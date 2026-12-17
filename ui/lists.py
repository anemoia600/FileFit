import time
from tkinter import ttk, messagebox as msg
from pathlib import Path
from .style import *


def stamp(ns):
    return time.strftime("%y.%m.%d  %H:%M", time.localtime(ns/1e9)) if ns>0 else "—"


def listing(app, area, page):
    files, groups, families, moves, _ = app.result
    rows, picked = [], set()
    root=app.rootpath
    def rel(f):
        return str(f.path.relative_to(root))
    if page==1:
        headers=["선택","원래 위치","이동할 위치","크기"]
        for f,d in moves:
            rows.append((f,d,"",rel(f),str(d.relative_to(root)),size(f.size)))
        picked.update(range(len(rows)))
    elif page==2:
        headers=["처리","그룹","파일","크기","수정일"]
        for j,g in enumerate(groups,1):
            for f in g:
                if f!=g[0]:
                    picked.add(len(rows))
                rows.append((f,g,"",str(j),rel(f),size(f.size),stamp(f.modified)))
    elif page==3:
        headers=["처리","그룹","파일","이름 유사도","수정일"]
        for j,g in enumerate(families,1):
            family=[f for _,f in g]
            for score,f in g:
                rows.append((f,family,"",str(j),rel(f),f"{score}%",stamp(f.modified)))
    else:
        headers=["작업","일시","이전 위치","이동 위치"]
        for _,t,act,src,dst,_,_,_,_,_,undo in app.log.rows():
            rows.append((Path(dst or src),None,"복구됨" if undo else act,stamp(t),src,dst or "Windows 휴지통"))
    if not rows:
        card=box(area,CARD)
        card.pack(fill="both",expand=True)
        text=["","분류할 파일이 없습니다.","같은 내용의 파일이 없습니다.","이름이 비슷한 파일이 없습니다.","아직 작업 기록이 없습니다."][page]
        label(card,text,17,MUTED,True).place(relx=.5,rely=.48,anchor="center")
        return
    footer=box(area)
    footer.pack(side="bottom",fill="x",pady=(12,0))
    summary=label(footer,"",13,LIGHT,True)
    summary.pack(side="left")
    detail=label(area,"행을 누르면 전체 경로를 확인할 수 있어요. 더블클릭하면 탐색기에 표시합니다.",12,MUTED,
                 wraplength=685,justify="left")
    detail.pack(side="bottom",anchor="w",pady=(8,0))
    panel=box(area,CARD)
    panel.pack(fill="both",expand=True)
    scale=area._get_widget_scaling()
    style=ttk.Style(app)
    style.theme_use("clam")
    idx=0 if app.opts.get("light") else 1
    style.configure("Treeview",background=CARD[idx],fieldbackground=CARD[idx],foreground=WHITE[idx],
                    font=("맑은 고딕",-int(13*scale)),rowheight=int(40*scale),borderwidth=0)
    style.configure("Treeview.Heading",background=SOFT[idx],foreground=MUTED[idx],relief="flat",
                    font=("맑은 고딕",-int(13*scale),"bold"),padding=int(8*scale))
    style.map("Treeview.Heading",background=[("active",SOFT[idx])])
    style.map("Treeview",background=[("selected","#304874")],foreground=[("selected","white")])
    tree=ttk.Treeview(panel,columns=headers,show="headings",selectmode="browse",height=3)
    y=c.CTkScrollbar(panel,command=tree.yview)
    x=c.CTkScrollbar(panel,orientation="horizontal",command=tree.xview)
    tree.configure(yscrollcommand=y.set,xscrollcommand=x.set)
    y.pack(side="right",fill="y")
    x.pack(side="bottom",fill="x")
    tree.pack(fill="both",expand=True)
    for h in headers:
        w={"처리":92,"선택":78,"작업":84,"일시":135,"그룹":60,"크기":96,"수정일":133,"이름 유사도":106}.get(h)
        tree.column(h,width=int((w or 240)*scale),anchor="center" if w else "w",stretch=w is None)
        tree.heading(h,text=h)
    tree.tag_configure("keep",foreground=MINT[idx])
    tree.tag_configure("pick",foreground=LIGHT[idx] if page==1 else ("#AE2541","#FFADBA")[idx])
    initial=picked.copy()

    def render(i):
        values=list(rows[i][2:])
        tag=""
        if page!=4:
            tag="pick" if i in picked else "keep"
            values[0]=("☑ 이동" if page==1 else "☑ 휴지통") if i in picked else ("☐ 제외" if page==1 else "☐ 보존")
        if tree.exists(str(i)):
            tree.item(str(i),values=values,tags=(tag,))
        else:
            tree.insert("","end",iid=str(i),values=values,tags=(tag,))

    def status():
        if page==4:
            summary.configure(text=f"최근 {len(rows):,}건")
        else:
            summary.configure(text=f"{len(rows):,}개 중 {len(picked):,}개 선택  ·  {size(sum(rows[i][0].size for i in picked))}")
            apply.configure(state="normal" if picked else "disabled")

    def refresh(selection):
        for i in picked.symmetric_difference(selection):
            if i in selection:
                picked.add(i)
            else:
                picked.remove(i)
            render(i)
        status()

    def toggle(item):
        if page==4 or not item:
            return
        i=int(item)
        if i in picked:
            picked.remove(i)
        else:
            if page!=1:
                group=rows[i][1]
                start=i-group.index(rows[i][0])
                if all(j==i or j in picked for j in range(start,start+len(group))):
                    msg.showinfo("보존 파일 필요","먼저 다른 파일의 휴지통 선택을 해제해 주세요. 그룹마다 한 개 이상 남겨야 합니다.")
                    return
            picked.add(i)
        render(i)
        status()

    def selected(e=None):
        if not tree.focus():
            return
        f,d,*_=rows[int(tree.focus())]
        text=str(f if page==4 else f.path)
        if page==1:
            text+="  →  "+str(d)
        if page==4:
            text="  →  ".join(rows[int(tree.focus())][-2:])
        detail.configure(text=text)

    def open_item(e):
        if tree.identify_column(e.x)!="#1" and tree.identify_row(e.y):
            f=rows[int(tree.identify_row(e.y))][0]
            app.reveal(f if page==4 else f.path)

    def process():
        if page==4:
            jobs=app.log.rows(True)
            if not jobs:
                return msg.showinfo("실행 취소","되돌릴 분류 작업이 없습니다.")
            return app.execute("복구",jobs,"최근 분류 작업을 되돌립니다. 변경된 파일과 경로가 겹치는 파일은 건너뜁니다.")
        if page==1:
            return app.execute("분류",[rows[i][:2] for i in sorted(picked)],"미리 본 위치로 파일을 옮깁니다. 하위 폴더의 파일도 선택한 기준 폴더로 모입니다.")
        targets={rows[i][0] for i in picked}
        jobs=[]
        for i in sorted(picked):
            f,g=rows[i][:2]
            guard=next(other for other in g if other not in targets) if page==2 else None
            jobs.append((f,guard))
        note="내용이 같은 사본만 다시 확인해 이동합니다." if page==2 else "이름이 비슷해도 내용이 다릅니다. 필요한 버전인지 직접 확인하셨나요?"
        app.execute("휴지통", jobs, note+"\n복원은 Windows 휴지통에서 가능합니다.")

    tree.bind("<ButtonRelease-1>",lambda e:toggle(tree.identify_row(e.y)) if tree.identify_column(e.x)=="#1" else None)
    tree.bind("<space>",lambda e:toggle(tree.focus()))
    tree.bind("<<TreeviewSelect>>",selected)
    tree.bind("<Double-1>",open_item)
    apply=btn(footer,["","선택 파일 이동","휴지통으로 이동","휴지통으로 이동","최근 분류 취소"][page],process,
              RED if page in (2,3) else BLUE,145)
    apply.pack(side="right")
    if page!=4:
        btn(footer,"선택 해제",lambda:refresh(set()),w=90).pack(side="right",padx=7)
        if page!=3:
            btn(footer,"전체 선택" if page==1 else "추천 선택",lambda:refresh(initial),w=90).pack(side="right")
    for i in range(len(rows)):
        render(i)
    status()

