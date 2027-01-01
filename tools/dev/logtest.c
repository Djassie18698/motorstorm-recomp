/* logtest IN OUT GAMEFOLDER: the file IN goes through the launcher's log (release/log.h) as if the game wrote it. See logtest.py. */
#include "../../release/log.h"
int wmain(int c, wchar_t** a)
{
    static char b[65536];
    DWORD n, m;
    HANDLE r, w = c == 4 ? log_open(a[2], a[3], &r) : NULL;
    HANDLE f = w ? CreateFileW(a[1], GENERIC_READ, 7, NULL, OPEN_EXISTING, 0, NULL) : INVALID_HANDLE_VALUE;
    if (f == INVALID_HANDLE_VALUE) return 1;
    while (ReadFile(f, b, sizeof b, &n, NULL) && n) WriteFile(w, b, n, &m, NULL);
    CloseHandle(w);
    log_close(r, 0xC0000005, 155000);
    return 0;
}
