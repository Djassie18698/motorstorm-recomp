/* prof PID SYMDIR NAME SECS: samples every thread called NAME; leaf functions, and the top two frames */
#include <windows.h>
#include <dbghelp.h>
#include <tlhelp32.h>
#include <stdio.h>
#include <stdlib.h>
typedef struct { char n[200]; int c; } E; static E L[600], Q[900]; static E R[3000]; static E Z[6000]; static int nl, nq, nr, nz;
static void add(E* e, int* n, int max, const char* s) { for (int i = 0; i < *n; i++) if (!strcmp(e[i].n, s)) { e[i].c++; return; } if (*n < max) { snprintf(e[*n].n, 200, "%s", s); e[(*n)++].c = 1; } }
static int cmp(const void* a, const void* b) { return ((E*)b)->c - ((E*)a)->c; }
int main(int c, char** v) {
    DWORD pid = atoi(v[1]); HANDLE p = OpenProcess(PROCESS_ALL_ACCESS, 0, pid); if (!p) return 1;
    SymSetOptions(SYMOPT_UNDNAME | SYMOPT_DEFERRED_LOADS | SYMOPT_LOAD_LINES); SymInitialize(p, v[2], TRUE);
    wchar_t want[64]; MultiByteToWideChar(CP_UTF8, 0, v[3], -1, want, 64); HANDLE T[32]; int n = 0;
    HANDLE s = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0); THREADENTRY32 e = { sizeof e };
    for (BOOL ok = Thread32First(s, &e); ok; ok = Thread32Next(s, &e)) if (e.th32OwnerProcessID == pid && n < 32) {
        HANDLE t = OpenThread(THREAD_ALL_ACCESS, 0, e.th32ThreadID); PWSTR d = 0; if (t && SUCCEEDED(GetThreadDescription(t, &d)) && d && (want[0]=='-' ? !d[0] : !wcscmp(d, want))) T[n++] = t; }
    if (want[0]=='-') { ULONGLONG u0[32]; FILETIME a,b,k,u; int best=0; ULONGLONG bv=0; for (int i=0;i<n;i++){GetThreadTimes(T[i],&a,&b,&k,&u);u0[i]=((ULONGLONG)u.dwHighDateTime<<32)|u.dwLowDateTime;} Sleep(700); for (int i=0;i<n;i++){GetThreadTimes(T[i],&a,&b,&k,&u);ULONGLONG q=(((ULONGLONG)u.dwHighDateTime<<32)|u.dwLowDateTime)-u0[i]; if(q>bv){bv=q;best=i;}} T[0]=T[best]; n=1; printf("busiest unnamed: %.2f cores\n", bv/7e6); }
    printf("%d threads\n", n); ULONGLONG end = GetTickCount64() + 1000 * atoi(v[4]); int tot = 0, wait = 0; timeBeginPeriod(1);
    while (GetTickCount64() < end) { for (int k = 0; k < n; k++) {
        SuspendThread(T[k]); CONTEXT x; x.ContextFlags = CONTEXT_FULL; GetThreadContext(T[k], &x); DWORD64 a[3]; int m = 0; STACKFRAME64 f = {0};
        f.AddrPC.Offset = x.Rip; f.AddrStack.Offset = x.Rsp; f.AddrFrame.Offset = x.Rbp; f.AddrPC.Mode = f.AddrStack.Mode = f.AddrFrame.Mode = AddrModeFlat;
        while (m < 3 && StackWalk64(IMAGE_FILE_MACHINE_AMD64, p, T[k], &f, &x, 0, SymFunctionTableAccess64, SymGetModuleBase64, 0) && f.AddrPC.Offset) a[m++] = f.AddrPC.Offset;
        ResumeThread(T[k]); char full[200] = "", leaf[200] = "?";
        for (int i = 0; i < m; i++) { char b[sizeof(SYMBOL_INFO) + 128]; SYMBOL_INFO* y = (SYMBOL_INFO*)b; y->SizeOfStruct = sizeof *y; y->MaxNameLen = 127; DWORD64 d;
            const char* nm = SymFromAddr(p, a[i], &d, y) ? y->Name : "?"; if (!i) { char o[160]; snprintf(leaf, 200, "%.150s", nm); } strncat(full, nm, 60); strncat(full, " < ", 199 - strlen(full)); }
        if (m) { char q[64]; DWORD64 b0 = SymGetModuleBase64(p, a[0]); snprintf(q, 64, "%llx %.30s", a[0] - b0, leaf); add(Z, &nz, 6000, q); }
        { IMAGEHLP_LINE64 li = { sizeof li }; DWORD dd; if (m && SymGetLineFromAddr64(p, a[0], &dd, &li)) { char q[200]; const char* f0 = strrchr(li.FileName, '\\'); snprintf(q, 200, "%.40s %s:%lu", leaf, f0 ? f0 + 1 : li.FileName, li.LineNumber); add(R, &nr, 3000, q); } }
        tot++; if (!strncmp(leaf, "Zw", 2) || !strncmp(leaf, "Nt", 2)) wait++; add(L, &nl, 600, leaf); add(Q, &nq, 900, full); } Sleep(1); }
    printf("%d samples, waiting %.0f%%\n", tot, 100.0 * wait / (tot ? tot : 1)); qsort(L, nl, sizeof(E), cmp); qsort(Q, nq, sizeof(E), cmp);
    for (int i = 0; i < 24 && i < nl; i++) printf("%5.1f%%  %s\n", 100.0 * L[i].c / tot, L[i].n); puts("--"); for (int i = 0; i < 14 && i < nq; i++) printf("%5.1f%%  %s\n", 100.0 * Q[i].c / tot, Q[i].n);
    qsort(R, nr, sizeof(E), cmp); puts("-- lines"); for (int i = 0; i < 40 && i < nr; i++) printf("%5.1f%%  %s\n", 100.0 * R[i].c / tot, R[i].n);
    if (c > 5) { FILE* f = fopen(v[5], "w"); for (int i = 0; i < nz; i++) fprintf(f, "%d %s\n", Z[i].c, Z[i].n); fclose(f); }
    return 0; }
