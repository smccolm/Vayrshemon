"""Realtime water and sunlight for the full-mix envelope and log spectrum."""
from align import *
import ctypes as c, os
from PIL import Image
import numpy as np
# Native screen rows. Keep the spectrum's frequency axis and the CUDA buffers in lockstep.
SKY_TOP, SPECTRUM_TOP, PLOT_END = 78, 226, 386
SPECTRUM_H=PLOT_END-SPECTRUM_TOP
PLOT_H=PLOT_END-SKY_TOP
assert PLOT_H%4==0
ptr=c.c_void_p
def check(v):
    if v:raise RuntimeError(f'GPU status {v}')
def pointer(fn,*a):
    p=ptr()
    check(fn(c.byref(p),*a))
    return p
class Sunset:
    resolution=(PLOT_H,1888)
    def program(self):
        return (here/'sunset.cu').read_bytes()
    def input_data(self,i,work):
        m=np.load((work or cache)/f'{i}.npz')
        wav=m['peaks'];rms=np.sqrt(m['power'].sum(0))
        ix=np.arange(1824)*len(wav)//1824
        with Image.open((work or media)/f'{i}mix.png')as image:
            spec=np.asarray(Image.fromarray(np.asarray(image)).resize((1824,SPECTRUM_H),Image.Resampling.LANCZOS),'f')
        return np.concatenate([np.maximum.reduceat(wav,ix),np.maximum.reduceat(rms,ix),spec.ravel()/255]).astype('f')
    def __init__(self,i,s,work=None):
        self.s=s
        lib=Path(os.getenv('NVRTC_BIN','C:/ProgramData/anaconda3/envs/imagesorter/Lib/site-packages/torch/lib'))
        self.dll=os.add_dll_directory(str(lib))
        self.nv=nv=c.WinDLL('nvcuda.dll')
        check(nv.cuInit(0))
        self.ctx=pointer(nv.cuDevicePrimaryCtxRetain,0)
        check(nv.cuCtxSetCurrent(self.ctx))
        rt=c.WinDLL(str(lib/'nvrtc64_120_0.dll'))
        prog=pointer(rt.nvrtcCreateProgram,self.program(),b'sunset.cu',0,None,None)
        args=(c.c_char_p*5)(b'--gpu-architecture=compute_89',b'--use_fast_math',
            f'-DTOP_Y={SKY_TOP}'.encode(),f'-DSPECTRUM_Y={SPECTRUM_TOP}'.encode(),f'-DEND_Y={PLOT_END}'.encode())
        error=rt.nvrtcCompileProgram(prog,len(args),args)
        size=c.c_size_t()
        if error:
            rt.nvrtcGetProgramLogSize(prog,c.byref(size))
            logs=c.create_string_buffer(size.value)
            rt.nvrtcGetProgramLog(prog,logs)
            raise RuntimeError(logs.value)
        check(rt.nvrtcGetPTXSize(prog,c.byref(size)))
        ptx=c.create_string_buffer(size.value)
        check(rt.nvrtcGetPTX(prog,ptx))
        self.module=pointer(nv.cuModuleLoadData,ptx)
        self.kernel=pointer(nv.cuModuleGetFunction,self.module,b'sea')
        check(rt.nvrtcDestroyProgram(c.byref(prog)))
        data=self.input_data(i,work)
        self.result=np.empty((*self.resolution,3),dtype='uint8')
        self.a=pointer(nv.cuMemAlloc_v2,c.c_size_t(data.nbytes))
        self.b=pointer(nv.cuMemAlloc_v2,c.c_size_t(self.result.nbytes))
        check(nv.cuMemcpyHtoD_v2(self.a,ptr(data.ctypes.data),c.c_size_t(data.nbytes)))
        self.i=i
    def frame(self,t,energy):
        u=min(t/self.s['length'],1)
        args=[self.a,self.b,c.c_float(t),c.c_float(u),c.c_float(energy),c.c_int(self.i)]
        signals=(ptr*len(args))(*[c.addressof(x) for x in args])
        h,w=self.resolution
        assert w%32==0 and h%4==0
        check(self.nv.cuLaunchKernel(self.kernel,w//32,h//4,1,32,4,1,0,None,signals,None))
        check(self.nv.cuMemcpyDtoH_v2(ptr(self.result.ctypes.data),self.b,c.c_size_t(self.result.nbytes)))
        return self.result
    def close(self):
        for p in [self.a,self.b]:check(self.nv.cuMemFree_v2(p))
        check(self.nv.cuModuleUnload(self.module))
        check(self.nv.cuDevicePrimaryCtxRelease(0))
        self.dll.close()
