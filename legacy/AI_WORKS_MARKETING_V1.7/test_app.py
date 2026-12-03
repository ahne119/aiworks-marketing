import unittest, tempfile, sqlite3, os
from pathlib import Path
from core import Store, CHANNELS, template_plan, ollama_plan
from unittest.mock import patch, MagicMock
import json

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'test.sqlite3'; self.s=Store(self.path)
    def tearDown(self):self.tmp.cleanup()
    def test_seed_and_reopen(self):
        self.assertEqual(self.s.brands()[0]['name'],'AI PICKSTER'); self.assertEqual(Store(self.path).counts(),(1,0,0))
    def test_brand_crud(self):
        b=self.s.save_brand('테스트','https://example.com','설명','고객'); self.s.save_brand('수정','','설명','고객',b); self.assertEqual(self.s.brands()[-1]['name'],'수정'); self.s.delete_brand(b); self.assertEqual(len(self.s.brands()),1)
    def test_validation(self):
        with self.assertRaises(ValueError):self.s.save_brand('','','','')
        with self.assertRaises(ValueError):self.s.save_brand('x','invalid','','')
        with self.assertRaises(sqlite3.IntegrityError):self.s.save_brand('AI PICKSTER','','','')
    def test_plans(self):
        b=self.s.brands()[0]; content=template_plan(b,CHANNELS[0],'테스트','교육'); pid=self.s.save_plan(b['id'],CHANNELS[0],'테스트','교육',content,'무료 템플릿'); self.s.update_plan(pid,'수정 내용','검토 완료'); self.assertEqual(Store(self.path).counts(),(1,1,1)); self.assertEqual(self.s.plans()[0]['content'],'수정 내용')
        with self.assertRaises(sqlite3.IntegrityError):self.s.delete_brand(b['id'])
    def test_all_channels(self):
        for ch in CHANNELS:self.assertIn('[해시태그]',template_plan(self.s.brands()[0],ch,'주제','목표'))
    def test_logs(self):
        self.s.log('INFO','테스트 로그'); self.assertEqual(Store(self.path).logs()[0]['message'],'테스트 로그')
    def test_ollama_mock(self):
        with patch('urllib.request.build_opener') as factory:
            response=factory.return_value.open.return_value.__enter__.return_value; response.read.return_value=json.dumps({'response':'AI 테스트'}).encode(); self.assertEqual(ollama_plan(self.s.brands()[0],CHANNELS[0],'주제','목표','mock'),'AI 테스트')

@unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','GUI display required')
class GUITest(unittest.TestCase):
    def test_gui_workflow(self):
        from app import App
        with tempfile.TemporaryDirectory() as tmp:
            s=Store(Path(tmp)/'gui.sqlite3'); a=App(s)
            try:
                a.update(); self.assertEqual(a.pbrand.get(),'AI PICKSTER'); a.generate_btn.invoke(); self.assertIn('[제목]',a.preview.get('1.0','end')); a.save_btn.invoke(); a.update(); self.assertEqual(s.counts(),(1,1,0)); pid=s.plans()[0]['id']; a.archive.selection_set(str(pid)); a.pick_plan(); a.review.set('검토 완료'); a.update_plan(); self.assertEqual(s.counts(),(1,1,1)); a.clear_brand(); a.bname.set('GUI 테스트'); a.save_brand(); self.assertEqual(s.counts(),(2,1,1))
            finally:a.close()
if __name__=='__main__':unittest.main(verbosity=2)
