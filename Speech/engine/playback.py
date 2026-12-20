"""Single local mono stream. Device progress is expressed in source PCM samples."""
import ctypes as ct
from collections import deque
from threading import Event, Thread

import numpy as np

from ..native import require
from ..voice import RATE
from .sound import unpack_wav
from .tempo import Tempo

DWORD = ct.c_uint32
WORD = ct.c_uint16
PTR = ct.c_void_p
BLOCK = RATE//50  # 20 ms of mono PCM
DEPTH = 4
DONE, PREPARED = 1, 2


class Format(ct.Structure):
    _pack_ = 1
    _fields_ = [("tag",WORD),("channels",WORD),("rate",DWORD),("bytes",DWORD),
                ("align",WORD),("bits",WORD),("extra",WORD)]


class Header(ct.Structure):
    _fields_ = [("data",PTR),("length",DWORD),("recorded",DWORD),("user",PTR),
                ("flags",DWORD),("loops",DWORD),("next",PTR),("reserved",PTR)]


class Output:
    def __init__(self):
        self.handle = PTR()
        self.start = self.end = self.cursor = 0
        self.pcm = None
        self.volume = 100
        self.speed_percent = 100
        self.muted = False
        self._level = 1.
        self._worker = None
        self._blocks = []

    def set_speed(self,percent):
        require(type(percent) is int and 5<=percent<=100,"Use a playback speed of 5–100%")
        self.speed_percent = percent

    def set_mix(self, volume, muted):
        require(type(volume) is int and 0<=volume<=100 and type(muted) is bool,
                "Use a volume from 0 to 100 and a mute switch")
        self.volume,self.muted = volume,muted
        self._level = 0. if muted else (volume/100)**2

    def _write(self, block):
        # Only touch our own buffers. The source PCM and Windows mixer stay unchanged.
        data,header = block
        # A rate change applies only to unqueued audio. Keep the source
        # position in hundredths of a sample to avoid rounding at block edges.
        speed = self.speed_percent
        if not self._clock or self._clock[-1][2]!=speed:
            self._clock.append((self._frames,self._queued,speed))
        n = min(BLOCK,(self._limit-self._queued+speed-1)//speed)
        samples = self._tempo.read(self._queued,n,speed)
        level = self._level
        if level!=self._previous:
            # Ease into live changes over 5 ms to avoid discontinuities.
            ramp = min(n,RATE//200)
            scaled = samples.astype(float)*level
            scaled[:ramp] = samples[:ramp]*np.linspace(self._previous,level,ramp)
            data[:n] = np.rint(scaled)
        elif level==1.:
            data[:n] = samples
        elif not level:
            data[:n] = 0
        else:
            data[:n] = np.rint(samples*level)
        self._previous = level
        header.length = 2*n
        self._call("Write",self.handle,ct.byref(header),ct.sizeof(Header))
        self._frames += n
        self._queued += n*speed
        if self._queued>=self._limit:
            self._last = header

    def _refill(self):
        try:
            i = 0
            while self._queued<self._limit and not self._halt.is_set():
                block = self._blocks[i]
                if block[1].flags & DONE:
                    self._write(block)
                    i = (i+1)%len(self._blocks)
                else:
                    self._halt.wait(.005)
        except Exception as exc:
            self._error = exc

    def _call(self, suffix, *args):
        fn = getattr(self.api, "waveOut"+suffix)
        code = fn(*args)
        if code:
            raise OSError(f"Audio device · {suffix} failed ({code}). Check the default output.")

    def load(self, raw):
        self.pause()
        self.pcm = unpack_wav(raw)
        self.cursor = 0

    def play(self, start=None, end=None, *, clip=None):
        self.pause()
        self.start = self.cursor if start is None else start
        self.end = len(self.pcm) if end is None else end
        require(0 <= self.start < self.end <= len(self.pcm),"Invalid playback range")
        source = self.pcm[self.start:self.end] if clip is None else clip
        require(source.shape==(self.end-self.start,) and source.dtype==np.dtype("<i2"),
                "Preview must match the playback interval")
        self.api = ct.WinDLL("winmm.dll",winmode=0x800)
        fmt = Format(1,1,RATE,RATE*2,2,16,0)
        self._call("Open",ct.byref(self.handle),DWORD(-1),ct.byref(fmt),0,0,0)
        self._halt = Event()
        self._last = self._error = None
        self._tempo = Tempo(source)
        self._clock = deque()
        self._frames = self._queued = 0
        self._limit = (self.end-self.start)*100
        self._previous = self._level
        self._blocks = []
        try:
            step = BLOCK*self.speed_percent
            for _ in range(min(DEPTH,(self._limit+step-1)//step)):
                data = np.empty(BLOCK,dtype="<i2")
                header = Header(data.ctypes.data,data.nbytes)
                self._blocks.append((data,header))
                self._call("PrepareHeader",self.handle,ct.byref(header),ct.sizeof(Header))
            for block in self._blocks:
                self._write(block)
            if self._queued<self._limit:
                worker = Thread(target=self._refill,name="Speech playback",daemon=True)
                worker.start()
                self._worker = worker
        except Exception:
            self.close()
            raise
        self.cursor = self.start

    @property
    def playing(self):
        return bool(self.handle.value)

    def position(self):
        if self.playing:
            if self._error:
                raise self._error
            if self._last is not None and self._last.flags & DONE:
                self.cursor = self.end
                self.close()
            else:
                # Request TIME_SAMPLES. A driver may substitute TIME_BYTES or TIME_MS.
                clock = (DWORD*3)(2,0,0)
                self._call("GetPosition",self.handle,ct.byref(clock),ct.sizeof(clock))
                require(clock[0] in (1,2,4),"Unsupported audio clock")
                pos = {1:clock[1]*RATE//1000, 2:clock[1], 4:clock[1]//2}[clock[0]]
                while len(self._clock)>1 and self._clock[1][0]<=pos:
                    self._clock.popleft()
                first,source,speed = self._clock[0]
                elapsed = source+max(0,pos-first)*speed
                self.cursor = min(self.start+elapsed//100,self.end)
        return self.cursor

    def pause(self):
        if self.playing:
            try:
                self.position()
            finally:
                self.close()

    def seek(self, sample):
        require(0 <= sample <= len(self.pcm),"Time outside recording")
        resume = self.playing
        self.pause()
        self.cursor = sample
        if resume and sample<len(self.pcm):
            self.play()

    def close(self):
        if self.playing:
            self._halt.set()
            if self._worker is not None:
                self._worker.join()
                self._worker = None
            self._call("Reset",self.handle)
            for _,header in self._blocks:
                if header.flags & PREPARED:
                    self._call("UnprepareHeader",self.handle,ct.byref(header),ct.sizeof(Header))
            self._call("Close",self.handle)
            self.handle = PTR()
            self._blocks = []
            self._tempo = None
