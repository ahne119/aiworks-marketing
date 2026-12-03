import unittest,tempfile,sqlite3,os
from pathlib import Path
from core import Store,CHANNELS
from strategy import MarketingStore
class StrategyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'db.sqlite3'; self.s=MarketingStore(self.path); self.bid=self.s.brands()[0]['id']; self.s.save_strategy(self.bid,'교육','통계 소개\n기록 분석\n데이터 읽기','조회수')
    def tearDown(self):self.tmp.cleanup()
    def test_strategy(self):
        self.s.save_strategy(self.bid,'정보','주제','방문'); self.assertEqual(MarketingStore(self.path).strategy(self.bid)['goal'],'정보')
    def test_week(self):
        args=(self.bid,'2026-12-03',7,CHANNELS[:2],3,'18:00'); self.assertEqual(self.s.generate_calendar(*args),6); self.assertEqual(self.s.generate_calendar(*args),0); self.assertEqual(len(self.s.calendar(self.bid,'2026-12-03','2026-12-09')),6)
    def test_month(self):
        self.assertEqual(self.s.generate_calendar(self.bid,'2026-12-03',30,CHANNELS[:1],7,'18:00'),30); self.assertEqual(len(self.s.calendar(self.bid,'2026-12-03','2027-01-01')),30)
    def test_event(self):
        eid=self.s.save_event(self.bid,'2026-12-03','12:00',CHANNELS[0],'주제','목표','기획 예정'); self.s.save_event(self.bid,'2026-12-04','13:00',CHANNELS[0],'수정','목표','발행 완료',eid); self.assertEqual(self.s.calendar(self.bid,'2026-12-03','2026-12-04')[0]['status'],'발행 완료'); self.s.delete_event(eid); self.assertFalse(self.s.calendar(self.bid,'2026-12-03','2026-12-04'))
    def test_validation(self):
        with self.assertRaises(ValueError):self.s.generate_calendar(self.bid,'bad',7,CHANNELS,3,'18:00')
        with self.assertRaises(ValueError):self.s.generate_calendar(self.bid,'2026-12-03',7,[],3,'18:00')
        with self.assertRaises(ValueError):self.s.save_event(self.bid,'2026-12-03','25:00',CHANNELS[0],'x','y','기획 예정')
    def test_brand_isolation(self):
        b=self.s.save_brand('OTHER','','',''); self.assertIsNone(self.s.strategy(b)); self.assertEqual(self.s.calendar(b,'2026-12-03','2026-12-09'),[])
        with self.assertRaises(sqlite3.IntegrityError):self.s.delete_brand(self.bid)
    def test_legacy_migration(self):
        p=Path(self.tmp.name)/'legacy.sqlite3'; old=Store(p); b=old.brands()[0]['id']; old.save_plan(b,CHANNELS[0],'old','goal','content','무료 템플릿'); old.log('INFO','old log'); new=MarketingStore(p); self.assertEqual(new.plans(),old.plans()); self.assertEqual(new.logs(),old.logs()); self.assertEqual(new.brands(),old.brands())
@unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','GUI display required')
class NewGUI(unittest.TestCase):
    def test_strategy_calendar(self):
        from app import App
        with tempfile.TemporaryDirectory() as tmp:
            a=App(Store(Path(tmp)/'db.sqlite3'))
            try:
                a.update(); a.suggest_strategy(); a.save_strategy_ui(); a.generate_schedule(); a.update(); self.assertEqual(len(a.cal_tree.get_children()),6); a.cal_tree.selection_set(a.cal_tree.get_children()[0]); a.pick_event(); a.send_event(); self.assertEqual(a.topic.get(),a.ep.get()); self.assertEqual(a.channel.get(),a.ec.get()); a.es.set('제작 중'); a.save_event_ui(); self.assertIn('제작 중',[r['status'] for r in a.calendar_rows()])
            finally:a.close()
