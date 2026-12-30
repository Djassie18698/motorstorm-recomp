"""Full screen test on a desktop of its own, not shown to anyone."""
import ctypes as C, os, subprocess, sys, time, runpy
from ctypes import wintypes as W
u=C.WinDLL("user32",use_last_error=True); k=C.WinDLL("kernel32",use_last_error=True)
u.CreateDesktopW.restype=C.c_void_p; u.SetThreadDesktop.argtypes=[C.c_void_p]
d=u.CreateDesktopW("ms_test",None,None,0,0x10000000,None); assert d
src=open("tools/boot.py",encoding="utf-8").read(); ns={"os":os,"P":__import__("pathlib").Path("I:/Recomps/MotorStorm")}
exec(src[src.index("ENV = {"):src.index("u, g =")],ns)
env={**os.environ,**ns["ENV"],"PS3_GAMEDATA_ROOT":"I:/Recomps/MotorStorm/build/sv/a","PAD_NO_KEYBOARD":"1","PS3RECOMP_FULLSCREEN":sys.argv[1]}; env.pop("PS3_WINDOW_QUIET"); env["PS3RECOMP_ABOUT"]="test text"; env["PS3RECOMP_ABOUT_URL"]="https://recomp.fyi/"
si=subprocess.STARTUPINFO(); 
class SI(C.Structure): _fields_=[("cb",W.DWORD),("r",W.LPWSTR),("desk",W.LPWSTR),("title",W.LPWSTR)]+[(f"a{i}",W.DWORD) for i in range(8)]+[("sw",W.WORD),("r2",W.WORD),("p",C.c_void_p),("i",W.HANDLE),("o",W.HANDLE),("e",W.HANDLE)]
class PI(C.Structure): _fields_=[("h",W.HANDLE),("t",W.HANDLE),("pid",W.DWORD),("tid",W.DWORD)]
s=SI(); s.cb=C.sizeof(s); s.desk="ms_test"; pi=PI()
block="".join(f"{a}={b}\0" for a,b in env.items())+"\0"
cmd=C.create_unicode_buffer('"I:\\Recomps\\MotorStorm\\build\\port\\MotorStorm.exe" "I:\\Recomps\\MotorStorm\\game\\disc\\PS3_GAME\\USRDIR\\EBOOT.elf"')
assert k.CreateProcessW(None,cmd,None,None,False,0x400|0x08000000,C.create_unicode_buffer(block),"I:\\Recomps\\MotorStorm",C.byref(s),C.byref(pi)),C.get_last_error()
try:
    assert u.SetThreadDesktop(d); u.SetProcessDPIAware(); time.sleep(28); hw=[]
    @C.WINFUNCTYPE(C.c_bool,W.HWND,W.LPARAM)
    def cb(h,l):
        b=C.create_unicode_buffer(64); u.GetClassNameW(h,b,64)
        if b.value=="ps3recomp_d3d12": hw.append(h)
        return True
    u.EnumDesktopWindows(C.c_void_p(d),cb,0); h=hw[0]; v=u.FindWindowExW(h,None,"Static",None)
    def show(what):
        time.sleep(1.5); a=W.RECT(); b=W.RECT(); u.GetWindowRect(h,C.byref(a)); u.GetWindowRect(v,C.byref(b)); t=C.create_unicode_buffer(200); u.GetWindowTextW(h,t,200)
        print("%-10s window %s picture %s hung %d | %s"%(what,(a.left,a.top,a.right,a.bottom),(b.left,b.top,b.right,b.bottom),u.IsHungAppWindow(h),t.value),flush=True)
    show("start"); 
    u.PostMessageW(h,0x100,0x70,1); time.sleep(1.5); b=u.FindWindowW("#32770","About"); print("About box:",bool(b)); u.PostMessageW(b,0x111,7,0); time.sleep(.7); print("closed:",not u.IsWindow(b))
    for n,msg,key in (("F11",0x100,0x7A),("F11",0x100,0x7A),("Alt+Enter",0x104,13),("Esc",0x100,0x1B)): u.PostMessageW(h,msg,key,0x20000001 if msg==0x104 else 1); show(n)
    u.PostMessageW(h,0x100,0x1B,1); print("Esc in window: ended", k.WaitForSingleObject(pi.h,15000)==0)
finally: k.TerminateProcess(pi.h,1)
