# start the shipped MotorStorm.exe like a player, drive the menus, take pictures of the child's window
import sys,os,subprocess,time
sys.path.insert(0,"tools"); sys.argv=["x"]+sys.argv[1:]
folder,name,secs=sys.argv[1],sys.argv[2],int(sys.argv[3]); shots=[int(x) for x in sys.argv[4].split(",")]
src=open("tools/boot.py",encoding="utf-8").read(); src=src[:src.index("ap = argparse")]
import types; m=types.ModuleType("boot"); m.__file__=os.path.abspath("tools/boot.py"); exec(compile(src,"boot.py","exec"),m.__dict__)
out=os.path.join("build/runs",name); os.makedirs(out,exist_ok=True)
env={k:v for k,v in os.environ.items() if not k.startswith(("PS3","RSX","SPU"))}
env["PATH"]=r"C:\Windows\System32;C:\Windows"
env.update(PS3_WINDOW_QUIET="1",PS3_MUTE="1",PAD_SCRIPT="16:0x4000,28:0x4000,38:0x0008,48:0x4000,58:0x4000,68:0x4000,78:0x4000,90:0x4000,100:0x4000,110:0x4000,118:0x0200:80")
p=subprocess.Popen([os.path.abspath(folder+"/MotorStorm.exe")],env=env); t=time.time(); child=None
while (time.time()-t<secs or not child) and p.poll() is None:
    time.sleep(.2)
    if not child:
        r=subprocess.run(["powershell","-NoProfile","-c",f"(Get-CimInstance Win32_Process -Filter \"ParentProcessId={p.pid} and Name='MotorStorm-game.exe'\").ProcessId"],capture_output=True,text=True).stdout.split()
        child=int(r[0]) if r else None
        if child: t=time.time(); print("game started",flush=True)
        elif time.time()-t<330: continue
    if shots and time.time()-t>shots[0]:
        s=shots.pop(0); w=m.windows(child); print(s,"window",len(w), m.shot(w[0],__import__("pathlib").Path(out)/f"shot_{s}.png") if w else None,flush=True)
print("exit",p.poll(),"after",int(time.time()-t),"s"); p.kill(); time.sleep(1)
print("child still running:",subprocess.run(["tasklist","/FI",f"PID eq {child}"],capture_output=True,text=True).stdout.count("MotorStorm"))
