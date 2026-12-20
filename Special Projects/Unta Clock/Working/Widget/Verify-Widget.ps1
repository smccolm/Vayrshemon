# Only inspect and right-click a window belonging to this installed clock.
$ErrorActionPreference='Stop'
$exe=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Programs\Meridian Clock\Meridian Clock.exe'
$shortcut=Join-Path ([Environment]::GetFolderPath('Startup')) 'Meridian Clock.lnk'
$link=(New-Object -ComObject WScript.Shell).CreateShortcut($shortcut)
if ($link.TargetPath -ne $exe -or $link.Arguments) {throw 'Invalid sign-in link.'}
if ((Get-FileHash -LiteralPath $exe).Hash -ne (Get-FileHash -LiteralPath (Join-Path $PSScriptRoot '..\..\Meridian Clock.exe')).Hash) {throw 'Different installed version.'}
$instances=@(Get-Process -Name 'Meridian Clock' -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq $exe})
if ($instances.Count -ne 1) {throw "Expected one running clock, found $($instances.Count)."}
Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public static class InspectClock {
    [StructLayout(LayoutKind.Sequential)] public struct Bounds {public int l,t,r,b;}
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] public struct Info {
        public int size; public Bounds bounds,work; public int flags;
        [MarshalAs(UnmanagedType.ByValTStr,SizeConst=32)] public string device;
    }
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern IntPtr FindWindow(string cls,string title);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h,out Bounds rect);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,StringBuilder title,int size);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern IntPtr MonitorFromWindow(IntPtr h,uint flag);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern bool GetMonitorInfo(IntPtr m,ref Info info);
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr h);
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr mode);
    [DllImport("user32.dll")] static extern IntPtr SendMessageTimeout(IntPtr h,uint msg,IntPtr wp,IntPtr lp,uint flags,uint ms,out IntPtr result);
    static string Title(IntPtr h) {
        var s=new StringBuilder(180);
        GetWindowText(h,s,180);
        return s.ToString();
    }
    public static void Check(uint pid) {
        IntPtr h=FindWindow(null,"Meridian Clock \u00b7 Meridian");
        if(h==IntPtr.Zero)h=FindWindow(null,"Meridian Clock \u00b7 Porcelain");
        uint owner;GetWindowThreadProcessId(h,out owner);
        if(h==IntPtr.Zero || owner!=pid || !IsWindowVisible(h))throw new Exception("The installed window was not found on this desktop.");
        IntPtr old=SetThreadDpiAwarenessContext(new IntPtr(-4));
        try{
            var m=new Info{size=Marshal.SizeOf(typeof(Info))};
            Bounds r;
            if(!GetMonitorInfo(MonitorFromWindow(h,0),ref m)||!GetWindowRect(h,out r))throw new Exception("Missing monitor");
            var dpi=GetDpiForWindow(h);
            int gap=m.work.r-r.r,top=r.t-m.work.t,pad=(int)Math.Round(16*dpi/96.0);
            int w=r.r-r.l;
            Console.WriteLine("PID {0} on {1}, primary={2}, DPI {3}, size {4}x{5}, gaps right {6} top {7}",pid,m.device,(m.flags&1)==1,dpi,w,r.b-r.t,gap,top);
            if((m.flags&1)!=1||Math.Abs(gap-pad)>1||Math.Abs(top-pad)>1||w!=r.b-r.t)throw new Exception("Position mismatch.");
            string first=Title(h);
            for(int i=0;i<2;i++){
                string prev=Title(h);
                var xy=new IntPtr((w/2)*65537);
                IntPtr result;
                var watch=System.Diagnostics.Stopwatch.StartNew();
                if(SendMessageTimeout(h,0x204,new IntPtr(2),xy,2,2000,out result)==IntPtr.Zero)throw new Exception("Press failed.");
                string after=Title(h);
                if(SendMessageTimeout(h,0x205,IntPtr.Zero,xy,2,2000,out result)==IntPtr.Zero)throw new Exception("Release failed.");
                if(prev==after)throw new Exception("Did not switch on press.");
                Console.WriteLine("Right click: "+prev+" -> "+after+" ("+watch.ElapsedMilliseconds+" ms to handle)");
                System.Threading.Thread.Sleep(250);
            }
            if(first!=Title(h))throw new Exception("Original state not restored.");
        }finally{SetThreadDpiAwarenessContext(old);}
    }
}
'@
[InspectClock]::Check($instances[0].Id)
Get-Content -LiteralPath (Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Meridian Clock\settings.txt')
