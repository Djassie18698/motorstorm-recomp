/* MotorStorm.exe, the program players start.
 *
 *   MotorStorm.exe                                 plays (asks for the disc copy when the game is not set up)
 *   MotorStorm.exe --prepare --game=PATH [--program=EBOOT.elf]
 *                                                  sets up without a window, prints "progress 0.4 Text" lines
 *   MotorStorm.exe PATH [EBOOT.elf]                the same in a console window (files dropped on the program)
 *
 * This file holds no code of the game. tools\setup.py makes that on the player's
 * PC, from their own copy, as game\bin\MotorStorm-game.exe.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shellapi.h>
#include <stdio.h>
#include <wchar.h>

#define N 4096
static wchar_t dir[N], data[N];

static int exists(const wchar_t* rel)
{
    wchar_t p[N];
    _snwprintf(p, N, L"%ls\\%ls", dir, rel);
    return GetFileAttributesW(p) != INVALID_FILE_ATTRIBUTES;
}

static void quote(wchar_t* out, const wchar_t* arg)     /* paths: no quotes inside; a trailing \ is doubled */
{
    size_t n = wcslen(arg);
    wcsncat(out, L" \"", N - wcslen(out) - 1);
    wcsncat(out, arg, N - wcslen(out) - 1);
    if (n && arg[n - 1] == L'\\') wcsncat(out, L"\\", N - wcslen(out) - 1);
    wcsncat(out, L"\"", N - wcslen(out) - 1);
}

/* Runs a command and waits. Everything it starts ends with this program. */
static DWORD run(wchar_t* cmd, const wchar_t* cwd, HANDLE log)
{
    STARTUPINFOW si = { sizeof si };
    PROCESS_INFORMATION pi;
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION li;
    HANDLE job = CreateJobObjectW(NULL, NULL);
    DWORD rc = 1;
    memset(&li, 0, sizeof li);
    li.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
    SetInformationJobObject(job, JobObjectExtendedLimitInformation, &li, sizeof li);
    si.dwFlags = STARTF_USESTDHANDLES;
    si.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
    si.hStdOutput = log ? log : GetStdHandle(STD_OUTPUT_HANDLE);
    si.hStdError = log ? log : GetStdHandle(STD_ERROR_HANDLE);
    if (!CreateProcessW(NULL, cmd, NULL, NULL, TRUE, CREATE_SUSPENDED | (log ? CREATE_NO_WINDOW : 0), NULL, cwd, &si, &pi))
        return GetLastError();
    AssignProcessToJobObject(job, pi.hProcess);
    ResumeThread(pi.hThread);
    WaitForSingleObject(pi.hProcess, INFINITE);
    GetExitCodeProcess(pi.hProcess, &rc);
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    CloseHandle(job);
    return rc;
}

static DWORD setup(int n, wchar_t** a)
{
    wchar_t cmd[N * 2] = L"";
    _snwprintf(cmd, N, L"\"%ls\\tools\\python\\python.exe\" -I -u \"%ls\\tools\\setup.py\"", dir, dir);
    for (int i = 0; i < n; i++) quote(cmd, a[i]);
    return run(cmd, dir, NULL);
}

static void def(const wchar_t* name, const wchar_t* value)
{
    if (!GetEnvironmentVariableW(name, NULL, 0)) SetEnvironmentVariableW(name, value);
}

static DWORD play(void)
{
    wchar_t p[N], cmd[N * 2];
    CreateDirectoryW(data, NULL);
    _snwprintf(p, N, L"%ls\\saves", data);   CreateDirectoryW(p, NULL); def(L"PS3_GAMEDATA_ROOT", p);
    _snwprintf(p, N, L"%ls\\shaders", data); CreateDirectoryW(p, NULL); def(L"RSX_SHADER_CACHE_DIR", p);
    _snwprintf(p, N, L"%ls\\logs", data);    CreateDirectoryW(p, NULL);
    static const wchar_t* const set[][2] = {
        { L"PS3_TITLE", L"MotorStorm" },
        { L"SPU_INTERP_UNLIFTED", L"1" },
        { L"PS3RECOMP_SPURS_WORKER_WAKE", L"1" },
        { L"PS3RECOMP_SPURS_STORE_WAKE", L"1" },
        { L"PS3RECOMP_GCM_PPU_PUT_KICK", L"1" },
        { L"PS3RECOMP_GCM_SPU_PUT_KICK", L"1" },
        { L"PS3RECOMP_GCM_FLIP_PACING", L"adaptive" },
        { L"PS3RECOMP_SPU_TASK_POOL", L"1" },
        { L"PS3RECOMP_SPU_LIVE_HOLDERS", L"1" },
        { L"SPU_DMA_REPEAT_SECS", L"86400" },
        { L"GCM_SEMA_ACQUIRE", L"1" },           /* the graphics queue waits for its commands, as on the console */
        { L"GCM_SEMA_ACQUIRE_MS", L"10000" },
    };
    for (size_t i = 0; i < sizeof set / sizeof *set; i++) def(set[i][0], set[i][1]);

    SECURITY_ATTRIBUTES sa = { sizeof sa, NULL, TRUE };
    wcsncat(p, L"\\motorstorm.log", N - wcslen(p) - 1);
    HANDLE log = CreateFileW(p, GENERIC_WRITE, FILE_SHARE_READ, &sa, CREATE_ALWAYS, 0, NULL);
    _snwprintf(cmd, N * 2, L"\"%ls\\game\\bin\\MotorStorm-game.exe\" \"%ls\\game\\disc\\PS3_GAME\\USRDIR\\EBOOT.elf\"", dir, dir);
    return run(cmd, dir, log == INVALID_HANDLE_VALUE ? NULL : log);
}

/* Set up in a console window of our own, so the player sees the progress. */
static DWORD setup_console(int n, wchar_t** a, const wchar_t* title)
{
    AllocConsole();
    SetConsoleTitleW(title);
    SECURITY_ATTRIBUTES sa = { sizeof sa, NULL, TRUE };
    HANDLE o = CreateFileW(L"CONOUT$", GENERIC_READ | GENERIC_WRITE, FILE_SHARE_WRITE | FILE_SHARE_READ, &sa, OPEN_EXISTING, 0, NULL);
    SetStdHandle(STD_OUTPUT_HANDLE, o);
    SetStdHandle(STD_ERROR_HANDLE, o);
    return setup(n, a);
}

/* The player's copy is here (EBOOT.elf comes last), but the game is not built, or from the sources before an update. */
static int outdated(void)
{
    if (!exists(L"game\\disc\\PS3_GAME\\USRDIR\\EBOOT.elf")) return 0;
    if (!exists(L"game\\ready.txt") || !exists(L"game\\bin\\MotorStorm-game.exe")) return 1;
    char id[2][64] = { "", "" };
    const wchar_t* f[2] = { L"game\\ready.txt", L"tools\\build-id.txt" };
    for (int i = 0; i < 2; i++) {
        wchar_t p[N];
        _snwprintf(p, N, L"%ls\\%ls", dir, f[i]);
        FILE* h = _wfopen(p, L"rb");
        if (!h) return 0;
        if (fscanf(h, "%63s", id[i]) != 1) id[i][0] = 0;
        fclose(h);
    }
    return strcmp(id[0], id[1]) != 0;
}

int WINAPI wWinMain(HINSTANCE h, HINSTANCE prev, PWSTR line, int show)
{
    int n;
    wchar_t** a = CommandLineToArgvW(GetCommandLineW(), &n);
    (void)h; (void)prev; (void)line; (void)show;
    GetModuleFileNameW(NULL, dir, N);
    *wcsrchr(dir, L'\\') = 0;
    if (!GetEnvironmentVariableW(L"RECOMPLAUNCHER_DATA", data, N)) _snwprintf(data, N, L"%ls\\data", dir);

    if (n > 1 && !wcscmp(a[1], L"--prepare")) return (int)setup(n - 2, a + 2);
    if (n > 1 && a[1][0] != L'-') {
        DWORD rc = setup_console(n - 1, a + 1, L"MotorStorm: setting up");
        MessageBoxW(NULL, rc ? L"The setup stopped. The console window says why." : L"MotorStorm is set up. Start MotorStorm.exe to play.",
                    L"MotorStorm", rc ? MB_ICONERROR : MB_ICONINFORMATION);
        return (int)rc;
    }
    if (outdated()) {
        if (setup_console(0, NULL, L"MotorStorm: building the game, a few minutes")) {
            MessageBoxW(NULL, L"Building the game failed. The console window says why.", L"MotorStorm", MB_ICONERROR);
            return 20;
        }
        CloseHandle(GetStdHandle(STD_OUTPUT_HANDLE));     /* an open handle keeps the window */
        SetStdHandle(STD_OUTPUT_HANDLE, NULL);
        SetStdHandle(STD_ERROR_HANDLE, NULL);
        FreeConsole();
    }
    if (!exists(L"game\\ready.txt") || !exists(L"game\\bin\\MotorStorm-game.exe")) {
        if (!GetEnvironmentVariableW(L"RECOMPLAUNCHER", NULL, 0))
            MessageBoxW(NULL, L"The game is not set up yet.\n\nSelect your disc copy (the .iso, or the folder with PS3_GAME) together with "
                              L"EBOOT.elf, and drop them on MotorStorm.exe. README.txt explains it.", L"MotorStorm", MB_ICONINFORMATION);
        return 20;
    }
    return (int)play();
}
