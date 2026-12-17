import os
import time
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from .scanner import DATA, File, check_dir
from .duplicate import equal


def plan(root, files, enabled, tick):
    moves, taken = [], set()
    for i, f in enumerate(files):
        tick("이동 경로 계산", i+1, len(files))
        folder = root / f.kind
        if f.path.parent == folder or f.kind not in enabled:
            continue
        dest = folder / f.path.name
        n = 1
        while dest in taken or os.path.lexists(dest):
            dest = folder / f"{f.path.stem} ({n}){f.path.suffix}"
            n += 1
        taken.add(dest)
        moves.append((f, dest))
    return moves


def recycle(path):
    import pythoncom
    from win32com.shell import shell, shellcon
    from win32com.server.exception import COMException
    from send2trash.win.IFileOperationProgressSink import FileOperationProgressSink

    class Guard(FileOperationProgressSink):
        def PreDeleteItem(self, flags, item):
            if not flags & shellcon.TSF_DELETE_RECYCLE_IF_POSSIBLE:
                raise COMException(desc="휴지통 사용 불가", scode=-2147467259)
            return 0

    pythoncom.CoInitialize()
    try:
        op = pythoncom.CoCreateInstance(shell.CLSID_FileOperation, None, pythoncom.CLSCTX_ALL, shell.IID_IFileOperation)
        op.SetOperationFlags(0x00080000 | shellcon.FOF_NOERRORUI | shellcon.FOF_SILENT |
                             shellcon.FOFX_EARLYFAILURE | shellcon.FOF_NOCONFIRMATION)
        sink = pythoncom.WrapObject(Guard(), shell.IID_IFileOperationProgressSink)
        item = shell.SHCreateItemFromParsingName(str(path), None, shell.IID_IShellItem)
        op.DeleteItem(item, sink)
        if op.PerformOperations() or op.GetAnyOperationsAborted() or path.exists():
            raise OSError("휴지통으로 이동할 수 없습니다.")
        del item, sink, op
    finally:
        pythoncom.CoUninitialize()


class Log:
    def __init__(self, folder=DATA):
        folder.mkdir(exist_ok=True, parents=True)
        self.db = folder / "history.sqlite"
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS events(
                id INTEGER PRIMARY KEY, batch INTEGER, action TEXT, src TEXT, dst TEXT,
                size INTEGER, modified INTEGER, created INTEGER, fid TEXT, device TEXT,
                undone INTEGER DEFAULT 0)""")

    def rows(self, undo=False):
        with closing(sqlite3.connect(self.db)) as db:
            if undo:
                return db.execute("""SELECT * FROM events WHERE undone=0 AND action='분류'
                    AND batch=(SELECT max(batch) FROM events WHERE undone=0 AND action='분류')
                    ORDER BY id DESC""").fetchall()
            return db.execute("SELECT * FROM events ORDER BY id DESC LIMIT 2000").fetchall()

    def run(self, action, jobs, tick, trash=recycle):
        # Jobs are pairs (source, destination) or (source, retained file).
        batch, errors, count = time.time_ns(), [], 0
        targets = {f.path for f, _ in jobs} if action == "휴지통" else set()
        with closing(sqlite3.connect(self.db)) as db:
            for i, job in enumerate(jobs):
                tick(action, i+1, len(jobs))
                if action == "복구":
                    idx, _, _, src, dst, size, mt, ct, fid, dev, _ = job
                    f, dest = File(Path(dst), size, mt, ct, int(fid), int(dev)), Path(src)
                else:
                    f, dest = job
                try:
                    f.verify()
                    if action == "휴지통":
                        if dest:
                            if dest.path in targets:
                                raise OSError("그룹에서 하나 이상 보존하세요.")
                            dest.verify()
                            if not equal(f, dest):
                                raise OSError("내용이 다릅니다.")
                            dest.verify()
                            f.verify()
                        trash(f.path)
                        dest = ""
                    else:
                        if action == "분류":
                            check_dir(dest.parent.parent)
                            dest.parent.mkdir(exist_ok=True)
                        check_dir(dest.parent)
                        if os.path.lexists(dest):
                            raise OSError("기존 파일과 충돌합니다.")
                        # Windows rename refuses to overwrite an existing file.
                        f.path.rename(dest)
                except Exception as exc:
                    errors.append(f"{f.path.name}  ·  {exc}")
                    continue
                with db:
                    if action == "복구":
                        db.execute("UPDATE events SET undone=1 WHERE id=?", (idx,))
                    db.execute("""INSERT INTO events(batch,action,src,dst,size,modified,created,fid,device)
                        VALUES (?,?,?,?,?,?,?,?,?)""", (batch, action, str(f.path), str(dest),
                        f.size, f.modified, f.created, str(f.identity), str(f.device)))
                count += 1
        return count, errors

