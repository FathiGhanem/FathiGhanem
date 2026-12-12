"""A small QR code encoder (byte mode, versions 1 to 6), standard library only.

Follows ISO/IEC 18004. Enough for a short URL on a card; not a general library.
"""

# error correction level -> (format bits, ECC codewords per block by version, blocks by version)
_ECC = {
    "L": (1, [None, 7, 10, 15, 20, 26, 18], [None, 1, 1, 1, 1, 1, 2]),
    "M": (0, [None, 10, 16, 26, 18, 24, 16], [None, 1, 1, 1, 2, 2, 4]),
    "Q": (3, [None, 13, 22, 18, 26, 18, 24], [None, 1, 1, 2, 2, 4, 4]),
    "H": (2, [None, 17, 28, 22, 16, 22, 28], [None, 1, 1, 2, 4, 4, 4]),
}
MAX_VERSION = 6

# GF(256) with the QR polynomial x^8 + x^4 + x^3 + x^2 + 1
_EXP = [0] * 512
_LOG = [0] * 256
_v = 1
for _i in range(255):
    _EXP[_i] = _v
    _LOG[_v] = _i
    _v <<= 1
    if _v & 0x100:
        _v ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _mul(a, b):
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def rs_remainder(data, degree):
    """Reed-Solomon error correction codewords for one block."""
    gen = [1]
    for i in range(degree):  # gen *= (x - a^i)
        gen = [c ^ _mul(n, _EXP[i]) for c, n in zip(gen + [0], [0] + gen)]
    gen = gen[1:]
    rem = [0] * degree
    for b in data:
        factor = b ^ rem.pop(0)
        rem.append(0)
        for i, coef in enumerate(gen):
            rem[i] ^= _mul(coef, factor)
    return rem


def _raw_modules(ver):
    n = (16 * ver + 128) * ver + 64
    if ver >= 2:
        align = ver // 7 + 2
        n -= (25 * align - 10) * align - 55
    return n


def _data_capacity(ver, ecl):
    return _raw_modules(ver) // 8 - _ECC[ecl][1][ver] * _ECC[ecl][2][ver]


def _align_positions(ver):
    if ver == 1:
        return []
    size = ver * 4 + 17
    return [6, size - 7]  # versions 2-6 have one alignment pattern


def _codewords(payload, ver, ecl):
    bits = [0, 1, 0, 0]  # byte mode
    bits += [(len(payload) >> i) & 1 for i in range(7, -1, -1)]
    for byte in payload:
        bits += [(byte >> i) & 1 for i in range(7, -1, -1)]
    cap = _data_capacity(ver, ecl) * 8
    bits += [0] * min(4, cap - len(bits))
    bits += [0] * (-len(bits) % 8)
    data = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = 0xEC
    while len(data) < cap // 8:
        data.append(pad)
        pad ^= 0xEC ^ 0x11
    # split into blocks, add ECC, interleave
    n_blocks, ecc_len = _ECC[ecl][2][ver], _ECC[ecl][1][ver]
    raw = _raw_modules(ver) // 8
    short_blocks = n_blocks - raw % n_blocks
    short_len = raw // n_blocks
    blocks, k = [], 0
    for i in range(n_blocks):
        n = short_len - ecc_len + (0 if i < short_blocks else 1)
        dat = data[k:k + n]
        k += n
        blocks.append((dat, rs_remainder(dat, ecc_len)))
    out = []
    for i in range(max(len(d) for d, _ in blocks)):
        out += [d[i] for d, _ in blocks if i < len(d)]
    for i in range(ecc_len):
        out += [e[i] for _, e in blocks]
    return out


_MASKS = [
    lambda r, c: (r + c) % 2 == 0,
    lambda r, c: r % 2 == 0,
    lambda r, c: c % 3 == 0,
    lambda r, c: (r + c) % 3 == 0,
    lambda r, c: (r // 2 + c // 3) % 2 == 0,
    lambda r, c: (r * c) % 2 + (r * c) % 3 == 0,
    lambda r, c: ((r * c) % 2 + (r * c) % 3) % 2 == 0,
    lambda r, c: ((r + c) % 2 + (r * c) % 3) % 2 == 0,
]


def format_bits(ecl, mask):
    data = _ECC[ecl][0] << 3 | mask
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    return (data << 10 | rem) ^ 0x5412


class _Grid:
    def __init__(self, ver):
        self.size = ver * 4 + 17
        self.dark = [[False] * self.size for _ in range(self.size)]
        self.fixed = [[False] * self.size for _ in range(self.size)]

    def set(self, r, c, dark):
        self.dark[r][c] = dark
        self.fixed[r][c] = True


def _function_patterns(g, ver):
    s = g.size
    for i in range(s):
        g.set(6, i, i % 2 == 0)
        g.set(i, 6, i % 2 == 0)
    for cr, cc in ((3, 3), (3, s - 4), (s - 4, 3)):
        for dr in range(-4, 5):
            for dc in range(-4, 5):
                r, c = cr + dr, cc + dc
                if 0 <= r < s and 0 <= c < s:
                    g.set(r, c, max(abs(dr), abs(dc)) not in (2, 4))
    pos = _align_positions(ver)
    for r in pos:
        for c in pos:
            if (r, c) in ((6, 6), (6, s - 7), (s - 7, 6)):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    g.set(r + dr, c + dc, max(abs(dr), abs(dc)) != 1)
    _draw_format(g, 0)


def _draw_format(g, bits):
    s = g.size
    bit = lambda i: (bits >> i) & 1 == 1  # noqa: E731
    for i in range(6):
        g.set(i, 8, bit(i))
    g.set(7, 8, bit(6))
    g.set(8, 8, bit(7))
    g.set(8, 7, bit(8))
    for i in range(9, 15):
        g.set(8, 14 - i, bit(i))
    for i in range(8):
        g.set(8, s - 1 - i, bit(i))
    for i in range(8, 15):
        g.set(s - 15 + i, 8, bit(i))
    g.set(s - 8, 8, True)  # the dark module


def _place(g, codewords):
    s, i = g.size, 0
    total = len(codewords) * 8
    right = s - 1
    while right >= 1:
        if right == 6:
            right = 5
        upward = ((right + 1) & 2) == 0
        for vert in range(s):
            r = s - 1 - vert if upward else vert
            for j in range(2):
                c = right - j
                if not g.fixed[r][c] and i < total:
                    g.dark[r][c] = (codewords[i >> 3] >> (7 - (i & 7))) & 1 == 1
                    i += 1
        right -= 2


def _penalty(m):
    s, score = len(m), 0
    lines = m + [list(col) for col in zip(*m)]
    for line in lines:  # runs of five or more
        run, prev = 0, None
        for v in line:
            run = run + 1 if v == prev else 1
            prev = v
            if run == 5:
                score += 3
            elif run > 5:
                score += 1
        txt = "".join("1" if v else "0" for v in line)  # finder-like patterns
        score += 40 * (txt.count("10111010000") + txt.count("00001011101"))
    for r in range(s - 1):  # 2x2 blocks
        for c in range(s - 1):
            if m[r][c] == m[r][c + 1] == m[r + 1][c] == m[r + 1][c + 1]:
                score += 3
    dark = sum(v for row in m for v in row)
    score += 10 * (abs(dark * 20 - s * s * 10) // (s * s))
    return score


def encode(text, ecl="Q"):
    """Returns the module matrix (list of rows, True = dark) for text."""
    payload = text.encode("utf-8")
    for ver in range(1, MAX_VERSION + 1):
        if 12 + 8 * len(payload) <= _data_capacity(ver, ecl) * 8:
            break
    else:
        raise ValueError("text too long for this encoder")
    base = _Grid(ver)
    _function_patterns(base, ver)
    _place(base, _codewords(payload, ver, ecl))
    best = None
    for mask, fn in enumerate(_MASKS):
        g = _Grid(ver)
        g.dark = [row[:] for row in base.dark]
        g.fixed = [row[:] for row in base.fixed]
        for r in range(g.size):
            for c in range(g.size):
                if not g.fixed[r][c] and fn(r, c):
                    g.dark[r][c] = not g.dark[r][c]
        _draw_format(g, format_bits(ecl, mask))
        score = _penalty(g.dark)
        if best is None or score < best[0]:
            best = (score, g.dark)
    return best[1]


def svg_path(matrix, x, y, module):
    """One <path> d string drawing the dark modules, merged per row run."""
    d = []
    for r, row in enumerate(matrix):
        c = 0
        while c < len(row):
            if row[c]:
                start = c
                while c < len(row) and row[c]:
                    c += 1
                d.append(f"M{x + start * module:g} {y + r * module:g}h{(c - start) * module:g}v{module:g}h{-(c - start) * module:g}z")
            else:
                c += 1
    return "".join(d)
