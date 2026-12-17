import customtkinter as c
from pathlib import Path
from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parents[1] / "assets"
BG = ("#F1F5FB","#10141D")
SIDE = ("#E6ECF6","#141A26")
CARD = ("#FFFFFF","#1B2332")
SOFT = ("#E3EAF6","#283348")
MUTED = ("#51637E","#ABB9D0")
WHITE = ("#192843","#F3F6FF")
BLUE = "#4269E9"
LIGHT = ("#2C55CA","#92AEFF")
MINT = ("#087660","#62DDC3")
RED = "#B93B58"
COLORS = ["#688DFF", MINT, "#C39BFF", "#FFBD74", "#F981A4","#56C4EE","#DED779","#BCA593","#98A4BE","#8B99ED"]


def font(n=14, bold=False):
    return c.CTkFont("맑은 고딕", n, "bold" if bold else "normal")


def box(parent, color="transparent", r=14, **kw):
    return c.CTkFrame(parent, fg_color=color, corner_radius=r, **kw)


def label(parent, text, n=14, color=WHITE, bold=False, **kw):
    return c.CTkLabel(parent, text=text, text_color=color, font=font(n,bold), anchor="w", **kw)


def btn(parent, text, cmd, color=SOFT, w=105, **kw):
    return c.CTkButton(parent, text=text, command=cmd, fg_color=color, corner_radius=9,
                       height=38, width=w, font=font(14,True), text_color="white" if color in (BLUE,RED) else WHITE,
                       hover_color={BLUE:"#537DFF",RED:"#DA4867"}.get(color,("#CDDCF5","#35435D")), **kw)


def icon(index):
    im=Image.new("RGBA",(96,96))
    d=ImageDraw.Draw(im)
    def rect(x,y,u,v):
        d.rounded_rectangle((x,y,u,v),7,outline="#C0D0ED",width=6)
    def line(*points):
        d.line(points,fill="#C0D0ED",width=6,joint="curve")
    if index==0:
        for x in [10,55]:
            for y in [10,55]:
                rect(x,y,x+30,y+30)
    if index==1:
        rect(9,28,87,79)
        line(10,34,10,15,38,15,49,28)
    if index==2:
        rect(30,30,85,85)
        line(18,64,10,64,10,10,64,10,64,18)
    if index==3:
        d.ellipse((9,9,68,68),outline="#C0D0ED",width=6)
        line(60,60,87,87)
    if index==4:
        d.arc((10,10,86,86),195,510,fill="#C0D0ED",width=6)
        line(48,23,48,49,65,59)
    if index==5:
        for y,x in [(18,30),(48,62),(78,38)]:
            line(9,y,87,y)
            d.ellipse((x-10,y-10,x+10,y+10),fill=SIDE[1],outline="#C0D0ED",width=5)
    light=Image.new("RGBA",im.size,"#45618F")
    light.putalpha(im.getchannel("A"))
    return c.CTkImage(light_image=light,dark_image=im,size=(20,20))


def size(n):
    if n<1024:
        return f"{n} B"
    for unit in ("KB","MB","GB","TB","PB"):
        n/=1024
        if n<1024:
            return f"{n:,.1f} {unit}"
    return f"{n:,.1f} PB"


def short(s, limit=34):
    s=str(s)
    return s if len(s)<=limit else s[:limit//2-2]+"…"+s[-limit//2:]

