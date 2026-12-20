"""Streaming speech slowdown. The only input is the requested half-open PCM slice."""
import numpy as np

from ..voice import RATE

HOP = RATE//100          # 10 ms crossfade
SEARCH = RATE//160       # ±6.25 ms around the source clock
FADE = .5-.5*np.cos(np.linspace(0,np.pi,HOP))
DISTANCE = .12*(np.arange(-SEARCH,SEARCH+1)/SEARCH)**2


def similarity(region,reference):
    """Normalized correlation for every possible alignment of the reference."""
    energy = np.concatenate(([0.],np.cumsum(region**2)))
    power = energy[HOP:]-energy[:-HOP]
    return 2*np.correlate(region,reference)/(power+reference@reference+1.)


class Tempo:
    """Waveform similarity overlap-add, with fixed memory even at 5%."""

    def __init__(self,pcm):
        self.pcm = pcm
        self.tail = None
        self.phases = None

    def _window(self,start,size):
        # Reflect at the selected edges, never borrow neighbouring phonemes.
        end = start+size
        if start>=0 and end<=len(self.pcm):
            return self.pcm[start:end].astype(float)
        indices = np.arange(start,end)
        if len(self.pcm)==1:
            return np.full(size,self.pcm[0],dtype=float)
        edge = len(self.pcm)-1
        return self.pcm[edge-np.abs(indices%(2*edge)-edge)].astype(float)

    def _unvoiced(self,grain,choices,speed):
        # At extreme slowdown a repeated patch of breath or friction can
        # acquire a false 100 Hz buzz. Test for a period in the *source*
        # over the vocal range before changing any phases.
        reference = choices[SEARCH:SEARCH+HOP]
        region = choices[SEARCH+RATE//500:SEARCH+HOP+RATE//70]
        periodicity = similarity(region,reference).max()
        if periodicity>=.52 or not grain.any():
            return grain
        # Preserve spectral magnitudes. Fade phase dispersion out as the
        # sound becomes voiced. The same audition must sound identical.
        if self.phases is None:
            self.phases = np.random.default_rng(431)
        amount = min(1,(.52-periodicity)/.21)*min(1,(36-speed)/16)
        phase = self.phases.uniform(-np.pi,np.pi,HOP+1)*amount
        phase[0] = phase[-1] = 0
        dispersed = np.fft.irfft(np.fft.rfft(grain)*np.exp(1j*phase))
        return np.clip(dispersed,-32768,32767)

    def _hop(self,position,speed):
        # Align each grain to the absolute clock. Local pitch matching
        # must never accumulate a timing error or change the clip length.
        target = (position-HOP*(100-speed)+50)//100
        if self.tail is None:
            grain = self._window(position//100,2*HOP)
            wave = grain[:HOP]
        else:
            choices = self._window(target-SEARCH,2*(HOP+SEARCH))
            score = similarity(choices[:HOP+2*SEARCH],self.tail)
            best = int(np.argmax(score-DISTANCE))
            grain = choices[best:best+2*HOP]
            if speed<36:
                grain = self._unvoiced(grain,choices,speed)
            wave = self.tail + FADE*(grain[:HOP]-self.tail)
        self.tail = grain[HOP:]
        return wave

    def read(self,position,count,speed):
        """Source position is in hundredths of a sample. Count is in device frames."""
        if speed==100:
            start = position//100
            direct = self.pcm[start:start+count]
            if self.tail is None:
                return direct
            # Ease back into the untouched source after a live speed change.
            n = min(count,HOP)
            result = direct.copy()
            result[:n] = np.rint(self.tail[:n]+FADE[:n]*(direct[:n]-self.tail[:n]))
            self.tail = None
            return result
        pieces = [self._hop(position+i*speed,speed) for i in range(0,count,HOP)]
        return np.rint(np.concatenate(pieces)[:count]).astype("<i2")
