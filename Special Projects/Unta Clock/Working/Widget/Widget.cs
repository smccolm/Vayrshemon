using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Threading;
using Tray=System.Windows.Forms;

namespace MeridianClock
{
    internal sealed class Widget : Window
    {
        const string NamePrefix="Meridian Clock";
        static readonly string DirectoryName=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),NamePrefix);
        static readonly string Settings=Path.Combine(DirectoryName,"settings.txt");
        readonly Dial dial=new Dial();
        readonly DispatcherTimer tick=new DispatcherTimer(), settle=new DispatcherTimer(), gleam=new DispatcherTimer();
        readonly Tray.ContextMenuStrip menu=new Tray.ContextMenuStrip();
        readonly Tray.NotifyIcon tray=new Tray.NotifyIcon();
        readonly Tray.ToolStripMenuItem pin=new Tray.ToolStripMenuItem("Always on top");
        readonly int[] sizes={180,240,320};
        readonly System.Drawing.Icon emblem;
        int size=240, target=14;
        IntPtr hwnd;
        bool closing;

        [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr w,IntPtr after,int x,int y,int cx,int cy,uint flags);
        [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr w);
        [DllImport("user32.dll",EntryPoint="GetWindowLongW")] static extern int GetWindowLong(IntPtr w,int index);
        [DllImport("user32.dll",EntryPoint="SetWindowLongW")] static extern int SetWindowLong(IntPtr w,int index,int value);

        public Widget()
        {
            WindowStyle=WindowStyle.None;
            ResizeMode=ResizeMode.NoResize;
            AllowsTransparency=true;
            Background=null;
            ShowInTaskbar=false;
            ShowActivated=false;
            Focusable=false;
            WindowStartupLocation=WindowStartupLocation.Manual;
            Content=dial;
            try
            {
                if(File.Exists(Settings)){
                    var items=File.ReadAllLines(Settings);
                    dial.Porcelain=items.Contains("Porcelain");
                    foreach(var s in sizes)if(items.Contains(s.ToString(CultureInfo.InvariantCulture)))size=s;
                    Topmost=items.Contains("Topmost");
                }
            }catch(IOException){}catch(UnauthorizedAccessException){}
            Width=Height=size;
            Left=SystemParameters.WorkArea.Right-size-16;
            Top=SystemParameters.WorkArea.Top+16;
            emblem=System.Drawing.Icon.ExtractAssociatedIcon(Process.GetCurrentProcess().MainModule.FileName);
            tray.Icon=emblem;
            menu.Items.Add("Show clock",null,(s,e)=>Reveal());
            menu.Items.Add("Switch clock",null,(s,e)=>Switch());
            menu.Items.Add(new Tray.ToolStripSeparator());
            var scale=new Tray.ToolStripMenuItem("Size");
            string[] labels={"Small","Medium","Large"};
            for(int i=0;i<sizes.Length;i++){
                int px=sizes[i];
                var item=new Tray.ToolStripMenuItem(labels[i]);
                item.Click+=(s,e)=>{size=px;Place(false);Save();};
                scale.DropDownOpening+=(s,e)=>item.Checked=(px==size);
                scale.DropDownItems.Add(item);
            }
            menu.Items.Add(scale);
            pin.Checked=Topmost;
            pin.Click+=(s,e)=>{Topmost=!Topmost;pin.Checked=Topmost;Save();Place(false);};
            menu.Items.Add(pin);
            menu.Items.Add(new Tray.ToolStripSeparator());
            menu.Items.Add("Exit clock",null,(s,e)=>Close());
            tray.ContextMenuStrip=menu;
            tray.MouseClick+=(s,e)=>{if(e.Button==Tray.MouseButtons.Left)Reveal();};

            tick.Tick+=(s,e)=>RefreshTime();
            settle.Interval=TimeSpan.FromMilliseconds(425);
            settle.Tick+=(s,e)=>{settle.Stop();Place(false);RefreshTime();};
            gleam.Interval=TimeSpan.FromMilliseconds(22);
            gleam.Tick+=(s,e)=>{
                int d=target-dial.Reflection;
                if(d!=0){
                    dial.Reflection+=Math.Sign(d)*Math.Max(1,(int)Math.Round(Math.Abs(d)*.28));
                    dial.InvalidateVisual();
                }
                if(dial.Reflection==target)gleam.Stop();
            };
            MouseMove+=(s,e)=>{
                if(dial.Porcelain||!SystemParameters.ClientAreaAnimation||e.StylusDevice!=null)return;
                Point p=e.GetPosition(dial);
                target=Math.Max(0,Math.Min(28,(int)Math.Round(21*p.X/ActualWidth+7*p.Y/ActualHeight)));
                if(target!=dial.Reflection)gleam.Start();
            };
            MouseLeave+=(s,e)=>{target=14;if(dial.Reflection!=14)gleam.Start();};
            UpdateName();
            RefreshTime();
            Loaded+=(s,e)=>{tray.Visible=true;Place(true);};
        }

        protected override void OnSourceInitialized(EventArgs e)
        {
            base.OnSourceInitialized(e);
            hwnd=new WindowInteropHelper(this).Handle;
            // Tool window with no activation. Switching faces preserves typing
            // focus in whatever program is currently in the foreground.
            SetWindowLong(hwnd,-20,GetWindowLong(hwnd,-20)|0x08000000|0x00000080);
            HwndSource.FromHwnd(hwnd).AddHook(Messages);
            Place(false);
        }

        IntPtr Messages(IntPtr source,int msg,IntPtr wp,IntPtr lp,ref bool handled)
        {
            if(closing)return IntPtr.Zero;
            switch(msg)
            {
                case 0x0204: // WM_RBUTTONDOWN
                case 0x0206: // WM_RBUTTONDBLCLK is the second press
                    handled=true;
                    Switch();
                    break;
                case 0x0205:
                case 0x007b: // no context menu on the clock itself
                    handled=true;
                    break;
                case 0x0021:
                    handled=true;
                    return new IntPtr(3); // MA_NOACTIVATE
                case 0x001a: // work area, including taskbar changes
                case 0x007e: // display change
                case 0x02e0: // DPI
                case 0x0218: // resume
                case 0x001e: // time change
                    settle.Stop();settle.Start();
                    break;
            }
            return IntPtr.Zero;
        }

        void Place(bool raise)
        {
            if(hwnd==IntPtr.Zero||closing)return;
            var work=Tray.Screen.PrimaryScreen.WorkingArea;
            double dpi=GetDpiForWindow(hwnd)/96.0;
            if(dpi<=0)dpi=1;
            int pad=(int)Math.Round(16*dpi);
            int pixels=Math.Min((int)Math.Round(size*dpi),Math.Min(work.Width,work.Height)-2*pad);
            if(pixels<=0)return;
            int x=work.Right-pixels-pad,y=work.Top+pad;
            // Use physical work-area coordinates. Do not raise on display changes.
            SetWindowPos(hwnd,Topmost?new IntPtr(-1):IntPtr.Zero,x,y,pixels,pixels,raise?0x0010u:0x0014u);
        }

        public void Reveal()
        {
            if(closing)return;
            if(WindowState!=WindowState.Normal)WindowState=WindowState.Normal;
            if(!IsVisible)Show();
            Place(true);
            RefreshTime();
        }

        void RefreshTime()
        {
            tick.Stop();
            var now=DateTimeOffset.Now;
            dial.SetTime(now);
            tick.Interval=TimeSpan.FromMilliseconds(1004-now.Millisecond);
            tick.Start();
        }

        void UpdateName()
        {
            string face=dial.Porcelain?"Porcelain":"Meridian";
            Title=NamePrefix+" · "+face;
            tray.Text=Title+" — Right-click clock to switch";
            System.Windows.Automation.AutomationProperties.SetName(dial,face+" clock");
        }

        void Switch()
        {
            dial.Porcelain=!dial.Porcelain;
            target=dial.Reflection=14;
            gleam.Stop();
            RefreshTime();
            UpdateName();
            Save();
        }

        void Save()
        {
            try{
                Directory.CreateDirectory(DirectoryName);
                File.WriteAllLines(Settings,new[]{dial.Porcelain?"Porcelain":"Meridian",
                    size.ToString(CultureInfo.InvariantCulture),Topmost?"Topmost":"Normal"});
            }catch(Exception err) when(err is IOException || err is UnauthorizedAccessException){
                tray.ShowBalloonTip(3000,NamePrefix,"The clock is running, but Windows could not save your preferences.",Tray.ToolTipIcon.Warning);
            }
        }

        protected override void OnClosed(EventArgs e)
        {
            closing=true;
            tick.Stop();gleam.Stop();settle.Stop();
            tray.Visible=false;tray.Dispose();menu.Dispose();emblem.Dispose();
            base.OnClosed(e);
        }

        [STAThread]
        public static int Main()
        {

            bool owner;
            using(var guard=new Mutex(true,@"Local\MeridianClock.54b25836",out owner))
            using(var show=new EventWaitHandle(false,EventResetMode.AutoReset,@"Local\MeridianClock.54b25836.Show"))
            {
                if(!owner){show.Set();return 0;}
                var app=new Application{ShutdownMode=ShutdownMode.OnMainWindowClose};
                var clock=new Widget();
                var listener=ThreadPool.RegisterWaitForSingleObject(show,
                    (state,timedOut)=>clock.Dispatcher.BeginInvoke(new Action(clock.Reveal)),null,-1,false);
                try{return app.Run(clock);}
                finally{listener.Unregister(null);guard.ReleaseMutex();}
            }
        }
    }
}
