// Moonlight extension for the Song Engine kernel. The input buffers are unchanged.
// All colors below are in the output display's RGB space.
#define D __device__ __forceinline__
struct C {
 float r,g,b;
 D C operator+(C q) const {return {r+q.r,g+q.g,b+q.b};}
 D C operator*(float k) const {return {r*k,g*k,b*k};}
};
D float sat(float u){return fminf(1.f,fmaxf(0.f,u));}
D float smooth(float u){u=sat(u);return u*u*(3.f-2.f*u);}
D float sq(float u){return u*u;}
D C mix(C a,C b,float u){u=sat(u);return a*(1.f-u)+b*u;}
D float randXY(int x,int y){
 unsigned n=(unsigned)x*0x13d31923u+(unsigned)y*0x4b54a41bu;
 n=(n^(n>>15))*0x2c1b3c6du;
 n=(n^(n>>12))*0x297a2d39u;
 return ((n^(n>>15))&0xffffffu)*(1.f/16777216.f);
}
D float noise(float x,float y){
 int i=__float2int_rd(x),j=__float2int_rd(y);
 float u=smooth(x-i),v=smooth(y-j);
 return ((1-u)*randXY(i,j)+u*randXY(i+1,j))*(1-v)+v*((1-u)*randXY(i,j+1)+u*randXY(i+1,j+1));
}
D unsigned char b8(float a){return (unsigned char)(sat(a/255.f)*255.f+.5f);}
extern "C" __global__ void sea(const float* a,unsigned char* dst,float t,float phase,float amp,int take){
 const int W=1824;
 int ix=blockIdx.x*32+threadIdx.x-32,iy=blockIdx.y*4+threadIdx.y;
 float x=ix+.5f,y=iy+TOP_Y+.5f;
 float sx=phase*(W-1)+.5f, sy=126.f-13.f*sinf(phase*3.1415927f);
 float dx=x-sx,dy=y-sy,ax=fabsf(dx),d=sqrtf(dx*dx+dy*dy);
 float h=171.f,l=y-h,bottom=sat(l/(END_Y-h));
 float glow=expf(-ax*.006f), mid=sat((y-TOP_Y)/(h-TOP_Y));
 float bloom=expf(-d*.015f),aura=expf(-fabsf(d-22.f)*.075f);
 float cloud=.55f*noise(x*.009f+.023f*t,y*.114f)+.29f*noise(x*.022f-.032f*t,y*.32f)+.16f*noise(x*.004f,y*.061f);
 // Soft cones through high cirrus. The dark spaces between the beams keep the spectral ridges legible.
 float angle=atan2f(dx,dy+.001f),drift=.038f*sinf(t*.31f);
 float haze=noise((angle+drift)*7.f,.066f*t);
 float shaft=powf(noise((angle+.24f*drift)*19.f,.088f*t),3.f);
 float narrow=sq(noise((angle-drift)*49.f,.078f*t));
 float beam=(.085f+.56f*haze*haze+.7f*shaft+.18f*narrow)*smooth((dy+1.f)/30.f)
             *expf(-d*.0039f)*(.8f+.2f*amp);
 C midnight={8,15,38},glacier={140,207,255},opal={204,235,255},ice={235,250,255};
 C c=mix(midnight,C{55,62,126},mid);
 c=c+C{76,53,134}*mid*(cloud-.34f)+C{26,56,95}*glow;
 float seed=randXY(ix,iy);
 if(seed>.9969f && l<0.f)c=c+ice*((seed-.9969f)*250.f*(.8f+.19f*sinf(t*1.54f+ix*7.1f))*sat(1.f-mid));
 c=c+glacier*(beam*.65f+bloom*.48f)+opal*aura*.33f;
 float w=.12f/(1.f+bottom*2.25f);
 float v=l+1.68f*sinf(x*.0075f+.57f*t)+.59f*sinf(x*.032f+.42f*t+l*.18f);
 float q=noise(x*w+t*.59f,v*.72f-t*.68f);
 float r=noise(x*w*.36f-t*.43f,v*.46f+.55f*t);
 float ripple=.51f*q+.34f*r+.15f*noise(x*.021f+.22f*t,v*.23f-.39f*t);
 float width=18.f+bottom*47.f;
 float shift=(noise(v*.19f,t*.53f)-.5f)*width*.85f+width*.09f*sinf(l*.12f+t);
 float reflection=expf(-sq((dx-shift)/width))*(.09f+1.24f*smooth((ripple-.44f)*3.86f))
                  +expf(-ax*.012f)*.17f*ripple;
 if(l>0.f)c=C{10,17,47}+C{34,54,96}*ripple+glacier*(.42f*beam+.14f*glow)+opal*reflection*.89f;
 if(ix<0 || ix>=W){
    float side=sat((32.f-fmaxf(-ix,ix-W+1))/32.f);
    c=mix(C{8,17,40},c,smooth(side)*smooth((SPECTRUM_Y-y)/36.f));
 }else if(y<SPECTRUM_Y){
    float am=fabsf(l),pw=54.f*sat(a[ix]),rw=51.f*sat(a[W+ix]*2.f);
    float wave=sat(fmaxf(pw,rw)-am+.66f),fill=sat(rw-am+.5f);
    C edge=mix(C{190,183,245},C{171,224,255},smooth(.5f-dx*.014f));
    C body=mix(C{118,120,198},C{93,161,206},smooth(.5f-dx*.014f));
    C color=mix(edge,body,fill)+C{48,47,62}*(cloud-.46f);
    color=mix(color,ice,.05f+.54f*glow+.45f*beam);
    color=color*(.97f+(ripple-.5f)*(l>0.f?.98f:.17f)) + opal*(reflection*.42f+.11f*bloom);
    c=mix(c,color,wave*.98f)+ice*(.22f*expf(-am*1.18f));
 }else{
    float f=a[(2+iy+TOP_Y-SPECTRUM_Y)*W+ix];
    C z=mix(C{4,9,30},C{28,35,82},(f-.05f)*3.4f);
    z=mix(z,C{65,70,140},(f-.33f)*4.65f);
    z=mix(z,C{66,166,207},(f-.54f)*4.65f);
    z=mix(z,C{185,243,255},(f-.74f)*4.8f);
    z=mix(z,ice,(f-.93f)*12.f);
    C silver=mix(C{21,32,69},C{91,122,183},(f-.08f)*2.6f);
    silver=mix(silver,C{188,221,255},(f-.44f)*3.1f);
    silver=mix(silver,ice,(f-.76f)*4.f);
    c=mix(z,silver,.4f*glow+.28f*beam)+opal*(.32f*beam+.74f*reflection)+C{29,35,53}*((ripple-.46f)*(.67f+glow));
 }
 if(d<36.f)c=mix(c,C{74,104,163},.22f*expf(-fabsf(d-22.f)*.9f));
 c=mix(C{15,27,56},c,smooth((y-TOP_Y)/12.f));
 int j=3*(iy*(W+64)+ix+32);
 dst[j]=b8(c.r);dst[j+1]=b8(c.g);dst[j+2]=b8(c.b);
}
