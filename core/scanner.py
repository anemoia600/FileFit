import os, sys, stat
from pathlib import Path
from dataclasses import dataclass

DATA = Path(os.environ["LOCALAPPDATA"]) / "FileFit"
PROTECTED = [DATA] + [Path(os.environ[k]) for k in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData") if k in os.environ]
SKIP = {".git", ".venv", "node_modules", "__pycache__", "$recycle.bin", "system volume information"}
TYPES = {
    "문서": "pdf hwp hwpx doc docx txt rtf odt md",
    "프레젠테이션": "ppt pptx odp",
    "스프레드시트": "xls xlsx csv ods",
    "이미지": "jpg jpeg png gif webp tiff tif bmp heic svg",
    "동영상": "mp4 avi mov mkv webm wmv",
    "오디오": "mp3 wav flac m4a ogg",
    "압축 파일": "zip rar 7z alz tar gz egg",
    "소스 코드": "py c cpp java js ts html css h hpp cs",
    "실행 파일": "exe msi", "기타": ""
}
LOOKUP = {ext: name for name, exts in TYPES.items() for ext in exts.split()}


def check_dir(p):
    if not p.is_absolute() or ".." in p.parts or any(p.is_relative_to(d) for d in PROTECTED):
        raise OSError("보호된 경로입니다.")
    for d in [p, *p.parents]:
        if d == d.parent:
            continue
        s = d.lstat()
        if not stat.S_ISDIR(s.st_mode) or s.st_file_attributes & 1024:
            raise OSError("연결된 폴더는 사용할 수 없습니다.")


@dataclass(frozen=True)
class File:
    path: Path
    size: int
    modified: int
    created: int
    identity: int
    device: int

    @property
    def kind(self):
        return LOOKUP.get(self.path.suffix.lower()[1:], "기타")

    def verify(self):
        check_dir(self.path.parent)
        if info(self.path) != self:
            raise OSError("분석 후 파일이 변경되었습니다.")


def info(p):
    s = p.lstat()
    if (s.st_file_attributes & (2 | 4 | 1024 | 4096) or not stat.S_ISREG(s.st_mode)
            or s.st_nlink != 1 or p == Path(sys.executable)):
        raise OSError("보호된 파일입니다.")
    return File(p, s.st_size, s.st_mtime_ns, s.st_birthtime_ns, s.st_ino, s.st_dev)


def scan(root, recursive, excluded, tick, warnings):
    check_dir(root)
    if root.parent == root or root == Path.home():
        raise OSError("드라이브 전체나 사용자 홈 대신 하위 폴더를 선택하세요.")
    todo, files = [root], []
    while todo:
        folder = todo.pop()
        try:
            check_dir(folder)
            with os.scandir(folder) as entries:
                for e in entries:
                    tick("파일 목록 확인", len(files), 0)
                    p = Path(e.path)
                    try:
                        if e.is_dir(follow_symlinks=False):
                            if (recursive and p.name.lower() not in excluded | SKIP
                                    and not e.stat(follow_symlinks=False).st_file_attributes & 1030):
                                todo.append(p)
                        elif not p.name.lower().endswith((".part", ".crdownload", ".tmp")) and not p.name.startswith("~$"):
                            files.append(info(p))
                    except OSError:
                        warnings.append(str(p))
        except OSError:
            if folder == root:
                raise
            warnings.append(str(folder))
    return sorted(files, key=lambda f: f.path)

