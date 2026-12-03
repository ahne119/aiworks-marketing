import tempfile, unittest, wave, os
from pathlib import Path
from PIL import Image
from video import VideoStore, parse_srt, scene_bounds, produce_video, run, frame
from audio import AudioStore
class VideoTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def test_store(self):
        p=self.p/'db';old=AudioStore(p);bid=old.brands()[0]['id'];old.save_voice(bid,'남성 - InJoon',0,0);s=VideoStore(p);s.record_video(bid,'test',self.p/'x.mp4',2);self.assertEqual(s.video_history(bid)[0]['duration'],2);self.assertEqual(s.voice_settings(bid)['rate'],0)
    def test_srt(self):
        p=self.p/'s.srt';p.write_text('1\n00:00:00,000 --> 00:00:01,000\n한국어\n',encoding='utf-8-sig');self.assertEqual(parse_srt(p),[(0,1,'한국어')])
    def test_invalid_srt(self):
        p=self.p/'s.srt';p.write_text('bad');self.assertRaises(ValueError,parse_srt,p)
    def test_bounds(self):self.assertEqual(scene_bounds(2,3,[(0,1,'a'),(1,3,'b')]),[0,30,90])
    def test_equal_bounds(self):self.assertEqual(scene_bounds(2,3,[]),[0,45,90])
    def test_missing_files(self):self.assertRaises(ValueError,produce_video,[],self.p/'a.wav',None,None,15,'컷 전환',self.p)
    def test_render(self):
        img=self.p/'img.png';Image.new('RGB',(200,100),'blue').save(img);self.assertEqual(frame(img,'한국어').size,(1080,1920))
    def test_actual_mp4(self):
        imgs=[]
        for i,c in enumerate(('blue','green')):
            p=self.p/f'{i}.png';Image.new('RGB',(270,480),c).save(p);imgs.append(p)
        wav=self.p/'voice.wav';music=self.p/'music.wav'
        for p in (wav,music):
            with wave.open(str(p),'wb') as w:w.setparams((1,2,24000,0,'NONE','not compressed'));w.writeframes(b'\0\0'*48000)
        s=self.p/'s.srt';s.write_text('1\n00:00:00,000 --> 00:00:01,000\n첫 장면\n\n2\n00:00:01,000 --> 00:00:02,000\n두 번째 장면\n',encoding='utf-8')
        out,d=produce_video(imgs,wav,s,music,15,'페이드 전환',self.p);self.assertEqual(d,2);self.assertGreater(out.stat().st_size,1000);run('-i',out,'-f','null','-')
    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','GUI display required')
    def test_gui(self):
        from app import App
        a=App(VideoStore(self.p/'db'))
        try:
            a.update();self.assertEqual(a.vbrand.get(),'AI PICKSTER');a.generate_btn.invoke();a.video_plan();a.video_card();self.assertEqual(len(a.video_images),1)
        finally:a.close()
