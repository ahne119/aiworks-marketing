import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, timedelta
import csv
from core import CHANNELS
from strategy import STATES

def csv_safe(value):
    value=str(value)
    return "'"+value if value.lstrip().startswith(('=','+','-','@')) else value

class StrategyUI:
    def build_strategy(self):
        f=self.pages['마케팅 전략']; self.sb=tk.StringVar(); self.sg=tk.StringVar(); self.sk=tk.StringVar()
        ttk.Label(f,text='브랜드별 마케팅 전략').pack(anchor='w'); self.sc=ttk.Combobox(f,textvariable=self.sb,state='readonly'); self.sc.pack(fill='x'); self.sc.bind('<<ComboboxSelected>>',lambda e:self.load_strategy())
        self.field(f,'마케팅 목표',self.sg); self.field(f,'측정 KPI (예: 조회수, 방문자, 문의)',self.sk)
        ttk.Label(f,text='콘텐츠 주제 (한 줄에 하나)').pack(anchor='w'); self.sp=self.text_area(f,8)
        r=ttk.Frame(f); r.pack(fill='x'); self.button(r,'추천 전략 초안',self.suggest_strategy,side='left'); self.button(r,'전략 저장',self.save_strategy_ui,side='left',padx=5); self.button(r,'저장된 전략 불러오기',self.load_strategy,side='left')
    def brand_id(self,name):
        b=next((x for x in self.store.brands() if x['name']==name),None)
        if not b:raise ValueError('브랜드를 선택하세요.')
        return b['id']
    def load_strategy(self):
        self.sg.set(''); self.sk.set(''); self.sp.delete('1.0','end')
        if not self.sb.get():return
        s=self.store.strategy(self.brand_id(self.sb.get()))
        if s:self.sg.set(s['goal']); self.sk.set(s['kpi']); self.sp.insert('1.0',s['pillars'])
    def suggest_strategy(self):
        self.brand_id(self.sb.get()); self.sg.set('브랜드 인지도 및 정보 이해 향상'); self.sk.set('조회수, 시청 지속 시간, 홈페이지 방문')
        topics=['경기 통계 읽는 방법','팀별 경기 기록 이해하기','데이터 시각화 소개','스포츠 분석에서 불확실성 이해','서비스 화면 사용법','통계 용어 설명','주간 데이터 학습 정리'] if self.sb.get()=='AI PICKSTER' else ['브랜드 소개','상품 사용법','자주 묻는 질문','서비스 이용 안내','고객에게 유용한 정보','제품 특징 설명','주간 정보 정리']
        self.sp.delete('1.0','end'); self.sp.insert('1.0','\n'.join(topics)); self.log('INFO','규칙 기반 전략 초안 생성')
    def save_strategy_ui(self):
        self.store.save_strategy(self.brand_id(self.sb.get()),self.sg.get(),self.sp.get('1.0','end-1c'),self.sk.get()); self.log('INFO','마케팅 전략 저장: '+self.sb.get())
    def build_calendar(self):
        f=self.pages['콘텐츠 일정']; self.cb=tk.StringVar(); self.cs=tk.StringVar(value=date.today().isoformat()); self.cd=tk.StringVar(value='7'); self.cf=tk.StringVar(value='3'); self.ct=tk.StringVar(value='18:00'); self.eid=None
        r=ttk.Frame(f); r.pack(fill='x')
        for i,(label,var,values) in enumerate([('브랜드',self.cb,()),('시작일 YYYY-MM-DD',self.cs,None),('기간(일)',self.cd,('7','30')),('주간 발행일 수',self.cf,tuple(map(str,range(1,8)))),('시간',self.ct,None)]):
            ttk.Label(r,text=label).grid(row=0,column=i,sticky='w'); w=ttk.Entry(r,textvariable=var,width=13) if values is None else ttk.Combobox(r,textvariable=var,values=values,state='readonly',width=15); w.grid(row=1,column=i,sticky='ew',padx=3); r.columnconfigure(i,weight=1)
            if i==0:self.cc=w; w.bind('<<ComboboxSelected>>',lambda e:self.safe(self.change_calendar_brand))
        r=ttk.Frame(f); r.pack(fill='x'); self.cv=[]
        for i,ch in enumerate(CHANNELS):
            v=tk.BooleanVar(value=i<2); self.cv.append(v); ttk.Checkbutton(r,text=ch,variable=v).pack(side='left')
        r=ttk.Frame(f); r.pack(fill='x'); self.button(r,'일정 자동 생성',self.generate_schedule,side='left'); self.button(r,'조회',self.refresh_calendar,side='left'); self.button(r,'CSV 내보내기',self.export_calendar,side='left')
        self.cal_tree=self.tree(f,('day','time','channel','topic','status'),('날짜','시간','채널','주제','상태'),(100,65,130,240,90)); self.cal_tree.bind('<<TreeviewSelect>>',self.pick_event)
        self.ed=tk.StringVar(value=date.today().isoformat()); self.et=tk.StringVar(value='18:00'); self.ec=tk.StringVar(value=CHANNELS[0]); self.ep=tk.StringVar(); self.eg=tk.StringVar(); self.es=tk.StringVar(value=STATES[0]); r=ttk.Frame(f); r.pack(fill='x')
        for i,(label,var,vals) in enumerate([('날짜',self.ed,None),('시간',self.et,None),('채널',self.ec,CHANNELS),('상태',self.es,STATES)]):
            ttk.Label(r,text=label).grid(row=0,column=i); w=ttk.Entry(r,textvariable=var,width=14) if vals is None else ttk.Combobox(r,textvariable=var,values=vals,state='readonly',width=15); w.grid(row=1,column=i,sticky='ew'); r.columnconfigure(i,weight=1)
        self.field(f,'주제',self.ep); self.field(f,'목표',self.eg); r=ttk.Frame(f); r.pack(fill='x'); self.button(r,'신규',self.clear_event,side='left'); self.button(r,'저장',self.save_event_ui,side='left'); self.button(r,'삭제',self.delete_event_ui,side='left'); self.button(r,'콘텐츠 기획으로 보내기',self.send_event,side='left'); ttk.Label(r,text='발행 상태는 수동 기록입니다.').pack(side='right')
    def change_calendar_brand(self):self.clear_event(); self.refresh_calendar()
    def calendar_rows(self):
        a=date.fromisoformat(self.cs.get()); return self.store.calendar(self.brand_id(self.cb.get()),a.isoformat(),(a+timedelta(days=int(self.cd.get())-1)).isoformat())
    def refresh_calendar(self):
        if not self.cb.get():self.fill(self.cal_tree,[],()); return
        rows=self.calendar_rows(); selected=self.eid
        self.fill(self.cal_tree,rows,('day','time','channel','topic','status'))
        if selected is not None and str(selected) in self.cal_tree.get_children():self.cal_tree.selection_set(str(selected))
        elif selected is not None:self.clear_event()
    def generate_schedule(self):
        bid=self.brand_id(self.cb.get())
        if not self.store.strategy(bid):
            if messagebox.askyesno('전략 필요','저장된 전략이 없습니다. 마케팅 전략 탭에서 추천 초안을 확인하고 저장하시겠습니까?',parent=self):
                self.sb.set(self.cb.get()); self.load_strategy(); self.suggest_strategy(); self.tabs.select(self.pages['마케팅 전략'])
            return
        n=self.store.generate_calendar(self.brand_id(self.cb.get()),self.cs.get(),int(self.cd.get()),[ch for ch,v in zip(CHANNELS,self.cv) if v.get()],int(self.cf.get()),self.ct.get()); self.refresh_calendar(); self.log('INFO',f'일정 {n}건 생성 (중복 제외)')
    def clear_event(self):
        self.eid=None; self.cal_tree.selection_remove(*self.cal_tree.selection()); self.ed.set(self.cs.get()); self.et.set(self.ct.get()); self.ep.set(''); self.eg.set(''); self.es.set(STATES[0])
    def pick_event(self,event=None):
        sel=self.cal_tree.selection()
        if not sel:return
        r=self.store.query('SELECT * FROM calendar WHERE id=?',(int(sel[0]),))[0]; self.eid=r['id']
        for v,k in [(self.ed,'day'),(self.et,'time'),(self.ec,'channel'),(self.ep,'topic'),(self.eg,'goal'),(self.es,'status')]:v.set(r[k])
    def save_event_ui(self):
        self.store.save_event(self.brand_id(self.cb.get()),self.ed.get(),self.et.get(),self.ec.get(),self.ep.get(),self.eg.get(),self.es.get(),self.eid); self.clear_event(); self.refresh_calendar(); self.log('INFO','일정 저장 완료')
    def delete_event_ui(self):
        if self.eid is None:raise ValueError('일정을 선택하세요.')
        if messagebox.askyesno('삭제','선택한 일정을 삭제할까요?',parent=self):self.store.delete_event(self.eid); self.clear_event(); self.refresh_calendar(); self.log('INFO','일정 삭제 완료')
    def send_event(self):
        if self.eid is None:raise ValueError('일정을 선택하세요.')
        if self.busy:raise ValueError('AI 생성이 끝난 후 다시 시도하세요.')
        self.pbrand.set(self.cb.get()); self.channel.set(self.ec.get()); self.topic.set(self.ep.get()); self.goal.set(self.eg.get()); self.tabs.select(self.pages['콘텐츠 기획']); self.log('INFO','일정 정보를 콘텐츠 기획에 전달 (초안 생성 버튼을 누르세요)')
    def export_calendar(self):
        rows=self.calendar_rows(); path=filedialog.asksaveasfilename(parent=self,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if path:
            with open(path,'w',encoding='utf-8-sig',newline='') as f:
                w=csv.writer(f); w.writerow(['날짜','시간','채널','주제','목표','상태']); w.writerows([[csv_safe(r[k]) for k in ('day','time','channel','topic','goal','status')] for r in rows])
            self.log('INFO','일정 CSV 저장 완료')
    def refresh_strategy_ui(self,names):
        for combo,var in [(self.sc,self.sb),(self.cc,self.cb)]:
            combo.configure(values=names)
            if var.get() not in names:
                var.set(names[0] if names else '')
                if var is self.sb:self.load_strategy()
                else:self.clear_event()
        try:self.refresh_calendar()
        except ValueError:self.status.set('콘텐츠 일정의 날짜 또는 기간을 확인하세요.')
