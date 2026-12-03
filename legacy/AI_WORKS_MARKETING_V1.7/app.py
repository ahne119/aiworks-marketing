import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3, threading, queue, traceback
from pathlib import Path
from core import Store, CHANNELS, template_plan, ollama_plan

from advanced import Options, DURATIONS, TONES, FORMATS, detailed_plan, detailed_ollama
from strategy import MarketingStore
from strategy_ui import StrategyUI

from images import ImageStore
from video import VideoStore
from video_ui import VideoUI
from posts import PostStore
from post_ui import PostUI
from audio_ui import AudioUI
from image_ui import ImageUI

from youtube_api import YouTubeStore
from youtube_ui import YouTubeUI

class App(YouTubeUI, PostUI, VideoUI, AudioUI, ImageUI, StrategyUI, tk.Tk):
    def __init__(self, store=None):
        super().__init__(); self.store=YouTubeStore(store.path) if store is not None else YouTubeStore(); self.title('AI WORKS MARKETING V1.7'); self.geometry('1120x780'); self.minsize(850,620)
        self.selected_brand=None; self.selected_plan=None; self.draft=None; self.busy=False; self.results=queue.Queue(); self.closing=False
        self.protocol('WM_DELETE_WINDOW',self.close)
        style=ttk.Style(self); style.theme_use('clam'); style.configure('TButton',padding=7); style.configure('TNotebook.Tab',padding=(9,9)); style.configure('Treeview',rowheight=27)
        top=tk.Frame(self,bg='#16243b',padx=20,pady=16); top.pack(fill='x'); tk.Label(top,text='AI WORKS  /  MARKETING',font=('Segoe UI',20,'bold'),bg='#16243b',fg='white').pack(anchor='w'); tk.Label(top,text='V1.7  |  로컬 콘텐츠 기획 워크스페이스',bg='#16243b',fg='#c7d6e9').pack(anchor='w')
        self.status=tk.StringVar(value='준비 완료'); ttk.Label(self,textvariable=self.status,relief='sunken',padding=5).pack(side='bottom',fill='x')
        self.tabs=ttk.Notebook(self); self.tabs.pack(fill='both',expand=True,padx=12,pady=10)
        self.pages={}
        for name in ('대시보드','브랜드 관리','콘텐츠 기획','기획 보관함','마케팅 전략','콘텐츠 일정','홍보 이미지','음성·자막','숏폼 영상','SNS 게시물','YouTube','시스템 로그'):
            f=ttk.Frame(self.tabs,padding=12); self.tabs.add(f,text=name); self.pages[name]=f
        self.build_dashboard(); self.build_brands(); self.build_planner(); self.build_archive(); self.build_logs(); self.build_strategy(); self.build_calendar(); self.build_images(); self.build_audio(); self.build_video(); self.build_posts(); self.build_youtube(); self.refresh(); self.log('INFO','AI WORKS MARKETING V1.7 시작'); self.poll_id=self.after(150,self.poll)
    def log(self,level,msg):
        self.store.log(level,msg); print(f'[{level}] {msg}',flush=True); self.refresh_logs(); self.status.set(str(msg))
    def safe(self,fn):
        try: return fn()
        except Exception as e:
            self.log('ERROR',str(e)); messagebox.showerror('오류',str(e),parent=self)
    def button(self,parent,label,fn,**pack):
        b=ttk.Button(parent,text=label,command=lambda:self.safe(fn)); b.pack(**pack); return b
    def text_area(self,parent,height=8):
        f=ttk.Frame(parent); f.pack(fill='both',expand=True,pady=4); t=tk.Text(f,wrap='word',height=height,font=('맑은 고딕',10),undo=True); s=ttk.Scrollbar(f,command=t.yview); t.configure(yscrollcommand=s.set); s.pack(side='right',fill='y'); t.pack(side='left',fill='both',expand=True); return t
    def field(self,parent,label,var):
        ttk.Label(parent,text=label).pack(anchor='w',pady=(6,1)); e=ttk.Entry(parent,textvariable=var); e.pack(fill='x'); return e
    def tree(self,parent,cols,labels,widths):
        f=ttk.Frame(parent); f.pack(fill='both',expand=True); t=ttk.Treeview(f,columns=cols,show='headings',selectmode='browse'); s=ttk.Scrollbar(f,command=t.yview); t.configure(yscrollcommand=s.set); s.pack(side='right',fill='y'); t.pack(fill='both',expand=True)
        for c,l,w in zip(cols,labels,widths): t.heading(c,text=l); t.column(c,width=w,minwidth=45)
        return t
    def fill(self,t,rows,cols):
        t.delete(*t.get_children())
        for r in rows: t.insert('', 'end',iid=str(r['id']),values=[r[c] for c in cols])
    def build_dashboard(self):
        f=self.pages['대시보드']; ttk.Label(f,text='운영 현황',font=('맑은 고딕',19,'bold')).pack(anchor='w',pady=10); row=ttk.Frame(f); row.pack(fill='x'); self.metrics=[]
        for label in ('등록 브랜드','저장된 기획','검토 완료'):
            x=ttk.LabelFrame(row,text=label,padding=20); x.pack(side='left',fill='x',expand=True,padx=5); v=tk.StringVar(value='0'); self.metrics.append(v); ttk.Label(x,textvariable=v,font=('Segoe UI',27,'bold')).pack()
        ttk.Label(f,text='시작 순서: 브랜드 확인 → 마케팅 전략 저장 → 일정 생성 → 콘텐츠 기획 → 검토',wraplength=760).pack(anchor='w',pady=24); ttk.Label(f,text='V1.7은 전략, 콘텐츠 일정, 이미지, 음성·자막, MP4 제작 도구입니다. YouTube 탭에서 명시적 승인 후 업로드할 수 있습니다.',wraplength=760).pack(anchor='w'); self.button(f,'콘텐츠 기획 시작',lambda:self.tabs.select(self.pages['콘텐츠 기획']),anchor='w',pady=15)
    def build_brands(self):
        f=self.pages['브랜드 관리']; left=ttk.Frame(f); left.pack(side='left',fill='both',expand=True,padx=(0,12)); right=ttk.LabelFrame(f,text='브랜드 편집',padding=12,width=350); right.pack(side='right',fill='both',expand=True)
        self.brand_tree=self.tree(left,('name','website'),('브랜드','웹사이트'),(145,230)); self.brand_tree.bind('<<TreeviewSelect>>',self.pick_brand)
        self.bname=tk.StringVar(); self.bweb=tk.StringVar(); self.baud=tk.StringVar(); self.field(right,'브랜드명',self.bname); self.field(right,'웹사이트',self.bweb); self.field(right,'대상 고객',self.baud); ttk.Label(right,text='서비스 설명').pack(anchor='w',pady=(8,0)); self.bdesc=self.text_area(right,5)
        row=ttk.Frame(right); row.pack(fill='x'); self.button(row,'신규',self.clear_brand,side='left'); self.button(row,'저장',self.save_brand,side='left',padx=5); self.button(row,'삭제',self.delete_brand,side='left')
    def clear_brand(self):
        self.selected_brand=None; self.brand_tree.selection_remove(*self.brand_tree.selection()); self.bname.set(''); self.bweb.set(''); self.baud.set(''); self.bdesc.delete('1.0','end')
    def pick_brand(self,event=None):
        sel=self.brand_tree.selection()
        if not sel:return
        self.selected_brand=int(sel[0]); b=next((r for r in self.store.brands() if r['id']==self.selected_brand),None)
        if b: self.bname.set(b['name']); self.bweb.set(b['website']); self.baud.set(b['audience']); self.bdesc.delete('1.0','end'); self.bdesc.insert('1.0',b['description'])
    def save_brand(self):
        bid=self.store.save_brand(self.bname.get(),self.bweb.get(),self.bdesc.get('1.0','end-1c'),self.baud.get(),self.selected_brand); self.refresh(); self.brand_tree.selection_set(str(bid)); self.pick_brand(); self.log('INFO',f'브랜드 저장: {self.bname.get()}')
    def delete_brand(self):
        if self.selected_brand is None: raise ValueError('삭제할 브랜드를 선택하세요.')
        if not messagebox.askyesno('삭제','선택한 브랜드를 삭제하시겠습니까? 저장된 기획, 전략 또는 일정이 있는 브랜드는 삭제할 수 없습니다. 삭제 시 로고, 이미지 및 음성 기록은 삭제되며 저장된 파일은 유지됩니다.',parent=self):return
        try:self.store.delete_brand(self.selected_brand)
        except sqlite3.IntegrityError:raise ValueError('저장된 기획, 전략 또는 일정이 있는 브랜드는 삭제할 수 없습니다. 삭제 시 로고, 이미지 및 음성 기록은 삭제되며 저장된 파일은 유지됩니다.')
        self.clear_brand(); self.refresh(); self.log('INFO','브랜드 삭제 완료')
    def build_planner(self):
        f=self.pages['콘텐츠 기획']; form=ttk.Frame(f); form.pack(fill='x'); self.pbrand=tk.StringVar(); self.channel=tk.StringVar(value=CHANNELS[0]); self.engine=tk.StringVar(value='무료 템플릿'); self.model=tk.StringVar(value='qwen2.5:3b'); self.topic=tk.StringVar(value='스포츠 경기 데이터를 읽는 방법'); self.goal=tk.StringVar(value='브랜드 인지도 및 스포츠 통계 이해 향상')
        for i,(label,var,values) in enumerate([('브랜드',self.pbrand,()),('채널',self.channel,CHANNELS),('생성 방식',self.engine,('무료 템플릿','로컬 Ollama AI'))]):
            ttk.Label(form,text=label).grid(row=0,column=i,sticky='w',padx=4); cb=ttk.Combobox(form,textvariable=var,values=values,state='readonly'); cb.grid(row=1,column=i,sticky='ew',padx=4); form.columnconfigure(i,weight=1)
            if i==0:self.brand_combo=cb
        self.field(f,'콘텐츠 주제',self.topic); self.field(f,'마케팅 목표',self.goal); self.field(f,'Ollama 모델명 (AI 방식에서만 사용)',self.model)
        opts=ttk.Frame(f); opts.pack(fill='x',pady=4); self.content_format=tk.StringVar(value=FORMATS[1]); self.duration=tk.StringVar(value='30'); self.tone=tk.StringVar(value=TONES[0])
        for label,var,vals in [('기획 형식',self.content_format,FORMATS),('영상 길이(초)',self.duration,tuple(map(str,DURATIONS))),('말투',self.tone,TONES)]:
            ttk.Label(opts,text=label).pack(side='left',padx=3); ttk.Combobox(opts,textvariable=var,values=vals,state='readonly',width=15).pack(side='left',padx=3)
        row=ttk.Frame(f); row.pack(fill='x',pady=5); self.generate_btn=self.button(row,'초안 생성',self.generate,side='left'); self.save_btn=self.button(row,'기획 저장',self.save_draft,side='left',padx=5); self.button(row,'복사',lambda:self.copy(self.preview),side='left'); self.button(row,'TXT 내보내기',lambda:self.export(self.preview),side='left',padx=5); self.draft_info=tk.StringVar(value='무료 템플릿은 실제 AI 모델을 사용하지 않습니다.'); ttk.Label(f,textvariable=self.draft_info,wraplength=850).pack(anchor='w'); self.preview=self.text_area(f,12)
    def generate(self):
        if self.busy:return
        if self.draft and self.preview.get('1.0','end-1c').strip() and not messagebox.askyesno('새 초안','현재 초안을 새 내용으로 교체할까요?',parent=self):return
        b=next((x for x in self.store.brands() if x['name']==self.pbrand.get()),None); topic=self.topic.get().strip(); goal=self.goal.get().strip(); channel=self.channel.get(); engine=self.engine.get(); model=self.model.get()
        if not b or not topic:raise ValueError('브랜드와 콘텐츠 주제를 입력하세요.')
        options=Options(int(self.duration.get()),self.tone.get()); detailed=self.content_format.get()==FORMATS[1]
        meta=(b['id'],channel,topic,goal,engine)
        if engine=='무료 템플릿': self.set_draft(meta,detailed_plan(b,channel,topic,goal,options) if detailed else template_plan(b,channel,topic,goal));return
        self.busy=True; self.generate_btn.state(['disabled']); self.save_btn.state(['disabled']); self.log('INFO',f'로컬 AI 생성 시작: {model}')
        def worker():
            try:self.results.put(('ok',meta,detailed_ollama(b,channel,topic,goal,model,options) if detailed else ollama_plan(b,channel,topic,goal,model)))
            except Exception as e:self.results.put(('error',meta,str(e)))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        if self.closing:return
        try:
            kind,meta,data=self.results.get_nowait(); self.busy=False; self.generate_btn.state(['!disabled']); self.save_btn.state(['!disabled'])
            if kind=='ok': self.set_draft(meta,data)
            else:self.log('ERROR','Ollama 생성 실패: '+data); messagebox.showerror('AI 연결 오류','Ollama 실행 및 모델 설치를 확인하세요. 무료 템플릿도 이용할 수 있습니다.\n'+data,parent=self)
        except queue.Empty:pass
        finally:
            try:
                self.poll_audio(); self.poll_video()
            finally:self.poll_id=self.after(150,self.poll)
    def set_draft(self,meta,content):
        self.draft=meta; self.preview.delete('1.0','end'); self.preview.insert('1.0',content); self.draft_info.set(f'생성된 초안: {meta[1]} / {meta[2]} / {meta[4]} (생성 당시 설정으로 저장)'); self.log('INFO','콘텐츠 초안 생성 완료')
    def save_draft(self):
        if not self.draft:raise ValueError('먼저 초안을 생성하세요.')
        bid,ch,topic,goal,engine=self.draft; pid=self.store.save_plan(bid,ch,topic,goal,self.preview.get('1.0','end-1c'),engine); self.draft=None; self.draft_info.set(f'기획 #{pid} 저장 완료. 수정은 기획 보관함에서 가능합니다.'); self.refresh(); self.log('INFO',f'기획 #{pid} 저장 완료')
    def build_archive(self):
        f=self.pages['기획 보관함']; self.archive=self.tree(f,('brand','channel','topic','status','engine'),('브랜드','채널','주제','상태','생성 방식'),(115,135,260,100,110)); self.archive.bind('<<TreeviewSelect>>',self.pick_plan); row=ttk.Frame(f); row.pack(fill='x',pady=5); self.review=tk.StringVar(value='검토 대기'); ttk.Combobox(row,textvariable=self.review,values=('검토 대기','검토 완료'),state='readonly',width=12).pack(side='left'); self.button(row,'변경 저장',self.update_plan,side='left',padx=5); self.button(row,'복사',lambda:self.copy(self.arch_text),side='left'); self.button(row,'TXT 내보내기',lambda:self.export(self.arch_text),side='left',padx=5); self.arch_text=self.text_area(f,10)
    def pick_plan(self,event=None):
        sel=self.archive.selection()
        if not sel:return
        self.selected_plan=int(sel[0]); p=next((x for x in self.store.plans() if x['id']==self.selected_plan),None)
        if p:self.review.set(p['status']); self.arch_text.delete('1.0','end'); self.arch_text.insert('1.0',p['content'])
    def update_plan(self):
        if not self.selected_plan:raise ValueError('기획을 선택하세요.')
        pid=self.selected_plan; self.store.update_plan(pid,self.arch_text.get('1.0','end-1c'),self.review.get()); self.refresh(); self.archive.selection_set(str(pid)); self.pick_plan(); self.log('INFO',f'기획 #{pid} 변경 저장')
    def copy(self,t):
        text=t.get('1.0','end-1c'); self.clipboard_clear(); self.clipboard_append(text); self.log('INFO','클립보드 복사 완료')
    def export(self,t):
        content=t.get('1.0','end-1c').strip()
        if not content:raise ValueError('내보낼 내용이 없습니다.')
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.txt',filetypes=[('텍스트','*.txt')],initialfile='marketing_plan.txt')
        if path:Path(path).write_text(content,encoding='utf-8-sig'); self.log('INFO',f'TXT 저장: {path}')
    def build_logs(self):
        f=self.pages['시스템 로그']; self.button(f,'새로고침',self.refresh_logs,anchor='w'); self.log_text=self.text_area(f,20); self.log_text.configure(state='disabled')
    def refresh_logs(self):
        self.log_text.configure(state='normal'); self.log_text.delete('1.0','end'); self.log_text.insert('1.0','\n'.join(f"{r['created']} [{r['level']}] {r['message']}" for r in self.store.logs())); self.log_text.see('end'); self.log_text.configure(state='disabled')
    def refresh(self):
        brands=self.store.brands(); self.fill(self.brand_tree,brands,('name','website')); names=[b['name'] for b in brands]; self.brand_combo.configure(values=names)
        if self.pbrand.get() not in names:self.pbrand.set(names[0] if names else '')
        self.fill(self.archive,self.store.plans(),('brand','channel','topic','status','engine'))
        for v,n in zip(self.metrics,self.store.counts()):v.set(str(n))
        self.refresh_logs(); self.refresh_strategy_ui(names); self.refresh_images(names); self.refresh_audio(names); self.refresh_video(names); self.refresh_posts(names); self.refresh_youtube(names)
    def close(self):
        if self.yt_busy:
            messagebox.showinfo("작업 중","YouTube 작업이 끝난 후 종료하세요.",parent=self);return
        if self.video_busy:
            messagebox.showinfo('제작 중','영상 제작이 끝난 후 종료하세요.',parent=self);return
        if self.audio_busy:
            messagebox.showinfo('제작 중','음성 제작이 끝난 후 종료하세요.',parent=self);return
        if self.busy and not messagebox.askyesno('종료','AI 생성 중입니다. 종료하시겠습니까?',parent=self):return
        self.stop_audio(); self.closing=True; self.after_cancel(self.poll_id); self.after_cancel(self.yt_poll_id); self.destroy()

if __name__=='__main__':
    App().mainloop()
