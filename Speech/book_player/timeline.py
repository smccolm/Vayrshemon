"""Separate manuscript navigation, measured display windows and the PCM stream."""
from bisect import bisect_left, bisect_right
from functools import lru_cache
from hashlib import sha256

import numpy as np

from ..engine.sound import unpack_wav
from ..native import require
from ..voice import RATE
from . import english

STEPS = ("Word","Sentence","Passage","Chapter")


def windows(points, end, rate=RATE):
    """Minimum-cost partition. Each candidate is (sample, boundary penalty).
    Keep a complete sentence when possible, even if the result is short.
    """
    points = [*points,(end,0)]
    costs, previous = [0.], [None]
    for i in range(1,len(points)):
        right, penalty = points[i]
        best, cut = float("inf"), None
        for j in range(i-1,-1,-1):
            length = (right-points[j][0])/rate
            if length>60:
                break
            cost = costs[j] + penalty + ((length-38)/14)**2 + (max(0,18-length)/5)**2
            if cost < best:
                best, cut = cost, j
        require(cut is not None,"One spoken word exceeds the waveform limit")
        costs.append(best)
        previous.append(cut)
    ends, i = [], len(points)-1
    while i is not None:
        ends.append(points[i][0])
        i = previous[i]
    return ends[::-1]


class Timeline:
    """Locations are (passage, word) pairs, even before generation finishes."""
    def __init__(self, rows):
        self.rows = rows
        self.units = {key:[] for key in STEPS}
        self.pages, self.chapters = {}, {}
        self.cut = {}
        self.source_ranges = {}
        for i,row in enumerate(rows):
            chapter = row["chapter"]
            if chapter not in self.chapters:
                self.units["Chapter"].append((i,0))
                self.chapters[chapter] = i
            self.units["Passage"].append((i,0))
            for j,word in enumerate(row["words"]):
                self.units["Word"].append((i,j))
                self.pages.setdefault(word["page"],(i,j))
                if word["sentence"]:
                    self.units["Sentence"].append((i,j))
        self.load({})

    def load(self, ready):
        self.ready = ready
        self.offset = [0]
        self.cut.clear()
        self.runs = {}
        self.ends = {}
        start = 0
        for i,row in enumerate(self.rows):
            self.offset.append(self.offset[-1]+ready.get(i,{}).get("length",0))
            if i not in ready:
                start = i+1
                continue
            if i+1 not in ready:
                # Only stop at a complete thought when a job is unfinished.
                edge = self.offset[i+1]
                if i+1 < len(self.rows) and not self.rows[i+1]["words"][0]["sentence"]:
                    units = self.units["Sentence"]
                    k = bisect_right(units,(i,len(row["words"])))-1
                    if units[k][0] >= start:
                        edge = self.sample(units[k])
                for index in range(start,i+1):
                    self.runs[index] = (start,i+1)
                    self.ends[index] = edge

    def unit(self, kind, location, delta=0):
        units = self.units[kind]
        k = bisect_right(units,location)-1+delta
        return units[k] if 0<=k<len(units) else None

    def chapter(self, index):
        location = (index,0)
        start = self.unit("Chapter",location)[0]
        following = self.unit("Chapter",location,1)
        return start, following[0] if following else len(self.rows)

    def sample(self, location):
        i,j = location
        require(i in self.ready,"This passage is still waiting for audio")
        return self.offset[i]+self.ready[i]["ranges"][j][0]

    def interval(self, kind, location):
        first = self.unit(kind,location)
        following = self.unit(kind,location,1)
        i,j = first
        require(i in self.ready,"This selection starts in an unprepared passage")
        end = following[0]+bool(following[1]) if following else len(self.rows)
        require(end<=self.runs[i][1],"This selection is still being prepared")
        if kind=="Word":
            return self.sample(first),self.offset[i]+self.ready[i]["ranges"][j][1]
        return self.sample(first),self.sample(following) if following and following[1] else self.offset[end]

    def locate(self, sample):
        require(0<=sample<self.offset[-1],"Outside the prepared audio")
        i = bisect_right(self.offset,sample)-1
        j = bisect_right(self.ready[i]["ranges"],[sample-self.offset[i],float("inf")])-1
        return i,max(0,j)

    def bounds(self, index):
        start, end = self.chapter(index)
        if index not in self.ready:
            return 0,0
        a,b = self.runs[index]
        return self.offset[max(a,start)],self.offset[min(b,end)]

    def window(self, sample):
        index,_ = self.locate(sample)
        lo,hi = self.bounds(index)
        if (lo,hi) not in self.cut:
            points = []
            for i in range(bisect_right(self.offset,lo)-1,bisect_left(self.offset,hi)):
                row = self.rows[i]
                for j,word in enumerate(row["words"]):
                    if not j and row["paragraph"]:
                        penalty = 0
                    elif word["sentence"]:
                        penalty = .45
                    else:
                        if j:
                            boundary = row["words"][j-1]["nativeRange"][1]
                            prev = row["native"][:boundary]
                        else:
                            prev = self.rows[i-1]["native"]
                        if prev.endswith((";",":","—")):
                            penalty = 40
                        elif prev.endswith(",") or not j:
                            penalty = 55
                        elif self.ready[i]["ranges"][j][0]-self.ready[i]["ranges"][j-1][1] > RATE//25:
                            penalty = 80
                        else:
                            penalty = 160
                    points.append((self.sample((i,j)),penalty))
            self.cut[lo,hi] = windows(points,hi)
        edges = self.cut[lo,hi]
        n = bisect_right(edges,sample)-1
        return edges[n],edges[n+1]

    def _source_ranges(self, i):
        if i not in self.source_ranges:
            self.source_ranges[i] = english.align(self.rows[i])
        return self.source_ranges[i]

    def display(self, i, *, include_lead=True):
        row = self.rows[i]
        times = self.ready.get(i,{}).get("ranges",[])
        source,spans = row["source"],self._source_ranges(i)
        if i and include_lead:
            source,spans = english.with_lead(self.rows[i-1],row,self._source_ranges(i-1),spans)
        words = [dict(w,sampleRange=[a+self.offset[i],b+self.offset[i]],sourceRange=span)
                 for w,(a,b),span in zip(row["words"],times,spans)]
        english.align_calculation(row,words)
        return dict(row,source=source,wordEstimates=words,nativeRange=[0,len(row["native"])],glossRange=None)


class Track:
    """Lazy seekable audio. Never allocate the book or even a chapter in RAM."""
    def __init__(self, library, timeline):
        self.lib, self.timeline = library, timeline
        self.load = lru_cache(maxsize=8)(self._load)

    def __len__(self):
        return self.timeline.offset[-1]

    def _load(self,i,key):
        raw = self.lib.path(i).read_bytes()
        require(sha256(raw).hexdigest()==key, f"Damaged recording {i+1}. Verify and resume preparation.")
        info = self.timeline.ready[i]
        data = unpack_wav(raw)[info["trim"]:]
        require(len(data)==info["length"],"Audio length changed")
        return data

    def read(self, a, b):
        require(0<=a<b<=len(self),"Invalid audio interval")
        offsets = self.timeline.offset
        i = bisect_right(offsets,a)-1
        require(b<=offsets[self.timeline.runs[i][1]],"Cannot play across missing audio")
        pieces = []
        while a<b:
            samples = self.load(i,self.timeline.ready[i]["sha"])
            pieces.append(samples[a-offsets[i]:min(b,offsets[i+1])-offsets[i]])
            a = offsets[i+1]
            i += 1
        return pieces[0] if len(pieces)==1 else np.concatenate(pieces)

    def __getitem__(self, span):
        return Clip(self,span.start,span.stop)


class Clip:
    """An Output/Tempo-compatible view with selection-relative edge reflection."""
    dtype = np.dtype("<i2")

    def __init__(self, track, start, end):
        self.track, self.start = track, start
        self.shape = (end-start,)

    def __len__(self):
        return self.shape[0]

    def __getitem__(self, index):
        if isinstance(index,slice):
            a,b,_ = index.indices(len(self))
            return self.track.read(self.start+a,self.start+b)
        if isinstance(index,np.ndarray):
            a,b = int(index.min()),int(index.max())+1
            return self.track.read(self.start+a,self.start+b)[index-a]
        return self.track.read(self.start+index,self.start+index+1)[0]
