"""Local video rendering: still scenes, timed captions, narration and optional music."""
import math, re, shutil, subprocess, tempfile, uuid, wave
from pathlib import Path
from audio import AudioStore, decode
from core import now
from images import pillow, font_path

SIZE=(1080,1920)
FPS=30
class VideoStore(AudioStore):
    def __init__(self,path=None):
        super().__init__(path)
        with self.connect() as c:
            c.execute('CREATE TABLE IF NOT EXISTS video_history(id INTEGER PRIMARY KEY, brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE, topic TEXT NOT NULL, path TEXT NOT NULL, duration REAL NOT NULL, created TEXT NOT NULL)')
    def record_video(self,bid,topic,path,duration):
        return self.write('INSERT INTO video_history(brand_id,topic,path,duration,created) VALUES(?,?,?,?,?)',(bid,topic,str(Path(path).resolve()),duration,now()))
    def video_history(self,bid):
        return self.query('SELECT * FROM video_history WHERE brand_id=? ORDER BY id DESC',(bid,))

def run(*args):
    import imageio_ffmpeg
    p=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','error','-y','-threads','2',*map(str,args)],capture_output=True,timeout=600,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode:raise RuntimeError('영상 변환 실패: '+p.stderr.decode(errors='replace')[-1600:])

def parse_srt(path):
    if not path:return []
    def stamp(t):
        h,m,s,ms=map(int,re.split('[:,.]',t));return h*3600+m*60+s+ms/1000
    cues=[]
    for block in re.split(r'\n\s*\n',Path(path).read_text(encoding='utf-8-sig').strip()):
        lines=block.splitlines(); idx=next((i for i,l in enumerate(lines) if '-->' in l),None)
        if idx is None:raise ValueError('SRT 시간 형식 오류')
        match=re.fullmatch(r'\s*(\d{2,}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2,}:\d{2}:\d{2}[,.]\d{3})\s*',lines[idx])
        if not match:raise ValueError('SRT 시간 형식 오류')
        a,b=map(stamp,match.groups());text='\n'.join(lines[idx+1:]).strip()
        if not text or b<=a or (cues and a<cues[-1][1]):raise ValueError('SRT 자막 시간 중복 또는 빈 자막')
        cues.append((a,b,text))
    return cues

def scene_bounds(n,total,cues):
    if not 1<=n<=30:raise ValueError('이미지는 1~30개 선택하세요.')
    if total<n*.3:raise ValueError('영상 길이에 비해 이미지가 너무 많습니다.')
    if len(cues)==n and abs(cues[0][0])<.1 and all(cues[i][0]-cues[i-1][0]>=.3 for i in range(1,n)) and total-cues[-1][0]>=.3:
        return [0]+[round(a*FPS) for a,_,_ in cues[1:]]+[round(total*FPS)]
    return [round(total*FPS*i/n) for i in range(n+1)]

def frame(src,text,size=SIZE):
    Image,Draw,Font,Ops=pillow();w,h=size
    with Image.open(src) as raw:
        im=Ops.exif_transpose(raw).convert('RGB');bg=Ops.fit(im,size)
        from PIL import ImageFilter, ImageEnhance
        bg=ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(max(4,w//35)))).enhance(.45)
        im.thumbnail(size,Image.Resampling.LANCZOS);bg.paste(im,((w-im.width)//2,(h-im.height)//2))
    if text:
        d=Draw.Draw(bg); limit=int(w*.80); lines=[]
        for sz in range(max(18,int(w*.047)),max(10,int(w*.024))-1,-2):
            f=Font.truetype(font_path(True),sz);lines=[]
            for para in text.splitlines():
                line=''
                for ch in para:
                    if line and d.textlength(line+ch,font=f)>limit:lines.append(line.strip());line=ch
                    else:line+=ch
                if line:lines.append(line.strip())
            step=int(sz*1.4)
            if len(lines)*step<=h*.22:break
        else:raise ValueError('자막이 너무 깁니다. SRT를 짧게 나누세요.')
        y=int(h*.80)-len(lines)*step; pad=max(8,w//40)
        d.rounded_rectangle((int(w*.07),y-pad,int(w*.93),y+len(lines)*step+pad),radius=pad,fill='#101827')
        for line in lines:
            d.text((w/2,y),line,font=f,fill='white',anchor='mt');y+=step
    return bg

def produce_video(images,narration,srt,music,volume,effect,root,progress=lambda msg:None,*,size=SIZE):
    images=[Path(x) for x in images];root=Path(root);root.mkdir(parents=True,exist_ok=True)
    if not images or any(not p.is_file() for p in images):raise ValueError('이미지 파일을 확인하세요.')
    if not Path(narration).is_file():raise ValueError('내레이션 파일을 선택하세요.')
    if music and not Path(music).is_file():raise ValueError('배경음악 파일을 확인하세요.')
    if not 0<=volume<=100 or effect not in ('컷 전환','페이드 전환'):raise ValueError('음량 및 전환 효과를 확인하세요.')
    cues=parse_srt(srt)
    with tempfile.TemporaryDirectory(dir=root) as temp:
        t=Path(temp);wav=t/'voice.wav';decode(narration,wav)
        with wave.open(str(wav),'rb') as f:duration=f.getnframes()/f.getframerate()
        if not .5<=duration<=180:raise ValueError('내레이션 길이는 0.5~180초 범위여야 합니다.')
        total=math.ceil(duration*FPS)/FPS
        if cues and cues[-1][1]>total+.1:raise ValueError('SRT 종료 시간이 음성보다 깁니다.')
        bounds=scene_bounds(len(images),total,cues);clips=[]
        for i,src in enumerate(images):
            progress(f'장면 {i+1}/{len(images)} 렌더링 중');a,b=bounds[i:i+2];cuts={a,b}
            for x,y,_ in cues:
                for z in (round(x*FPS),round(y*FPS)):
                    if a<z<b:cuts.add(z)
            cuts=sorted(cuts);listing=[]
            for j,(x,y) in enumerate(zip(cuts,cuts[1:])):
                text=next((s for st,en,s in cues if round(st*FPS)<=x<round(en*FPS)), '')
                name=f's{i}_{j}.png';frame(src,text,size).save(t/name);listing += [f"file '{name}'",f'option framerate {FPS}',f'duration {(y-x)/FPS:.9f}']
            listing.extend([f"file '{name}'",f'option framerate {FPS}']);lst=t/f'scene{i}.txt';lst.write_text('\n'.join(listing)+'\n',encoding='ascii')
            secs=(b-a)/FPS;vf=f'fps={FPS},format=yuv420p'
            if effect=='페이드 전환':
                fade=min(.35,secs/3);vf+=f',fade=t=in:st=0:d={fade:.6f},fade=t=out:st={secs-fade:.6f}:d={fade:.6f}'
            clip=t/f'clip{i}.mp4';run('-f','concat','-safe','0','-i',lst,'-vf',vf,'-frames:v',b-a,'-an','-c:v','libx264','-preset','veryfast','-crf','21','-threads','2',clip);clips.append(clip)
        progress('내레이션 및 배경음악 합성 중');lst=t/'clips.txt';lst.write_text(''.join(f"file '{p.name}'\n" for p in clips),encoding='ascii');out=t/'final.mp4'
        args=['-f','concat','-safe','1','-i',lst,'-i',wav]
        if music:args+=['-stream_loop','-1','-i',music,'-filter_complex',f'[1:a]aresample=48000,apad[v];[2:a]aresample=48000,volume={volume/100}[m];[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]','-map','0:v','-map','[a]']
        else:args+=['-map','0:v','-map','1:a','-af','apad']
        run(*args,'-t',f'{total:.9f}','-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',out)
        dest=root/f'video_{uuid.uuid4().hex[:12]}.mp4';out.rename(dest)
    return dest,total
