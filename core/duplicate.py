import hashlib
from collections import defaultdict
from .similarity import preference

CHUNK = 1024 * 1024


def digest(file, partial=False, poll=lambda: None):
    h = hashlib.sha256()
    with file.path.open("rb") as stream:
        if partial:
            h.update(stream.read(65536))
            stream.seek(-65536, 2)
            h.update(stream.read(65536))
        else:
            while block := stream.read(CHUNK):
                poll()
                h.update(block)
    return h.digest()


def equal(a, b, poll=lambda: None):
    with a.path.open("rb") as left, b.path.open("rb") as right:
        while True:
            poll()
            block = left.read(CHUNK)
            if block != right.read(CHUNK):
                return False
            if not block:
                return True


def candidates(items, key, warnings):
    table = defaultdict(list)
    for item in items:
        try:
            table[key(item)].append(item)
        except OSError:
            warnings.append(str(item.path))
    return [g for g in table.values() if len(g) > 1]


def duplicates(files, tick, warnings):
    by_size = candidates(files, lambda f: f.size, warnings)
    total = sum(map(len, by_size))
    done = 0
    result = []

    def poll():
        tick("중복 검사", done, total)

    def full(f):
        nonlocal done
        poll()
        value = digest(f, poll=poll)
        done += 1
        return value

    for group in by_size:
        poll()
        if group[0].size >= CHUNK:
            def sample(f):
                poll()
                return digest(f, partial=True)
            parts = candidates(group, sample, warnings)
            done += len(group) - sum(map(len, parts))
        else:
            parts = [group]
        for part in parts:
            for matches in candidates(part, full, warnings):
                try:
                    confirmed = [matches[0]]
                    for item in matches[1:]:
                        if equal(matches[0], item, poll):
                            confirmed.append(item)
                    for item in confirmed:
                        poll()
                        item.verify()
                    if len(confirmed) > 1:
                        result.append(sorted(confirmed, key=preference))
                except OSError:
                    warnings.append(str(matches[0].path))
    return sorted(result, key=lambda g: -g[0].size*(len(g)-1))

