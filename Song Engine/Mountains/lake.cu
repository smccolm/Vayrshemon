// Cycles plates. Camera height +2.8 m, reflected camera -2.8 m, focal length 1580 px.
#define S (1920*636)
#define T (560*636)
D C rgb(const unsigned char *p,int i) {
    p+=i*4;return C{float(p[0]),float(p[1]),float(p[2])};
}
D C reflected(const unsigned char *p,float x,float y){
    x=fmaxf(0,fminf(x,1918.99f));y=fmaxf(0,fminf(y,634.99f));
    int i=int(x)+1920*int(y);
    float u=x-int(x),v=y-int(y);
    return mix(mix(rgb(p,i),rgb(p,i+1),u),mix(rgb(p,i+1920),rgb(p,i+1921),u),v);
}
D C lake(const unsigned char *r,float x,float y,float t,int k){
    float h=fmaxf(1.f,y-438.5f);
    // Project onto the lake, then sample short and long waves in metres.
    float z=4424.f/h, X=z*(x-959.5f)/1580.f;
    float v=h/198.f;
    float a=.87f*sinf(.65f*X+5.25f*z+5.94f*t+.76f*sinf(1.9f*X+t*.87f));
    float b=.81f*sinf(1.15f*X-9.39f*z-8.5f*t+.67f*sinf(2.22f*z-1.34f*t));
    float c=noise(2.4f*X+.37f*t,z*7.55f+3.8f*t)-.5f;
    float d=noise(.79f*X+.63f*t,2.23f*z+1.21f*t)-.5f;
    float e=noise(5.64f*X-.84f*t,z*12.18f+4.29f*t)-.5f;
    float wave=(a*.23f+b*.19f+c*.67f+d*.96f+e*.48f)*smooth(h/80.f);
    float wind=(k==1?.72f:.86f)*(.83f+.22f*sinf(.52f*t+.12f*X));
    float fall=(10.f+26.f*v)*wind;
    float du=(d+.53f*c+.18f*b)*fall*.34f*smooth(h/65.f);
    float dv=fall*wave;
    // At a grazing angle each screen pixel averages many wavelengths.
    // Add coherent, slower travelling crests closer to the observer.
    float swell=noise(.017f*x+.55f*t,y*.47f-.51f*t+.5f*sinf(.027f*x+t));
    dv= dv*smooth(h/96.f)+(swell-.5f)*7.f*smooth(h/73.f);
    C scene=reflected(r,x+du,877.f-y+dv);
    C deep=k==0?C{4,87,91}:k==1?C{21,61,107}:C{12,91,96};
    float fresnel=powf(sat(1.f-h*.00063291f+wave*.014f),5.f);
    C value=mix(deep,scene,.92f*fresnel);
    value=value+C{40,65,75}*(.3f+.28f*v+.25f*wave);
    float luminance=smooth((a*.16f+c*.42f+d*.27f+e*.47f-.46f)*8);
    float sparkle=smooth(h/100.f)*luminance*(.26f+.74f*expf(-sq((x-(k==1?791:362))/259.f)));
    float spec=smooth((swell-.59f)*4.72f)*smooth((noise(.013f*x+.18f*t,.24f*y-t*.38f)-.47f)*6.f);
    float track=expf(-sq((x-(k==1?774:317))/152.f))*smooth(h/62.f);
    return value+C{236,214,164}*(sparkle*.59f+track*(.04f+.65f*spec)*(k==1?.29f:1.f));
}
D C leaves(const unsigned char *p,int i,C under){
    return mix(under,rgb(p,i),p[i*4+3]/255.f);
}
extern "C" __global__ void sea(const unsigned char *p,unsigned char *dst,float t,float phase,float energy,int k){
    int x=blockIdx.x*32+threadIdx.x,y=blockIdx.y*4+threadIdx.y;
    int j=y*1920+x;
    C value=rgb(p,j);
    float opacity=p[4*j+3]/255.f;
    if(opacity<1.f)value=mix(lake(p+4*S,x,y,t,k),value,opacity);
    float light=sat((value.r+value.g+value.b-345.f)/318.f);
    float top=smooth(1.f-y/232.f);
    // A cool skylight and grazing sun on warm faces. Preserve the colour
    // separation of the snow and the shadows under the trees.
    if(k==0) {
        float sky=smooth((value.b-value.r+12.f)/37.f)*top*light;
        value=mix(value,C{32,135,214},.83f*sky);
        value=value+C{12,9,2}*(.15f+.85f*light);
    }
    if(k==1){
        value=mix(value,C{51,84,157},.23f*top);
        value=value+C{63,37,8}*(expf(-sq((x-773.f)/276.f)-sq((y-108.f)/165.f))*light);
    }
    if(k==2) {
        float theta=atan2f(x-123.f,y+127.f);
        float p1=noise(25.f*theta+sin(t*.23f)*.25f,t*.039f);
        float p2=noise(57.f*theta,t*.073f);
        float beam=sq(sq(p1))*.43f+.13f*sq(p2);
        float a=sat(1.08f-y*.00179f)*expf(-sq((x-355.f)/451.f));
        value=mix(value,C{255,225,160},a*(.25f+.98f*beam));
        value=value+C{37,19,2}*(top*a);
    }
    // Mist lies in the cool troughs behind the near trees. Its lifted
    // edge crosses the spur much more slowly than the surface of the lake.
    float fogline=338.f+28.f*sinf(.0087f*x+k*.77f)+9.f*sinf(.023f*x-.095f*t);
    float haze=expf(-sq((y-fogline)/34.f))*(.56f+.44f*noise(.006f*x-.104f*t,.033f*y));
    float sunward=k==1?825.f:283.f;
    float warm=expf(-sq((x-sunward)/257.f));
    value=mix(value,k==1?C{201,224,250}:C{163,202,217},haze*(k==1?.24f:.21f));
    float veil=expf(-sq((y-179.f)/299.f))*warm;
    float a=atan2f(x-(k==1?1097.f:-44.f),y+128.f);
    float shafts=sq(sq(noise(22*a+.14f*sinf(.26f*t),.057f*t)));
    value=value+(k==1?C{189,209,255}:C{255,202,118})*(veil*(.049f+.077f*shafts));
    if(x<560){
        float u=2.97f+1.47f*sinf(t*1.29f)+.82f*sinf(t*.63f+.41f)+.48f*sinf(t*2.31f);
        if(k==1)u=3.f+.68f*(u-3.f);
        int z=int(u),pix=x+y*560;
        const unsigned char *f=p+(2*S+z*T)*4;
        value=mix(leaves(f,pix,value),leaves(f+T*4,pix,value),u-z);
    }
    float glow=expf(-sq((x-(k==1?908.f:73.f))/324.f)-sq((y+35.f)/200.f));
    value=value+C{255,199,120}*(glow*(k==1?.032f:.166f));
    // The shaded area is part of the card design. Avoid a hard edge
    // between the lake and the title register.
    float grad=.894f*smooth((x-658.f)/628.f)+.048f*smooth((x-890.f)/740.f);
    C night=k==0?C{6,34,42}:k==1?C{16,29,55}:C{13,33,39};
    float vignette=1.f-.18f*sq((x-725.f)/1100.f)-.10f*sq((y-302.f)/336.f);
    value=mix(value*vignette,night,grad);
    dst[3*j]=b8(value.r);dst[3*j+1]=b8(value.g);dst[3*j+2]=b8(value.b);
}
