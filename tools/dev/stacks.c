/* stacks PID: every thread's call stack, with names from the PDB */
#include <windows.h>
#include <dbghelp.h>
#include <tlhelp32.h>
#include <stdio.h>
#include <stdlib.h>
int main(int c, char** v) {
    DWORD pid = atoi(v[1]); HANDLE p = OpenProcess(PROCESS_ALL_ACCESS, 0, pid); if (!p) { printf("open %lu\n", GetLastError()); return 1; }
    SymSetOptions(SYMOPT_UNDNAME | SYMOPT_DEFERRED_LOADS); if (!SymInitialize(p, c > 2 ? v[2] : NULL, TRUE)) printf("sym %lu\n", GetLastError());
    HANDLE s = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0); THREADENTRY32 e = { sizeof e };
    for (BOOL ok = Thread32First(s, &e); ok; ok = Thread32Next(s, &e)) {
        if (e.th32OwnerProcessID != pid) continue;
        HANDLE t = OpenThread(THREAD_ALL_ACCESS, 0, e.th32ThreadID); if (!t) continue;
        SuspendThread(t); CONTEXT x; x.ContextFlags = CONTEXT_FULL; GetThreadContext(t, &x);
        void* a[24]; int n = 0; STACKFRAME64 f = {0};
        f.AddrPC.Offset = x.Rip; f.AddrStack.Offset = x.Rsp; f.AddrFrame.Offset = x.Rbp; f.AddrPC.Mode = f.AddrStack.Mode = f.AddrFrame.Mode = AddrModeFlat;
        while (n < 24 && StackWalk64(IMAGE_FILE_MACHINE_AMD64, p, t, &f, &x, 0, SymFunctionTableAccess64, SymGetModuleBase64, 0) && f.AddrPC.Offset) a[n++] = (void*)f.AddrPC.Offset;
        ResumeThread(t); CloseHandle(t);
        printf("T%lu", e.th32ThreadID);
        for (int i = 0; i < n; i++) { char b[sizeof(SYMBOL_INFO) + 256]; SYMBOL_INFO* y = (SYMBOL_INFO*)b; y->SizeOfStruct = sizeof *y; y->MaxNameLen = 255; DWORD64 d = 0;
            if (SymFromAddr(p, (DWORD64)a[i], &d, y)) printf(" < %s+%llx", y->Name, d); else printf(" < %p", a[i]); }
        printf("\n");
    }
    return 0;
}
