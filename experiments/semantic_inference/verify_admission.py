"""Reconstructed independent admission oracles; synthetic inputs only."""
from itertools import product, permutations
from io import BytesIO
from hashlib import sha256
from zipfile import ZipFile, ZIP_DEFLATED
from source_identity import audit_overlap
from archive_identity import verify_archive
from zip_members import read_members


def check(call, expected, accept=True):
    try:
        actual = call()
    except ValueError:
        if accept:
            raise
    else:
        if not accept or actual != expected:
            raise AssertionError((accept, expected, actual))


def overlap():
    pairs = (("a","b"),("b","a"),("a","a"),("b","b"))
    subsets = [tuple(p for i,p in enumerate(pairs) if mask & (1<<i)) for mask in range(16)]
    count = 0
    for groups in product(subsets, repeat=3):
        exact = reversed_count = 0
        for i,j in ((0,1),(0,2),(1,2)):
            for a,b in groups[i]:
                for c,d in groups[j]:
                    exact += (a,b)==(c,d)
                    reversed_count += a!=b and (a,b)==(d,c)
        for order in permutations(range(3)):
            splits = {("train","dev","test")[i]:groups[i] for i in order}
            check(lambda: audit_overlap(splits), {"exact":exact,"reversed":reversed_count})
            count += 1
    return count


class Short(BytesIO):
    def __init__(self, data, limit):
        super().__init__(data)
        self.limit = limit
        self.calls = 0

    def read(self, n):
        self.calls += 1
        return super().read(min(n,self.limit))


def read_budget():
    count = 0
    for n,k,budget in product(range(1,33),range(1,9),range(2,35)):
        data = b"x"*n
        stream = Short(data,k)
        check(lambda: verify_archive(stream,sha256(data).hexdigest(),n,max_reads=budget),
              data, (n+k-1)//k+1 <= budget)
        if stream.calls > budget:
            raise AssertionError("read budget exceeded")
        count += 1
    return count


def archive_integrity():
    count = 0
    for n,k in product((1,3,65535,65536,65537,150000),(1,65536)):
        data = b"x"*n
        for candidate in (data,data[:-1],data+b"x",b"y"+data[1:]):
            check(lambda: verify_archive(Short(candidate,k),sha256(data).hexdigest(),n,max_reads=n+2),
                  data,candidate==data)
            count += 1
    return count


def zip_members():
    count = 0
    for a,b in product(range(5),repeat=2):
        members = {"a":b"a"*a,"b":b"b"*b}
        stream = BytesIO()
        with ZipFile(stream,"w",compression=ZIP_DEFLATED) as z:
            for name,data in members.items():
                z.writestr(name,data)
        archive = stream.getvalue()
        for names,budget in product((("a",),("b",),("a","b"),("b","a")),range(1,10)):
            expected = {name:members[name] for name in names}
            check(lambda: read_members(archive,names,max_total_bytes=budget),expected,
                  sum(map(len,expected.values()))<=budget)
            count += 1
    return count


if __name__ == "__main__":
    for oracle in (overlap,read_budget,archive_integrity,zip_members):
        print(oracle.__name__,oracle())
