/* Print the call stack of every thread of a running process.
 *
 *     stacks.exe <pid> [frames per thread, default 14]
 *
 * For a port that hangs: which thread waits, and for what. Only looks; each
 * thread is suspended for the moment its stack is walked.
 * Build: tools\stacks.bat                                                     */
#include <windows.h>
#include <tlhelp32.h>
#include <dbghelp.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char** argv)
{
    if (argc < 2) { puts("stacks.exe <pid> [frames]"); return 2; }
    DWORD pid = (DWORD)atoi(argv[1]);
    int max = argc > 2 ? atoi(argv[2]) : 14;
    HANDLE p = OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, FALSE, pid);
    if (!p) { printf("cannot open process %lu: %lu\n", pid, GetLastError()); return 1; }
    SymSetOptions(SYMOPT_UNDNAME | SYMOPT_LOAD_LINES | SYMOPT_DEFERRED_LOADS | SYMOPT_FAIL_CRITICAL_ERRORS);
    if (!SymInitialize(p, NULL, TRUE)) { printf("SymInitialize: %lu\n", GetLastError()); return 1; }

    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
    THREADENTRY32 te = { sizeof te };
    for (BOOL ok = Thread32First(snap, &te); ok; ok = Thread32Next(snap, &te)) {
        if (te.th32OwnerProcessID != pid) continue;
        HANDLE t = OpenThread(THREAD_ALL_ACCESS, FALSE, te.th32ThreadID);
        if (!t) continue;
        FILETIME c, e, k, u;
        GetThreadTimes(t, &c, &e, &k, &u);
        ULONGLONG ms = ((((ULONGLONG)k.dwHighDateTime << 32) | k.dwLowDateTime) +
                        (((ULONGLONG)u.dwHighDateTime << 32) | u.dwLowDateTime)) / 10000;
        printf("\nthread %lu  cpu %llu ms\n", te.th32ThreadID, ms);
        CONTEXT ctx; memset(&ctx, 0, sizeof ctx);
        ctx.ContextFlags = CONTEXT_FULL;
        SuspendThread(t);
        if (GetThreadContext(t, &ctx)) {
            STACKFRAME64 f; memset(&f, 0, sizeof f);
            f.AddrPC.Offset = ctx.Rip;    f.AddrPC.Mode = AddrModeFlat;
            f.AddrFrame.Offset = ctx.Rbp; f.AddrFrame.Mode = AddrModeFlat;
            f.AddrStack.Offset = ctx.Rsp; f.AddrStack.Mode = AddrModeFlat;
            for (int i = 0; i < max && StackWalk64(IMAGE_FILE_MACHINE_AMD64, p, t, &f, &ctx, NULL,
                                                   SymFunctionTableAccess64, SymGetModuleBase64, NULL); i++) {
                char b[sizeof(SYMBOL_INFO) + 512];
                SYMBOL_INFO* s = (SYMBOL_INFO*)b;
                memset(s, 0, sizeof *s); s->SizeOfStruct = sizeof *s; s->MaxNameLen = 511;
                DWORD64 d = 0; DWORD ld = 0;
                IMAGEHLP_LINE64 l = { sizeof l };
                IMAGEHLP_MODULE64 m; memset(&m, 0, sizeof m); m.SizeOfStruct = sizeof m;
                SymGetModuleInfo64(p, f.AddrPC.Offset, &m);
                BOOL hs = SymFromAddr(p, f.AddrPC.Offset, &d, s);
                BOOL hl = SymGetLineFromAddr64(p, f.AddrPC.Offset, &ld, &l);
                const char* fn = hl ? strrchr(l.FileName, '\\') : NULL;
                printf("  %2d %s!%s+0x%llx", i, m.ModuleName[0] ? m.ModuleName : "?", hs ? s->Name : "?", d);
                if (hl) printf("  (%s:%lu)", fn ? fn + 1 : l.FileName, l.LineNumber);
                putchar('\n');
            }
        }
        ResumeThread(t);
        CloseHandle(t);
    }
    return 0;
}
