"""Window test: wintest.py PID OUTDIR [full]  -- resizes the game's window, checks the picture's area, switches full screen."""
import ctypes as C, sys, time
from ctypes import wintypes as W
u=C.windll.user32; u.SetProcessDPIAware()
pid=int(sys.argv[1]); hw=[]
@C.WINFUNCTYPE(C.c_bool,W.HWND,W.LPARAM)
def cb(h,l):
    p=W.DWORD(); u.GetWindowThreadProcessId(h,C.byref(p)); b=C.create_unicode_buffer(64); u.GetClassNameW(h,b,64)
    if p.value==pid and b.value=="ps3recomp_d3d12": hw.append(h)
    return True
u.EnumWindows(cb,0); h=hw[0]; v=u.FindWindowExW(h,None,"Static",None)
def show(what):
    time.sleep(1.5); a=W.RECT(); b=W.RECT(); u.GetWindowRect(h,C.byref(a)); u.GetWindowRect(v,C.byref(b)); c=W.RECT(); u.GetClientRect(h,C.byref(c))
    w,k=b.right-b.left,b.bottom-b.top
    print(what,"client",c.right,c.bottom,"picture",w,k,"ratio %.3f"%(w/k),"window at",a.left,a.top,"hung",u.IsHungAppWindow(h),flush=True)
show("start")
r=W.RECT(); u.GetWindowRect(h,C.byref(r))
for w,k in ((1600,700),(900,1000),(2560,1440)):
    u.SetWindowPos(h,None,0,0,w,k,2|4|0x10); show(f"{w}x{k}")
u.SetWindowPos(h,None,0,0,r.right-r.left,r.bottom-r.top,2|4|0x10)
class L(C.Structure): _fields_=[("n",C.c_uint),("t",C.c_uint)]
l=L(8,0); u.GetLastInputInfo(C.byref(l)); idle=(C.windll.kernel32.GetTickCount()-l.t)/1000; print("idle s",round(idle))
if "full" in sys.argv and idle>120:
    u.PostMessageW(h,0x100,0x7A,1); show("F11"); u.PostMessageW(h,0x100,0x1B,1); show("Esc"); print("alive",bool(u.IsWindow(h)))
