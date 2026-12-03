"""Local, deterministic marketing graphics. No network or paid API."""
from pathlib import Path
from io import BytesIO
from datetime import datetime
from strategy import MarketingStore
from core import now

SIZES={'유튜브 썸네일':(1280,720),'인스타그램 정사각형':(1080,1080),'인스타그램 세로 게시물':(1080,1350),'숏폼 세로 이미지':(1080,1920)}
PALETTES={'네이비 / 블루':('#101c34','#233d65','#63d8ff'),'차콜 / 골드':('#171923','#393747','#f7cf83'),'화이트 / 그린':('#edf6f1','#cde6d9','#16764f')}

def pillow():
    try:
        from PIL import Image, ImageDraw, ImageFont, ImageOps
        return Image,ImageDraw,ImageFont,ImageOps
    except ImportError:
        raise RuntimeError('Pillow 설치 필요: python -m pip install Pillow') from None

class ImageStore(MarketingStore):
    def __init__(self,path=None):
        super().__init__(path)
        with self.connect() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS brand_logos(brand_id INTEGER PRIMARY KEY REFERENCES brands(id) ON DELETE CASCADE, png BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS image_history(id INTEGER PRIMARY KEY, brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE, kind TEXT NOT NULL, headline TEXT NOT NULL, path TEXT NOT NULL, created TEXT NOT NULL);''')
    def logo(self,bid):
        rows=self.query('SELECT png FROM brand_logos WHERE brand_id=?',(bid,)); return rows[0]['png'] if rows else None
    def set_logo(self,bid,path):
        Image,_,_,Ops=pillow()
        with Image.open(path) as raw:
            im=Ops.exif_transpose(raw).convert('RGBA'); im.thumbnail((800,800)); buf=BytesIO(); im.save(buf,format='PNG')
        self.write('INSERT INTO brand_logos VALUES(?,?) ON CONFLICT(brand_id) DO UPDATE SET png=excluded.png',(bid,buf.getvalue()))
    def remove_logo(self,bid):self.write('DELETE FROM brand_logos WHERE brand_id=?',(bid,))
    def record_image(self,bid,kind,headline,path):return self.write('INSERT INTO image_history(brand_id,kind,headline,path,created) VALUES(?,?,?,?,?)',(bid,kind,headline,str(Path(path).resolve()),now()))
    def image_history(self,bid):return self.query('SELECT * FROM image_history WHERE brand_id=? ORDER BY id DESC',(bid,))

def font_path(bold=False):
    import os
    root=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    candidates=[root/('malgunbd.ttf' if bold else 'malgun.ttf'),Path('/usr/share/fonts/truetype/nanum')/('NanumGothicBold.ttf' if bold else 'NanumGothic.ttf'),Path('/usr/share/fonts/opentype/noto')/('NotoSansCJK-Bold.ttc' if bold else 'NotoSansCJK-Regular.ttc'),root/'malgun.ttf']
    for p in candidates:
        if p.is_file():return str(p)
    raise RuntimeError('한글 글꼴을 찾을 수 없습니다. Windows 맑은 고딕 또는 나눔고딕 설치를 확인하세요.')

def render(brand,headline,subline,kind,palette,logo=None,background=None):
    Image,Draw,Font,Ops=pillow()
    if kind not in SIZES or palette not in PALETTES:raise ValueError('이미지 규격과 디자인을 선택하세요.')
    if not headline.strip() or len(headline)>160 or len(subline)>240:raise ValueError('제목 1~160자, 보조 문구 최대 240자로 입력하세요.')
    w,h=SIZES[kind]; base,alt,accent=PALETTES[palette]; light=palette.startswith('화이트'); fg='#162b25' if light else '#ffffff'; muted='#33554a' if light else '#cbd9ea'
    im=Image.new('RGB',(w,h),base); d=Draw.Draw(im); import PIL.ImageColor as C
    a,b=C.getrgb(base),C.getrgb(alt)
    for y in range(h):
        t=y/max(1,h-1); d.line((0,y,w,y),fill=tuple(round(x+(z-x)*t) for x,z in zip(a,b)))
    if background:
        with Image.open(background) as raw: photo=Ops.fit(Ops.exif_transpose(raw).convert('RGB'),(w,h))
        im=Image.blend(im,photo,.22); d=Draw.Draw(im)
    m=int(w*.085); right=w-m; top=int(h*(.14 if h>w*1.5 else .10)); bottom=int(h*(.79 if h>w*1.5 else .90))
    d.rounded_rectangle((m,top,right,bottom),radius=26,fill=base,outline=alt,width=3)
    pad=int(w*.045); x=m+pad; end=right-pad; y=top+pad; inner=end-x
    def font(size,bold=False):return Font.truetype(font_path(bold),size)
    def fit(text,max_width,max_height,start,minimum,bold=False):
        for size in range(start,minimum-1,-2):
            f=font(size,bold); lines=[]
            for para in text.splitlines() or ['']:
                line=''
                for ch in para:
                    if line and d.textlength(line+ch,font=f)>max_width:lines.append(line.rstrip());line=ch.lstrip()
                    else:line+=ch
                lines.append(line)
            step=int(size*1.35)
            if len(lines)*step<=max_height:return f,lines,step
        raise ValueError('문구가 이미지에 비해 너무 깁니다. 제목 또는 보조 문구를 줄이세요.')
    if logo:
        with Image.open(BytesIO(logo)) as raw: lg=raw.convert('RGBA');lg.thumbnail((int(w*.14),int(h*.095)))
        im.paste(lg,(x,y),lg); brand_x=x+lg.width+18
    else: brand_x=x
    f,ls,step=fit(brand['name'],end-brand_x,int(h*.10),int(w*.034),18,True)
    for i,line in enumerate(ls):d.text((brand_x,y+i*step),line,font=f,fill=fg)
    y+=int(h*.12); d.rounded_rectangle((x,y,x+int(w*.10),y+8),radius=4,fill=accent);y+=int(h*.055)
    available=bottom-pad-y; title_h=int(available*(.62 if subline.strip() else .92))
    f,ls,step=fit(headline.strip(),inner,title_h,int(w*.076),24,True)
    for line in ls:d.text((x,y),line,font=f,fill=fg);y+=step
    if subline.strip():
        y+=int(h*.035); f,ls,step=fit(subline.strip(),inner,bottom-pad-y,int(w*.032),18)
        for line in ls:d.text((x,y),line,font=f,fill=muted);y+=step
    return im

def save_image(im,path):
    p=Path(path); ext=p.suffix.lower()
    if ext not in ('.png','.jpg','.jpeg'):raise ValueError('PNG 또는 JPG 확장자를 선택하세요.')
    im.save(p,format='PNG' if ext=='.png' else 'JPEG',**({} if ext=='.png' else {'quality':94,'subsampling':0}));return p
