"""Minimal QR Code encoder (byte mode, versions 1-6, EC L/M/Q/H) — ISO/IEC 18004 algorithm."""
# (total codewords, ec per block, [(blocks, data per block), ...]) for versions 1..6
EC_TABLE = {
 1: {'L': (7, [(1, 19)]), 'M': (10, [(1, 16)]), 'Q': (13, [(1, 13)]), 'H': (17, [(1, 9)])},
 2: {'L': (10, [(1, 34)]), 'M': (16, [(1, 28)]), 'Q': (22, [(1, 22)]), 'H': (28, [(1, 16)])},
 3: {'L': (15, [(1, 55)]), 'M': (26, [(1, 44)]), 'Q': (18, [(2, 17)]), 'H': (22, [(2, 13)])},
 4: {'L': (20, [(1, 80)]), 'M': (18, [(2, 32)]), 'Q': (26, [(2, 24)]), 'H': (16, [(4, 9)])},
 5: {'L': (26, [(1, 108)]), 'M': (24, [(2, 43)]), 'Q': (18, [(2, 15), (2, 16)]), 'H': (22, [(2, 11), (2, 12)])},
 6: {'L': (18, [(2, 68)]), 'M': (16, [(4, 27)]), 'Q': (24, [(4, 19)]), 'H': (28, [(4, 15)])},
}
ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34]}
EC_BITS = {'L': 1, 'M': 0, 'Q': 3, 'H': 2}

# GF(256)
EXP = [0] * 512; LOG = [0] * 256
x = 1
for i in range(255):
    EXP[i] = x; LOG[x] = i
    x <<= 1
    if x & 0x100: x ^= 0x11D
for i in range(255, 512): EXP[i] = EXP[i - 255]
def gmul(a, b): return 0 if a == 0 or b == 0 else EXP[LOG[a] + LOG[b]]
def rs_ec(data, n):
    gen = [1]
    for i in range(n):
        ng = [0] * (len(gen) + 1)
        for j, c in enumerate(gen):
            ng[j] ^= gmul(c, EXP[i]); ng[j + 1] ^= c
        gen = ng
    gen = gen[::-1]  # highest degree first
    msg = list(data) + [0] * n
    for i in range(len(data)):
        coef = msg[i]
        if coef:
            for j in range(1, len(gen)):
                msg[i + j] ^= gmul(gen[j], coef)
    return msg[len(data):]

def encode(text, version, ec, force_mask=None):
    data = text.encode('utf-8')
    ecn, groups = EC_TABLE[version][ec]
    cap = sum(b * d for b, d in groups)
    bits = '0100' + format(len(data), '08b') + ''.join(format(b, '08b') for b in data)
    assert len(bits) <= cap * 8, 'too long for this version'
    bits += '0' * min(4, cap * 8 - len(bits))
    bits += '0' * (-len(bits) % 8)
    cw = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    pad = [0xEC, 0x11]; k = 0
    while len(cw) < cap: cw.append(pad[k % 2]); k += 1
    blocks, pos = [], 0
    for b, d in groups:
        for _ in range(b): blocks.append(cw[pos:pos + d]); pos += d
    ecs = [rs_ec(bl, ecn) for bl in blocks]
    final = []
    for i in range(max(len(b) for b in blocks)):
        for bl in blocks:
            if i < len(bl): final.append(bl[i])
    for i in range(ecn):
        for e in ecs: final.append(e[i])
    size = 17 + 4 * version
    M = [[None] * size for _ in range(size)]
    def finder(r, c):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                rr, cc = r + dr, c + dc
                if 0 <= rr < size and 0 <= cc < size:
                    on = (0 <= dr <= 6 and dc in (0, 6)) or (0 <= dc <= 6 and dr in (0, 6)) or (2 <= dr <= 4 and 2 <= dc <= 4)
                    M[rr][cc] = 1 if on else 0
    finder(0, 0); finder(0, size - 7); finder(size - 7, 0)
    for i in range(8, size - 8): M[6][i] = M[i][6] = 1 if i % 2 == 0 else 0
    for r in ALIGN[version]:
        for c in ALIGN[version]:
            if M[r][c] is not None: continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    M[r + dr][c + dc] = 1 if max(abs(dr), abs(dc)) != 1 else 0
    M[4 * version + 9][8] = 1  # dark module
    reserved = [[M[r][c] is not None for c in range(size)] for r in range(size)]
    for i in range(9):  # format areas
        if i < size: reserved[8][i] = reserved[i][8] = True
    for i in range(8): reserved[8][size - 1 - i] = reserved[size - 1 - i][8] = True
    # place data
    bitstr = ''.join(format(b, '08b') for b in final)
    bi = 0; up = True; c = size - 1
    D = [[0] * size for _ in range(size)]
    while c > 0:
        if c == 6: c -= 1
        rows = range(size - 1, -1, -1) if up else range(size)
        for r in rows:
            for cc in (c, c - 1):
                if not reserved[r][cc]:
                    D[r][cc] = int(bitstr[bi]) if bi < len(bitstr) else 0; bi += 1
        up = not up; c -= 2
    MASKS = [lambda r, c: (r + c) % 2 == 0, lambda r, c: r % 2 == 0, lambda r, c: c % 3 == 0, lambda r, c: (r + c) % 3 == 0,
             lambda r, c: (r // 2 + c // 3) % 2 == 0, lambda r, c: (r * c) % 2 + (r * c) % 3 == 0,
             lambda r, c: ((r * c) % 2 + (r * c) % 3) % 2 == 0, lambda r, c: ((r + c) % 2 + (r * c) % 3) % 2 == 0]
    def fmt_bits(mask):
        v = (EC_BITS[ec] << 3) | mask; d = v << 10
        g = 0b10100110111
        for i in range(14, 9, -1):
            if d & (1 << i): d ^= g << (i - 10)
        return ((v << 10) | d) ^ 0b101010000010010
    def build(mask):
        G = [row[:] for row in M]
        for r in range(size):
            for c in range(size):
                if not reserved[r][c]: G[r][c] = D[r][c] ^ (1 if MASKS[mask](r, c) else 0)
        f = fmt_bits(mask)
        bits = [(f >> i) & 1 for i in range(15)]  # bit 0 = LSB
        # around top-left
        coords1 = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8), (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
        coords2 = [(size - 1, 8), (size - 2, 8), (size - 3, 8), (size - 4, 8), (size - 5, 8), (size - 6, 8), (size - 7, 8),
                   (8, size - 8), (8, size - 7), (8, size - 6), (8, size - 5), (8, size - 4), (8, size - 3), (8, size - 2), (8, size - 1)]
        for i in range(15):
            b = bits[14 - i]
            (r1, c1), (r2, c2) = coords1[i], coords2[i]
            G[r1][c1] = b; G[r2][c2] = b
        G[4 * version + 9][8] = 1
        return G
    def penalty(G):
        p = 0
        for line in G + [list(col) for col in zip(*G)]:
            run = 1
            for i in range(1, size):
                if line[i] == line[i - 1]: run += 1
                else:
                    if run >= 5: p += run - 2
                    run = 1
            if run >= 5: p += run - 2
            s = ''.join(map(str, line))
            for pat in ('10111010000', '00001011101'): p += 40 * s.count(pat) if pat in s else 0
        for r in range(size - 1):
            for c in range(size - 1):
                if G[r][c] == G[r][c + 1] == G[r + 1][c] == G[r + 1][c + 1]: p += 3
        dark = sum(map(sum, G)); k = abs(dark * 20 - size * size * 10) // (size * size)
        return p + 10 * k
    best = force_mask if force_mask is not None else min(range(8), key=lambda m: penalty(build(m)))
    return build(best), best

def to_svg_path(G, border=1):
    parts = []
    for r, row in enumerate(G):
        for c, v in enumerate(row):
            if v: parts.append('M%d %dh1v1h-1z' % (c + border, r + border))
    return ''.join(parts)
