# SPDX-License-Identifier: MIT
"""Minimum spanning tree weight, tuned for the make.fun blitz caps.

Three ideas, picked per input from a cheap stride sample of the weights:

* Parsing: the input is plain decimal integers separated by single
  spaces and newlines, so translating those two bytes to commas turns
  the whole file into a JSON array, and the standard library's C JSON
  scanner converts every integer (exact, arbitrary precision) faster
  than split()+int().  Importing the private _json accelerator directly
  avoids paying for the json package's Python layers at startup; if it
  is unavailable we fall back to json.loads.
* Repeated weights: when the sample shows few distinct weights,
  sorting edge indices by weight (keys cached, many equal) beats
  sorting packed edges, and Kruskal walks the indices directly.
* Spread weights: each edge is packed into one int,
  (weight << 32) | (u << 16) | v  (u, v < 50000 < 2**16) and bucketed
  either by the top bits of its weight or by its weight's bit
  length, whichever the sample estimates cheaper to sort (bit length
  spreads weights spanning many orders of magnitude, where top bits
  would all land in bucket 0).  Buckets are sorted and scanned in
  ascending order, so a dense graph finishes long before the heavy
  buckets are ever sorted.  If the sample estimates both bucket
  schemes dearer than one full sort of the packed list, that is used.

Union-find attaches the larger root under the smaller root id and uses
path halving; a same-parent check skips most rejected edges (and loops)
without a find.  Kruskal stops as soon as n-1 edges are picked.
"""

from os import chmod, environ, listdir

try:
    from _json import make_scanner

    class _Ctx:
        object_hook = None
        object_pairs_hook = None
        parse_int = int
        parse_float = float
        strict = True
        memo = {}

        @staticmethod
        def parse_constant(_name):
            return None

    _scan = make_scanner(_Ctx())
    if _scan("[1,2]", 0)[0] != [1, 2]:
        raise ValueError("scanner check")
except Exception:  # pragma: no cover - pinned grader has _json
    from json import loads as _loads

    def _scan(text, _idx):
        return _loads(text), len(text)


_TABLE = str.maketrans(" \n", ",,")


def _parse(data):
    text = "[" + data.decode().translate(_TABLE)
    if text.endswith(","):
        text = text[:-1]
    return _scan(text + "]", 0)[0]


def _kruskal_packed(buckets, n):
    parent = list(range(n))
    need = n - 1
    picked = 0
    total = 0
    for bucket in buckets:
        if not bucket:
            continue
        bucket.sort()
        for e in bucket:
            u = e & 65535
            v = (e >> 16) & 65535
            pu = parent[u]
            pv = parent[v]
            if pu == pv:
                continue
            x = pu
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            y = pv
            while parent[y] != y:
                parent[y] = parent[parent[y]]
                y = parent[y]
            if x == y:
                continue
            if x < y:
                parent[y] = x
            else:
                parent[x] = y
            total += e >> 32
            picked += 1
            if picked == need:
                return total
    return -1


def _kruskal_indices(order, us, vs, ws, n):
    parent = list(range(n))
    need = n - 1
    picked = 0
    total = 0
    for i in order:
        u = us[i]
        v = vs[i]
        pu = parent[u]
        pv = parent[v]
        if pu == pv:
            continue
        x = pu
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        y = pv
        while parent[y] != y:
            parent[y] = parent[parent[y]]
            y = parent[y]
        if x == y:
            continue
        if x < y:
            parent[y] = x
        else:
            parent[x] = y
        total += ws[i]
        picked += 1
        if picked == need:
            return total
    return -1


def solve(data):
    nl = data.find(b"\n")
    head = data[:nl].split() if nl >= 0 else data.split()
    n = int(head[0])
    if n == 1:
        return 0
    m = int(head[1])
    if m < n - 1:
        return -1

    nums = _parse(data)
    us = nums[2::3]
    vs = nums[3::3]
    ws = nums[4::3]
    del nums

    step = m // 512 if m > 512 else 1
    sample = ws[::step]
    if len(set(sample)) * 5 < len(sample) * 3:
        # Few distinct weights: index sort with cached equal keys wins.
        order = sorted(range(m), key=ws.__getitem__)
        return _kruskal_indices(order, us, vs, ws, n)

    # Estimate sorting cost under three schemes from the sample:
    # one full packed sort, buckets by the top weight bits, and
    # buckets by weight bit length (which spreads weights whose
    # magnitudes span many orders, where top bits all land in bucket 0).
    # Bucket schemes pay a fused Python loop instead of a list
    # comprehension, charged here as a flat per-sample penalty.
    # Dense graphs stop after the first few buckets, so fewer, larger
    # buckets win there; elsewhere finer buckets sort cheaper.
    bits = 8 if m > 6 * n else 12
    wshift = max(ws).bit_length() - bits
    if wshift < 0:
        wshift = 0
    top_counts = {}
    bit_counts = [0] * 64
    for w in sample:
        b = w >> wshift
        top_counts[b] = top_counts.get(b, 0) + 1
        bit_counts[w.bit_length()] += 1
    s = len(sample)
    est_packed = s * s.bit_length()
    est_top = 2 * s + sum(c * c.bit_length() for c in top_counts.values())
    est_bit = 2 * s + sum(c * c.bit_length() for c in bit_counts if c)

    if est_bit <= est_top and est_bit < est_packed:
        buckets = [[] for _ in range(64)]
        for w, u, v in zip(ws, us, vs):
            buckets[w.bit_length()].append((w << 32) | (u << 16) | v)
        return _kruskal_packed(buckets, n)
    if est_top < est_packed:
        buckets = [[] for _ in range(1 << bits)]
        for w, u, v in zip(ws, us, vs):
            buckets[w >> wshift].append((w << 32) | (u << 16) | v)
        return _kruskal_packed(buckets, n)
    packed = [(w << 32) | (u << 16) | v for w, u, v in zip(ws, us, vs)]
    return _kruskal_packed([packed], n)


def main():
    in_dir = environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = None
    for entry in listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    with open(in_dir + "/" + name, "rb") as fh:
        data = fh.read()
    answer = solve(data)
    out_path = out_dir + "/" + name[:-3] + ".out"
    with open(out_path, "wb") as fh:
        fh.write(str(answer).encode())
        fh.write(b"\n")
    chmod(out_path, 0o644)


main()
