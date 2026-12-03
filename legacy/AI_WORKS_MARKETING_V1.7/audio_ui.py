import os, sys, subprocess, threading, queue, shutil
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from audio import VOICES, PRESETS, extract_narration, produce, validate

class AudioUI:
    def build_audio(self):
        f=self.pages['음성·자막'];self.audio_queue=queue.Queue();self.audio_busy=False;self.audio_folder=None
        self.ab=tk.StringVar();self.av=tk.StringVar(value=next(iter(VOICES)));self.ar=tk.StringVar(value='-10');self.ap=tk.StringVar(value='-5');self.at=tk.StringVar(value='직접 작성');self.ast=tk.StringVar(value='준비 완료')
        top=ttk.Frame(f);top.pack(fill='x');ttk.Label(top,text='브랜드').pack(side='left');self.audio_combo=ttk.Combobox(top,textvariable=self.ab,state='readonly',width=22);self.audio_combo.pack(side='left',padx=4);self.audio_combo.bind('<<ComboboxSelected>>',lambda e:self.safe(self.load_audio_settings));ttk.Label(top,text='음성').pack(side='left');ttk.Combobox(top,textvariable=self.av,values=list(VOICES),state='readonly',width=20).pack(side='left',padx=4)
        row=ttk.Frame(f);row.pack(fill='x',pady=4)
        for label,var,lo,hi in [('속도 %',self.ar,-40,40),('음높이 Hz',self.ap,-20,20)]:
            ttk.Label(row,text=label).pack(side='left');ttk.Spinbox(row,textvariable=var,from_=lo,to=hi,width=5).pack(side='left',padx=4)
        self.audio_preset=tk.StringVar(value='차분한 다큐멘터리');c=ttk.Combobox(row,textvariable=self.audio_preset,values=list(PRESETS),state='readonly',width=19);c.pack(side='left',padx=4);c.bind('<<ComboboxSelected>>',lambda e:self.apply_audio_preset());self.button(row,'브랜드 음성 설정 저장',self.save_audio_settings,side='left')
        row=ttk.Frame(f);row.pack(fill='x');self.button(row,'현재 초안 가져오기',lambda:self.import_audio_plan(False),side='left');self.button(row,'보관함 기획 가져오기',lambda:self.import_audio_plan(True),side='left',padx=4);ttk.Label(row,textvariable=self.at).pack(side='left',padx=4)
        ttk.Label(f,text='대본 (한 줄에 한 장면 권장) — 외부 전송 전 검토').pack(anchor='w');self.audio_text=self.text_area(f,7)
        row=ttk.Frame(f);row.pack(fill='x');self.audio_gen=self.button(row,'AI 음성 생성 (온라인 테스트)',lambda:self.start_audio(None),side='left');self.audio_import=self.button(row,'보유 음성 가져오기',self.choose_audio,side='left',padx=4);self.button(row,'미리듣기',self.play_audio,side='left');self.button(row,'재생 중지',self.stop_audio,side='left',padx=4);self.button(row,'MP3/WAV/SRT 저장',self.export_audio,side='left');self.button(row,'폴더 열기',self.open_audio_folder,side='left',padx=4)
        ttk.Label(f,textvariable=self.ast,wraplength=1000).pack(anchor='w',pady=4);ttk.Label(f,text='온라인 Edge 음성은 비공식 테스트용입니다. 상업적 이용 권한 확인 전 공개 금지. 보유 음성은 권리 확인 후 사용하고 자막 시간을 검수하세요.',wraplength=1000).pack(anchor='w')
        self.audio_tree=self.tree(f,('topic','voice','duration','created'),('주제','음성','초','제작일'),(240,155,70,200));self.audio_tree.bind('<<TreeviewSelect>>',lambda e:self.safe(self.select_audio));self.audio_tree.configure(height=4)
        self.audio_player=None
    def refresh_audio(self,names):
        self.audio_combo.configure(values=names)
        if self.ab.get() not in names:
            self.ab.set(names[0] if names else '');self.load_audio_settings()
        else:self.refresh_audio_history()
    def audio_brand(self):
        b=next((b for b in self.store.brands() if b['name']==self.ab.get()),None)
        if not b:raise ValueError('브랜드를 선택하세요.')
        return b
    def load_audio_settings(self):
        if self.ab.get():
            s=self.store.voice_settings(self.audio_brand()['id']);self.av.set(s['voice']);self.ar.set(str(s['rate']));self.ap.set(str(s['pitch']))
        self.audio_folder=None;self.refresh_audio_history()
    def refresh_audio_history(self):
        rows=self.store.audio_history(self.audio_brand()['id']) if self.ab.get() else [];self.fill(self.audio_tree,rows,('topic','voice','duration','created'))
    def apply_audio_preset(self):
        r,p=PRESETS[self.audio_preset.get()];self.ar.set(str(r));self.ap.set(str(p))
    def save_audio_settings(self):
        self.store.save_voice(self.audio_brand()['id'],self.av.get(),int(self.ar.get()),int(self.ap.get()));self.log('INFO','브랜드 음성 설정 저장')
    def import_audio_plan(self,archive):
        if archive:
            p=next((x for x in self.store.plans() if x['id']==self.selected_plan),None)
            if not p:raise ValueError('기획 보관함에서 기획을 선택하세요.')
            bid,topic,content=p['brand_id'],p['topic'],p['content']
        else:
            if not self.draft:raise ValueError('현재 초안을 생성하거나 보관함에서 가져오세요.')
            bid,topic=self.draft[0],self.draft[2];content=self.preview.get('1.0','end-1c')
        text=extract_narration(content);b=next(x for x in self.store.brands() if x['id']==bid);self.ab.set(b['name']);self.load_audio_settings();self.at.set(topic);self.audio_text.delete('1.0','end');self.audio_text.insert('1.0',text);self.log('INFO','내레이션 가져오기 완료')
    def choose_audio(self):
        p=filedialog.askopenfilename(parent=self,filetypes=[('음성','*.wav *.mp3 *.m4a *.flac *.ogg'),('모든 파일','*.*')]);
        if p:self.start_audio(p)
    def start_audio(self,source):
        if self.audio_busy:return
        bid=self.audio_brand()['id'];voice=self.av.get();rate=int(self.ar.get());pitch=int(self.ap.get());validate(voice,rate,pitch);text=self.audio_text.get('1.0','end-1c');topic=self.at.get()
        from audio import split_script
        split_script(text)
        if not source and not messagebox.askyesno('온라인 음성 테스트','대본이 외부 음성 서비스로 전송됩니다. 비공식 Edge 연동은 테스트용이며 상업 이용 권한은 별도 확인해야 합니다. 계속할까요?',parent=self):return
        if source and not messagebox.askyesno('음성 가져오기','사용 권한이 있는 음성인지 확인하세요. SRT는 글자 수 비례 추정으로 생성되며 시간 검수가 필요합니다. 계속할까요?',parent=self):return
        self.audio_busy=True;self.audio_gen.state(['disabled']);self.audio_import.state(['disabled']);self.ast.set('음성 제작 시작');self.log('INFO','음성 제작 시작');root=self.store.path.parent/'audio';engine='가져온 음성' if source else 'Edge 테스트'
        def work():
            try:
                folder,duration=produce(text,voice,rate,pitch,root,source=source,progress=lambda m:self.audio_queue.put(('progress',m)));self.audio_queue.put(('ok',(bid,topic,engine,voice if not source else '외부 음성',duration,folder)))
            except Exception as e:self.audio_queue.put(('error',str(e)))
        threading.Thread(target=work,daemon=True).start()
    def poll_audio(self):
        while True:
            try:k,v=self.audio_queue.get_nowait()
            except queue.Empty:break
            if k=='progress':self.ast.set(v);continue
            self.audio_busy=False;self.audio_gen.state(['!disabled']);self.audio_import.state(['!disabled'])
            if k=='ok':
                bid,topic,engine,voice,duration,folder=v
                try:
                    self.store.record_audio(*v);self.refresh_audio_history()
                    if self.ab.get() and self.audio_brand()['id']==bid:self.audio_folder=folder
                    self.ast.set(f'완료: {duration:.2f}초 / MP3, WAV, SRT 생성');self.log('INFO',f'음성 제작 완료: {folder}')
                except Exception as e:self.ast.set(f'파일 생성 완료, 기록 저장 실패: {folder}');self.log('ERROR',str(e))
            else:self.ast.set('제작 실패: '+v);self.log('ERROR',v);messagebox.showerror('음성 제작 오류',v,parent=self)
    def select_audio(self):
        sel=self.audio_tree.selection()
        if sel:
            r=next(x for x in self.store.audio_history(self.audio_brand()['id']) if x['id']==int(sel[0]));self.audio_folder=Path(r['folder']);self.ast.set(f"저장된 음성: {r['duration']:.2f}초 / {r['engine']}")
    def require_audio(self):
        if not self.audio_folder or not (self.audio_folder/'narration.wav').is_file():raise ValueError('음성을 생성하거나 저장 기록을 선택하세요. 파일이 이동되었는지 확인하세요.')
        return self.audio_folder
    def play_audio(self):
        p=self.require_audio()/'narration.wav';self.stop_audio()
        if os.name=='nt':
            import winsound
            winsound.PlaySound(str(p),winsound.SND_FILENAME|winsound.SND_ASYNC)
        else:
            exe=shutil.which('ffplay')
            if not exe:raise RuntimeError('미리듣기에는 ffplay가 필요합니다. 저장 파일을 직접 재생하세요.')
            self.audio_player=subprocess.Popen([exe,'-nodisp','-autoexit','-loglevel','error',str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    def stop_audio(self):
        if os.name=='nt':
            import winsound
            winsound.PlaySound(None,0)
        elif self.audio_player and self.audio_player.poll() is None:self.audio_player.terminate()
    def export_audio(self):
        folder=self.require_audio();dest=filedialog.askdirectory(parent=self,title='MP3/WAV/SRT를 저장할 폴더')
        if dest:
            target=Path(dest)/folder.name;shutil.copytree(folder,target);self.log('INFO',f'음성 및 자막 내보내기: {target}')
    def open_audio_folder(self):
        p=self.require_audio()
        if os.name=='nt':os.startfile(str(p))
        else:subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',str(p)])
