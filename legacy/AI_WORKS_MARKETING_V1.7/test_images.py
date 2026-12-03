import unittest,tempfile,os
from pathlib import Path
from images import ImageStore,render,save_image,SIZES,PALETTES,pillow
from strategy import MarketingStore
from core import CHANNELS
class ImageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.s=ImageStore(self.root/'db.sqlite3');self.b=self.s.brands()[0]
    def tearDown(self):self.tmp.cleanup()
    def test_all_sizes(self):
        for k,sz in SIZES.items():self.assertEqual(render(self.b,'스포츠 데이터 분석','출처 확인',k,next(iter(PALETTES))).size,sz)
    def test_palettes(self):
        for p in PALETTES:self.assertEqual(render(self.b,'데이터 분석','',next(iter(SIZES)),p).mode,'RGB')
    def test_formats(self):
        Image,*_=pillow();im=render(self.b,'데이터 분석','',next(iter(SIZES)),next(iter(PALETTES)))
        for ext,fmt in [('png','PNG'),('jpg','JPEG')]:
            p=save_image(im,self.root/f'test.{ext}');
            with Image.open(p) as out:self.assertEqual((out.format,out.size),(fmt,im.size))
    def test_logo_isolation(self):
        Image,*_=pillow();p=self.root/'logo.png';Image.new('RGBA',(100,100),'red').save(p);bid=self.b['id'];other=self.s.save_brand('다른 브랜드','','','');self.s.set_logo(bid,p);p.unlink();self.assertTrue(ImageStore(self.s.path).logo(bid));self.assertIsNone(self.s.logo(other));self.s.remove_logo(bid);self.assertIsNone(self.s.logo(bid))
    def test_background_logo(self):
        Image,*_=pillow();p=self.root/'bg.png';Image.new('RGB',(300,500),'red').save(p);self.s.set_logo(self.b['id'],p);self.assertEqual(render(self.b,'테스트','설명',next(iter(SIZES)),next(iter(PALETTES)),self.s.logo(self.b['id']),p).size,(1280,720))
    def test_history(self):
        self.s.record_image(self.b['id'],next(iter(SIZES)),'제목',self.root/'image.png');self.assertEqual(ImageStore(self.s.path).image_history(self.b['id'])[0]['headline'],'제목')
    def test_upgrade(self):
        old=MarketingStore(self.root/'old.sqlite3');bid=old.brands()[0]['id'];old.save_strategy(bid,'목표','주제','KPI');old.save_plan(bid,CHANNELS[0],'주제','목표','내용','무료 템플릿');old.generate_calendar(bid,'2026-12-03',7,[CHANNELS[0]],3,'18:00');new=ImageStore(old.path);self.assertEqual(new.counts(),(1,1,0));self.assertEqual(new.strategy(bid)['goal'],'목표');self.assertEqual(len(new.calendar(bid,'2026-12-03','2026-12-10')),3)
    def test_validation(self):
        with self.assertRaises(ValueError):render(self.b,'','',next(iter(SIZES)),next(iter(PALETTES)))
    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','GUI display required')
    def test_gui_image(self):
        from app import App
        from unittest.mock import patch
        a=App(self.s)
        try:
            a.update();a.tabs.select(a.pages['홍보 이미지']);a.generate_image();self.assertEqual(a.current_image.size,(1280,720));p=self.root/'gui.png'
            with patch('image_ui.filedialog.asksaveasfilename',return_value=str(p)):a.export_image()
            self.assertTrue(p.exists());self.assertEqual(len(self.s.image_history(self.b['id'])),1);a.generate_btn.invoke();a.import_image_plan();self.assertEqual(a.ik.get(),'숏폼 세로 이미지');a.update()
        finally:a.close()
