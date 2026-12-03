import unittest,tempfile
from pathlib import Path
from unittest.mock import Mock
from youtube_api import YouTubeStore,payload,upload,channel_info
class YTTests(unittest.TestCase):
    def test_store(self):
        with tempfile.TemporaryDirectory() as d:
            s=YouTubeStore(Path(d)/'db');b=s.brands()[0]['id'];s.link(b,{'id':'UC1','snippet':{'title':'test'}});self.assertEqual(s.account(b)['channel_id'],'UC1');r=s.begin_upload(b,'UC1','title','private');s.finish_upload(r,'abc','private','done');s.stats(r,{'viewCount':'5'});self.assertEqual(s.history(b)[0]['views'],5);s.unlink(b);self.assertFalse(s.history(b));self.assertIsNone(s.account(b))
    def test_payload(self):
        p=payload('제목','설명 #태그','#태그','private',False,True);self.assertEqual(p['snippet']['tags'],['태그']);self.assertTrue(p['status']['containsSyntheticMedia'])
    def test_invalid(self):
        with self.assertRaises(ValueError):payload('','x','','private',False,False)
    def test_channel(self):
        s=Mock();s.channels().list().execute.return_value={'items':[{'id':'UC1'}]};self.assertEqual(channel_info(s)['id'],'UC1')
    def test_upload(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.mp4';p.write_bytes(b'test');s=Mock();req=s.videos().insert();status=Mock();status.progress.return_value=.5;req.next_chunk.side_effect=[(status,None),(None,{'id':'abc'})];progress=[];self.assertEqual(upload(s,p,{},progress.append,Mock())['id'],'abc');self.assertEqual(progress,[50,100])
    def test_missing(self):
        with self.assertRaises(ValueError):upload(Mock(),'missing.mp4',{},lambda n:None,Mock())
    def test_gui(self):
        from app import App
        with tempfile.TemporaryDirectory() as d:
            a=App(YouTubeStore(Path(d)/'db'));a.update();self.assertEqual(a.yt_privacy.get(),'private');self.assertIn('YouTube',a.pages);a.close()
