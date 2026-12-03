"""Offline channel-specific publishing drafts and portable export packages."""
import json, re, zipfile
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
from core import CHANNELS, now
from advanced import tags_for
from video import VideoStore

SOURCES=dict(zip(CHANNELS,('youtube','instagram','tiktok','naver_blog')))
FIELDS=('title','body','description','tags','keyword','url','campaign','thumbnail','video')

def tracking_url(url,channel,campaign,content):
    if channel not in SOURCES: raise ValueError('채널을 확인하세요.')
    if not url.strip(): return ''
    p=urlsplit(url.strip())
    if p.scheme not in ('http','https') or not p.hostname or p.username or p.password: raise ValueError('공개 HTTP/HTTPS 주소를 입력하세요.')
    q=[(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if k.lower() not in ('utm_source','utm_medium','utm_campaign','utm_content')]
    q.extend([('utm_source',SOURCES[channel]),('utm_medium','organic_social'),('utm_campaign',campaign.strip() or 'brand_awareness'),('utm_content',content.strip())])
    return urlunsplit((p.scheme,p.netloc,p.path,urlencode(q),p.fragment))

def section(text,name):
    m=re.search(r'(?m)^\['+re.escape(name)+r'\]\s*\n(.*?)(?=\n\[|\Z)',text,re.S)
    return m.group(1).strip() if m else ''

def make_post(brand,channel,topic,plan='',campaign='brand_awareness',website=None):
    topic=' '.join(topic.split())
    if not topic or channel not in CHANNELS: raise ValueError('주제와 채널을 입력하세요.')
    name=brand['name']; desc=brand['description'].strip(); caption=section(plan,'게시 문구 초안')
    base=caption or f'{topic}의 핵심 내용을 살펴봅니다.\n{desc}'
    title=f'{topic} | {name}'; tags=tags_for(brand,channel,topic)
    if channel==CHANNELS[0]:
        title=title[:100]; body=base; description=f'{base}\n\n{desc}' if desc and desc not in base else base
    elif channel==CHANNELS[1]:
        body=f'{topic}\n\n{base}\n\n관련 내용을 저장해 두고 다시 확인해 보세요.'; description=f'릴스 소개: {topic}'
    elif channel==CHANNELS[2]:
        body=f'{topic} 핵심 정리\n{base}'; description=f'영상 주제: {topic}'
    else:
        title=f'{topic}: 핵심 내용과 확인 방법 | {name}'; body=f'{topic}에 대해 알아봅니다.\n\n1. 핵심 내용\n{base}\n\n2. 브랜드 소개\n{desc or "공식 브랜드 정보를 확인하세요."}\n\n3. 확인 방법\n실제 자료와 공식 안내를 비교하고 출처를 확인하세요.'; description=f'{topic} 관련 정보 및 확인 방법을 정리합니다.'
    return dict(title=title,body=body,description=description,tags=tags,keyword=topic,url=tracking_url(brand['website'] if website is None else website,channel,campaign,topic),campaign=campaign,thumbnail='',video='')

def preview(channel,p):
    link=p['url']; note=''
    if link and channel in CHANNELS[:3]: note='\n링크 클릭 가능 여부는 채널 및 계정 설정에 따라 다릅니다. 프로필 링크 등을 직접 확인하세요.'
    return f"[제목]\n{p['title']}\n\n[본문]\n{p['body']}\n\n[설명]\n{p['description']}\n\n[해시태그]\n{p['tags']}\n\n[SEO 키워드]\n{p['keyword']}\n\n[추적 링크]\n{link}{note}\n\n[썸네일]\n{p['thumbnail']}\n\n[영상]\n{p['video']}"

def validate(p):
    if not p['title'].strip() or not p['body'].strip(): raise ValueError('제목과 본문을 입력하세요.')
    for k,exts in [('thumbnail',{'.png','.jpg','.jpeg','.webp'}),('video',{'.mp4'})]:
        if p[k] and (not Path(p[k]).is_file() or Path(p[k]).suffix.lower() not in exts): raise ValueError(f'{k} 파일 경로 및 확장자를 확인하세요.')

def export_package(path,channel,p):
    validate(p)
    target=Path(path)
    if target.exists(): raise FileExistsError('기존 파일을 덮어쓰지 않습니다. 다른 이름으로 저장하세요.')
    manifest=dict(p)
    try:
        with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for k in ('thumbnail','video'):
                if p[k]:
                    asset=Path(p[k]); name='assets/'+k+asset.suffix.lower(); z.write(asset,name); manifest[k]=name
            z.writestr('post.txt',preview(channel,manifest))
            z.writestr('post.json',json.dumps({'channel':channel,**manifest},ensure_ascii=False,indent=2))
            z.writestr('CHECKLIST.txt','수동 발행용 초안입니다. 사실·저작권·음성 사용권·채널 정책·링크·고객 승인을 확인하세요. SEO 순위 또는 조회수는 보장되지 않습니다. UTM 측정에는 방문 사이트의 분석 설정이 필요합니다.')
    except Exception:
        target.unlink(missing_ok=True); raise
    return target

class PostStore(VideoStore):
    def __init__(self,path=None):
        super().__init__(path)
        with self.connect() as c:
            c.execute('CREATE TABLE IF NOT EXISTS posts(id INTEGER PRIMARY KEY, brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE RESTRICT, channel TEXT NOT NULL, topic TEXT NOT NULL, payload TEXT NOT NULL, created TEXT NOT NULL)')
    def save_post(self,bid,channel,topic,p):
        validate(p)
        if channel not in CHANNELS or not topic.strip(): raise ValueError('채널과 주제를 확인하세요.')
        return self.write('INSERT INTO posts(brand_id,channel,topic,payload,created) VALUES(?,?,?,?,?)',(bid,channel,topic,json.dumps(p,ensure_ascii=False),now()))
    def post_history(self,bid): return self.query('SELECT * FROM posts WHERE brand_id=? ORDER BY id DESC',(bid,))
