import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from images import SIZES,PALETTES,pillow,render,save_image

class ImageUI:
    def build_images(self):
        f=self.pages['홍보 이미지']; left=ttk.Frame(f);left.pack(side='left',fill='both',expand=True,padx=(0,12)); right=ttk.Frame(f);right.pack(side='right',fill='both',expand=True)
        self.ib=tk.StringVar();self.ik=tk.StringVar(value=next(iter(SIZES)));self.ip=tk.StringVar(value=next(iter(PALETTES)));self.ih=tk.StringVar(value='스포츠 경기 데이터를 읽는 방법');self.isub=tk.StringVar(value='기록의 출처와 비교 기준을 확인하세요.');self.bg_path=None;self.current_image=None;self.image_meta=None
        for label,var,vals in [('브랜드',self.ib,()),('이미지 규격',self.ik,tuple(SIZES)),('디자인',self.ip,tuple(PALETTES))]:
            ttk.Label(left,text=label).pack(anchor='w');cb=ttk.Combobox(left,textvariable=var,values=vals,state='readonly');cb.pack(fill='x',pady=(0,5))
            if label=='브랜드':self.image_brand_combo=cb;cb.bind('<<ComboboxSelected>>',lambda e:self.refresh_image_history())
        self.field(left,'제목',self.ih);self.field(left,'보조 문구',self.isub)
        row=ttk.Frame(left);row.pack(fill='x',pady=5);self.button(row,'로고 등록',self.choose_logo,side='left');self.button(row,'로고 제거',self.clear_logo,side='left');self.logo_status=tk.StringVar();ttk.Label(left,textvariable=self.logo_status).pack(anchor='w')
        row=ttk.Frame(left);row.pack(fill='x');self.button(row,'배경 사진',self.choose_background,side='left');self.button(row,'배경 제거',self.clear_background,side='left');self.bg_status=tk.StringVar(value='기본 배경');ttk.Label(left,textvariable=self.bg_status,wraplength=300).pack(anchor='w')
        row=ttk.Frame(left);row.pack(fill='x',pady=5);self.button(row,'기획 가져오기',self.import_image_plan,side='left');self.button(row,'이미지 생성',self.generate_image,side='left')
        self.button(left,'PNG / JPG 저장',self.export_image,anchor='w');ttk.Label(left,text='저장 기록 (브랜드별)').pack(anchor='w',pady=(6,0));self.image_tree=self.tree(left,('kind','headline','path'),('규격','제목','파일 경로'),(100,130,180))
        self.image_tree.bind('<<Double-1>>',lambda e:self.safe(self.open_saved_image));self.image_preview=ttk.Label(right,text='이미지 생성 후 미리보기',anchor='center');self.image_preview.pack(fill='both',expand=True);ttk.Label(right,text='무료 디자인 합성 · 실제 발행 전 문구/저작권 검토',wraplength=420).pack()
    def image_brand(self):
        b=next((r for r in self.store.brands() if r['name']==self.ib.get()),None)
        if not b:raise ValueError('브랜드를 선택하세요.')
        return b
    def refresh_images(self,names):
        self.image_brand_combo.configure(values=names)
        if self.ib.get() not in names:self.ib.set(names[0] if names else '')
        self.refresh_image_history()
    def refresh_image_history(self):
        if not self.ib.get():self.image_tree.delete(*self.image_tree.get_children());self.logo_status.set('');return
        b=self.image_brand();self.logo_status.set('로고 등록됨' if self.store.logo(b['id']) else '로고 없음 (브랜드명 표시)');self.fill(self.image_tree,self.store.image_history(b['id']),('kind','headline','path'))
    def choose_logo(self):
        p=filedialog.askopenfilename(parent=self,filetypes=[('이미지','*.png *.jpg *.jpeg *.webp')]);
        if p:self.store.set_logo(self.image_brand()['id'],p);self.refresh_image_history();self.log('INFO','브랜드 로고 등록 완료')
    def clear_logo(self):
        self.store.remove_logo(self.image_brand()['id']);self.refresh_image_history();self.log('INFO','브랜드 로고 제거')
    def choose_background(self):
        p=filedialog.askopenfilename(parent=self,filetypes=[('이미지','*.png *.jpg *.jpeg *.webp')]);
        if p:self.bg_path=p;self.bg_status.set(Path(p).name)
    def clear_background(self):self.bg_path=None;self.bg_status.set('기본 배경')
    def import_image_plan(self):
        if self.draft:meta=self.draft
        else:
            p=next((r for r in self.store.plans() if r['id']==self.selected_plan),None)
            if not p:raise ValueError('초안을 생성하거나 기획 보관함에서 저장된 기획을 선택하세요.')
            meta=(p['brand_id'],p['channel'],p['topic'])
        bid=meta[0];b=next((r for r in self.store.brands() if r['id']==bid),None)
        if not b:raise ValueError('기획 브랜드가 존재하지 않습니다.')
        self.ib.set(b['name']);self.ih.set(meta[2]);self.isub.set('');self.ik.set('숏폼 세로 이미지' if meta[1] in ('YouTube Shorts','Instagram Reels','TikTok') else '인스타그램 정사각형');self.refresh_image_history()
    def show_image(self,im):
        from PIL import ImageTk
        thumb=im.copy();thumb.thumbnail((490,510));self.image_photo=ImageTk.PhotoImage(thumb,master=self);self.image_preview.configure(image=self.image_photo,text='')
    def generate_image(self):
        b=self.image_brand();im=render(b,self.ih.get(),self.isub.get(),self.ik.get(),self.ip.get(),self.store.logo(b['id']),self.bg_path);self.show_image(im);self.current_image=im;self.image_meta=(b['id'],self.ik.get(),self.ih.get());self.log('INFO',f'이미지 생성 완료: {im.width}×{im.height}')
    def export_image(self):
        if self.current_image is None:raise ValueError('먼저 이미지를 생성하세요.')
        if self.image_meta!=(self.image_brand()['id'],self.ik.get(),self.ih.get()):raise ValueError('설정이 변경되었습니다. 이미지를 다시 생성하세요.')
        p=filedialog.asksaveasfilename(parent=self,defaultextension='.png',filetypes=[('PNG','*.png'),('JPEG','*.jpg')],initialfile='marketing_image.png')
        if p:save_image(self.current_image,p);self.store.record_image(*self.image_meta,p);self.refresh_image_history();self.log('INFO',f'이미지 저장: {p}')
    def open_saved_image(self):
        sel=self.image_tree.selection()
        if not sel:return
        r=next(x for x in self.store.image_history(self.image_brand()['id']) if x['id']==int(sel[0]));Image,*_=pillow()
        with Image.open(r['path']) as im:self.show_image(im)
        self.current_image=None;self.image_meta=None
