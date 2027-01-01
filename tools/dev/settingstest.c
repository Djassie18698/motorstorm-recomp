/* settingstest FILE: reads data\settings.ini as the launcher does (release/settings.h) and prints what the game would get. See settingstest.py. */
#include "../../release/settings.h"
static void show(const wchar_t* name, const wchar_t* value) { printf("%ls=%ls\n", name, value); }
int wmain(int c, wchar_t** a)
{
    if (c != 2) return 1;
    settings(a[1], show);
    return 0;
}
