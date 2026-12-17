import json
import queue
import subprocess
import threading
import time
from tkinter import filedialog, messagebox as msg
from core.scanner import DATA, TYPES
from core.analysis import analyze
from core.organizer import Log
from .style import *
from .dashboard import dashboard
from .lists import listing

PAGES=["대시보드","자동 분류","중복 파일","유사 파일","작업 기록","설정"]
NOTES=["분석 결과를 확인한 뒤 원하는 작업을 선택하세요.",
       "첫 열을 눌러 이동할 파일을 선택하세요. 동일한 이름은 번호를 붙여 저장합니다.",
       "SHA-256과 바이트 비교를 통과한 파일입니다. 첫 열에서 보존할 파일을 바꿀 수 있어요.",
       "복사·수정 표시를 뺀 이름 기준입니다. 내용이 다를 수 있으니 직접 확인하세요.",
       "최근 2,000건까지 표시합니다. 휴지통으로 보낸 파일은 Windows에서 복원하세요.",
       "설정을 저장하면 다음 분석부터 적용됩니다."]


class App(c.CTk):
    def __init__(self, data=DATA):
        c.set_appearance_mode("dark")
        super().__init__(fg_color=BG)
        self.title("FileFit   •   파일 정리")
        self.iconbitmap(str(ASSETS/"icon.ico"))
        self.after(300, lambda:self.iconbitmap(str(ASSETS/"icon.ico")))
        self.geometry("1120x750")
        self.minsize(950,630)
        if self.winfo_screenheight()/self._get_window_scaling()<800 or self.winfo_screenwidth()/self._get_window_scaling()<1140:
            self.after(150,lambda:self.state("zoomed"))
        self.protocol("WM_DELETE_WINDOW",self.close)
        self.log=Log(data)
        self.settings=data/"settings.json"
        self.opts={"recursive":False,"types":list(TYPES),"exclude":""}
        if self.settings.exists():
            try:
                self.opts.update(json.loads(self.settings.read_text("utf8")))
            except (ValueError,OSError,TypeError):
                pass
        c.set_appearance_mode("light" if self.opts.get("light") else "dark")
        self.ready=self.busy=False
        self.rootpath=None
        self.result=([],[],[],[],[])
        self.side=box(self,SIDE,0,width=194)
        self.side.pack(side="left",fill="y")
        self.side.pack_propagate(False)
        mark=c.CTkImage(Image.open(ASSETS/"mark.png"),size=(37,37))
        label(self.side,"  FileFit",24,WHITE,True,image=mark,compound="left").pack(anchor="w",padx=24,pady=(26,34))
        self.nav=[]
        for i,name in enumerate(PAGES):
            if i in (0,4):
                label(self.side,"파일 관리" if i==0 else "시스템",12,MUTED,True).pack(anchor="w",padx=26,pady=(0 if not i else 24,6))
            b=btn(self.side,"   "+name,lambda i=i:self.show(i),"transparent",158,image=icon(i),anchor="w",border_spacing=10)
            b.pack(fill="x",padx=14,pady=3)
            self.nav.append(b)
        label(self.side,"●  로컬 전용    v1.0",12,MINT).pack(side="bottom",anchor="w",padx=26,pady=22)
        main=box(self)
        main.pack(fill="both",expand=True,padx=28,pady=22)
        top=box(main)
        top.pack(fill="x")
        self.titletext=label(top,"",25,WHITE,True)
        self.titletext.pack(side="left")
        self.analyze_button=btn(top,"분석하기",self.start,BLUE)
        self.analyze_button.pack(side="right")
        self.pick=btn(top,"폴더 선택",self.choose)
        self.pick.pack(side="right",padx=9)
        self.pathtext=label(main,"폴더를 선택하면 자동으로 분석합니다.",13,LIGHT,cursor="hand2")
        self.pathtext.pack(anchor="w",pady=(7,0))
        self.pathtext.bind("<Button-1>",lambda e:self.choose() if not self.busy else None)
        self.note=label(main,"",13,MUTED)
        self.note.pack(anchor="w",pady=(0,12))
        self.area=None
        self.show(0)

    def reset(self):
        if self.area:
            self.area.destroy()
        self.area=box(self.note.master)
        self.area.pack(fill="both",expand=True)

    def close(self):
        if self.busy:
            msg.showinfo("작업 중","진행 중인 작업이 끝난 후 닫아 주세요.")
        else:
            self.destroy()

    def warn(self):
        msg.showinfo("분석 제외","숨김·연결 파일 또는 접근할 수 없는 항목 (최대 10건)\n\n"+"\n".join(self.result[4][:10]))

    def reveal(self,p):
        if p.exists():
            subprocess.Popen(["explorer.exe", "/select,", str(p)])
        else:
            msg.showinfo("위치 확인","이 위치에 파일이 없습니다.")

    def show(self,page):
        if self.busy:
            return
        if page in (1,2,3) and not self.ready:
            return self.choose(page)
        self.page=page
        self.titletext.configure(text=PAGES[page])
        self.note.configure(text=NOTES[page])
        for i,b in enumerate(self.nav):
            b.configure(fg_color=("#D6E5FF","#25385C") if i==page else "transparent",text_color=WHITE if i==page else MUTED)
        self.reset()
        if page==0:
            dashboard(self,self.area)
        elif page==5:
            self.preferences()
        else:
            listing(self,self.area,page)

    def preferences(self):
        body=c.CTkScrollableFrame(self.area,fg_color=CARD,corner_radius=14)
        body.pack(fill="both",expand=True)
        recursive=c.BooleanVar(value=self.opts["recursive"])
        c.CTkSwitch(body,text="하위 폴더 포함",variable=recursive,font=font(16,True),progress_color=BLUE).pack(anchor="w",padx=22,pady=(20,8))
        label(body,"켜면 하위 폴더의 파일도 기준 폴더의 유형별 폴더로 모입니다. 프로젝트 폴더에서는 주의하세요.",13,MUTED).pack(anchor="w",padx=22)
        label(body,"제외할 하위 폴더 이름",14,WHITE,True).pack(anchor="w",padx=22,pady=(18,4))
        exclude=c.CTkEntry(body,height=38,font=font(),fg_color=SIDE,border_color=SOFT,placeholder_text="쉼표로 구분   예) 과제, 보관함")
        exclude.pack(fill="x",padx=22)
        if self.opts["exclude"]:
            exclude.insert(0,self.opts["exclude"])
        label(body,"중복 파일 보존 우선 폴더 이름",14,WHITE,True).pack(anchor="w",padx=22,pady=(16,4))
        priority=c.CTkEntry(body,height=38,font=font(),fg_color=SIDE,border_color=SOFT,placeholder_text="예) 원본   ·   해당 폴더 안의 파일을 먼저 보존하도록 추천")
        priority.pack(fill="x",padx=22)
        if self.opts.get("priority"):
            priority.insert(0,self.opts["priority"])
        light=c.BooleanVar(value=self.opts.get("light",False))
        c.CTkSwitch(body,text="밝은 테마",variable=light,font=font(14,True),progress_color=BLUE).pack(anchor="w",padx=22,pady=(18,0))
        label(body,"자동 분류할 유형",14,WHITE,True).pack(anchor="w",padx=22,pady=(20,8))
        grid=box(body)
        grid.pack(anchor="w",padx=22)
        flags={}
        for i,name in enumerate(TYPES):
            flags[name]=c.BooleanVar(value=name in self.opts["types"])
            c.CTkCheckBox(grid,text=name,font=font(14),width=150,variable=flags[name],fg_color=BLUE).grid(row=i//4,column=i%4,sticky="w",pady=7)
        label(body,"설정과 이동 경로는 이 PC의 %LOCALAPPDATA%\\FileFit에 저장합니다.",13,MUTED).pack(anchor="w",padx=22,pady=(20,6))

        def save():
            self.opts=dict(recursive=recursive.get(),exclude=exclude.get(),priority=priority.get(),light=light.get(),types=[k for k,v in flags.items() if v.get()])
            self.settings.write_text(json.dumps(self.opts,ensure_ascii=False),"utf8")
            c.set_appearance_mode("light" if self.opts["light"] else "dark")
            if self.rootpath:
                self.start()
            else:
                self.show(0)
        btn(body,"저장 후 분석" if self.rootpath else "설정 저장",save,BLUE,125).pack(anchor="w",padx=22,pady=12)

    def choose(self,page=0):
        s=filedialog.askdirectory(title="정리할 폴더 선택",mustexist=True)
        if s:
            self.rootpath=Path(s)
            self.pathtext.configure(text=short(s,70))
            self.start(page)

    def start(self,page=0):
        if not self.rootpath:
            return self.choose(page)
        self.ready=False
        self.result=([],[],[],[],[])
        def finish(result):
            self.result=result
            self.ready=True
            self.show(page)
        self.worker(lambda tick:analyze(self.rootpath,self.opts,tick),finish,True)

    def execute(self,action,jobs,note):
        if not jobs or not msg.askyesno(action,f"{len(jobs):,}개 파일에 적용할까요?\n\n"+note,default="no"):
            return
        def finish(result):
            count,errors=result
            message=f"{count:,}개 완료   ·   {len(errors):,}개 건너뜀"
            if errors:
                msg.showwarning(action,message+"\n\n"+"\n".join(errors[:6]))
            else:
                msg.showinfo(action,message)
            if self.rootpath:
                self.start(self.page)
            else:
                self.show(4)
        self.worker(lambda tick:self.log.run(action,jobs,tick),finish,False)

    def worker(self,task,finish,can_cancel):
        self.busy=True
        self.reset()
        for b in (self.analyze_button,self.pick):
            b.configure(state="disabled")
        self.note.configure(text="파일을 변경하지 않고 분석하고 있어요." if can_cancel else "작업이 끝날 때까지 창을 닫지 마세요.")
        center=box(self.area)
        center.place(relx=.5,rely=.48,anchor="center")
        status=label(center,"준비 중",18,WHITE,True)
        status.pack()
        bar=c.CTkProgressBar(center,width=365,height=8,progress_color=BLUE,fg_color=SOFT)
        bar.set(0)
        bar.pack(pady=20)
        stop=threading.Event()
        if can_cancel:
            btn(center,"분석 취소",stop.set).pack()
        events=queue.Queue()
        last=0
        def tick(name,n,total):
            nonlocal last
            if stop.is_set():
                raise InterruptedError()
            now=time.monotonic()
            if now-last>.08:
                events.put(("progress",(name,n,total)))
                last=now

        def run():
            try:
                result=task(tick)
                events.put(("done",result))
            except Exception as exc:
                events.put(("error",exc))

        def poll():
            while not events.empty():
                event,val=events.get()
                if event=="progress":
                    name,n,total=val
                    status.configure(text=f"{name}    {n:,}"+(f" / {total:,}" if total else "개"))
                    bar.set(n/total if total else 0)
                    continue
                self.busy=False
                for b in (self.analyze_button,self.pick):
                    b.configure(state="normal")
                if event=="error":
                    if not isinstance(val,InterruptedError):
                        msg.showerror("작업 오류",str(val))
                    self.ready=False
                    self.show(0)
                else:
                    finish(val)
                return
            self.after(45,poll)
        threading.Thread(target=run,daemon=True).start()
        self.after(45,poll)

