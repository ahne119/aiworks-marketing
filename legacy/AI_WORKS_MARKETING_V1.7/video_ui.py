import os, sys, shutil, subprocess, threading, queue
from pathlib import Path
from tkinter import ttk, filedialog, messagebox, StringVar, Listbox, END
from video import produce_video
from images import render

class VideoUI:
    def build_video(self):
        f=self.pages['숏폼 영상']; self.video_busy=False; self.video_queue=queue.Queue(); self.video_path=None; self.video_images=[]
        self.vbrand=StringVar();self.vtopic=StringVar(value='직접 제작');self.vn=StringVar();self.vs=StringVar();self.vm=StringVar();self.vvol=StringVar(value='15');self.ve=StringVar(value='페이드 전환');self.vstatus=StringVar(value='준비 완료')
        row=ttk.Frame(f);row.pack(fill='x');ttk.Label(row,text='브랜드').pack(side='left');self.video_combo=ttk.Combobox(row,textvariable=self.vbrand,state='readonly',width=20);self.video_combo.pack(side='left',padx=4);self.video_combo.bind('<<ComboboxSelected>>',lambda e:self.safe(self.reset_video_brand));ttk.Label(row,text='주제').pack(side='left');ttk.Entry(row,textvariable=self.vtopic).pack(side='left',fill='x',expand=True,padx=4)
        row=ttk.Frame(f);row.pack(fill='x',pady=4)
        for label,fn in [('기획 가져오기',self.video_plan),('최근 브랜드 이미지',self.video_recent_images),('음성·자막 가져오기',self.video_audio),('기본 장면 제작',self.video_card)]:self.button(row,label,fn,side='left',padx=2)
        ttk.Label(f,text='장면 이미지 (위에서 아래 순서 / 최대 30개)').pack(anchor='w');row=ttk.Frame(f);row.pack(fill='both',expand=True);self.video_list=Listbox(row,height=5,exportselection=False);self.video_list.pack(side='left',fill='both',expand=True);btns=ttk.Frame(row);btns.pack(side='right')
        for label,fn in [('이미지 추가',self.video_add),('선택 삭제',self.video_remove),('위로',lambda:self.video_move(-1)),('아래로',lambda:self.video_move(1)),('전체 비우기',self.video_clear)]:self.button(btns,label,fn,fill='x')
        for label,var,types in [('내레이션',self.vn,'*.wav *.mp3 *.m4a *.flac'),('자막 (선택)',self.vs,'*.srt'),('배경음악 (선택)',self.vm,'*.wav *.mp3 *.m4a *.ogg')]:
            row=ttk.Frame(f);row.pack(fill='x');ttk.Label(row,text=label,width=17).pack(side='left');ttk.Entry(row,textvariable=var).pack(side='left',fill='x',expand=True);self.button(row,'파일 선택',lambda v=var,t=types:self.video_choose(v,t),side='left');self.button(row,'비우기',lambda v=var:v.set(''),side='left')
        row=ttk.Frame(f);row.pack(fill='x');ttk.Label(row,text='음악 음량 %').pack(side='left');ttk.Spinbox(row,textvariable=self.vvol,from_=0,to=100,width=5).pack(side='left');ttk.Label(row,text='전환').pack(side='left',padx=5);ttk.Combobox(row,textvariable=self.ve,values=('컷 전환','페이드 전환'),state='readonly',width=14).pack(side='left');ttk.Label(row,text='1080×1920 / 30fps / H.264').pack(side='left',padx=8)
        row=ttk.Frame(f);row.pack(fill='x',pady=4);self.video_gen=self.button(row,'MP4 영상 제작',self.start_video,side='left');self.button(row,'영상 미리보기',self.play_video,side='left',padx=4);self.button(row,'MP4 저장',self.export_video,side='left');self.button(row,'폴더 열기',self.open_video_folder,side='left',padx=4)
        ttk.Label(f,textvariable=self.vstatus,wraplength=900).pack(anchor='w');ttk.Label(f,text='음성 길이 기준 제작. 음악·이미지·음성 사용 권한 확인 필수. Edge 테스트 음성은 공개용으로 사용하지 마세요.',wraplength=900).pack(anchor='w')
        self.video_tree=self.tree(f,('topic','duration','created'),('주제','초','제작일'),(260,70,200));self.video_tree.configure(height=3);self.video_tree.bind('<<TreeviewSelect>>',lambda e:self.safe(self.video_select))
    def video_brand(self):
        b=next((x for x in self.store.brands() if x['name']==self.vbrand.get()),None)
        if not b:raise ValueError('브랜드를 선택하세요.')
        return b
    def refresh_video(self,names):
        self.video_combo.configure(values=names)
        if self.vbrand.get() not in names:self.vbrand.set(names[0] if names else '');self.reset_video_brand()
        else:self.video_history_refresh()
    def reset_video_brand(self):
        self.video_clear();self.vn.set('');self.vs.set('');self.vm.set('');self.vtopic.set('직접 제작');self.video_path=None;self.video_history_refresh()
    def video_history_refresh(self):self.fill(self.video_tree,self.store.video_history(self.video_brand()['id']) if self.vbrand.get() else [],('topic','duration','created'))
    def video_list_refresh(self):
        self.video_list.delete(0,END)
        for p in self.video_images:self.video_list.insert(END,str(p))
    def video_add(self):
        p=filedialog.askopenfilenames(parent=self,filetypes=[('이미지','*.png *.jpg *.jpeg *.webp'),('모든 파일','*.*')]);self.add_video_paths(p)
    def add_video_paths(self,paths):
        if len(self.video_images)+len(paths)>30:raise ValueError('이미지 최대 30개')
        self.video_images.extend(map(Path,paths));self.video_list_refresh()
    def video_clear(self):self.video_images=[];self.video_list_refresh()
    def video_remove(self):
        s=self.video_list.curselection()
        if s:self.video_images.pop(s[0]);self.video_list_refresh()
    def video_move(self,d):
        s=self.video_list.curselection()
        if not s:return
        i=s[0];j=i+d
        if 0<=j<len(self.video_images):self.video_images[i],self.video_images[j]=self.video_images[j],self.video_images[i];self.video_list_refresh();self.video_list.selection_set(j)
    def video_choose(self,var,types):
        p=filedialog.askopenfilename(parent=self,filetypes=[('지원 파일',types),('모든 파일','*.*')]);
        if p:var.set(p)
    def video_plan(self):
        if self.draft:bid,topic=self.draft[0],self.draft[2]
        else:
            p=next((x for x in self.store.plans() if x['id']==self.selected_plan),None)
            if not p:
                self.tabs.select(self.pages['콘텐츠 기획']);raise ValueError('초안을 생성하거나 기획 보관함에서 선택한 후 돌아오세요.')
            bid,topic=p['brand_id'],p['topic']
        b=next(x for x in self.store.brands() if x['id']==bid)
        if self.vbrand.get()!=b['name']:self.vbrand.set(b['name']);self.reset_video_brand()
        self.vtopic.set(topic);self.vstatus.set('기획 주제 가져오기 완료. 이미지 및 음성을 연결하세요.')
    def video_recent_images(self):
        rows=[r for r in self.store.image_history(self.video_brand()['id']) if Path(r['path']).is_file()];paths=[r['path'] for r in rows if r['kind']=='숏폼 세로 이미지'] or [r['path'] for r in rows]
        if not paths:raise ValueError('저장한 브랜드 이미지가 없습니다.')
        self.add_video_paths(list(reversed(paths[:min(5,30-len(self.video_images))])))
    def video_audio(self):
        bid=self.video_brand()['id'];rows=self.store.audio_history(bid);folder=self.audio_folder if self.ab.get()==self.vbrand.get() else None
        if not folder or not (folder/'narration.wav').is_file():folder=next((Path(r['folder']) for r in rows if Path(r['folder'],'narration.wav').is_file()),None)
        if not folder:raise ValueError('먼저 음성·자막 탭에서 음성을 제작하세요.')
        self.vn.set(str(folder/'narration.wav'));self.vs.set(str(folder/'subtitles.srt') if (folder/'subtitles.srt').is_file() else '');self.vstatus.set('음성 및 자막 연결 완료. 주제와 파일을 확인하세요.')
    def video_card(self):
        import uuid
        b=self.video_brand();root=self.store.path.parent/'video_assets';root.mkdir(exist_ok=True,parents=True);p=root/f'{uuid.uuid4().hex}.png';render(b,self.vtopic.get(),'','숏폼 세로 이미지','네이비 / 블루',self.store.logo(b['id'])).save(p);self.add_video_paths([p])
    def start_video(self):
        if self.video_busy:return
        bid=self.video_brand()['id'];topic=self.vtopic.get().strip();images=list(self.video_images);n=self.vn.get();s=self.vs.get() or None;m=self.vm.get() or None;vol=int(self.vvol.get());effect=self.ve.get()
        if not topic or not images or not n:raise ValueError('주제, 이미지, 내레이션을 준비하세요.')
        if not messagebox.askyesno('영상 제작','이미지·음성·음악의 사용 권한을 확인하세요. Edge 테스트 음성은 비공개 테스트만 허용하는 설정입니다. 계속할까요?',parent=self):return
        self.video_busy=True;self.video_gen.state(['disabled']);self.video_path=None;self.vstatus.set('영상 제작 시작');self.log('INFO','숏폼 영상 제작 시작');root=self.store.path.parent/'videos'
        def work():
            try:
                p,d=produce_video(images,n,s,m,vol,effect,root,lambda msg:self.video_queue.put(('progress',msg)));self.video_queue.put(('ok',(bid,topic,p,d)))
            except Exception as e:self.video_queue.put(('error',str(e)))
        threading.Thread(target=work,daemon=True).start()
    def poll_video(self):
        while True:
            try:k,v=self.video_queue.get_nowait()
            except queue.Empty:return
            if k=='progress':self.vstatus.set(v);continue
            self.video_busy=False;self.video_gen.state(['!disabled'])
            if k=='ok':
                bid,topic,p,d=v
                try:
                    self.store.record_video(bid,topic,p,d);self.video_history_refresh()
                    if self.vbrand.get() and self.video_brand()['id']==bid:self.video_path=p
                    self.vstatus.set(f'완료: {d:.2f}초 / {p}');self.log('INFO',f'영상 제작 완료: {p}')
                except Exception as e:self.vstatus.set(f'파일 생성 완료, 기록 실패: {p}');self.log('ERROR',str(e))
            else:self.vstatus.set('실패: '+v);self.log('ERROR',v);messagebox.showerror('영상 제작 오류',v,parent=self)
    def video_select(self):
        s=self.video_tree.selection()
        if s:self.video_path=Path(next(x['path'] for x in self.store.video_history(self.video_brand()['id']) if x['id']==int(s[0])))
    def require_video(self):
        if not self.video_path or not self.video_path.is_file():raise ValueError('영상 제작 또는 기록 선택이 필요합니다.')
        return self.video_path
    def video_open(self,p):
        if os.name=='nt':os.startfile(str(p))
        else:subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',str(p)])
    def play_video(self):self.video_open(self.require_video())
    def open_video_folder(self):self.video_open(self.require_video().parent)
    def export_video(self):
        src=self.require_video();p=filedialog.asksaveasfilename(parent=self,defaultextension='.mp4',filetypes=[('MP4','*.mp4')]);
        if p:
            if Path(p).suffix.lower()!='.mp4':raise ValueError('MP4 확장자를 선택하세요.')
            if Path(p).resolve()!=src.resolve():shutil.copy2(src,p)
            self.log('INFO',f'MP4 저장: {p}')
