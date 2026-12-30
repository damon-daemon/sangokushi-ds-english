"""English names at draw time. Every string of the game goes through one drawer (0x02029808): its entry is hooked (ENTRY), the string is expanded into a buffer and that is drawn.
  - Japanese name -> English, longest key first; family name (S) + given name (G) directly behind it = "Family Given" (full names need no entry of their own).
  - 2 or more spaces at the start of a line before a name (short names centred by the game) are dropped: English names need the room.
  - any other run of 2 or more spaces = a column: the text behind it stays where the 6 px letters of the game put it: TAB 0x1f, 0x20 + pixels (handled by the word-wrap hook, patch.WRAP).
Dictionary: IDX = u32 n, n x (u16 first character big-endian value, u16 offset into BLOB), sorted. BLOB = per first character, longest key first: u8 flags | length of the rest of the key,
rest of the key, English, NUL; 0 ends the group. Dict.expand is the model of the ARM code; build() checks every pair with it, tools/hooktest.py compares the two."""
import struct
import nameentry
ANY, G, S = 0x20, 0x40, 0x80; ALL = ANY | G | S; CAP = 1024; SPACE = 4; TAB = 0x1f; DRAWER = 0x02029808
PARAMS = {0x3d: 2, 0x42: 1, 0x43: 1, 0x45: 1, 0x52: 1, 0x56: 1}     # bytes after ESC + letter
lead = lambda c: 0x81 <= c <= 0x9f or 0xe0 <= c <= 0xfc
low = lambda c: 0x61 <= c <= 0x7a
class Dict:
    def __init__(self, widths): self.ent, self.w = {}, widths
    def lookup(self, s, i, mask):
        for n in range(min(len(s) - i, 33), 1, -1):
            e = self.ent.get(s[i:i + n])
            if e and e[1] & mask: return e[0], n, e[1]
    def expand(self, s):
        o, i, sx, dx, w = bytearray(), 0, 0, 0, self.w
        def put(e):
            nonlocal dx
            o.extend(e); dx += sum(w[c] for c in e)
        while i < len(s) and len(o) < CAP - 64:
            c = s[i]
            if lead(c) and i + 1 < len(s):
                h = self.lookup(s, i, ANY)
                if not h and sx == 0 and (i + 2 == len(s) or s[i + 2] == 10): h = self.lookup(s, i, ALL)
                if not h: o += s[i:i + 2]; i += 2; sx += 12; dx += 12; continue
                if len(o) > 1 and low(o[-1]) and o[-2] != 0x1b: put(b' ')
                put(h[0]); i += h[1]; sx += 6 * h[1]
                if h[2] & S and (g := self.lookup(s, i, G)): put(b' ' + g[0]); i += g[1]; sx += 6 * g[1]
                continue
            if c == 0x20:
                j = i
                while j < len(s) and s[j] == 0x20: j += 1
                if j - i >= 2:
                    if dx == 0 and (not o or o[-1] == 10) and j + 1 < len(s) and lead(s[j]) and self.lookup(s, j, ANY): sx += 6 * (j - i); i = j; continue
                    sx += 6 * (j - i); i = j; p = sx - dx
                    if p < SPACE: put(b' ')
                    else:
                        while p > 0: n = min(p, 192); o += bytes([TAB, 0x20 + n]); dx += n; p -= n
                    continue
            if c == 0x1b:
                n = 2 + PARAMS.get(s[i + 1] if i + 1 < len(s) else 0, 0); o += s[i:i + n]
                if s[i + 1:i + 2] == b'=': sx = dx = 0
                i += n; continue
            o.append(c); i += 1
            if c == 10: sx = dx = 0
            else: sx += 6; dx += w[c] if c < 0x80 else 6
        return bytes(o)
def second(k):
    """the same name with the other code (FA40-FC4B) of the characters that have two; Python only writes ED40-EEFC, the game has both"""
    o = bytearray(); i = 0
    while i < len(k): n = 2 if lead(k[i]) else 1; o += OTHER.get(k[i:i + n], k[i:i + n]); i += n
    return bytes(o)
OTHER = {}
for _a in range(0xfa, 0xfd):
    for _b in range(0x40, 0xfd):
        try: _c = bytes([_a, _b]).decode('cp932').encode('cp932')
        except UnicodeDecodeError: continue
        if _c != bytes([_a, _b]): OTHER[_c] = bytes([_a, _b])
def build(pairs, fam, giv, not_alone, _, widths):
    d = Dict(widths); enc = {j.encode('cp932'): (j, e.encode('ascii')) for j, e in pairs.items()}; enc.update({second(k): v for k, v in enc.items()}); after = set()
    for k, (j, e) in enc.items():
        if j in not_alone: after.add(k)     # names of one character (Wu, Ye, Wan, Qiao) are swapped anywhere: no Japanese text is left around them
        f = (0 if k in after else ANY) | (S if j in fam else 0) | (G if j in giv else 0) or G
        if f != ANY: d.ent[k] = e, f
    for _ in range(3):                  # what does not compose gets its own entry
        bad = [k for k, (j, e) in enc.items() if k not in after and d.expand(k) != e]
        for k in bad: d.ent[k] = enc[k][1], d.ent[k][1] if k in d.ent else ANY
    assert not bad, [enc[k][0] for k in bad[:10]]
    return d
def pack(d):
    groups = {}
    for k, (e, f) in d.ent.items(): assert len(k) - 2 < 32 and len(e) < 48; groups.setdefault(k[:2], []).append((k, e, f))
    blob, idx = bytearray(), []
    for first in sorted(groups):
        idx.append((first[0] << 8 | first[1], len(blob)))
        for k, e, f in sorted(groups[first], key=lambda x: -len(x[0])): blob += bytes([f | len(k) - 2]) + k[2:] + e + b'\0'
        blob.append(0)
    assert len(blob) < 0x10000; r = struct.pack('<I', len(idx)) + b''.join(struct.pack('<HH', *x) for x in idx) + blob; return r + bytes(-len(r) % 4)
ENTRY = '''
entry:
    push {{r1, r2, r3, lr}}
    bl expand
    bl {check}                  @ patch.fitcheck: narrow letters?
    pop {{r1, r2, r3, lr}}
    push {{r4, r5, r6, r7, r8, sb, sl, lr}}
    b {back}
measure:                        @ r0 = string -> r0 = width as drawn, in units of 6 px (rounded up): replaces strlen where the game multiplies the length by 6
    push {{r1, r2, r3, ip, lr}}
    bl expand
    ldr r3, p_widths
    mov r2, #5
width:
    ldrb r1, [r0], #1
    cmp r1, #0
    beq measured
    cmp r1, #{tab}
    ldrbeq r1, [r0], #1
    subeq r1, r1, #0x20
    beq widen
    cmp r1, #0x1b
    addeq r0, r0, #2
    beq width
    cmp r1, #0x80
    ldrblo r1, [r3, r1]
    movhs r1, #6
widen:
    add r2, r2, r1
    b width
measured:
    ldr r1, sixth
    mul r0, r2, r1
    lsr r0, r0, #18
    pop {{r1, r2, r3, ip, pc}}
sixth:
    .word 43691
expand:                         @ r0 = string -> r0 = buffer. r4 source, r5 output, r6 / r7 x in the source (6 px a byte) / in the output, r8 dictionary, sb widths, sl end
    push {{r4, r5, r6, r7, r8, sb, sl, lr}}
    mov r4, r0
    ldr r5, p_buf
    mov r6, #0
    mov r7, #0
    ldr r8, p_idx
    ldr sb, p_widths
    add sl, r5, #{limit}
loop:
    ldrb r0, [r4]
    cmp r0, #0
    beq done
    cmp r5, sl
    bhs done
    cmp r0, #0x81
    blo single
    cmp r0, #0x9f
    bls double
    cmp r0, #0xe0
    blo single
    cmp r0, #0xfc
    bhi single
double:
    ldrb r1, [r4, #1]
    cmp r1, #0
    beq single
    mov r0, r4
    mov r1, #{any}
    bl lookup
    cmp r0, #0
    bne hit
    cmp r6, #0
    bne nohit
    ldrb r1, [r4, #2]
    cmp r1, #0
    cmpne r1, #0xa
    bne nohit
    mov r0, r4
    mov r1, #{all}
    bl lookup
    cmp r0, #0
    bne hit
nohit:
    ldrb r0, [r4], #1
    strb r0, [r5], #1
    ldrb r0, [r4], #1
    strb r0, [r5], #1
    add r6, r6, #12
    add r7, r7, #12
    b loop
hit:
    ldr r3, p_buf
    add r3, r3, #1
    cmp r5, r3
    bls nospace
    ldrb r3, [r5, #-1]
    sub r3, r3, #0x61
    cmp r3, #25
    bhi nospace
    ldrb r3, [r5, #-2]
    cmp r3, #0x1b
    beq nospace
    bl putspace
nospace:
    bl putname
    tst r2, #{s}
    beq loop
    mov r0, r4
    mov r1, #{g}
    bl lookup
    cmp r0, #0
    beq loop
    bl putspace
    bl putname
    b loop
putspace:
    mov r3, #0x20
    strb r3, [r5], #1
    add r7, r7, #{space}
    bx lr
putname:                        @ r0 English, r1 length of the key
    add r4, r4, r1
    add r6, r6, r1, lsl #1
    add r6, r6, r1, lsl #2
name:
    ldrb r3, [r0], #1
    cmp r3, #0
    bxeq lr
    strb r3, [r5], #1
    ldrb r3, [sb, r3]
    add r7, r7, r3
    b name
single:
    cmp r0, #0x20
    beq spaces
    cmp r0, #0x1b
    beq escape
copy:
    add r4, r4, #1
    strb r0, [r5], #1
    cmp r0, #0xa
    moveq r6, #0
    moveq r7, #0
    beq loop
    add r6, r6, #6
    cmp r0, #0x80
    ldrblo r1, [sb, r0]
    movhs r1, #6
    add r7, r7, r1
    b loop
spaces:
    ldrb r1, [r4, #1]
    cmp r1, #0x20
    bne copy
run:
    ldrb r1, [r4]
    cmp r1, #0x20
    addeq r4, r4, #1
    addeq r6, r6, #6
    beq run
    cmp r7, #0
    bne column
    ldr r3, p_buf               @ start of a line? (nothing drawn yet and only these spaces before)
    cmp r5, r3
    beq centred
    ldrb r3, [r5, #-1]
    cmp r3, #0xa
    bne column
centred:
    mov r0, r4
    ldrb r1, [r4]
    cmp r1, #0x81
    blo column
    mov r1, #{any}
    bl lookup
    cmp r0, #0
    bne loop
column:
    sub r1, r6, r7
    cmp r1, #{space}
    bge tabs
    bl putspace
    b loop
tabs:
    cmp r1, #192
    movle r2, r1
    movgt r2, #192
    mov r3, #{tab}
    strb r3, [r5], #1
    add r3, r2, #0x20
    strb r3, [r5], #1
    add r7, r7, r2
    subs r1, r1, r2
    bgt tabs
    b loop
escape:
    ldrb r1, [r4, #1]
    mov r2, #2
    cmp r1, #0x3d
    moveq r2, #4
    moveq r6, #0
    moveq r7, #0
    cmp r1, #0x42
    cmpne r1, #0x43
    cmpne r1, #0x45
    cmpne r1, #0x52
    cmpne r1, #0x56
    moveq r2, #3
esc:
    ldrb r0, [r4]
    cmp r0, #0
    beq done
    add r4, r4, #1
    strb r0, [r5], #1
    subs r2, r2, #1
    bne esc
    b loop
done:
    mov r0, #0
    strb r0, [r5]
    ldr r0, p_buf
    pop {{r4, r5, r6, r7, r8, sb, sl, pc}}
lookup:                         @ r0 = text, r1 = flags wanted -> r0 = English or 0, r1 = length of the key, r2 = flags
    push {{r4, r5, r6, r7, lr}}
    ldrb r2, [r0]
    sub r3, r2, #0xf1
    cmp r3, #8
    blo token
    ldrb r3, [r0, #1]
    orr r2, r3, r2, lsl #8
    ldr r5, [r8]
    add r3, r8, #4
    mov r4, #0
find:                           @ first r4 <= entry < r5
    cmp r4, r5
    bhs none
    add r6, r4, r5
    mov r6, r6, lsr #1
    mov r7, r6, lsl #2
    ldrh ip, [r3, r7]
    cmp ip, r2
    beq found
    addlo r4, r6, #1
    movhi r5, r6
    b find
none:
    mov r0, #0
    pop {{r4, r5, r6, r7, pc}}
found:
    add r7, r7, #2
    ldrh r7, [r3, r7]
    ldr r5, [r8]
    add r3, r3, r5, lsl #2
    add r3, r3, r7
    add r0, r0, #2
entries:
    ldrb r2, [r3], #1
    cmp r2, #0
    beq none
    and r4, r2, #31
    tst r2, r1
    beq skip
    mov r5, #0
match:
    cmp r5, r4
    beq yes
    ldrb r6, [r3, r5]
    ldrb r7, [r0, r5]
    add r5, r5, #1
    cmp r6, r7
    beq match
skip:
    add r3, r3, r4
rest:
    ldrb r6, [r3], #1
    cmp r6, #0
    bne rest
    b entries
yes:
    add r0, r3, r4
    add r1, r4, #2
    pop {{r4, r5, r6, r7, pc}}
token:                          @ name of a created officer (tools/nameentry.py): F1-F8 -> letters in the record with that name
    adr r7, tables
tables1:
    ldr r3, [r7], #4
    cmp r3, #0
    beq unknown
    ldr r4, [r7], #4
record:
    mov r5, #0
same:
    add r6, r3, r5
    ldrb r6, [r6, #13]
    ldrb ip, [r0, r5]
    cmp r6, ip
    bne other
    add r5, r5, #1
    cmp r5, #6
    blo same
    add r0, r3, #20
    b known
other:
    add r3, r3, #36
    subs r4, r4, #1
    bne record
    b tables1
unknown:
    adr r0, question
known:
    mov r1, #6
    mov r2, #{any}
    pop {{r4, r5, r6, r7, pc}}
question:
    .word 0x003f3f3f
tables:
    {tables}
    .word 0
p_buf:
    .word {buf}
p_idx:
    .word {idx}
p_widths:
    .word {widths}
'''
def source(buf, idx, widths, check):
    s = ENTRY.format(check=check, back=DRAWER + 4, limit=CAP - 64, any=ANY, all=ALL, s=S, g=G, space=SPACE, tab=TAB, buf=buf, idx=idx, widths=widths, tables='\n    '.join(f'.word {a}, {n}' for a, n in nameentry.TABLES))
    return '\n'.join(l.split('@')[0] for l in s.split('\n'))
