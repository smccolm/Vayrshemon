using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using CosineKitty;

namespace MeridianClock
{
    // The assembly contains the stationary faces and transparent moving parts
    // from layers.cjs. There is no browser, web connection or project path at runtime.
    internal sealed class Dial : FrameworkElement
    {
        static Stream Part(string name) => Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
        static BitmapSource Image(string name)
        {
            using (var stream=Part(name+".png"))
            {
                var img=BitmapFrame.Create(stream,BitmapCreateOptions.PreservePixelFormat,BitmapCacheOption.OnLoad);
                img.Freeze();
                return img;
            }
        }

        readonly BitmapSource sky=Image("meridian"), china=Image("porcelain"), hand=Image("pointer");
        readonly BitmapSource hour=Image("hour"), minute=Image("minute"), second=Image("second"), hub=Image("hub");
        readonly BitmapSource[] symbols=Enumerable.Range(0,12).Select(i=>Image("digit"+i)).ToArray();
        readonly BitmapSource[] plates=new BitmapSource[29];
        readonly double[] digits;
        readonly RadialGradientBrush gold;
        readonly int[] values=new int[5];
        DateTime moonTime;
        StreamGeometry light;
        RotateTransform orientation;
        int elapsed;

        public bool Porcelain {get; set;}
        public int Reflection {get; set;}=14;
        internal double Fraction {get; private set;}
        internal double Tilt {get; private set;}

        public Dial()
        {
            using(var file=new StreamReader(Part("positions.txt")))
                digits=file.ReadToEnd().Trim().Split(' ').Select(s=>double.Parse(s,CultureInfo.InvariantCulture)).ToArray();
            plates[14]=Image("plate14");
            gold=new RadialGradientBrush {
                RadiusX=.7, RadiusY=.7, Center=new Point(.42,.32),GradientOrigin=new Point(.42,.32),
                GradientStops=new GradientStopCollection {
                    new GradientStop(Color.FromRgb(255,245,200),0),
                    new GradientStop(Color.FromRgb(248,211,139),.5),
                    new GradientStop(Color.FromRgb(220,167,94),1)
                }
            };
            gold.Freeze();
            RenderOptions.SetBitmapScalingMode(this,BitmapScalingMode.HighQuality);
        }

        internal static void ToBase12(int seconds,int[] output)
        {
            for(int i=4;i>=0;i--){output[i]=seconds%12;seconds/=12;}
        }

        public void SetTime(DateTimeOffset time)
        {
            elapsed=time.Hour*3600+time.Minute*60+time.Second;
            ToBase12(elapsed,values);
            var utc=time.UtcDateTime;
            if(light==null || Math.Abs((utc-moonTime).TotalSeconds)>=60)
            {
                SetMoon(utc);
                moonTime=utc;
            }
            InvalidateVisual();
        }

        void SetMoon(DateTime utc)
        {
            // Match phase.js. Geocentric illumination, bright limb towards the
            // projected Sun, celestial north at the top of both clocks.
            var t=new AstroTime(utc);
            Fraction=Astronomy.Illumination(Body.Moon,t).phase_fraction;
            var rot=Astronomy.Rotation_EQJ_EQD(t);
            var m=Astronomy.RotateVector(rot,Astronomy.GeoVector(Body.Moon,t,Aberration.Corrected));
            var sun=Astronomy.RotateVector(rot,Astronomy.GeoVector(Body.Sun,t,Aberration.Corrected));
            double r=Math.Sqrt(m.x*m.x+m.y*m.y),len=Math.Sqrt(r*r+m.z*m.z);
            double east=(m.x*sun.y-m.y*sun.x)/r,north=(sun.z*r-m.z*(sun.x*m.x+sun.y*m.y)/r)/len;
            Tilt=Math.Atan2(-north,-east)*180/Math.PI;
            orientation=new RotateTransform(Tilt);
            orientation.Freeze();
            light=new StreamGeometry();
            var top=new Point(0,-60);
            using(var ctx=light.Open())
            {
                ctx.BeginFigure(top,true,true);
                ctx.ArcTo(new Point(0,60),new Size(60,60),0,false,SweepDirection.Clockwise,false,true);
                double rx=60*Math.Abs(1-2*Fraction);
                if(rx<.00001)ctx.LineTo(top,false,true);
                else ctx.ArcTo(top,new Size(rx,60),0,false,Fraction<.5?SweepDirection.Counterclockwise:SweepDirection.Clockwise,false,true);
            }
            light.Freeze();
        }

        static void Rotate(DrawingContext dc,BitmapSource img,double degrees,bool pointer=false)
        {
            dc.PushTransform(new RotateTransform(degrees,500,500));
            dc.DrawImage(img,pointer?new Rect(476,48,48,148):new Rect(468,56,64,544));
            dc.Pop();
        }

        protected override void OnRender(DrawingContext dc)
        {
            if(light==null)return;
            dc.PushTransform(new ScaleTransform(ActualWidth/1000,ActualHeight/1000));
            dc.DrawImage(Porcelain?china:sky,new Rect(0,0,1000,1000));
            dc.PushTransform(new TranslateTransform(500,Porcelain?621:683));
            double scale=Porcelain?43.0/60:1;
            dc.PushTransform(new ScaleTransform(scale,scale));
            dc.PushTransform(orientation);
            dc.DrawGeometry(gold,null,light);
            dc.Pop();dc.Pop();dc.Pop();
            if(Porcelain)
            {
                Rotate(dc,hour,elapsed%43200/120.0);
                Rotate(dc,minute,elapsed%3600/10.0);
                Rotate(dc,second,elapsed%60*6);
                dc.DrawImage(hub,new Rect(474,474,52,52));
            }
            else
            {
                int i=Reflection;
                if(plates[i]==null)plates[i]=Image("plate"+i);
                dc.DrawImage(plates[i],new Rect(172,424,656,160));
                for(int j=0;j<5;j++)
                    dc.DrawImage(symbols[values[j]],new Rect(digits[j],454,80,96));
                Rotate(dc,hand,elapsed/240.0-180,true);
            }
            dc.Pop();
        }
    }
}
