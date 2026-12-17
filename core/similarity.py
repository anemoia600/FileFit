from collections import defaultdict
from difflib import SequenceMatcher
import re

TAIL = re.compile(r"(?:[\s_.-]*(?:\(\d+\)|진짜최종|최종본?|수정본?|복사본|사본|final|copy|v\d+)\d*)+$", re.I)


def normal(f):
    name = f.path.stem.casefold()
    return TAIL.sub("", name).strip() or name


def preference(f):
    return (bool(TAIL.search(f.path.stem)), f.created, len(f.path.name), str(f.path))


def similar(files, groups, tick):
    omit = {f for group in groups for f in group[1:]}
    buckets = defaultdict(list)
    for f in files:
        if f not in omit:
            buckets[(f.path.suffix.lower(), normal(f))].append(f)
    results = []
    keys = sorted(buckets)
    used = set()
    for i, key in enumerate(keys):
        tick("파일명 비교", i+1, len(keys))
        if key in used:
            continue
        ext, name = key
        family = [(100, f) for f in buckets[key]]
        if len(name) >= 5:
            for other in keys[i+1:i+17]:
                if other[0] != ext or other[1][:2] != name[:2]:
                    break
                if other in used:
                    continue
                score = SequenceMatcher(None, name, other[1], autojunk=False).ratio()
                if score >= 0.86:
                    family.extend((round(score*100), f) for f in buckets[other])
                    used.add(other)
        if len(family) > 1:
            results.append(sorted(family, key=lambda x: -x[1].modified))
    return results

