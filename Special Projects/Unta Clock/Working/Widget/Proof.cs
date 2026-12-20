using System;
using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace MeridianClock
{
    internal static class Proof
    {
        [STAThread]
        public static int Main()
        {
            var d=new Dial();
            var digits=new int[5];
            for(int i=0;i<86400;i++){
                Dial.ToBase12(i,digits);
                int t=0;
                foreach(int x in digits){
                    if(x<0||x>=12)throw new Exception("Invalid digit");
                    t=t*12+x;
                }
                if(t!=i)throw new Exception("Counter mismatch");
            }
            var sample=new DateTimeOffset(2026,12,17,10,7,47,TimeSpan.FromHours(-7));
            d.SetTime(sample);
            Console.WriteLine("All 86400 readings passed. Moon {0:R}, tilt {1:R}",d.Fraction,d.Tilt);
            if(Math.Abs(d.Fraction-.5499617003751466)>1e-7||Math.Abs(d.Tilt-23.16026947886948)>1e-5)
                throw new Exception("Lunar calculation differs from the gallery");
            foreach(var s in new[]{1000,240}){
                foreach(bool porcelain in new[]{false,true}){
                    d.Porcelain=porcelain;d.SetTime(sample);
                    d.Measure(new Size(s,s));d.Arrange(new Rect(0,0,s,s));d.UpdateLayout();
                    var target=new RenderTargetBitmap(s,s,96,96,PixelFormats.Pbgra32);
                    target.Render(d);
                    var enc=new PngBitmapEncoder();
                    enc.Frames.Add(BitmapFrame.Create(target));
                    using(var file=File.Create("proof-"+(porcelain?"P":"M")+s+".png"))enc.Save(file);
                }
            }
            return 0;
        }
    }
}
