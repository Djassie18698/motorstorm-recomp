/* data\settings.ini: the player's settings, read when the game starts. Each one becomes an environment variable of the game.
 *
 * A value that is not one of a setting's choices counts as its default. Settings the file does not have yet (it is from an
 * older version) are added at its end; what the player wrote stays as it is. The names and values are also in
 * recomplauncher.json. Tested by tools/dev/settingstest.py.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

enum { CHOICES = 6 };
static const struct setting {
    const char *name, *value;           /* in the file, and its default */
    const wchar_t* env;                 /* the variable; NULL: a key */
    const char* choices[CHOICES];       /* the values the file may have */
    const char* text;                   /* the line above it in the file */
} setting[] = {
    { "fullscreen", "0", L"PS3RECOMP_FULLSCREEN", { "0", "1" }, "Full screen: 0 = off, 1 = on. F11 or Alt+Enter also switches it while you play." },
    { "shadows", "1", L"MS_SHADOWS", { "0", "1" }, "Shadows: 1 = on, 0 = off." },
    { "anisotropy", "0", L"RSX_ANISO", { "0", "2", "4", "8", "16" }, "Anisotropic filtering, sharper ground in the distance: 0 = as the game asks for it, 2, 4, 8 or 16." },
    { "antialiasing", "0", L"RSX_AA", { "0", "2" }, "Antialiasing, smoother edges: 0 = off, 2 = two samples a pixel." },
    { "render_scale", "100", L"RSX_SCALE", { "50", "75", "100", "150", "200" }, "Render scale in percent of 1280x720: 50, 75, 100, 150 (1080p) or 200 (1440p)." },
    { "window", "1280x720", L"RSX_WINDOW", { "1280x720", "1600x900", "1920x1080", "2560x1440", "3840x2160" }, "Size of the window: 1280x720, 1600x900, 1920x1080, 2560x1440 or 3840x2160." },
    { "motion_blur", "1", L"MS_MOTION_BLUR", { "1", "0" }, "Motion blur: 1 = on, 0 = off." },
    { "endless_boost", "0", L"MS_ENDLESS_BOOST", { "0", "1" }, "Cheat, endless boost: 1 = your boost never overheats, 0 = off. Your opponents stay as they are." },
    { "no_damage", "0", L"MS_NO_DAMAGE", { "0", "1" }, "Cheat, no damage: 1 = hits and explosions do not wreck you, 0 = off. Your opponents stay as they are." },
    { "key.up", "Up", NULL, { NULL }, "Keys: letters, digits, F2 to F12, Space, Return, Tab, Backspace, Shift, Ctrl, Alt, Up, Down, Left, Right,\n"
      "; Mouse Left, Mouse Right, Mouse Middle, Mouse 4, Mouse 5. Two keys for one button: key.cross=Z|Space" },
    { "key.down", "Down" }, { "key.left", "Left" }, { "key.right", "Right" },
    { "key.cross", "Z" }, { "key.circle", "X" }, { "key.square", "A" }, { "key.triangle", "S" },
    { "key.l1", "Q" }, { "key.r1", "W" }, { "key.l2", "1" }, { "key.r2", "2" },
    { "key.start", "Return" }, { "key.select", "Tab" },
};
enum { SETTINGS = sizeof setting / sizeof *setting };

static int key_code(const char* k)
{
    static const struct { const char* name; int vk; } key[] = {
        { "up", VK_UP }, { "down", VK_DOWN }, { "left", VK_LEFT }, { "right", VK_RIGHT }, { "space", VK_SPACE },
        { "return", VK_RETURN }, { "enter", VK_RETURN }, { "tab", VK_TAB }, { "backspace", VK_BACK }, { "shift", VK_SHIFT },
        { "ctrl", VK_CONTROL }, { "alt", VK_MENU }, { "mouse left", VK_LBUTTON }, { "mouse right", VK_RBUTTON },
        { "mouse middle", VK_MBUTTON }, { "mouse 4", VK_XBUTTON1 }, { "mouse 5", VK_XBUTTON2 },
    };
    if (k[0] && !k[1]) {
        if (k[0] >= 'a' && k[0] <= 'z') return k[0] - 32;
        return (k[0] >= 'A' && k[0] <= 'Z') || (k[0] >= '0' && k[0] <= '9') ? k[0] : 0;
    }
    for (size_t i = 0; i < sizeof key / sizeof *key; i++) if (!_stricmp(k, key[i].name)) return key[i].vk;
    int f = (k[0] == 'F' || k[0] == 'f') ? atoi(k + 1) : 0;
    return f >= 2 && f <= 12 && f != 11 ? VK_F1 + f - 1 : 0;        /* F1 is About, F11 full screen */
}

/* The codes of "Z|Space"; 0 = a name in it is not a key. Empty is allowed: no key for that button. */
static int key_codes(const char* value, int code[2])
{
    char v[64];
    int n = 0;
    strcpy(v, value);
    code[0] = code[1] = 0;
    for (char* q = v; q && *v; ) {
        char* next = strchr(q, '|');
        if (next) *next++ = 0;
        if (n == 2 || !(code[n++] = key_code(q))) return 0;
        q = next;
    }
    return 1;
}

static int valid(const struct setting* s, const char* v)
{
    int code[2];
    if (!s->env) return key_codes(v, code);
    for (int i = 0; i < CHOICES && s->choices[i]; i++) if (!strcmp(v, s->choices[i])) return 1;
    return 0;
}

static void write_setting(FILE* f, const struct setting* s)
{
    if (s->text) fprintf(f, "\n; %s\n", s->text);
    fprintf(f, "%s=%s\n", s->name, s->value);
}

static void settings(const wchar_t* path, void (*set)(const wchar_t* name, const wchar_t* value))
{
    char value[SETTINGS][64], line[256], keys[1024] = "";
    int have[SETTINGS] = { 0 }, missing = 0, last = '\n';
    wchar_t w[1024];
    for (int i = 0; i < SETTINGS; i++) strcpy(value[i], setting[i].value);
    FILE* f = _wfopen(path, L"r");
    if (f) {
        while (fgets(line, sizeof line, f)) {
            char k[32], v[64] = "";
            last = line[strlen(line) - 1];
            if (sscanf(line, " %31[a-z0-9._] = %63[^\r\n]", k, v) < 1 || !strchr(line, '=')) continue;
            for (size_t n = strlen(v); n && (v[n - 1] == ' ' || v[n - 1] == '\t'); ) v[--n] = 0;
            for (int i = 0; i < SETTINGS; i++) if (!strcmp(k, setting[i].name)) {
                have[i] = 1;
                if (setting[i].env && (!_stricmp(v, "true") || !_stricmp(v, "on"))) strcpy(v, "1");
                if (setting[i].env && (!_stricmp(v, "false") || !_stricmp(v, "off"))) strcpy(v, "0");
                strcpy(value[i], valid(&setting[i], v) ? v : setting[i].value);
            }
        }
        fclose(f);
        for (int i = 0; i < SETTINGS; i++) missing += !have[i];
        if (missing && (f = _wfopen(path, L"a"))) {
            if (last != '\n') fputs("\n", f);
            fputs("\n; Added by a newer version of MotorStorm:\n", f);
            for (int i = 0; i < SETTINGS; i++) if (!have[i]) write_setting(f, &setting[i]);
            fclose(f);
        }
    } else if (GetFileAttributesW(path) == INVALID_FILE_ATTRIBUTES && (f = _wfopen(path, L"w"))) {
        fputs("; MotorStorm settings, read when the game starts. A value that is not listed here counts as the default.\n", f);
        for (int i = 0; i < SETTINGS; i++) write_setting(f, &setting[i]);
        fclose(f);
    }
    for (int i = 0; i < SETTINGS; i++) {
        int code[2];
        if (setting[i].env) {
            _snwprintf(w, 1024, L"%hs", value[i]);
            set(setting[i].env, w);
            continue;
        }
        key_codes(value[i], code);
        for (int n = 0; n < 2; n++) if (code[n] || !n)
            snprintf(keys + strlen(keys), sizeof keys - strlen(keys), "%s%s=%d", *keys ? "," : "", setting[i].name + 4, code[n]);
    }
    _snwprintf(w, 1024, L"%hs", keys);
    set(L"PAD_KEYS", w);
}
