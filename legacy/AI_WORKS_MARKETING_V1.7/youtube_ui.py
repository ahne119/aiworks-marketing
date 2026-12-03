import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import threading,queue,webbrowser,json
from pathlib import Path
from youtube_api import authenticate,channel_info,payload,upload,WARNING
class YouTubeUI:
    def build_youtube(self):
        f=self.pages['YouTube'];self.yt_busy=False;self.yt_sessions={};self.yt_queue=queue.Queue();self.yt_brand=tk.StringVar();self.yt_account=tk.StringVar(value='미연결');self.yt_progress=tk.IntVar();self.yt_title=tk.StringVar();self.yt_tags=tk.StringVar();self.yt_path=tk.StringVar();self.yt_privacy=tk.StringVar(value='private');self.yt_kids=tk.StringVar(value='미선택');self.yt_synthetic=tk.StringVar(value='미선택');self.yt_rights=tk.BooleanVar()
        row=ttk.Frame(f);row.pack(fill='x');self.yt_combo=ttk.Combobox(row,textvariable=self.yt_brand,state='readonly',width=22);self.yt_combo.pack(side='left');self.yt_combo.bind('<<ComboboxSelected>>',lambda e:self.safe(self.yt_switch));self.button(row,'Google OAuth 로그인',self.yt_login,side='left');self.button(row,'연결 해제 / 기록 삭제',self.yt_disconnect,side='left');ttk.Label(row,textvariable=self.yt_account).pack(side='left',padx=8)
        row=ttk.Frame(f);row.pack(fill='x');self.button(row,'현재 SNS 게시물 가져오기',self.yt_import,side='left');self.button(row,'MP4 선택',self.yt_file,side='left');ttk.Entry(row,textvariable=self.yt_path).pack(side='left',fill='x',expand=True)
        self.field(f,'제목',self.yt_title);self.field(f,'태그 (공백 구분)',self.yt_tags);ttk.Label(f,text='설명 (해시태그 및 링크 포함, 직접 수정 가능)').pack(anchor='w');self.yt_desc=self.text_area(f,4)
        row=ttk.Frame(f);row.pack(fill='x');
        for label,var,vals in [('공개 범위',self.yt_privacy,('private','unlisted','public')),('아동용',self.yt_kids,('미선택','예','아니요')),('공개 대상 합성 콘텐츠',self.yt_synthetic,('미선택','예','아니요'))]:
            ttk.Label(row,text=label).pack(side='left');ttk.Combobox(row,textvariable=var,values=vals,state='readonly',width=12).pack(side='left',padx=4)
        ttk.Checkbutton(f,text='저작권·음성 사용권·개인정보 및 YouTube 정책 확인 완료',variable=self.yt_rights).pack(anchor='w');ttk.Label(f,text=WARNING,wraplength=1000).pack(anchor='w')
        row=ttk.Frame(f);row.pack(fill='x');self.button(row,'서비스 약관',lambda:webbrowser.open('https://www.youtube.com/t/terms'),side='left');self.button(row,'개인정보 안내',self.yt_privacy_notice,side='left');self.button(row,'최종 승인 후 업로드',self.yt_upload,side='left');self.button(row,'선택 영상 통계 수집',self.yt_stats,side='left');self.button(row,'영상 열기',self.yt_open,side='left');self.button(row,'YouTube Studio',lambda:webbrowser.open('https://studio.youtube.com/'),side='left');ttk.Progressbar(f,variable=self.yt_progress,maximum=100).pack(fill='x')
        self.yt_tree=self.tree(f,('title','privacy','status','video_id','views','likes'),('제목','공개 범위','상태','영상 ID','조회수','좋아요'),(200,85,120,120,70,70));self.yt_tree.configure(height=4);self.yt_poll_id=self.after(150,self.yt_poll)
    def yt_privacy_notice(self):
        messagebox.showinfo('개인정보 안내','OAuth 토큰은 실행 중 메모리에만 보관합니다. 채널 ID·이름, 업로드 기록 및 통계는 로컬 DB에 저장됩니다. 연결 해제로 로컬 기록을 삭제할 수 있습니다. Google 계정에서 접근 권한을 철회할 수 있습니다. 외부 서버로 별도 전송하지 않습니다.',parent=self);webbrowser.open('https://policies.google.com/privacy')
    def yt_bid(self):
        return next(b['id'] for b in self.store.brands() if b['name']==self.yt_brand.get())
    def refresh_youtube(self,names):
        self.yt_combo.configure(values=names)
        if self.yt_brand.get() not in names:self.yt_brand.set(names[0] if names else '')
        self.yt_refresh()
    def yt_switch(self):
        self.yt_title.set('');self.yt_tags.set('');self.yt_path.set('');self.yt_desc.delete('1.0','end');self.yt_rights.set(False);self.yt_privacy.set('private');self.yt_kids.set('미선택');self.yt_synthetic.set('미선택');self.yt_refresh()
    def yt_refresh(self):
        if not self.yt_brand.get():return
        bid=self.yt_bid();a=self.store.account(bid);self.yt_account.set((a['channel_name']+' / '+('인증됨' if bid in self.yt_sessions else '재로그인 필요')) if a else '미연결');self.store.expire_stats();self.fill(self.yt_tree,self.store.history(bid),('title','privacy','status','video_id','views','likes'))
    def yt_job(self,fn,done):
        if self.yt_busy:raise ValueError('현재 작업이 끝난 후 진행하세요.')
        self.yt_busy=True;self.yt_combo.configure(state='disabled');self.yt_progress.set(0)
        def work():
            try:self.yt_queue.put(('done',done,fn()))
            except Exception as e:self.yt_queue.put(('error',None,type(e).__name__+' : 작업 실패. 계정 권한, 네트워크, API 할당량 및 YouTube Studio를 확인하세요.'))
        threading.Thread(target=work,daemon=True).start()
    def yt_poll(self):
        try:
            while True:
                kind,fn,value=self.yt_queue.get_nowait()
                if kind=='progress':self.yt_progress.set(value);continue
                self.yt_busy=False;self.yt_combo.configure(state='readonly')
                if kind=='done':self.safe(lambda:fn(value))
                else:self.log('ERROR',value);messagebox.showerror('YouTube',value,parent=self)
                self.yt_refresh()
        except queue.Empty:pass
        self.yt_poll_id=self.after(150,self.yt_poll)
    def yt_login(self):
        if self.yt_busy:return
        bid=self.yt_bid();p=filedialog.askopenfilename(filetypes=[('OAuth JSON','*.json')],parent=self)
        if not p:return
        def work():
            service,cred=authenticate(p);return service,cred,channel_info(service)
        def done(r):
            service,cred,ch=r;old=self.store.account(bid)
            if old and old['channel_id']!=ch['id']:raise ValueError('다른 채널입니다. 기존 연결을 먼저 해제하세요.')
            if not messagebox.askyesno('채널 연결',f"{ch['snippet']['title']} ({ch['id']}) 채널을 연결할까요?",parent=self):return
            self.store.link(bid,ch);self.yt_sessions[bid]=(service,cred);self.log('INFO','YouTube 채널 연결 완료')
        self.yt_job(work,done)
    def yt_disconnect(self):
        if self.yt_busy:return
        bid=self.yt_bid()
        if messagebox.askyesno('연결 해제','이 브랜드의 로컬 YouTube 연결 및 기록을 삭제합니다. 실제 영상은 삭제하지 않습니다. Google 계정에서 권한을 철회하세요.',parent=self):
            self.yt_sessions.pop(bid,None);self.store.unlink(bid);self.yt_refresh();webbrowser.open('https://myaccount.google.com/permissions')
    def yt_file(self):
        p=filedialog.askopenfilename(filetypes=[('MP4','*.mp4')],parent=self)
        if p:self.yt_path.set(p);self.yt_rights.set(False)
    def yt_import(self):
        if self.yt_busy:return
        if self.post_channel.get()!='YouTube Shorts':raise ValueError('SNS 게시물에서 YouTube Shorts를 선택하세요.')
        self.yt_brand.set(self.post_brand.get());self.yt_switch();p=self.post_data();self.yt_title.set(p['title']);self.yt_tags.set(p['tags']);self.yt_path.set(p['video']);self.yt_desc.insert('1.0','\n\n'.join(dict.fromkeys(x for x in (p['body'],p['description'],p['tags'],p['url']) if x)))
    def yt_upload(self):
        if self.yt_busy:return
        bid=self.yt_bid();a=self.store.account(bid)
        if not a or bid not in self.yt_sessions:raise ValueError('먼저 Google OAuth 로그인하세요.')
        if not self.yt_rights.get() or '미선택' in (self.yt_kids.get(),self.yt_synthetic.get()):raise ValueError('권리 확인 및 아동용/합성 콘텐츠 설정을 완료하세요.')
        p=Path(self.yt_path.get());body=payload(self.yt_title.get(),self.yt_desc.get('1.0','end-1c'),self.yt_tags.get(),self.yt_privacy.get(),self.yt_kids.get()=='예',self.yt_synthetic.get()=='예')
        if not p.is_file() or p.suffix.lower()!='.mp4':raise ValueError('MP4 파일을 선택하세요.')
        if not messagebox.askyesno('최종 업로드 승인',f"채널: {a['channel_name']}\n파일: {p}\n공개: {body['status']}\n제목: {body['snippet']['title']}\n설명: {body['snippet']['description']}\n태그: {body['snippet']['tags']}\n\n{WARNING}\n실제로 업로드하시겠습니까?",parent=self):return
        self.yt_rights.set(False);service=self.yt_sessions[bid][0];cid=a['channel_id'];rid=self.store.begin_upload(bid,cid,body['snippet']['title'],body['status']['privacyStatus'])
        def work():
            try:
                if channel_info(service)['id']!=cid:raise ValueError('채널 불일치')
                r=upload(service,p,body,lambda n:self.yt_queue.put(('progress',None,n)));self.store.finish_upload(rid,r['id'],r.get('status',{}).get('privacyStatus',body['status']['privacyStatus']),'업로드 접수');return r['id']
            except Exception:
                self.store.finish_upload(rid,None,body['status']['privacyStatus'],'미확인 / Studio 확인');raise
        self.yt_job(work,lambda vid:self.log('INFO','YouTube 업로드 접수 완료 (영상 ID는 기록에서 확인)'))
    def yt_stats(self):
        if self.yt_busy:return
        bid=self.yt_bid();s=self.yt_tree.selection()
        if not s or bid not in self.yt_sessions:raise ValueError('로그인 후 업로드 기록을 선택하세요.')
        r=next(r for r in self.store.history(bid) if str(r['id'])==s[0]);service=self.yt_sessions[bid][0]
        if not r['video_id']:raise ValueError('영상 ID가 없습니다.')
        def work():
            if channel_info(service)['id']!=r['channel_id']:raise ValueError('채널 불일치')
            items=service.videos().list(part='statistics,status,snippet',id=r['video_id']).execute().get('items',[])
            if not items or items[0]['snippet']['channelId']!=r['channel_id']:raise ValueError('영상 확인 실패')
            self.store.stats(r['id'],items[0]['statistics']);self.store.finish_upload(r['id'],r['video_id'],items[0]['status']['privacyStatus'],items[0]['status'].get('uploadStatus','확인'));return None
        self.yt_job(work,lambda _:self.log('INFO','YouTube 통계 갱신 완료'))

    def yt_open(self):
        sel=self.yt_tree.selection()
        if not sel:raise ValueError('영상 기록을 선택하세요.')
        r=next(r for r in self.store.history(self.yt_bid()) if str(r['id'])==sel[0])
        if not r['video_id']:raise ValueError('영상 ID가 없습니다.')
        webbrowser.open('https://www.youtube.com/watch?v='+r['video_id'])
