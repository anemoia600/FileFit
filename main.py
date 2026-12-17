import sys
import os
from pathlib import Path

if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")
from ui.app import App

if __name__ == "__main__":
    app = App()
    if len(sys.argv)==2 and Path(sys.argv[1]).is_dir():
        app.rootpath=Path(sys.argv[1]).absolute()
        app.pathtext.configure(text=str(app.rootpath)[-70:])
        app.after(300,app.start)
    app.mainloop()

