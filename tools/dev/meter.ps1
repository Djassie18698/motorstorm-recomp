param([int]$Secs=70)
Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices; using System.Collections.Generic; using System.Diagnostics;
[ComImport,Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class Enu{}
[Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IEnu{int a(int f,int m,out IntPtr p);int Def(int f,int r,out IDev d);}
[Guid("D666063F-1587-4E43-81F1-B948E807363F"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IDev{int Activate(ref Guid i,int c,IntPtr p,[MarshalAs(UnmanagedType.IUnknown)] out object o);}
[Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IMgr{int a();int b();int Enum(out ISesE e);}
[Guid("E2F5BB11-0570-40CA-ACDD-3AA01277DEE8"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface ISesE{int Count(out int n);int Get(int i,[MarshalAs(UnmanagedType.IUnknown)] out object s);}
[Guid("bfb7ff88-7239-4fc9-8fa2-07c950be9c6d"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface ICtl2{int a();int b();int c();int d();int e();int f();int g();int h();int i();int j();int k();int Pid(out uint p);}
[Guid("C02216F6-8C67-4B5B-9D00-D008E73E0064"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IMeter{int Peak(out float p);}
public class M{ public static int seen; public static float Peak(string name){ float best=0; seen=0; IDev d; ((IEnu)new Enu()).Def(0,0,out d); var g=typeof(IMgr).GUID; object o; d.Activate(ref g,23,IntPtr.Zero,out o); ISesE e; ((IMgr)o).Enum(out e); int n; e.Count(out n);
 for(int i=0;i<n;i++){ object s; e.Get(i,out s); uint p; ((ICtl2)s).Pid(out p); string q=""; try{q=Process.GetProcessById((int)p).ProcessName;}catch{} if(!q.StartsWith(name))continue; seen++; float f; ((IMeter)s).Peak(out f); if(f>best)best=f; } return best; } }
'@
$max=0; $s=0; $end=(Get-Date).AddSeconds($Secs)
while((Get-Date) -lt $end){ $v=[M]::Peak('MotorStorm'); if([M]::seen){$s++}; if($v -gt $max){$max=$v}; Start-Sleep -Milliseconds 100 }
"samples with the game's sound session: $s, loudest: $max"
