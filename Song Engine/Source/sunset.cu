// Full-mix wave + acoustic power. All coordinates refer to the final 1920 x 1080 plate.
#define D __device__ __forceinline__
struct C {
    float r,g,b;
    D C operator+(C y) const {return {r+y.r,g+y.g,b+y.b};}
    D C operator*(float x) const {return {r*x,g*x,b*x};}
};
D float sat(float a){return fminf(fmaxf(a,0.f),1.f);}
D float smooth(float x){x=sat(x);return x*x*(3.f-2.f*x);}
D float sq(float a){return a*a;}
D C mix(C a,C b,float x){return a*(1.f-sat(x))+b*sat(x);}
D float rnd(int x,int y){
    unsigned n=(unsigned)x*0x13d31923u+(unsigned)y*0x4b54a41bu;
    n=(n^(n>>15))*0x2c1b3c6du;
    n=(n^(n>>12))*0x297a2d39u;
    return ((n^(n>>15))&0xffffffu)*(1.f/16777216.f);
}
D float noise(float x,float y){
    int ix=__float2int_rd(x),iy=__float2int_rd(y);
    float a=smooth(x-ix),b=smooth(y-iy);
    float p=rnd(ix,iy)*(1-a)+rnd(ix+1,iy)*a;
    float q=rnd(ix,iy+1)*(1-a)+rnd(ix+1,iy+1)*a;
    return p+(q-p)*b;
}
D unsigned char b8(float a){return (unsigned char)(sat(a/255.f)*255.f+.5f);}
extern "C" __global__ void sea(const float* a,unsigned char* dst,float t,float phase,float amp,int take){
    int ix=blockIdx.x*32+threadIdx.x-32,iy=blockIdx.y*4+threadIdx.y;
    const int W=1824;
    float x=ix+.5f,y=iy+TOP_Y+.5f;
    float sx=phase*(W-1)+.5f, sy=139.f-28.f*sinf(phase*3.1415927f);
    float dx=x-sx,dy=y-sy,ax=fabsf(dx),dist=sqrtf(dx*dx+dy*dy);
    float h=171.f,l=y-h,bottom=sat(l/(END_Y-h));
    float glow=expf(-ax*.0043f),light=expf(-ax*.00185f);
    float bloom=expf(-dist*.021f),aura=expf(-dist*.051f);
    // Fan of oblique rays. Angular detail evolves slowly, anchored at the solar disk.
    float angle=atan2f(dx,dy+.001f);
    float roll=.016f*sinf(.265f*t)+.006f*sinf(.43f*t+1.6f);
    float g1=noise((angle+roll)*18.f,.115f*t);
    float g2=noise((angle-.56f*roll)*52.f,.156f*t);
    float shafts=(.15f+.72f*sq(g1)+.29f*sq(g2))*smooth((dy+20.f)/28.f);
    float scatter=shafts*expf(-dist*.0022f)*(.87f+.13f*amp);
    C amber={255,164,72},honey={255,211,120},cream={255,248,218};
    C sky=take?C{16,28,53}:C{7,31,48},seaColor=take?C{18,33,57}:C{6,36,50};
    float mid=sat((y-TOP_Y)/(h-TOP_Y));
    float clouds=noise(x*.008f+t*.017f,y*.18f)*.56f+noise(x*.022f-t*.022f,y*.7f)*.27f+noise(x*.0025f,y*.06f)*.17f;
    C c=mix(sky,take?C{69,57,96}:C{43,81,107},mid*.82f);
    c=mix(c,take?C{233,108,83}:C{230,130,84},(mid*mid*.65f+.47f*glow)*(.56f+.43f*light));
    c=c+amber*((clouds-.45f)*(.23f+.29f*glow)*mid+sq(mid)*.1f);
    c=c+honey*(scatter*.38f+bloom*.38f+aura*.41f);
    // Horizontal capillary glints. Larger apparent wavelength in the foreground.
    float v=l+1.8f*sinf(x*.007f+.55f*t)+.52f*sinf(x*.031f+.42f*t+l*.18f);
    float w=.11f/(1.f+bottom*2.f);
    float q=noise(x*w+t*.64f,v*.72f-t*.72f);
    float r=noise(x*w*.39f-t*.43f,v*.46f+.62f*t);
    float ripple=.51f*q+.34f*r+.15f*noise(x*.021f+.22f*t,v*.23f-.39f*t);
    float width=16.f+bottom*50.f;
    float drift=(noise(v*.19f,t*.53f)-.5f)*width*.88f+width*.12f*sinf(l*.12f+t);
    float caustic=expf(-sq((dx-drift)/width));
    float flicker=smooth((ripple-.43f)*3.8f);
    float path=caustic*(.12f+1.5f*flicker)+expf(-ax*.010f)*.20f*ripple;
    if(l>0.f){
        c=seaColor+ C{52,83,88}*ripple+C{113,55,23}*(glow*.9f);
        c=c+amber*(.28f*scatter+.15f*bloom+.18f*light*ripple)+honey*path;
    }
    if(ix<0 || ix>=W){
        float edge=sat((32.f-fmaxf(-ix,ix-W+1))/32.f);
        c=mix({9,39,50},c,smooth(edge)*smooth((SPECTRUM_Y-6.f-y)/40.f));
    }else if(y<SPECTRUM_Y){
        // True peak outline and RMS body around the water line. Leave the trace intact under the light.
        float am=fabsf(l);
        float pw=54.f*sat(a[ix]),rw=51.f*sat(a[W+ix]*2.f);
        float wave=sat(fmaxf(pw,rw)-am+.66f);
        float fill=sat(rw-am+.5f);
        C edge=take?C{157,181,219}:C{115,207,203};
        C body=take?C{120,147,205}:C{64,166,170};
        float across=smooth(.5f-dx*.019f);
        C color=mix(edge,body,fill)+C{34,39,22}*across;
        color=mix(color,honey,.09f+glow*1.2f+scatter*.42f);
        color=color*(.89f+.16f*(1.f-bottom)+(ripple-.5f)*(l>0?.84f:.26f));
        color=color+cream*(path*.68f+.24f*bloom+scatter*.18f);
        c=mix(c,color,wave*.94f);
        c=c+cream*(.25f*expf(-am*1.2f)*(.4f+glow));
    }else{
        float f=a[(2+iy+TOP_Y-SPECTRUM_Y)*W+ix];
        C depth=take?C{9,18,42}:C{6,23,37};
        C low=take?C{56,57,98}:C{23,77,95};
        C medium=take?C{149,85,126}:C{87,123,145};
        C high=take?C{225,136,101}:C{221,145,113};
        C z=mix(depth,low,(f-.09f)*3.5f);
        z=mix(z,medium,(f-.36f)*4.8f);
        z=mix(z,high,(f-.56f)*5.f);
        z=mix(z,cream,(f-.75f)*4.1f);
        C zhot=mix(C{38,26,52},C{150,66,58},(f-.04f)*2.6f);
        zhot=mix(zhot,C{243,149,65},(f-.39f)*3.6f);
        zhot=mix(zhot,C{255,238,166},(f-.65f)*3.4f);
        c=mix(z,zhot,glow*.87f+scatter*.26f);
        c=c+honey*(.28f*scatter+.05f*glow+path*.65f)+C{22,29,32}*((ripple-.45f)*(.6f+glow));
    }
    if(y<h+6.f){
        float radius=15.5f+amp*.5f;
        c=c+honey*(aura*.55f+.20f*expf(-ax/108.f-fabsf(dy)*.55f));
        c=mix(c,C{221,131,56},sat(radius+2.25f-dist)*.46f);
        c=mix(c,honey,sat(radius+1.4f-dist)*.60f);
        c=mix(c,mix(C{255,220,143},C{255,255,241},sat(.86f-dy*.04f)),sat(radius+.6f-dist));
    }
    c=mix(C{12,53,65},c,smooth((y-TOP_Y)/12.f));
    int j=3*(iy*(W+64)+ix+32);
    dst[j]=b8(c.r);dst[j+1]=b8(c.g);dst[j+2]=b8(c.b);
}
