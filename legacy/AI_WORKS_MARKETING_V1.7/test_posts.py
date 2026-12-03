import unittest,tempfile,json,zipfile,os
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from posts import *
from core import Store
class PostsTest(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.s=PostStore(self.root/'db.sqlite');self.b=self.s.brands()[0]
    def tearDown(self):self.tmp.cleanup()
    def test_channels(self):
        rows=[make_post(self.b,c,'스포츠 통계') for c in CHANNELS];self.assertEqual(len({r['body'] for r in rows}),4);self.assertTrue(all(r['tags'] and r['title'] for r in rows))
    def test_utm(self):
        u=tracking_url('https://example.com/a?x=1&utm_source=old#anchor',CHANNELS[0],'한글 캠페인','주제');p=urlsplit(u);q=parse_qs(p.query);self.assertEqual(q['utm_source'],['youtube']);self.assertEqual(q['x'],['1']);self.assertEqual(q['utm_campaign'],['한글 캠페인']);self.assertEqual(p.fragment,'anchor')
    def test_invalid_url(self):
        with self.assertRaises(ValueError):tracking_url('javascript:alert(1)',CHANNELS[0],'a','b')
    def test_no_url(self):self.assertEqual(tracking_url('',CHANNELS[0],'a','b'),'')
    def test_plan(self):self.assertIn('내 기획 문구',make_post(self.b,CHANNELS[0],'주제','[게시 문구 초안]\n내 기획 문구\n\n[해시태그]\n#x')['body'])
    def test_history(self):
        p=make_post(self.b,CHANNELS[0],'주제');self.s.save_post(self.b['id'],CHANNELS[0],'주제',p);self.assertEqual(json.loads(PostStore(self.s.path).post_history(self.b['id'])[0]['payload']),p);other=self.s.save_brand('other','','','');self.assertEqual(self.s.post_history(other),[])
    def test_migration(self):
        old=Store(self.root/'old.sqlite');old.save_plan(1,CHANNELS[0],'주제','목표','내용','무료');new=PostStore(old.path);self.assertEqual(new.counts(),(1,1,0));self.assertEqual(new.post_history(1),[])
    def test_zip(self):
        p=make_post(self.b,CHANNELS[0],'주제');a=self.root/'a.png';a.write_bytes(b'asset');p['thumbnail']=str(a);out=self.root/'post.zip';export_package(out,CHANNELS[0],p)
        with zipfile.ZipFile(out) as z:self.assertEqual(z.read('assets/thumbnail.png'),b'asset');self.assertEqual(json.loads(z.read('post.json'))['thumbnail'],'assets/thumbnail.png')
        with self.assertRaises(FileExistsError):export_package(out,CHANNELS[0],p)
    def test_missing_asset(self):
        p=make_post(self.b,CHANNELS[0],'주제');p['video']=str(self.root/'missing.mp4')
        with self.assertRaises(ValueError):export_package(self.root/'x.zip',CHANNELS[0],p)
    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','display required')
    def test_gui(self):
        from app import App
        a=App(self.s)
        try:
            a.update();a.post_topic.set('테스트');a.post_generate();a.post_save();self.assertEqual(len(self.s.post_history(1)),1);a.post_history_tree.selection_set('1');a.post_load();self.assertIn('테스트',a.post_data()['title'])
        finally:a.close()
