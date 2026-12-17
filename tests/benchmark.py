import tempfile
import sys
from pathlib import Path
from statistics import median
from time import perf_counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core.duplicate import candidates, digest, duplicates, equal
from core.scanner import info


def full(files):
    return [g for g in candidates(files,digest,[]) if all(equal(g[0],f) for f in g[1:])]


def optimized(files):
    return duplicates(files,lambda *a:None,[])


def benchmark(n):
    with tempfile.TemporaryDirectory() as t:
        files=[]
        for i in range(n):
            k=i-i%10 if i%10==9 else i
            p=Path(t)/str(i)
            p.write_bytes(b"x"*(262144+k))
            files.append(info(p))
        results={full:[],optimized:[]}
        for r in range(6):
            for func in ([full,optimized] if r%2==0 else [optimized,full]):
                start=perf_counter()
                groups=func(files)
                results[func].append((perf_counter()-start)*1000)
                assert {frozenset(f.path.name for f in g) for g in groups}=={frozenset([str(i),str(i+9)]) for i in range(0,n,10)}
        print(n, *(round(median(times),1) for times in results.values()), "ms", flush=True)


if __name__=="__main__":
    for n in (100,500,1000):
        benchmark(n)

