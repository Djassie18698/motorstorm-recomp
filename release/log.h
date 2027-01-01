/* What the game says, on its way to data\logs\motorstorm.log, so that a player's log tells something and stays small:
 *   - the first lines name the version and the computer
 *   - a line that comes again and again, with other numbers in it, is written KEEP times and then only counted;
 *     every minute one line has the counts
 *   - the game's folder and the player's own folder are left out of paths
 *   - after LIMIT bytes only the lines that matter() are still written, in the RESERVE, and one line says so
 *   - the last LAST lines are repeated at the end, complete: what happened before a crash
 * MS_LOG_ALL=1 writes every line. The game writes into a pipe and is not held up by any of this. */
#include <windows.h>
#include <intrin.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define KEEP 5
#define LAST 150
#define KEYS 4096               /* different lines; more than that are not told apart any more */
#define LINE 1000               /* the rest of a longer line is dropped */
/* RecompLauncher sends at most the last 2 MB of a log. LIMIT + RESERVE + the last lines (151 KB) stay under 2,000,000 bytes. */
#ifndef LIMIT
#define LIMIT 1500000
#endif
#define RESERVE 320000          /* more than four hours of [status] lines, one in five seconds */
#ifndef VERSION
#define VERSION "development"
#endif

struct key { unsigned long long hash; unsigned total, lately; char text[72]; };
static struct key keys[KEYS + 1];                       /* the last one is for all lines that found no place */
static char last[LAST][LINE + 8], home[2][1024];
static unsigned long long lines, written;
static HANDLE log_out;
static int log_all, full;                               /* full: lines were left out because of LIMIT */

static void out(const char* s)
{
    DWORD n;
    WriteFile(log_out, s, (DWORD)strlen(s), &n, NULL);
    written += strlen(s);
}

/* Lines that say how fast it ran, what did not reach the screen and how it ended. */
static int matter(const char* s)
{
    return !strncmp(s, "[status]", 8) || !strncmp(s, "[CRASH]", 7) || !strncmp(s, "[quit]", 6) || strstr(s, "Present failed") != NULL;
}

/* Whole lines, with their end. */
static void put(const char* s)
{
    if (written + strlen(s) <= LIMIT && !full) { out(s); return; }
    if (!full) {
        full = 1;
        out("[log] this file is full: from here on only the lines about speed, pictures and how it ended, the rest is left out\r\n");
    }
    if (matter(s) && written + strlen(s) <= LIMIT + RESERVE) out(s);
}

static int same(char a, char b)                         /* as Windows compares paths, for plain letters */
{
    if (a == '/') a = '\\';
    if (b == '/') b = '\\';
    if (a >= 'A' && a <= 'Z') a += 32;
    if (b >= 'A' && b <= 'Z') b += 32;
    return a == b;
}

static void hide(char* s)                               /* the names of folders */
{
    static const char* const with[2] = { "<game>", "<user>" };
    for (int h = 0; h < 2; h++) {
        const size_t n = strlen(home[h]);
        if (n < 4) continue;                            /* C:\ and the like tell nothing */
        for (char* p = s; *p; p++) {
            size_t i = 0;
            while (i < n && p[i] && same(p[i], home[h][i])) i++;
            if (i < n) continue;
            memmove(p + 6, p + n, strlen(p + n) + 1);   /* one_line's buffer has room for that */
            memcpy(p, with[h], 6);
        }
    }
}

/* The line without its numbers: hexadecimal ones too, but not letters within a word. */
static unsigned long long key_of(const char* s)
{
    unsigned long long h = 14695981039346656037ull;
    while (*s) {
        const char* p = s;
        int digit = 0;
        while ((*p >= '0' && *p <= '9') || (*p >= 'a' && *p <= 'z') || (*p >= 'A' && *p <= 'Z') || *p == '_') {
            if (*p >= '0' && *p <= '9') digit = 1;
            p++;
        }
        if (digit) { h = (h ^ '#') * 1099511628211ull; s = p; }         /* 0x1F, 12, t3: a word with a digit in it */
        else if (p > s) for (; s < p; s++) h = (h ^ (unsigned char)*s) * 1099511628211ull;
        else { h = (h ^ (unsigned char)*s) * 1099511628211ull; s++; }
    }
    return h ? h : 1;
}

static void counts(void)
{
    char b[200];
    int first = 1;
    for (int n = 0; n < 8; n++) {                       /* the eight that came most */
        struct key* k = NULL;
        for (int i = 0; i <= KEYS; i++) if (keys[i].lately && (!k || keys[i].lately > k->lately)) k = &keys[i];
        if (!k) break;
        if (first) put("[log] left out since the last count:\r\n");
        first = 0;
        snprintf(b, sizeof b, "[log] %7u x %s\r\n", k->lately, k->text);
        put(b);
        k->lately = 0;
    }
    for (int i = 0; i <= KEYS; i++) keys[i].lately = 0;
}

static void one_line(char* s)
{
    static ULONGLONG minute;
    static unsigned waiting;
    size_t n = strlen(s);
    while (n && (s[n - 1] == '\r' || s[n - 1] == ' ')) s[--n] = 0;
    hide(s);
    if (strlen(s) > LINE) s[LINE] = 0;                  /* a short folder makes it longer */
    strcpy(last[lines++ % LAST], s);
    if (!log_all && s[0] && !matter(s)) {
        const unsigned long long h = key_of(s);
        unsigned i = (unsigned)(h % KEYS), tries = 0;
        while (keys[i].hash && keys[i].hash != h && ++tries < 64) i = (i + 1) % KEYS;
        struct key* k = tries < 64 ? &keys[i] : &keys[KEYS];
        if (!k->hash) {
            k->hash = h;
            snprintf(k->text, sizeof k->text, "%s", k == &keys[KEYS] ? "(other lines)" : s);
        }
        if (k->total++ >= KEEP) { k->lately++; waiting++; s = NULL; }
    }
    const ULONGLONG t = GetTickCount64();
    if (!minute) minute = t;
    if (waiting && t - minute >= 60000) { counts(); waiting = 0; minute = t; }
    if (s) { strcat(s, "\r\n"); put(s); }               /* one_line's buffer has room for that */
}

static DWORD WINAPI log_reader(LPVOID in)
{
    static char b[65536], line[LINE + 512];
    DWORD got, n = 0;
    while (ReadFile((HANDLE)in, b, sizeof b, &got, NULL) && got)
        for (DWORD i = 0; i < got; i++) {
            if (b[i] == '\n') { line[n] = 0; one_line(line); n = 0; }
            else if (n < LINE - 8 && b[i]) line[n++] = b[i];
        }
    if (n) { line[n] = 0; one_line(line); }
    return 0;
}

static void computer(void)
{
    char b[600], cpu[52] = "", win[64] = "?", build[32] = "?";
    int r[4];
    DWORD len = 0, ubr = 0, z = sizeof ubr;
    unsigned cores = 0;
    __cpuid(r, 0x80000000);
    if ((unsigned)r[0] >= 0x80000004u) for (int i = 0; i < 3; i++) { __cpuid(r, 0x80000002 + i); memcpy(cpu + 16 * i, r, 16); }
    GetLogicalProcessorInformationEx(RelationProcessorCore, NULL, &len);
    char* p = len ? malloc(len) : NULL;
    if (p && GetLogicalProcessorInformationEx(RelationProcessorCore, (void*)p, &len))
        for (DWORD at = 0; at < len; at += ((PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX)(p + at))->Size) cores++;
    free(p);
    MEMORYSTATUSEX m = { sizeof m };
    GlobalMemoryStatusEx(&m);
    const char* key = "SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion";
    z = sizeof win;   RegGetValueA(HKEY_LOCAL_MACHINE, key, "DisplayVersion", RRF_RT_REG_SZ, NULL, win, &z);
    z = sizeof build; RegGetValueA(HKEY_LOCAL_MACHINE, key, "CurrentBuildNumber", RRF_RT_REG_SZ, NULL, build, &z);
    z = sizeof ubr;   RegGetValueA(HKEY_LOCAL_MACHINE, key, "UBR", RRF_RT_REG_DWORD, NULL, &ubr, &z);
    const char* c = cpu;
    while (*c == ' ') c++;
    for (size_t n = strlen(cpu); n && cpu[n - 1] == ' '; ) cpu[--n] = 0;
    snprintf(b, sizeof b, "MotorStorm for Windows, version " VERSION "\r\nWindows build %s.%lu (%s)\r\nProcessor: %s, %u cores, %lu threads\r\n"
             "Memory: %.1f GB, %.1f GB free\r\n", build, ubr, win, c, cores, GetActiveProcessorCount(ALL_PROCESSOR_GROUPS),
             m.ullTotalPhys / 1073741824.0, m.ullAvailPhys / 1073741824.0);
    put(b);
}

/* Opens the log and gives the end of the pipe the game writes to, NULL if that fails (then there is no log). */
static HANDLE log_open(const wchar_t* path, const wchar_t* game, HANDLE* reader)
{
    SECURITY_ATTRIBUTES sa = { sizeof sa, NULL, TRUE };
    HANDLE in, to;
    wchar_t u[1024];
    log_out = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, 0, NULL);
    if (log_out == INVALID_HANDLE_VALUE) return NULL;
    if (!CreatePipe(&in, &to, &sa, 1 << 20)) return NULL;
    SetHandleInformation(in, HANDLE_FLAG_INHERIT, 0);
    log_all = GetEnvironmentVariableW(L"MS_LOG_ALL", NULL, 0) > 1;
    if (!WideCharToMultiByte(CP_UTF8, 0, game, -1, home[0], sizeof home[0], NULL, NULL)) home[0][0] = 0;
    const DWORD n = GetEnvironmentVariableW(L"USERPROFILE", u, 1024);
    if (!n || n >= 1024 || !WideCharToMultiByte(CP_UTF8, 0, u, -1, home[1], sizeof home[1], NULL, NULL)) home[1][0] = 0;
    computer();
    *reader = CreateThread(NULL, 0, log_reader, in, 0, NULL);
    return to;
}

/* After the game has ended and the pipe is closed: the counts, the last lines, how it ended. */
static void log_close(HANDLE reader, DWORD rc, ULONGLONG ms)
{
    char b[120];
    if (WaitForSingleObject(reader, 5000) != WAIT_OBJECT_0) return;     /* something still has the pipe */
    counts();
    if ((!log_all || full) && lines) {                  /* from here on with out(): there is always room for the end */
        out("\r\n[log] the last lines, complete:\r\n");
        for (unsigned long long i = lines > LAST ? lines - LAST : 0; i < lines; i++) { out(last[i % LAST]); out("\r\n"); }
    }
    snprintf(b, sizeof b, "\r\n[log] the game ended after %llu:%02llu with code %lu (0x%08lX)\r\n", ms / 60000, ms / 1000 % 60, rc, rc);
    out(b);
    CloseHandle(log_out);
}
