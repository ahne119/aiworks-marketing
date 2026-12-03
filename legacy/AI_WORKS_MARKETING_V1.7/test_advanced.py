import unittest,tempfile,json,re,os
from pathlib import Path
from unittest.mock import patch
from core import Store,CHANNELS
from strategy import MarketingStore
from advanced import Options,DURATIONS,TONES,detailed_plan,detailed_ollama,advanced_prompt
class AdvancedTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.s=MarketingStore(Path(self.tmp.name)/'db.sqlite3'); self.b=self.s.brands()[0]
    def tearDown(self):self.tmp.cleanup()
    def test_duration(self):
        for d in DURATIONS:
            text=detailed_plan(self.b,CHANNELS[0],'기록 읽기','교육',Options(d)); pairs=[tuple(map(int,x)) for x in re.findall(r'(\d+)~(\d+)초',text)]; self.assertEqual(pairs[0][0],0);self.assertEqual(pairs[-1][1],d);self.assertTrue(all(a<b for a,b in pairs));self.assertEqual([b for a,b in pairs[:-1]],[a for a,b in pairs[1:]])
    def test_channels(self):
        texts=[detailed_plan(self.b,c,'통계','교육',Options()) for c in CHANNELS];self.assertEqual(len(set(texts)),4);self.assertIn('블로그 문단',texts[-1]);self.assertNotIn('내레이션:',texts[-1])
    def test_tones(self):
        self.assertEqual(len({detailed_plan(self.b,CHANNELS[0],'통계','교육',Options(30,t)) for t in TONES}),3)
    def test_invalid(self):
        with self.assertRaises(ValueError):Options(20)
        with self.assertRaises(ValueError):detailed_plan(self.b,'wrong','주제','교육',Options())
    def test_ollama(self):
        with patch('urllib.request.build_opener') as factory:
            response=factory.return_value.open.return_value.__enter__.return_value;response.read.return_value=json.dumps({'response':'AI 초안'}).encode();self.assertIn('AI 초안',detailed_ollama(self.b,CHANNELS[0],'주제','교육','mock',Options(45))); req=factory.return_value.open.call_args.args[0];self.assertIn('45',json.loads(req.data)['prompt'])
    def test_existing_records(self):
        bid=self.b['id'];self.s.save_strategy(bid,'목표','주제','KPI');self.s.generate_calendar(bid,'2026-12-03',7,CHANNELS[:1],3,'18:00');self.s.save_plan(bid,CHANNELS[0],'기존','목표','기존 내용','무료 템플릿');new=MarketingStore(self.s.path);self.assertEqual(new.plans(),self.s.plans());self.assertEqual(new.strategy(bid),self.s.strategy(bid));self.assertEqual(new.calendar(bid,'2026-12-03','2026-12-09'),self.s.calendar(bid,'2026-12-03','2026-12-09'))
@unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','GUI display required')
class AdvancedGUI(unittest.TestCase):
    def test_detailed_and_legacy(self):
        from app import App
        with tempfile.TemporaryDirectory() as tmp:
            a=App(Store(Path(tmp)/'db.sqlite3'))
            try:
                a.duration.set('45');a.generate();self.assertIn('37~45초',a.preview.get('1.0','end'));a.save_draft();a.content_format.set('기존 기본');a.generate();self.assertIn('25~30초',a.preview.get('1.0','end'));a.save_draft();self.assertEqual(len(a.store.plans()),2)
            finally:a.close()
    def test_strategy_guidance(self):
        from app import App
        with tempfile.TemporaryDirectory() as tmp:
            a=App(Store(Path(tmp)/'db.sqlite3'))
            try:
                with patch('strategy_ui.messagebox.askyesno',return_value=True):a.generate_schedule()
                self.assertEqual(a.tabs.select(),str(a.pages['마케팅 전략']));self.assertTrue(a.sg.get());a.save_strategy_ui();a.generate_schedule();self.assertEqual(len(a.calendar_rows()),6)
            finally:a.close()
