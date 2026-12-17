from collections import Counter
from .style import *


def dashboard(app, area):
    files, groups, families, moves, warnings = app.result
    if not app.ready:
        card = box(area,CARD)
        card.pack(fill="both",expand=True,pady=(6,0))
        center = box(card)
        center.place(relx=.5,rely=.48,anchor="center",relwidth=.95)
        mark = c.CTkImage(Image.open(ASSETS/"mark.png"),size=(76,76))
        label(center,"",image=mark).pack()
        label(center,"쌓인 파일을 한눈에 정리하세요",25,WHITE,True).pack(pady=(20,8))
        label(center,"폴더를 분석하면 이동할 위치와 중복 파일을 먼저 보여드려요.",15,MUTED).pack()
        btn(center,"폴더 선택하기",app.choose,BLUE,170).pack(pady=(24,20))
        label(center,"분석만으로는 파일이 이동하거나 삭제되지 않습니다.",13,MINT).pack()
        return
    total=sum(f.size for f in files)
    copies=[f for g in groups for f in g[1:]]
    row=box(area)
    row.pack(fill="x")
    for i,(title,num,sub,color) in enumerate([
        ("전체 파일",f"{len(files):,}개",size(total),WHITE),
        ("중복 사본",f"{len(copies):,}개",f"{len(groups):,}개 그룹",LIGHT),
        ("정리 가능 용량",size(sum(f.size for f in copies)),"휴지통 비우기 전 기준 추정치",MINT)]):
        row.columnconfigure(i,weight=1,uniform="col")
        card=box(row,CARD)
        card.grid(row=0,column=i,sticky="ew",padx=(0 if not i else 6,0 if i==2 else 6))
        label(card,title,14,MUTED,True).pack(anchor="w",padx=18,pady=(12,0))
        label(card,num,26,color,True).pack(anchor="w",padx=18)
        label(card,sub,12,MUTED).pack(anchor="w",padx=18,pady=(0,10))
    line=box(area,("#DCE7FC","#1D2D50"))
    line.pack(fill="x",pady=14)
    btn(line,"분류 미리보기",lambda:app.show(1),BLUE,130).pack(side="right",padx=14,pady=12)
    label(line,f"분류 대상  {len(moves):,}개     ·     유사 이름  {len(families):,}그룹",14,WHITE,True).pack(side="left",padx=18)
    if warnings:
        btn(line,f"제외 {len(warnings)}건",app.warn,w=96).pack(side="right")
    lower=box(area)
    lower.pack(fill="both",expand=True)
    lower.rowconfigure(0,weight=1)
    totals=Counter()
    for f in files:
        totals[f.kind]+=f.size
    for i,title in enumerate(["유형별 저장 공간","용량이 큰 파일   TOP 10"]):
        lower.columnconfigure(i,weight=1,uniform="half")
        card=box(lower,CARD)
        card.grid(row=0,column=i,sticky="nsew",padx=(0,7) if not i else (7,0))
        label(card,title,16,WHITE,True).pack(anchor="w",padx=18,pady=(14,6))
        body=c.CTkScrollableFrame(card,fg_color="transparent",height=80)
        body.pack(fill="both",expand=True,padx=10,pady=(0,10))
        if not files:
            label(body,"분석할 수 있는 파일이 없어요.",14,MUTED).pack(pady=18)
        if i==0:
            for j,(name,value) in enumerate(totals.most_common()):
                ratio=value/max(1,total)
                r=box(body)
                r.pack(fill="x",padx=4)
                label(r,name,13).pack(side="left")
                label(r,f"{size(value)}   ·   {ratio:.1%}",12,MUTED).pack(side="right")
                bar=c.CTkProgressBar(body,height=6,fg_color=SOFT,progress_color=COLORS[j])
                bar.set(ratio)
                bar.pack(fill="x",padx=4,pady=(1,7))
        else:
            for j,f in enumerate(sorted(files,key=lambda f:-f.size)[:10]):
                r=box(body)
                r.pack(fill="x",pady=3)
                label(r,f"{j+1:02}",12,LIGHT,True).pack(side="left",padx=(2,10))
                label(r,size(f.size),12,MUTED).pack(side="right")
                l=label(r,short(f.path.name,23),13,cursor="hand2")
                l.pack(side="left",fill="x",expand=True)
                l.bind("<Button-1>",lambda e,p=f.path:app.reveal(p))

