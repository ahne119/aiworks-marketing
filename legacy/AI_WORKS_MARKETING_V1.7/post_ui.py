import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
import json
from core import CHANNELS
from posts import FIELDS,make_post,tracking_url,preview,export_package

class PostUI:
    def build_posts(self):
        f=self.pages['SNS 게시물']; self.post_brand=tk.StringVar();self.post_channel=tk.StringVar(value=CHANNELS[0]);self.post_topic=tk.StringVar();self.post_site=tk.StringVar();self.post_source='';self.post_vars={k:tk.StringVar() for k in FIELDS if k not in ('body','description')};self.post_vars['campaign'].set('brand_awareness')
        row=ttk.Frame(f);row.pack(fill='x');ttk.Label(row,text='브랜드').pack(side='left');self.post_combo=ttk.Combobox(row,textvariable=self.post_brand,state='readonly',width=20);self.post_combo.pack(side='left',padx=4);self.post_combo.bind('<<ComboboxSelected>>',lambda e:self.safe(self.post_reset));ttk.Label(row,text='채널').pack(side='left');ttk.Combobox(row,textvariable=self.post_channel,values=CHANNELS,state='readonly',width=19).pack(side='left');self.button(row,'현재 초안',lambda:self.post_import(False),side='left',padx=3);self.button(row,'보관함 기획',lambda:self.post_import(True),side='left')
        row=ttk.Frame(f);row.pack(fill='x');ttk.Label(row,text='주제').pack(side='left');ttk.Entry(row,textvariable=self.post_topic).pack(side='left',fill='x',expand=True,padx=4);self.button(row,'게시물 자동 생성',self.post_generate,side='left')
        row=ttk.Frame(f);row.pack(fill='x');ttk.Label(row,text='원본 URL').pack(side='left');ttk.Entry(row,textvariable=self.post_site).pack(side='left',fill='x',expand=True,padx=4);ttk.Label(row,text='캠페인').pack(side='left');ttk.Entry(row,textvariable=self.post_vars['campaign'],width=18).pack(side='left');self.button(row,'UTM 생성',self.post_link,side='left')
        pane=ttk.Panedwindow(f,orient='horizontal');pane.pack(fill='both',expand=True);left=ttk.Frame(pane);right=ttk.Frame(pane);pane.add(left,weight=3);pane.add(right,weight=2)
        for k,label in [('title','제목'),('keyword','SEO 키워드'),('tags','해시태그'),('url','UTM 링크')]:
            ttk.Label(left,text=label).pack(anchor='w');ttk.Entry(left,textvariable=self.post_vars[k]).pack(fill='x')
        self.post_texts={}
        for k,label in [('body','본문'),('description','설명')]:
            ttk.Label(left,text=label).pack(anchor='w');self.post_texts[k]=self.text_area(left,3)
        for k,label in [('thumbnail','썸네일'),('video','MP4 영상')]:
            row=ttk.Frame(left);row.pack(fill='x');ttk.Label(row,text=label,width=8).pack(side='left');ttk.Entry(row,textvariable=self.post_vars[k]).pack(side='left',fill='x',expand=True);self.button(row,'선택',lambda k=k:self.post_asset(k),side='left');self.button(row,'기록',lambda k=k:self.post_recent(k),side='left')
        ttk.Label(right,text='게시물 미리보기 (수동 발행용)').pack(anchor='w');self.post_preview=self.text_area(right,6);self.post_preview.configure(state='disabled')
        self.post_history_tree=self.tree(right,('channel','topic','created'),('채널','주제','제작일'),(95,135,100));self.post_history_tree.configure(height=3);self.button(right,'선택 기록 불러오기',self.post_load,anchor='w')
        row=ttk.Frame(f);row.pack(fill='x');self.button(row,'미리보기 갱신',self.post_show,side='left');self.button(row,'전체 복사',self.post_copy,side='left');self.button(row,'본문 복사',lambda:self.post_clip(self.post_data()['body']),side='left');self.button(row,'기록 저장',self.post_save,side='left');self.button(row,'TXT 저장',self.post_txt,side='left');self.button(row,'ZIP 내보내기',self.post_zip,side='left')
        ttk.Label(f,text='규칙 기반 초안 · 실제 게시 아님 · SEO 순위 보장 없음 · UTM은 분석 도구 설정 필요 · 공개 전 소재 권리 확인',wraplength=1000).pack(anchor='w')
    def post_brand_row(self):
        b=next((b for b in self.store.brands() if b['name']==self.post_brand.get()),None)
        if not b:raise ValueError('브랜드를 선택하세요.')
        return b
    def refresh_posts(self,names):
        self.post_combo.configure(values=names)
        if self.post_brand.get() not in names:
            self.post_brand.set(names[0] if names else '');self.post_reset()
        else:self.post_history_refresh()
    def post_reset(self):
        self.post_source='';self.post_topic.set('');self.post_site.set(self.post_brand_row()['website'] if self.post_brand.get() else '');self.post_set({k:('brand_awareness' if k=='campaign' else '') for k in FIELDS});self.post_history_refresh()
    def post_history_refresh(self):self.fill(self.post_history_tree,self.store.post_history(self.post_brand_row()['id']) if self.post_brand.get() else [],('channel','topic','created'))
    def post_data(self):return {**{k:v.get() for k,v in self.post_vars.items()},**{k:v.get('1.0','end-1c') for k,v in self.post_texts.items()}}
    def post_set(self,p):
        for k,v in self.post_vars.items():v.set(p.get(k,''))
        for k,t in self.post_texts.items():t.delete('1.0','end');t.insert('1.0',p.get(k,''))
        self.post_show()
    def post_import(self,saved):
        if not saved and self.draft:bid,ch,topic,*_=self.draft;content=self.preview.get('1.0','end-1c')
        else:
            plans=self.store.plans();p=next((p for p in plans if p['id']==self.selected_plan),None) if saved else None
            if not p:raise ValueError('콘텐츠 기획에서 초안을 생성하거나 기획 보관함에서 저장한 기획을 선택하세요.')
            bid,ch,topic,content=p['brand_id'],p['channel'],p['topic'],p['content']
        self.post_brand.set(next(b['name'] for b in self.store.brands() if b['id']==bid));self.post_reset();self.post_channel.set(ch);self.post_topic.set(topic);self.post_source=content;self.post_generate()
    def post_generate(self):
        p=make_post(self.post_brand_row(),self.post_channel.get(),self.post_topic.get(),self.post_source,self.post_vars['campaign'].get(),self.post_site.get());old=self.post_data();p.update({k:old[k] for k in ('thumbnail','video')});self.post_set(p);self.log('INFO','SNS 게시물 초안 생성 완료')
    def post_link(self):self.post_vars['url'].set(tracking_url(self.post_site.get(),self.post_channel.get(),self.post_vars['campaign'].get(),self.post_topic.get()));self.post_show()
    def post_show(self):
        self.post_preview.configure(state='normal');self.post_preview.delete('1.0','end');self.post_preview.insert('1.0',preview(self.post_channel.get(),self.post_data()));self.post_preview.configure(state='disabled')
    def post_clip(self,text):self.clipboard_clear();self.clipboard_append(text);self.status.set('복사 완료')
    def post_copy(self):self.post_clip(preview(self.post_channel.get(),self.post_data()))
    def post_asset(self,k):
        p=filedialog.askopenfilename(parent=self,filetypes=[('지원 파일','*.mp4' if k=='video' else '*.png *.jpg *.jpeg *.webp')]);
        if p:self.post_vars[k].set(p);self.post_show()
    def post_recent(self,k):
        bid=self.post_brand_row()['id'];rows=self.store.video_history(bid) if k=='video' else self.store.image_history(bid);rows=[r for r in rows if Path(r['path']).is_file()]
        if not rows:raise ValueError('저장된 파일이 없습니다. 파일 선택을 이용하세요.')
        w=tk.Toplevel(self);w.title('브랜드 제작 기록 선택');w.geometry('750x350');lst=tk.Listbox(w);lst.pack(fill='both',expand=True)
        for r in rows:lst.insert('end',f"{r.get('topic',r.get('headline',''))} | {r['path']}")
        def choose():
            s=lst.curselection()
            if s:self.post_vars[k].set(rows[s[0]]['path']);self.post_show();w.destroy()
        self.button(w,'선택 적용',choose,anchor='e')
    def post_save(self):self.store.save_post(self.post_brand_row()['id'],self.post_channel.get(),self.post_topic.get(),self.post_data());self.post_history_refresh();self.log('INFO','SNS 게시물 기록 저장 완료')
    def post_load(self):
        s=self.post_history_tree.selection()
        if not s:raise ValueError('기록을 선택하세요.')
        r=next(r for r in self.store.post_history(self.post_brand_row()['id']) if str(r['id'])==s[0]);self.post_source='';self.post_topic.set(r['topic']);self.post_channel.set(r['channel']);self.post_set(json.loads(r['payload']))
    def post_txt(self):
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.txt',filetypes=[('텍스트','*.txt')]);
        if path:Path(path).write_text(preview(self.post_channel.get(),self.post_data()),encoding='utf-8-sig');self.log('INFO','게시물 TXT 저장 완료')
    def post_zip(self):
        if not messagebox.askyesno('내보내기','사실·소재 사용권·정책을 확인했습니까? 실제 게시가 아닌 파일 내보내기입니다.',parent=self):return
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.zip',filetypes=[('ZIP','*.zip')]);
        if path:export_package(path,self.post_channel.get(),self.post_data());self.log('INFO','게시물 ZIP 내보내기 완료')
