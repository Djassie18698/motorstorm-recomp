import ctypes as C
class L(C.Structure): _fields_=[("n",C.c_uint),("t",C.c_uint)]
l=L(8,0); C.windll.user32.GetLastInputInfo(C.byref(l)); print(int((C.windll.kernel32.GetTickCount()-l.t)/1000))
