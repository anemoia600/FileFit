import sys, tempfile, time, traceback
from pathlib import Path
from unittest.mock import patch
from PIL import ImageGrab
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ui.app import App, msg, c
from tkinter import ttk


def widgets(w):
    for child in w.winfo_children():
        yield child
        yield from widgets(child)


def button(name):
    return next(w for w in widgets(app) if isinstance(w,c.CTkButton) and w.cget("text")==name)


def wait():
    end=time.time()+15
    while app.busy and time.time()<end:
        app.update()
        time.sleep(.01)
    app.update()
    assert not app.busy
    if errors:
        raise errors[0]


def shot(name):
    app.update()
    time.sleep(.35)
    app.update()
    if "--capture" in sys.argv:
        import win32gui
        img=ImageGrab.grab(window=win32gui.GetParent(app.winfo_id()))
        img.thumbnail((940,670))
        img.save("../"+name+".png")


errors=[]
with tempfile.TemporaryDirectory() as t, patch.object(msg,"showerror",side_effect=lambda *a,**k:errors.append(RuntimeError(str(a)))), patch.object(msg,"askyesno",return_value=True),patch.object(msg,"showinfo"),patch.object(msg,"showwarning",side_effect=lambda *a,**k:errors.append(RuntimeError(str(a)))):
    base=Path(t)
    root=base/"다운로드"
    root.mkdir()
    for i,name in enumerate(["보고서.docx","보고서 (1).docx","보고서_수정본.docx","여행 사진.png","발표.pptx","프로젝트.zip","과학 실험.mp4","main.py"]):
        (root/name).write_bytes(b"test"*(max(i,1)*25000))
    app=App(base)
    app.report_callback_exception=lambda typ,exc,tb:errors.append(exc.with_traceback(tb))
    try:
        shot("home")
        app.rootpath=root
        app.pathtext.configure(text=str(root))
        app.start()
        wait()
        shot("dash")
        for i in [1,2,3,4,5]:
            app.show(i)
            app.update()
            if i==2:
                shot("dups")
        next(w for w in widgets(app) if isinstance(w,c.CTkSwitch) and w.cget("text")=="밝은 테마").toggle()
        button("저장 후 분석").invoke()
        wait()
        assert app.opts["light"]
        shot("light")
        app.show(1)
        app.update()
        button("선택 해제").invoke()
        button("전체 선택").invoke()
        button("선택 파일 이동").invoke()
        wait()
        assert (root/"문서"/"보고서.docx").is_file()
        app.show(4)
        app.update()
        button("최근 분류 취소").invoke()
        wait()
        assert (root/"보고서.docx").is_file()
        app.show(2)
        app.update()
        button("휴지통으로 이동").invoke()
        wait()
        assert (root/"보고서.docx").exists() and not (root/"보고서 (1).docx").exists()
        print("UI PASS")
    finally:
        app.destroy()

