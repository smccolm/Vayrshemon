"""Test the listener and WinMM buffer lifecycle without opening an audio device."""
import ctypes as ct
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

import numpy as np
from PySide6.QtCore import QEvent, QPoint, QSize, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from .api import Engine
from .desktop import Desk
from .playback import BLOCK, DEPTH, DONE, PREPARED, Header, Output
from .sound import pack
from .tempo import Tempo
from ..voice import RATE

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")


class Device:
    """Hold driver buffers pending until the test explicitly consumes them."""
    def __init__(self):
        self.queue = []
        self.offset = 0

    def waveOutOpen(self,handle,*args):
        ct.cast(handle,ct.POINTER(ct.c_void_p))[0] = 1
        self.offset = 0
        return 0

    def waveOutPrepareHeader(self,handle,address,size):
        address._obj.flags = PREPARED
        return 0

    def waveOutWrite(self,handle,address,size):
        header = ct.cast(address,ct.POINTER(Header)).contents
        assert all(ct.addressof(h)!=ct.addressof(header) for h in self.queue)
        assert header.flags & PREPARED
        header.flags = PREPARED
        self.queue.append(header)
        return 0

    def consume(self):
        until = time.monotonic()+2
        while not self.queue and time.monotonic()<until:
            time.sleep(.001)
        header = self.queue.pop(0)
        pcm = np.frombuffer(ct.string_at(header.data,header.length),dtype="<i2")
        self.offset += len(pcm)
        header.flags |= DONE
        return pcm

    def waveOutGetPosition(self,handle,clock,size):
        clock._obj[1] = self.offset
        return 0

    def waveOutReset(self,*args):
        self.queue.clear()
        return 0

    def waveOutUnprepareHeader(self,handle,address,size):
        address._obj.flags = 0
        return 0

    def waveOutClose(self,*args):
        return 0


class Controls(unittest.TestCase):
    def setUp(self):
        self.device = Device()
        fake = patch("Speech.engine.playback.ct.WinDLL",return_value=self.device,create=True)
        fake.start()
        self.addCleanup(fake.stop)
        self.out = Output()
        self.addCleanup(self.out.close)

    def window(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.app = QApplication.instance() or QApplication([])
        w = Desk(Engine(folder.name),self.out)
        self.addCleanup(w.close)
        w.show()
        self.app.processEvents()
        return w

    def test_window_icon_includes_taskbar_sizes(self):
        from .desktop import APP_NAME
        w = self.window()
        self.assertEqual(w.windowTitle(),APP_NAME)
        icon = w.windowIcon()
        sizes = {s.width() for s in icon.availableSizes() if s.width()==s.height()}
        self.assertEqual(sizes,{16,20,24,28,32,40,48,64,96,128,256})
        for side in sizes:
            with self.subTest(side=side):
                image = icon.pixmap(QSize(side,side),1.0).toImage()
                self.assertEqual(image.width(),side)
                self.assertEqual(image.pixelColor(0,0).alpha(),0)
                self.assertGreaterEqual(image.pixelColor(side//2,side//2).alpha(),250)
                tooth = image.pixelColor(side//2,side//8)
                self.assertGreater(tooth.red(),tooth.green()+100)

    def test_exact_buffer_playback(self):
        x = np.arange(13*BLOCK,dtype="<i2")
        self.out.load(pack(x))
        for a,b in [(11,12),(7,8*BLOCK+32),(0,len(x))]:
            self.out.play(a,b)
            heard = [self.device.consume() for _ in range((b-a+BLOCK-1)//BLOCK)]
            self.assertTrue(np.array_equal(np.concatenate(heard),x[a:b]))
            self.assertEqual(self.out.position(),b)
            self.assertFalse(self.out.playing)

    def test_app_mix_while_playing(self):
        x = np.full(24*BLOCK,16000,dtype="<i2")
        self.out.load(pack(x))
        self.out.play()
        for volume,muted,target in [(50,False,4000),(50,True,0),(100,False,16000)]:
            self.out.set_mix(volume,muted)
            rendered = [self.device.consume() for _ in range(DEPTH+2)]
            self.assertTrue(np.all(rendered[-1]==target))
            self.assertTrue(self.out.playing)
        self.assertTrue(np.array_equal(self.out.pcm,x))

    def test_pitch_and_duration_at_playback_speeds(self):
        frequency = 217
        x = np.rint(17000*np.sin(2*np.pi*frequency*np.arange(8601)/RATE)).astype("<i2")
        self.out.load(pack(x))
        for percent in (100,99,77,50,25,5):
            self.out.set_speed(percent)
            a,b = 111,8500
            self.out.play(a,b)
            n = ((b-a)*100+percent-1)//percent
            blocks = []
            for i in range((n+BLOCK-1)//BLOCK):
                blocks.append(self.device.consume())
                self.assertEqual(self.out.position(),min(b,a+(i+1)*BLOCK*percent//100))
            signal = np.concatenate(blocks)
            self.assertEqual(len(signal),n)
            self.assertFalse(self.out.playing)
            if percent==100:
                np.testing.assert_array_equal(signal,x[a:b])
            spectrum = np.abs(np.fft.rfft(signal*np.hanning(n),n=RATE*8))
            self.assertAlmostEqual(spectrum.argmax()/8,frequency,delta=1)
        np.testing.assert_array_equal(self.out.pcm,x)

    def test_short_marks_are_isolated_at_minimum_speed(self):
        x = np.full(3000,20000,dtype="<i2")
        self.out.set_speed(5)
        for size in (1,2,23,24,25,121,479,480,481):
            x[1000:1000+size] = -1234
            self.out.load(pack(x))
            self.out.play(1000,1000+size)
            frames = [self.device.consume() for _ in range((size*20+BLOCK-1)//BLOCK)]
            np.testing.assert_array_equal(np.concatenate(frames),np.full(size*20,-1234))
            self.assertEqual(self.out.position(),1000+size)

    def test_speed_change_uses_the_device_clock(self):
        x = np.arange(25*BLOCK,dtype="<i2")
        self.out.load(pack(x))
        self.out.play(31,21*BLOCK)
        self.out.set_speed(5)
        # The original queued blocks still run at full speed.
        for i in range(DEPTH):
            self.device.consume()
            self.assertEqual(self.out.position(),31+(i+1)*BLOCK)
        for i in range(4):
            self.device.consume()
            self.assertEqual(self.out.position(),31+DEPTH*BLOCK+(i+1)*BLOCK//20)
        self.out.pause()
        cursor = self.out.cursor
        self.out.play()
        self.device.consume()
        self.assertEqual(self.out.position(),cursor+BLOCK//20)

    def test_slow_breath_is_repeatable_and_returns_to_direct_playback(self):
        x = np.random.default_rng(24).integers(-10000,10000,size=8*BLOCK,dtype="<i2")
        def audition():
            tempo = Tempo(x)
            slow = [tempo.read(i*BLOCK*5,BLOCK,5) for i in range(20)]
            tempo.read(BLOCK*100,BLOCK,100)
            np.testing.assert_array_equal(tempo.read(2*BLOCK*100,BLOCK,100),x[2*BLOCK:3*BLOCK])
            return np.concatenate(slow)
        first = audition()
        np.testing.assert_array_equal(first,audition())
        self.assertGreater(np.std(first),2000)

    def test_speed_field_slider_transport_and_agent(self):
        w = self.window()
        bar,d = w.media,w.precision
        self.assertEqual((bar.speed_percent.text(),bar.speed.value()),("100%",100))
        self.assertLess(bar.speed_percent.geometry().right(),bar.speed.geometry().left())
        self.assertEqual(w.control("status")["speed"],1)
        w.precision.plot.setFocus()
        QTest.mouseClick(bar.speed_percent.lineEdit(),Qt.LeftButton)
        self.app.processEvents()
        self.assertEqual(bar.speed_percent.lineEdit().selectedText(),"100")
        QTest.keyClicks(bar.speed_percent,"37")
        QTest.keyClick(bar.speed_percent,Qt.Key_Return)
        self.assertEqual((bar.speed.value(),w.out.speed_percent),(37,37))
        QTest.keyClick(w.focusWidget(),Qt.Key_Space)
        self.device.consume()
        w.tick()
        self.assertEqual(w.out.cursor,w.out.start+BLOCK*37//100)
        w.control("stop")
        QTest.mouseClick(bar.speed,Qt.LeftButton,pos=QPoint(2,10))
        self.assertEqual(bar.speed_percent.text(),"5%")
        QTest.mouseClick(bar.speed,Qt.LeftButton,pos=QPoint(bar.speed.width()-1,10))
        self.assertEqual(w.out.speed_percent,100)
        with patch("Speech.engine.transport.command",side_effect=lambda folder,kw:w.control(**kw)):
            state = w.engine.call("player",dict(action="settings",speed=.25))
            self.assertEqual(state["speed"],.25)
        self.assertEqual((bar.speed_percent.text(),bar.speed.value()),("25%",25))
        for invalid in (True,.049,.005,1.05,.765,"25"):
            with self.assertRaises(ValueError):
                w.control("settings",speed=invalid)
        view = [42240,43300]
        w.control("detail",sampleRange=[42300,43100],viewRange=view)
        for action in (d.play.click,d.repeat.click,d.context.click,bar.replay.click,bar.toggle.click):
            action()
            start = self.out.start
            self.device.consume()
            w.tick()
            self.assertEqual(self.out.cursor,start+BLOCK//4)
            w.control("pause")
            self.assertEqual(d.plot.view,view)
        w.control("detail",take="expressive",cue=4)
        self.assertEqual(w.out.speed_percent,25)
        self.assertEqual(bar.speed_percent.text(),"25%")

    def test_speed_for_range_loop_comparisons_and_export(self):
        w = self.window()
        w.control("settings",speed=.5)
        a,b = 42241,42241+BLOCK
        args = dict(take="door",sampleRange=[a,b])
        w.control("detail",**args)
        w.precision.loop.setChecked(True)
        w.precision.play.click()
        for i in range(2):
            self.device.consume()
            w.tick()
            self.assertEqual(w.out.cursor,a+BLOCK//2)
            self.device.consume()
            w.tick()
            self.assertEqual(w.out.cursor,b)
            self.assertTrue(w.delay.isActive())
            w.delay.stop()
            w.delay.timeout.emit()
        w.pause()
        w.precision.loop.setChecked(False)
        item = w.engine.call("report",dict(args,note="Check this phrase"))
        w.engine.call("propose",dict(issue=item["issue"],version=1,scope="phrase",
                                     patch={"gainDb":-1},reason="Lower the phrase"))
        for action in ("auditionA","auditionB"):
            state = w.control(action,issue=item["issue"])
            self.assertEqual(state["speed"],.5)
            self.device.consume()
            w.tick()
            self.assertEqual(w.out.cursor,w.out.start+BLOCK//2)
            w.pause()
        self.assertEqual(w.engine.store.issue(item["issue"])["selection"]["sampleRange"],[a,b])
        exported = w.engine.call("export",dict(take="door"))
        self.assertEqual(Path(exported["wav"]).read_bytes(),w.engine.store.take("door")[1])

    def test_transport_and_selection(self):
        w = self.window()
        bar = w.media
        self.assertFalse(w.out.playing)
        bar.next.click()
        self.assertEqual(w.out.cursor,w.info["cues"][1]["sampleRange"][0])
        self.assertFalse(w.out.playing)
        bar.toggle.click()
        self.assertTrue(w.out.playing)
        self.assertEqual(bar.toggle.accessibleName(),"Pause")
        bar.previous.click()
        self.assertEqual(w.out.cursor,w.info["cues"][0]["sampleRange"][0])
        self.assertTrue(w.out.playing)
        QTest.mousePress(bar.seek,Qt.LeftButton,pos=QPoint(12,12))
        self.assertFalse(w.out.playing)
        QTest.mouseRelease(bar.seek,Qt.LeftButton,pos=QPoint(bar.seek.width()//2,12))
        self.assertTrue(w.out.playing)
        self.assertAlmostEqual(w.out.cursor/len(w.out.pcm),.5,delta=.005)
        bar.repeat.click()
        self.assertEqual(w.repeat,(0,len(w.out.pcm)))
        bar.toggle.click()
        self.assertFalse(w.out.playing)
        self.assertIsNone(w.repeat)
        QTest.mouseClick(bar.seek,Qt.LeftButton,pos=QPoint(30,12))
        self.assertFalse(w.out.playing)
        w.control("detail",sampleRange=[42276,44050])
        w.precision.play.click()
        self.device.consume()
        bar.toggle.click()
        self.assertFalse(w.out.playing)
        bar.toggle.click()
        self.assertEqual((w.out.start,w.out.end),(42276+BLOCK,44050))
        self.assertIsNone(w.repeat)
        bar.stop.click()
        self.assertEqual(w.out.cursor,0)
        self.assertEqual(w.precision.plot.span,[42276,44050])
        self.assertFalse(w.out.playing)
        self.assertEqual(bar.seek.value(),0)

    def test_range_leading_silence_never_shows_previous_line(self):
        w = self.window()
        d = w.precision
        a,b = 67556,127733
        view = [0,len(w.out.pcm)]
        onset = w.info["cues"][1]["sampleRange"][0]
        self.assertEqual(onset-a,1534)
        self.assertFalse(w.out.pcm[a:onset].any())
        w.control("detail",sampleRange=[a,b],viewRange=view)
        source = d.progressive.cells[3]
        self.assertEqual(source.toPlainText(),"A wet child came in.")
        self.assertEqual(d.phrases.currentIndex(),1)
        changes = []
        source.textChanged.connect(lambda:changes.append(source.toPlainText()))
        w.seek(b)
        for button in (d.play,d.repeat):
            button.click()
            self.assertEqual((w.out.start,w.out.end),(a,b))
            while w.out.cursor<onset:
                self.assertEqual(w.index(),1)
                self.assertEqual(d.phrases.currentIndex(),1)
                self.assertFalse(d.progressive.cells[2].extraSelections())
                self.device.consume()
                w.tick()
            self.assertEqual(w.control("status")["progressive"]["unit"],"p241.3")
            self.assertTrue(d.progressive.cells[2].extraSelections())
        self.assertEqual(changes,[])
        self.assertEqual(d.plot.view,view)
        self.assertEqual(d.plot.span,[a,b])

    def test_range_buttons_and_single_pass(self):
        w = self.window()
        d = w.precision
        self.assertFalse(d.play.isEnabled() or d.repeat.isEnabled())
        self.assertFalse(d.repeat.isCheckable())
        self.assertLess(d.play.geometry().right(),d.repeat.geometry().left())
        self.assertLess(d.repeat.geometry().right(),d.context.geometry().left())
        self.assertEqual(d.repeat.accessibleName(),"Repeat range")
        self.assertFalse(d.play.icon().isNull() or d.repeat.icon().isNull())
        with self.assertRaises(ValueError):
            w.control("repeatRange")
        a,b = 42241,43919
        view = [42512,42596]
        w.control("detail",sampleRange=[a,b],viewRange=view)
        self.assertTrue(d.play.isEnabled() and d.repeat.isEnabled())
        d.play.click()
        self.assertEqual(d.play.accessibleName(),"Pause range")
        self.device.consume()
        d.play.click()
        self.assertFalse(w.out.playing)
        self.assertEqual(d.play.accessibleName(),"Play range")
        d.play.click()
        self.assertEqual((w.out.start,w.out.end),(a+BLOCK,b))
        self.device.consume()
        d.repeat.click()
        self.assertEqual((w.out.start,w.out.end),(a,b))
        self.assertIsNone(w.paused_segment)
        self.assertIsNone(w.repeat)
        self.assertEqual(d.plot.view,view)
        w.clear_range()
        self.assertFalse(d.play.isEnabled() or d.repeat.isEnabled())

    def test_repeat_range_api_preserves_draft_and_zoom(self):
        w = self.window()
        d = w.precision
        span,view = [42241,43919],[42301,42380]
        w.control("detail",sampleRange=span,viewRange=view)
        self.addCleanup(d.note.clear)
        d.note.setPlainText("Listen again")
        with patch("Speech.engine.transport.command",side_effect=lambda folder,kw:w.control(**kw)):
            state = w.engine.call("player",dict(action="repeatRange",expectedAudio=w.info["audioSha256"]))
        self.assertEqual(state["viewRange"],view)
        self.assertEqual(state["sampleRange"],span)
        self.assertEqual(d.note.toPlainText(),"Listen again")
        self.assertEqual((w.out.start,w.out.end),tuple(span))
        self.assertIsNone(w.repeat)

    def test_repeat_range_interrupts_loop_and_cancels_pending_pass(self):
        w = self.window()
        d = w.precision
        a,b = 42241,43919
        w.control("detail",sampleRange=[a,b])
        w.control("settings",repeat=True)
        d.loop.setChecked(True)
        def finish():
            heard = [self.device.consume() for _ in range((b-a+BLOCK-1)//BLOCK)]
            self.assertTrue(np.array_equal(np.concatenate(heard),w.out.pcm[a:b]))
            w.tick()
            self.assertFalse(w.out.playing)
            self.assertEqual(w.out.cursor,b)
        for waiting in (False,True):
            d.play.click()
            self.assertEqual(w.repeat,(a,b))
            if waiting:
                finish()
                self.assertTrue(w.delay.isActive())
                w.control("repeatRange")
            else:
                self.device.consume()
                d.repeat.click()
            self.assertEqual((w.out.start,w.out.end),(a,b))
            self.assertFalse(w.delay.isActive())
            self.assertIsNone(w.repeat)
            finish()
            self.assertFalse(w.delay.isActive())
            w.delay.timeout.emit()
            self.assertFalse(w.out.playing or self.device.queue)
            self.assertTrue(d.loop.isChecked() and w.media.repeat.isChecked())
            self.assertEqual(d.plot.span,[a,b])
            self.assertEqual(d.play.accessibleName(),"Play range")

    def test_settings_and_shortcuts(self):
        w = self.window()
        bar = w.media
        w.precision.plot.setFocus()
        QTest.keyClick(w.precision.plot,Qt.Key_Space)
        self.assertTrue(w.out.playing)
        QTest.keyClick(w.precision.plot,Qt.Key_Space)
        self.assertFalse(w.out.playing)
        QTest.keyClick(w.precision.plot,Qt.Key_Right,Qt.ControlModifier)
        self.assertEqual(w.out.cursor,w.info["cues"][1]["sampleRange"][0])
        QTest.keyClick(w.precision.plot,Qt.Key_Home)
        self.assertEqual(w.out.cursor,0)
        QTest.keyClick(w.precision.plot,Qt.Key_M)
        self.assertTrue(w.out.muted)
        w.control("settings",volume=41,muted=True,repeat=True)
        self.assertEqual(bar.volume.value(),0)
        bar.mute.click()
        self.assertEqual(bar.volume.value(),41)
        self.assertFalse(w.out.muted)
        bar.volume.setValue(25)
        bar.mute.click()
        status = w.control("status")
        self.assertEqual((status["muted"],status["repeat"],status["volume"]),(True,True,25))
        w.control("next")
        w.control("replay")
        self.assertEqual(w.out.end,w.info["cues"][1]["sampleRange"][1])
        w.control("stop")
        self.assertFalse(w.out.playing)
        for invalid in [dict(volume=101),dict(volume=-1),dict(volume=True),dict(muted=1),dict(repeat="yes")]:
            with self.assertRaises(ValueError):
                w.engine.call("player",dict(action="settings",**invalid))
        try:
            QTest.keyClicks(w.precision.note,"more m")
            self.assertEqual(w.precision.note.toPlainText(),"more m")
            self.assertTrue(w.out.muted)
            self.assertFalse(w.out.playing)
        finally:
            w.precision.note.clear()

    def test_temporary_hand(self):
        w = self.window()
        d,p = w.precision,w.precision.plot
        w.control("detail",sampleRange=[36572,37714],viewRange=[34200,41400])
        self.addCleanup(d.note.clear)
        d.note.setPlainText("Keep the mark")
        def ctrl(widget,pressed,scan=0x1d,vk=0x11,repeat=False):
            kind = QEvent.KeyPress if pressed else QEvent.KeyRelease
            mods = Qt.ControlModifier if pressed else Qt.NoModifier
            QApplication.sendEvent(widget,QKeyEvent(kind,Qt.Key_Control,mods,scan,vk,0,"",repeat))

        for scan,vk in [(0x11d,0x11),(0x1d,0xa3)]:
            ctrl(p,True,scan,vk)
            self.assertFalse(p.hand)
            ctrl(p,False,scan,vk)
        ctrl(d.plus,True)
        self.assertTrue(p.hand and d.hand.isChecked())
        self.assertEqual(p.cursor().shape(),Qt.OpenHandCursor)
        ctrl(p,False,repeat=True)
        ctrl(p,False,0x11d)
        self.assertTrue(p.hand)
        QTest.mousePress(p,Qt.LeftButton,Qt.ControlModifier,pos=QPoint(520,124))
        self.assertEqual(p.cursor().shape(),Qt.ClosedHandCursor)
        QTest.mouseMove(p,QPoint(210,124))
        self.assertGreater(p.view[0],34200)
        ctrl(p,False)
        QTest.mouseRelease(p,Qt.LeftButton,pos=QPoint(200,124))
        self.assertEqual(p.cursor().shape(),Qt.CrossCursor)
        self.assertFalse(p.hand or d.hand.isChecked())
        self.assertEqual(p.span,[36572,37714])
        self.assertEqual(w.out.cursor,36572)
        self.assertEqual(d.note.toPlainText(),"Keep the mark")
        self.assertEqual(p.view[1]-p.view[0],7200)
        QTest.keyClick(p,Qt.Key_H)
        ctrl(p,True)
        ctrl(p,False)
        self.assertTrue(p.hand and d.hand.isChecked())
        QTest.keyClick(p,Qt.Key_Escape)
        ctrl(p,True)
        QApplication.sendEvent(w,QEvent(QEvent.WindowDeactivate))
        self.assertFalse(p.hand or d.hand_held)
        ctrl(p,True)
        w.passages()
        self.assertFalse(d.hand_held)

    def test_manual_zoom_survives_transport(self):
        w = self.window()
        d,p = w.precision,w.precision.plot
        boundary = w.info["cues"][1]["sampleRange"][0]
        # Put the playhead in a different phrase from the magnified detail.
        for width in (24,5371,len(self.out.pcm)):
            w.stop()
            w.seek(boundary-120)
            p.set_view([0,width])
            visible = list(p.view)
            QTest.keyClick(p,Qt.Key_Space)
            self.device.consume()
            w.tick()
            self.assertEqual(w.index(),1)
            self.assertEqual(p.view,visible)
            w.media.toggle.click()
            self.assertFalse(self.out.playing)
            w.media.toggle.click()
            self.device.consume()
            w.tick()
            self.assertEqual(p.view,visible)
            w.control("settings",repeat=True)
            w.delay.timeout.emit()
            self.assertEqual(w.out.cursor,0)
            self.assertEqual(p.view,visible)
            w.stop()
            self.assertEqual(p.view,visible)
        d.fit_phrase(0)
        w.seek(boundary-120)
        w.play()
        self.device.consume()
        w.tick()
        self.assertEqual(d.phrases.currentIndex(),1)
        self.assertTrue(p.follow_phrases)
        w.stop()
        d.plus.click()
        self.assertFalse(p.follow_phrases)
        width = p.view[1]-p.view[0]
        w.control("seek",position=boundary+120)
        self.assertEqual(p.view[1]-p.view[0],width)
        w.control("detail",sampleRange=[36572,37714],viewRange=[36820,36844])
        self.assertEqual(w.control("playRange")["viewRange"],[36820,36844])
        self.assertEqual((w.out.start,w.out.end),(36572,37714))
