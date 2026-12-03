import unittest,tempfile,wave,os,shutil
from pathlib import Path
from audio import AudioStore,extract_narration,split_script,stamp,srt_text,produce,ffmpeg,VOICES
from advanced import detailed_plan,Options
from core import CHANNELS

async def fake_synth(text,voice,rate,pitch,path):
    # Deterministic test tone, not speech or live provider response.
    ffmpeg('-f','lavfi','-i','sine=frequency=440:sample_rate=24000:duration=0.5','-c:a','libmp3lame',path)

class AudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.s=AudioStore(self.root/'test.db');self.bid=self.s.brands()[0]['id'];self.voice=next(iter(VOICES))
    def tearDown(self):self.tmp.cleanup()
    def test_extract(self):
        plan=detailed_plan(self.s.brands()[0],CHANNELS[0],'데이터','교육',Options());text=extract_narration(plan);self.assertEqual(len(text.splitlines()),4);self.assertNotIn('화면:',text);self.assertNotIn('자막:',text)
    def test_extract_legacy(self):self.assertEqual(extract_narration('[콘텐츠 구성]\n00~05초: 첫 문장\n05~15초: 두 문장\n[화면 소재]\n제외'),'첫 문장\n두 문장')
    def test_missing(self):
        with self.assertRaises(ValueError):extract_narration('제목만')
    def test_split(self):
        self.assertEqual(split_script('안녕하세요. 반갑습니다.\n세 번째'),['안녕하세요.','반갑습니다.','세 번째']);self.assertTrue(all(len(x)<=90 for x in split_script('가'*250)))
        with self.assertRaises(ValueError):split_script(' ')
    def test_stamp(self):self.assertEqual(stamp(3661234),'01:01:01,234');self.assertIn('00:00:00,000 --> 00:00:01,000',srt_text([(0,1000,'문장')]))
    def test_settings(self):
        bid=self.s.save_brand('other','','','');self.s.save_voice(self.bid,'여성 - SunHi',5,3);self.assertEqual(AudioStore(self.s.path).voice_settings(self.bid)['voice'],'여성 - SunHi');self.assertEqual(self.s.voice_settings(bid)['voice'],self.voice)
    def test_audio_and_subtitles(self):
        folder,d=produce('첫 문장\n두 문장',self.voice,0,0,self.root,synth=fake_synth);self.assertAlmostEqual(d,1,places=2)
        with wave.open(str(folder/'narration.wav')) as w:self.assertEqual(w.getnframes(),24000)
        self.assertGreater((folder/'narration.mp3').stat().st_size,100);self.assertIn('00:00:00,500 --> 00:00:01,000',(folder/'subtitles.srt').read_text(encoding='utf-8-sig'));self.s.record_audio(self.bid,'topic','test',self.voice,d,folder);self.assertEqual(len(AudioStore(self.s.path).audio_history(self.bid)),1)
    def test_import(self):
        src=self.root/'source.wav';ffmpeg('-f','lavfi','-i','sine=frequency=440:duration=1',src);folder,d=produce('가나\n다라',self.voice,0,0,self.root,source=src);self.assertAlmostEqual(d,1);self.assertIn('추정',(folder/'timing.txt').read_text(encoding='utf-8-sig'))
    def test_failed_job(self):
        async def bad(*args):raise RuntimeError('test failure')
        with self.assertRaises(RuntimeError):produce('문장',self.voice,0,0,self.root,synth=bad)
        self.assertFalse(list(self.root.glob('audio_*')))
    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','GUI required')
    def test_gui_import(self):
        from app import App
        a=App(self.s)
        try:
            a.generate_btn.invoke();a.import_audio_plan(False);self.assertEqual(a.ab.get(),'AI PICKSTER');self.assertEqual(len(a.audio_text.get('1.0','end-1c').splitlines()),4);a.av.set('여성 - SunHi');a.save_audio_settings();self.assertEqual(self.s.voice_settings(self.bid)['voice'],'여성 - SunHi')
        finally:a.close()
