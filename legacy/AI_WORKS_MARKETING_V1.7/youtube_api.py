"""Official YouTube Data API; OAuth credentials stay in memory."""
from pathlib import Path
import json
from core import now
from posts import PostStore
SCOPES=['https://www.googleapis.com/auth/youtube.upload','https://www.googleapis.com/auth/youtube.readonly']
WARNING='업로드하면 YouTube 서비스 약관 및 커뮤니티 가이드에 동의하게 됩니다. 타인의 저작권 또는 개인정보 보호 권리를 침해하지 마세요.'
class YouTubeStore(PostStore):
    def __init__(self,path=None):
        super().__init__(path)
        with self.connect() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS yt_accounts(brand_id INTEGER PRIMARY KEY REFERENCES brands(id) ON DELETE RESTRICT, channel_id TEXT NOT NULL, channel_name TEXT NOT NULL, connected TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS yt_uploads(id INTEGER PRIMARY KEY, brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE RESTRICT, channel_id TEXT NOT NULL, title TEXT NOT NULL, privacy TEXT NOT NULL, video_id TEXT, status TEXT NOT NULL, created TEXT NOT NULL, views INTEGER, likes INTEGER, checked TEXT);''')
    def account(self,bid):
        r=self.query('SELECT * FROM yt_accounts WHERE brand_id=?',(bid,));return r[0] if r else None
    def link(self,bid,channel):
        self.write('INSERT OR REPLACE INTO yt_accounts VALUES(?,?,?,?)',(bid,channel['id'],channel['snippet']['title'],now()))
    def history(self,bid):return self.query('SELECT * FROM yt_uploads WHERE brand_id=? ORDER BY id DESC',(bid,))
    def begin_upload(self,bid,cid,title,privacy):return self.write('INSERT INTO yt_uploads(brand_id,channel_id,title,privacy,status,created) VALUES(?,?,?,?,?,?)',(bid,cid,title,privacy,'업로드 중',now()))
    def finish_upload(self,rid,vid,privacy,status):self.write('UPDATE yt_uploads SET video_id=?,privacy=?,status=? WHERE id=?',(vid,privacy,status,rid))
    def stats(self,rid,stats):self.write('UPDATE yt_uploads SET views=?,likes=?,checked=? WHERE id=?',(stats.get('viewCount'),stats.get('likeCount'),now(),rid))
    def unlink(self,bid):
        with self.connect() as c:
            c.execute('DELETE FROM yt_accounts WHERE brand_id=?',(bid,));c.execute('DELETE FROM yt_uploads WHERE brand_id=?',(bid,))
    def expire_stats(self):self.write("UPDATE yt_uploads SET views=NULL,likes=NULL,checked=NULL WHERE checked IS NOT NULL AND julianday('now')-julianday(checked)>29")
def authenticate(path):
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    config=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if 'installed' not in config:raise ValueError('Desktop app OAuth JSON 파일이 필요합니다.')
    flow=InstalledAppFlow.from_client_config(config,SCOPES)
    cred=flow.run_local_server(host='127.0.0.1',port=0,open_browser=True,timeout_seconds=180,prompt='select_account consent')
    if not cred.has_scopes(SCOPES):raise ValueError('업로드 및 읽기 권한을 모두 승인해야 합니다.')
    return build('youtube','v3',credentials=cred,cache_discovery=False),cred
def channel_info(service):
    items=service.channels().list(part='snippet',mine=True,maxResults=50).execute().get('items',[])
    if len(items)!=1:raise ValueError('단일 YouTube 채널을 선택해 다시 인증하세요.')
    return items[0]
def payload(title,description,tags,privacy,kids,synthetic):
    title=title.strip(); tags=[t.strip().lstrip('#') for t in tags.replace(',', ' ').split() if t.strip().lstrip('#')]
    if not title or len(title)>100 or any(c in title+description for c in '<>'):raise ValueError('제목 1~100자 및 금지 문자(<, >)를 확인하세요.')
    if len(description.encode('utf-8'))>5000 or len(','.join(tags))>500:raise ValueError('설명 또는 태그 길이가 너무 깁니다.')
    if privacy not in ('private','unlisted','public') or kids not in (True,False) or synthetic not in (True,False):raise ValueError('공개 범위 및 콘텐츠 설정을 확인하세요.')
    return {'snippet':{'title':title,'description':description,'tags':tags,'categoryId':'27'},'status':{'privacyStatus':privacy,'selfDeclaredMadeForKids':kids,'containsSyntheticMedia':synthetic}}
def upload(service,path,body,progress,media_factory=None):
    p=Path(path)
    if not p.is_file() or p.suffix.lower()!='.mp4' or not p.stat().st_size:raise ValueError('유효한 MP4 파일을 선택하세요.')
    if media_factory is None:
        from googleapiclient.http import MediaFileUpload
        media_factory=MediaFileUpload
    req=service.videos().insert(part='snippet,status',body=body,media_body=media_factory(str(p),mimetype='video/mp4',chunksize=8*1024*1024,resumable=True))
    result=None
    while result is None:
        status,result=req.next_chunk(num_retries=0)
        if status:progress(int(status.progress()*100))
    if not result.get('id'):raise RuntimeError('영상 ID 미확인: YouTube Studio에서 확인하세요.')
    progress(100);return result
