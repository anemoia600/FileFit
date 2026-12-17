from .scanner import scan, TYPES
from .duplicate import duplicates
from .similarity import similar
from .organizer import plan


def analyze(root, options, tick=lambda *a: None):
    warnings = []
    excluded = {s.strip().lower() for s in options.get("exclude", "").split(",")}
    files = scan(root, options.get("recursive", False), excluded, tick, warnings)
    groups = duplicates(files, tick, warnings)
    priority = options.get("priority","").strip().casefold()
    if priority:
        for group in groups:
            group.sort(key=lambda f: priority not in [n.casefold() for n in f.path.parent.parts])
    families = similar(files, groups, tick)
    moves = plan(root, files, options.get("types", list(TYPES)), tick)
    return files, groups, families, moves, warnings

