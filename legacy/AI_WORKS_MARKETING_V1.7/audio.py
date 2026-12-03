"""Voice production; Edge online test adapter, local audio import, measured SRT timing."""
import asyncio, re, subprocess, tempfile, wave, shutil, os, uuid
from pathlib import Path
from images import ImageStore
from core import now

VOICES={'남성 - InJoon':'ko-KR-InJoonNeural','여성 - SunHi':'ko-KR-SunHiNeural'}
PRESETS={'기본':(0,0),'차분한 다큐멘터리':(-10,-5),'밝은 설명':(8,3)}
RATE=24000

class AudioStore(ImageStore):
    def __init__(self,path=None):
        super().__init__(path)
        with self.connect() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS audio_settings(brand_id INTEGER PRIMARY KEY REFERENCES brands(id) ON DELETE CASCADE, voice TEXT NOT NULL, rate INTEGER NOT NULL, pitch INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS audio_history(id INTEGER PRIMARY KEY, brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE, topic TEXT NOT NULL, engine TEXT NOT NULL, voice TEXT NOT NULL, duration REAL NOT NULL, folder TEXT NOT NULL, created TEXT NOT NULL);''')
    def voice_settings(self,bid):
        rows=self.query('SELECT * FROM audio_settings WHERE brand_id=?',(bid,));return rows[0] if rows else dict(voice=next(iter(VOICES)),rate=-10,pitch=-5)
    def save_voice(self,bid,voice,rate,pitch):
        validate(voice,rate,pitch)
        self.write('INSERT INTO audio_settings VALUES(?,?,?,?) ON CONFLICT(brand_id) DO UPDATE SET voice=excluded.voice,rate=excluded.rate,pitch=excluded.pitch',(bid,voice,rate,pitch))
    def record_audio(self,bid,topic,engine,voice,duration,folder):
        return self.write('INSERT INTO audio_history(brand_id,topic,engine,voice,duration,folder,created) VALUES(?,?,?,?,?,?,?)',(bid,topic,engine,voice,duration,str(Path(folder).resolve()),now()))
    def audio_history(self,bid):return self.query('SELECT * FROM audio_history WHERE brand_id=? ORDER BY id DESC',(bid,))

def validate(voice,rate,pitch):
    if voice not in VOICES or not -40<=rate<=40 or not -20<=pitch<=20:raise ValueError('음성, 속도(-40~40), 음높이(-20~20)를 확인하세요.')

def extract_narration(content):
    section=re.search(r'(?ms)^\s*\[콘텐츠 구성\]\s*\n(.*?)(?=^\s*\[|\Z)',content)
    source=section.group(1) if section else content
    lines=[]
    for line in source.splitlines():
        m=re.search(r'내레이션\s*[:：]\s*(.+)',line)
        if m:lines.append(m.group(1).strip());continue
        if section:
            m=re.match(r'\s*\d+\s*[~–-]\s*\d+\s*초\s*[:：]\s*(.+)',line)
            if m:lines.append(m.group(1).strip())
    if not lines:raise ValueError('내레이션 형식을 찾지 못했습니다. 필요한 대본만 복사해 직접 입력하세요.')
    return '\n'.join(lines)

def split_script(text):
    if not text.strip() or len(text)>6000:raise ValueError('대본은 1~6000자로 입력하세요.')
    chunks=[]
    for line in text.splitlines():
        for s in re.split(r'(?<=[.!?。！？])\s+',line.strip()):
            s=s.strip()
            if not s:continue
            while len(s)>90:
                n=s.rfind(' ',0,91);n=n if n>20 else 90;chunks.append(s[:n].strip());s=s[n:].strip()
            if s:chunks.append(s)
    if len(chunks)>100:raise ValueError('자막 구간은 최대 100개입니다.')
    return chunks

def stamp(ms):
    h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'

def srt_text(cues):
    return '\n\n'.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}' for i,(a,b,text) in enumerate(cues,1))+'\n'

def ffmpeg(*args):
    try:
        import imageio_ffmpeg
        exe=imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        exe=shutil.which('ffmpeg')
        if not exe:raise RuntimeError('imageio-ffmpeg 설치 필요: python -m pip install -r requirements.txt')
    p=subprocess.run([exe,'-nostdin','-hide_banner','-loglevel','error','-y',*map(str,args)],capture_output=True,timeout=180,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode:raise RuntimeError('음성 변환 실패: '+p.stderr.decode(errors='replace')[-1000:])

async def edge_save(text,voice,rate,pitch,path):
    try:import edge_tts
    except ImportError:raise RuntimeError('edge-tts 설치 필요: python -m pip install -r requirements.txt') from None
    await asyncio.wait_for(edge_tts.Communicate(text,VOICES[voice],rate=f'{rate:+d}%',pitch=f'{pitch:+d}Hz').save(str(path)),timeout=90)

def decode(src,dst):ffmpeg('-i',src,'-vn','-ac','1','-ar',RATE,'-c:a','pcm_s16le',dst)

def produce(text,voice,rate,pitch,root,*,synth=edge_save,source=None,progress=lambda msg:None):
    validate(voice,rate,pitch); chunks=split_script(text);root=Path(root);root.mkdir(parents=True,exist_ok=True)
    if source is not None and not Path(source).is_file():raise ValueError('가져올 음성 파일이 없습니다.')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        tmp=Path(tmp); out=tmp/'output';out.mkdir(); cues=[];frames=0
        with wave.open(str(out/'narration.wav'),'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE)
            if source is not None:
                progress('기존 음성 변환 중');p=tmp/'import.wav';decode(source,p)
                with wave.open(str(p),'rb') as r:
                    frames=r.getnframes();w.writeframes(r.readframes(frames))
                # Imported audio has no segment alignment: approximate by character weight.
                total=sum(len(x) for x in chunks);offset=0;endms=round(frames*1000/RATE)
                for t in chunks:
                    a=round(offset*endms/total);offset+=len(t);b=round(offset*endms/total);cues.append((a,b,t))
            else:
                for i,t in enumerate(chunks):
                    progress(f'음성 합성 {i+1}/{len(chunks)}');mp=tmp/f'{i}.mp3';p=tmp/f'{i}.wav';asyncio.run(synth(t,voice,rate,pitch,mp));decode(mp,p)
                    with wave.open(str(p),'rb') as r:
                        n=r.getnframes();data=r.readframes(n)
                    if n<=0:raise RuntimeError('빈 음성 구간입니다.')
                    a=round(frames*1000/RATE);w.writeframes(data);frames+=n;b=round(frames*1000/RATE);cues.append((a,b,t))
        if not frames or any(b<=a for a,b,_ in cues):raise ValueError('음성이 너무 짧거나 비어 있습니다.')
        ffmpeg('-i',out/'narration.wav','-c:a','libmp3lame','-b:a','128k',out/'narration.mp3')
        (out/'subtitles.srt').write_text(srt_text(cues),encoding='utf-8-sig');(out/'script.txt').write_text(text,encoding='utf-8-sig')
        (out/'timing.txt').write_text('가져온 음성: 글자 수 비례 추정, 수동 검수 필요' if source else '합성 구간별 실제 PCM 길이 기준. 단어별 정렬 아님.',encoding='utf-8-sig')
        dest=root/('audio_'+uuid.uuid4().hex[:12]);out.rename(dest)
    return dest,frames/RATE
