// A single optical path serves the lake, sky and moving light. Time runs
// left to right. Water distortion applies only to the reflected scene.
D float clouds(float x,float y,float t,int k){
    float u=(x-3.45f*t)*.011f, v=y*.035f+.088f*sinf(u*2+t*.084f);
    float field=.55f*noise(u,v)+.25f*noise(2.3f*u,2.5f*v+t*.019f)
               +.12f*noise(5.4f*u,5.6f*v)+.055f*noise(12*u,12*v)+.025f*noise(27*u,27*v);
    if(k==1)return .25f+.68f*field+.08f*cosf(u*.8f);
    float bank=cosf((x-t*1.48f)*.016f+.5f*sinf((x-t*1.48f)*.008f));
    return field+.227f*bank-.078f +.093f*sinf(v*4.f+.85f*u) +.04f*sinf(v*7-u*2);
}
D float flakes(float x,float y,float t,float period,float speed,float size){
    float v=(y-speed*t)/period;
    float u=(x-speed*.335f*t+4*sinf(t*1.3f+y*.018f))/period;
    int i=__float2int_rd(u),j=__float2int_rd(v);
    float a=rnd(i,j),b=rnd(j+13,i+45);
    float px=period*(u-i-.14f-.72f*a)-1.25f*sinf(t*1.8f+27*b);
    float py=period*(v-j-.14f-.72f*b);
    return smooth(1.4f-sqrtf(px*px+.67f*py*py)/(size*(.61f+.58f*a)))*(.5f+.5f*b);
}
D C view(const float *a,float x,float y,int k,float t,float sx,float sy,float vis,float amp){
    float dx=x-sx,dy=y-sy,d=sqrtf(dx*dx+dy*dy);
    float g=expf(-fabsf(dx)*.0052f), halo=expf(-d*.025f);
    C sky=k==0?C{26,119,186}:k==1?C{73,95,155}:C{40,128,185};
    C horizon=k==0?C{255,238,174}:k==1?C{255,213,191}:C{255,215,159};
    C c=mix(sky,horizon,smooth((y+12)*.0092f));
    C sun={255,249,199},gold={255,182,82};
    c=c+gold*(.20f*g+.10f*halo);
    if(k){
        float density=clouds(x,y,t,k);
        float fog=k==1?.95f:smooth((density-.31f)*5.6f);
        float l=noise((x-3.5f*t)*.018f,y*.096f);
        float edge=smooth((.59f-density)*3.9f);
        C base=k==1?C{80,104,150}:C{135,138,164};
        C cloud=mix(base,k==1?C{249,222,213}:C{255,241,209},
                    .22f+.23f*l+.39f*edge+.14f*sinf(y*.08f+1)+.23f*g);
        cloud=cloud+gold*(.26f*halo+.16f*edge);
        c=mix(c,cloud,fog);
    }
    int col=min(1887,max(0,__float2int_rn(x))),row=min(147,max(0,__float2int_rn(y)));
    const float *r=a+(row*1888+col)*4;
    C mountains={r[0],r[1],r[2]};
    float passed=smooth(.5f-dx/58.f);
    mountains=mountains*(.91f+.11f*passed)+gold*(.105f*g+.06f*passed)*vis;
    c=mix(c,mountains,r[3]);
    if(k==2 && dy>0){
        // Occlusion is evaluated *at the sun*, so all rays recede together.
        float theta=atan2f(dx,dy);
        float drift=.034f*sinf(t*.36f)+.024f*sinf(t*.17f);
        float a0=noise((theta+drift)*11,.085f*t);
        float a1=noise((theta-drift*.63f)*32,.053f*t);
        float beam=.032f+.72f*sq(sq(a0))+.22f*sq(sq(a1));
        c=mix(c,C{255,249,184},beam*vis*expf(-d*.0034f)*smooth(dy/16.f)*(.90f+.10f*amp));
    }
    float disc=smooth((13.5f-d)*.8f);
    float strength=k==1?.46f:.31f+.69f*vis;
    c=c+gold*((.44f*halo+.035f*g)*strength);
    c=mix(c,C{255,218,136},.33f*halo);
    c=mix(c,C{255,204,102},strength*.44f*expf(-sq((d-13.f)*.83f)));
    c=mix(c,C{255,255,228},disc*strength);
    if(k==1||vis<.9f){
        float m=clouds(x,y,t,k);
        c=mix(c,C{255,234,201},sat(.98f-1.02f*m)*(.8f*disc+.16f*halo));
    }
    return c;
}
extern "C" __global__ void sea(const float* a,unsigned char* dst,float t,float phase,float amp,int k){
    int ix=blockIdx.x*32+threadIdx.x,iy=blockIdx.y*4+threadIdx.y;
    float sx=32+1823*phase,sy=35.f-13.5f*sinf(phase*3.14159265f);
    float vis=k==0?1.f:k==1?.19f:1.f-smooth((clouds(sx,sy,t,k)-.30f)/.27f);
    float x=ix,y=iy,dx=x-sx;
    C c;
    if(iy<148){
        c=view(a,x,y,k,t,sx,sy,vis,amp);
        // A quiet trace on the lower slopes. The reflected landscape samples
        // view() directly so the trace never sprouts a moving duplicate.
        if(ix>=32 && ix<1856){
            const float *v=a+1888*(148*4+160)+2*ix;
            float height=14.f*v[0]+7.f*v[1];
            float dy=fabsf(y-125.f);
            float peak=smooth((height-dy+1.5f)/3.f);
            float core=smooth((10.f*v[1]-dy+1.5f)/3.f);
            float opacity=(.13f*peak+.09f*core)*smooth(height*1.7f);
            float nearSun=expf(-sq(dx/50.f));
            C tint=mix(C{184,232,245},C{255,237,175},.6f*smooth(.5f-dx/38.f)+.4f*nearSun);
            c=mix(c,tint,opacity*(1.f+.55f*nearSun));
        }
    }else{
        float l=y-147.5f,z=l/160.f;
        float v=l+1.4f*sinf(x*.017f+t*.54f)+.57f*sinf(x*.061f+l*.09f-t*.82f);
        float p=noise(x*.056f-t*.35f,v*.67f+t*.67f);
        float q=noise(x*.025f+t*.48f,v*.37f-t*.73f);
        float r=noise(x*.112f-t*.6f,v*.89f-t*.61f);
        float wave=.53f*p+.34f*q+.13f*r-.5f;
        float drift=(noise(v*.13f,t*.54f)-.5f);
        float xx=x+(5+46*z)*(wave+.41f*drift)*smooth(l/17);
        float yy=147.5f-l*.92f+(8+29*z)*wave*smooth(l/9);
        C reflection=view(a,xx,yy,k,t,sx,sy,vis,amp);
        C deep=k==0?C{2,48,65}:k==1?C{10,29,65}:C{4,44,58};
        C water=k==0?C{13,124,138}:k==1?C{45,89,144}:C{28,106,116};
        c=mix(reflection,mix(deep,water,.3f+wave*1.12f),.19f+.68f*smooth(l/124.f));
        c=c+C{90,155,161}*(.056f+.28f*wave+.30f*smooth((wave-.275f)*9));
        float spec=a[1888*148*4+(iy-148)*1888+ix];
        float h=sat((spec-.10f)*1.18f);
        C mid=k==0?C{26,178,185}:k==1?C{85,165,224}:C{50,173,164};
        C accent=k==0?C{255,214,124}:k==1?C{255,181,151}:C{255,163,147};
        C line=mix(deep,mid,h*1.82f);
        line=mix(line,accent,smooth((h-.42f)*2.7f));
        line=mix(line,C{255,249,194},smooth((h-.76f)*4));
        float opacity=.17f+.71f*smooth(l/92.f);
        c=mix(c,line,opacity*(.68f+.29f*h));
        c=c+C{80,147,144}*(wave*.36f+.13f*sq(h));
        float width=8.f+z*51.f;
        float spot=expf(-sq((dx+drift*width*.77f+wave*width*.96f)/width));
        float scatter=expf(-fabsf(dx)/(48+52*z));
        float rip=smooth((wave+.075f)*3.2f);
        float flare=(.245f+.58f*vis)*(.15f*scatter+spot*(.28f+1.24f*rip))*(.90f+.1f*amp);
        c=c+C{255,193,97}*flare;
        float sparkle=smooth((p+.52f*r+.39f*q-1.46f)*8.f)*(.3f+scatter);
        c=c+C{251,240,181}*(sparkle*(.32f+.86f*vis));
    }
    if(k==1){
        float snow=.52f*flakes(x,y,t,14.f,14.f,.86f)+.8f*flakes(x+451,y,t,24.f,24.f,1.21f)
              +.91f*flakes(x+812,y,t,49.f,40.f,1.85f);
        c=mix(c,C{246,252,255},snow*(1-.91f*smooth((y-144)/39)));
    }
    C frame=k==0?C{5,32,43}:k==1?C{15,26,51}:C{13,36,46};
    c=mix(frame,c,smooth(fminf(x,1887-x)/25));
    int dest=(iy*1888+ix)*3;
    dst[dest]=b8(c.r);dst[dest+1]=b8(c.g);dst[dest+2]=b8(c.b);
}
