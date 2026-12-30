"""Changes to the program (arm9). EXTRA = new memory: the heap arena starts at the literal ARENA; it is moved up and the room in front becomes one more autoload section:
moved strings and glyph texts (build.py), our code with the width table, name dictionary, letters for the glyph texts; behind it zeroed buffers. Addresses: notes/survey.md. Test after every change: tools/hooktest.py"""
import struct
import keystone, ndspy.code
import namedict, nameentry, narrow
B = 0x02000000; EXTRA = 0x02323d60; ARENA = 0x0200514c
HALF_FONT, HALF_LIST = 0x02127954, 0x020ffa60          # 24 bytes per glyph (6 x 12, 2 bits); list of 288 characters
FULL_FONT = 0x02129d54                                 # 36 bytes per glyph (12 x 12, 2 bits)
PEN, EDGE, LEFT = 0x021e26ce, 0x0211a118, 0x021e26ca   # u16 each
SPACE, TAB = namedict.SPACE, namedict.TAB; PRINTBUF, ROLLBUF = 1024, 256
DRAWER = namedict.DRAWER
STRLEN = 0x02015d54                                    # length in bytes; these places use it to set a name in the middle or at the right:
CENTRED = [*(('01', a) for a in (0x022fc658, 0x022fc6bc, 0x022fdd98)), ('02', 0x0230a528)]
GUIDE = 0x020eb128                                     # table of the lines for the guide line of the map
u32 = lambda a, x: struct.unpack_from('<I', a, x - B)[0]
def w32(a, at, old, new, base=B):
    v = struct.unpack_from('<I', a, at - base)[0]; assert v == old, f'{at:08x}: {v:08x}, expected {old:08x}'; struct.pack_into('<I', a, at - base, new)
def asm(src, at):
    b = bytes(keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM).asm('\n'.join(l.split('@')[0] for l in src.split('\n')), at)[0])
    assert not any(b[i:i + 3] == b'\xfe\xff\xff' and b[i + 3] & 0xe == 0xa for i in range(0, len(b), 4)), 'branch to itself'; return b      # keystone does that with a conditional bl to a later label
word = lambda src, at: struct.unpack('<I', asm(src, at))[0]
# wrap: top of the drawer's loop, for 'cmp r5, #0xa' (r5 = character, r4 -> it; r8 = 1 right after an automatic break). The game breaks a line only when the pen is past the edge; here a space becomes a line break
# when the word after it would end past the edge, or when a line was just broken (the game drops that one). An edge of 255 or more = the screen (256).
# advance: for 'add r0, r0, #6'. Digits 6 px (columns of numbers); a space SPACE px between words, 6 px next to another space or a digit (padding of numbers).
# gadv / sadv: advance of the glyph texts (r4 -> glyph number) in the drawers / in the scrolling guide line; gwidth: length of a guide line. print4 / print0: buffer of printf (was 151 bytes on the stack).
CODE = '''
    b wrap
    b advance
    b gadv
    b sadv
    b gwidth
    b print4
    b print0
    b rollw
    b rollcol
wrap:
    cmp r5, #{TAB}
    beq tab
    cmp r5, #0x20
    bne out
    cmp r8, #0
    movne r5, #0xa
    bne out
    ldr r3, pnarrow         @ narrow = one line in a field
    ldr r3, [r3]
    cmp r3, #0
    bne out
    ldrb r3, [r4, #-1]      @ never at the start of a string or line: padding of a number (the game lets the last character stand out over the edge)
    cmp r3, #0x20
    bls out
    push {{r4, r6}}
    ldr r0, pen
    ldrh ip, [r0]
    add ip, ip, #{SPACE}
    adr r6, table
    add r2, r4, #1
next:
    ldrb r3, [r2], #1
    cmp r3, #0x1b           @ colour codes do not end a word
    beq esc
    cmp r3, #0x20
    bls end
    cmp r3, #0x80
    ldrblo r1, [r6, r3]
    addlo ip, ip, r1
    blo next
    cmp r3, #0x9f
    bls double
    cmp r3, #0xe0
    addlo ip, ip, #6
    blo next
double:
    add ip, ip, #12
    ldrb r3, [r2], #1
    cmp r3, #0
    bne next
    b end
esc:
    ldrb r3, [r2], #1
    cmp r3, #0x43
    cmpne r3, #0x42
    bne end
    ldrb r3, [r2], #1
    cmp r3, #0
    bne next
end:
    pop {{r4, r6}}
    ldr r3, edge
    ldrh r3, [r3]
    cmp r3, #0xff
    blo test
    mov r3, #0x100
test:
    cmp ip, r3
    movgt r5, #0xa
out:
    cmp r5, #0xa
    bx lr
tab:
    ldrb r2, [r4, #1]!
    ldr r0, pen
    ldrh r3, [r0]
    sub r2, r2, #0x20
    add r3, r3, r2
    strh r3, [r0]
    ldrb r7, [r4, #1]       @ the drawer looks at the next character when the pen is exactly at the edge
    b out
advance:
    ldr r2, pnarrow
    ldr r3, [r2]
    cmp r3, #0
    beq normal
    ldr r2, [r2, #4]
    cmp r5, #0x80
    ldrblo r1, [r2, r5]
    movhs r1, #6
    add r0, r0, r1
    bx lr
normal:
    cmp r5, #0x20
    beq space
    cmp r5, #0x80
    adrlo r2, table
    ldrblo r1, [r2, r5]
    movhs r1, #6
    add r0, r0, r1
    bx lr
space:
    ldrb r2, [r4, #-1]
    ldrb r3, [r4, #1]
    mov r1, #{SPACE}
    cmp r2, #0x20
    cmpne r3, #0x20
    moveq r1, #6
    sub r3, r3, #0x30
    cmp r3, #9
    movls r1, #6
    add r0, r0, r1
    bx lr
gadv:                       @ for 'add r6, r6, r0', r0 = step of the caller
    ldrh r1, [r4]
    ldr r2, first
    sub r1, r1, r2
    cmp r1, #95
    adrlo r2, letters
    ldrblo r0, [r2, r1]
    add r6, r6, r0
    bx lr
rollcol:                    @ for 'cmp r7, #0xc' of the officer roll (one pixel row of a line per frame): only the columns of the letter, or the frame gets too long and the next line is left out
    ldrh r1, [r4]
    ldr r2, first
    sub r1, r1, r2
    cmp r1, #95
    mov r0, #12
    adrlo r2, letters
    ldrblo r0, [r2, r1]
    cmp r7, r0
    bx lr
sadv:                       @ for 'add r5, r5, r7'
    ldrh r1, [r4]
    ldr r2, first
    sub r1, r1, r2
    cmp r1, #95
    mov r0, r7
    adrlo r2, letters
    ldrblo r0, [r2, r1]
    add r5, r5, r0
    bx lr
gwidth:                     @ instead of 0x0201a6b0: r0 = number of the line -> pixels + 36
    push {{r4, r5, r6, lr}}
    ldr r1, guide
    ldr r4, [r1, r0, lsl #2]
    mov r6, #36
    cmp r4, #0
    moveq r6, #12
    beq gwout
gwnext:
    ldrh r1, [r4]
    ldr r2, stop
    cmp r1, r2
    beq gwout
    mov r0, #12
    bl gadv
    add r4, r4, #2
    b gwnext
gwout:
    mov r0, r6
    pop {{r4, r5, r6, pc}}
rollw:                      @ instead of 0x0230e960 (overlay 02): r0 -> glyph text -> width in units of 12 pixels, rounded up
    push {{r4, r5, lr}}
    mov r4, r0
    mov r5, #11
rwnext:
    ldrh r1, [r4]
    ldr r2, stop
    cmp r1, r2
    beq rwout
    mov r0, #12
    bl gadvw
    add r4, r4, #2
    b rwnext
gadvw:                      @ gadv with the sum in r5
    ldr r2, first
    sub r1, r1, r2
    cmp r1, #95
    adrlo r2, letters
    ldrblo r0, [r2, r1]
    add r5, r5, r0
    bx lr
rwout:
    mov r0, #0
rwdiv:
    subs r5, r5, #12
    addge r0, r0, #1
    bge rwdiv
    pop {{r4, r5, pc}}
print4:
    ldr r4, printbuf
    bx lr
print0:
    ldr r0, printbuf
    bx lr
pen: .word {PEN}
pnarrow: .word {NARROW}
edge: .word {EDGE}
first: .word {FIRST}
guide: .word {GUIDE}
stop: .word 0xfff2
printbuf: .word {PRINT}
table: .space 32
letters: .space 96
'''
# Narrow letters: a call in FIT goes to a stub that notes the width of the field; the drawer's entry (fitcheck) compares it with the text and sets NARROW until the next text. A narrow text gets the glyph numbers NUM + character - 32.
# skills: list of an officer's skills (r1 = 0) or of the unit in battle (r1 = 1): only the ones he has, one after another in 4 columns (5 / 6 columns from 21 / 26 skills on), the special ones in the last row.
NUM = 0x200; SKILLS = 0x0216f214
FITCODE = '''
    b fitcheck
    b nglyph
    b naddr
    b skills
fitw: .word 0
narrow: .word 0
ptable: .word {ntable}
wtable: .word {wtable}
nfont: .word {nfont}
fitcheck:                   @ r0 = expanded text, kept
    ldr r2, fitw
    mov r1, #0
    str r1, fitw
    str r1, narrow
    cmp r2, #0
    bxeq lr
    push {{r0, r4, lr}}
    ldr r3, wtable
    mov r4, #0
    mov ip, #0              @ ip = end of the last letter: a gap behind the text does not count
fnext:
    ldrb r1, [r0], #1
    cmp r1, #0x20
    blo fctl
    ldreq r1, [r3, #0x20]
    andeq r1, r1, #255
    addeq r4, r4, r1
    beq fnext
    cmp r1, #0x80
    ldrblo r1, [r3, r1]
    movhs r1, #6
    add r4, r4, r1
    mov ip, r4
    b fnext
fctl:
    cmp r1, #0
    beq fend
    cmp r1, #{TAB}
    ldrbeq r1, [r0], #1
    subeq r1, r1, #0x20
    addeq r4, r4, r1
    cmp r1, #0x1b
    addeq r0, r0, #2
    b fnext
fend:
    cmp ip, r2
    movgt r1, #1
    strgt r1, narrow
    pop {{r0, r4, pc}}
nglyph:                     @ instead of 0x020297ac: r0 = character -> number of its glyph
    ldr r1, narrow
    cmp r1, #0
    beq {char}
    sub r1, r0, #0x21
    cmp r1, #0x5e
    bhs {char}
    add r0, r0, #{NUMC}
    bx lr
naddr:                      @ entry of 0x0208c228: r0 = number -> address
    subs r1, r0, #{NUM}
    blo nold
    cmp r1, #95
    bhs nold
    ldr r2, nfont
    add r1, r1, r1, lsl #1
    add r0, r2, r1, lsl #3
    bx lr
nold:
    push {{r0, r1, r2, r3}}
    b 0x0208c22c
skills:
    push {{r4, r5, r6, r7, r8, sb, sl, fp, lr}}
    sub sp, sp, #52
    mov r8, r0
    mov sb, r1
    ldr r5, stable
    mov r4, #0
    mov r7, #0
sget:
    ldrh r1, [r5, #4]
    ldrh r2, [r5, #6]
    cmp sb, #0
    bne sbattle
    mov r0, r8
    cmp r2, #1
    adr lr, sgot
    blo 0x02029160
    beq 0x020291c8
    b 0x0209dfbc
sbattle:
    cmp r2, #1
    ldrlo r0, slist0
    ldreq r0, slist1
    ldrbls r0, [r0, r1]
    bls sgot
    mov r0, r1
    bl 0x02316d10
sgot:
    strb r0, [sp, r4]
    ldrh r2, [r5, #6]
    cmp r2, #2
    beq sspec
    cmp r0, #0
    addne r7, r7, #1
sspec:
    add r5, r5, #8
    add r4, r4, #1
    cmp r4, #44
    blo sget
    mov fp, #4              @ fp = columns, r8 = their width
    mov r8, #60
    cmp r7, #20
    movhi fp, #5
    movhi r8, #48
    cmp r7, #25
    movhi fp, #6
    movhi r8, #40
    str r7, [sp, #44]
    mov r6, #0              @ r6 = pass: 0 = skills with a level, 1 = special ones
    mov r7, #0              @ r7 = place in the list
spass:
    ldr r5, stable
    mov r4, #0
snext:
    ldrb sl, [sp, r4]
    cmp sl, #0
    beq sskip
    ldrh r2, [r5, #6]
    cmp r2, #2
    movne r2, #0
    moveq r2, #1
    cmp r2, r6
    bne sskip
    mov r0, #0
    bl 0x020296ac
    mov r0, r7
    mov r1, #0x6b
srow:
    cmp r0, fp
    subhs r0, r0, fp
    addhs r1, r1, #13
    bhs srow
    cmp r1, #0xb0
    bhs sout
    mul r2, r0, r8
    add r0, r2, #9
    bl 0x0202a020
    sub r0, r8, #12
    str r0, fitw
    adr r0, sfmt
    ldr r1, [r5]
    bl 0x02029fa4
    add r7, r7, #1
    cmp r6, #0
    bne sskip
    mov r0, #6
    cmp sb, #0
    bne scolb
    cmp sl, #1
    moveq r0, #0
    cmp sl, #9
    moveq r0, #3
    b scol
scolb:
    cmp sl, #6
    moveq r0, #3
scol:
    bl 0x020296ac
    adr r0, sfmt2
    mov r1, sl
    bl 0x02029fa4
sskip:
    add r5, r5, #8
    add r4, r4, #1
    cmp r4, #44
    blo snext
    add r6, r6, #1
    cmp r6, #2
    bhs sout
    add r0, fp, fp, lsl #2  @ special ones: last row
    cmp r7, r0
    movlo r7, r0
    b spass
sout:
    mov r0, #0
    bl 0x020296ac
    add sp, sp, #52
    pop {{r4, r5, r6, r7, r8, sb, sl, fp, pc}}
stable: .word {SKILLS}
slist0: .word 0x02319b8c
slist1: .word 0x02319b7c
sfmt: .word 0x00007325
sfmt2: .word 0x6425231f, 0
fitp:
    str ip, fitw
    b 0x02029fa4
fitd:
    str ip, fitw
    b {DRAWER}
{stubs}
'''
FITENTRIES = 'fitcheck nglyph naddr skills'.split(); PRINTF = 0x02029fa4; FITHEAD = 4 * len(FITENTRIES) + 8      # fitw, narrow = the two words behind the branches
# call that prints a text -> pixels up to the next thing on the screen (measured with tools/dev/textlog.py); (overlay, address) or address in arm9
STUBS = {}               # filled by apply(), for hooktest.py
FIT = {
    0x020c6244: 47, 0x02036508: 48, 0x02037018: 48, 0x02037238: 48, 0x02037630: 48, 0x020376b0: 40, 0x0203770c: 44, 0x02037c2c: 52, 0x02037edc: 48,                                                                 # lists: officers, new officers, cities (name, governor, strategist), rulers, castles
    0x0203652c: 30, 0x02037174: 30, 0x020373d8: 30,                                                 # lists: post ("Strategist" ran into the loyalty)
    0x0205d984: 52, 0x0205d9b4: 52, 0x0205d9f8: 52, 0x0205da28: 52,                 # negotiation: names in the window with the terms
    0x020b16e4: 24,                                                                 # duel: names above the bars
    0x020a45b0: 52, 0x020a4648: 52, 0x020a46e0: 52,                                 # city panel: ruler, strategist, governor
    0x0207cc14: 42, 0x0207cc5c: 42, 0x0207ccd8: 42, 0x0207d310: 50, 0x0207d63c: 50, 0x020ca5e8: 50, 0x020ca72c: 50, 0x020ca7a4: 50,     # choice of the ruler, settings
    ('01', 0x022fc7b0): 43, ('01', 0x022fc828): 43, ('01', 0x022fc86c): 66, ('01', 0x022fc8b0): 46, 0x020c05e4: 60,        # battle: rulers, commanders, unit window
    0x02063580: 43, 0x020635f0: 28, 0x02063694: 46, 0x0209b5e0: 43, 0x0209b638: 46,  # officer panel: name, post, city
}
NOKANA = [0x0206353c, 0x0207d2f0, 0x0207d618, 0x02086334, 0x0209b00c, 0x0209b5b8, 0x020a45dc, 0x020a4674, 0x020a470c, 0x020ca74c, 0x020ca7c4, ('00', 0x02316500), ('02', 0x022ff370), ('02', 0x022ff40c), ('02', 0x023006fc)]      # Japanese readings above names: not drawn
CLEAR = {('01', 0x022fc798): (58, 48), ('01', 0x022fc810): (58, 48), ('01', 0x022fc844): (36, 68), ('01', 0x022fc888): (36, 46), ('01', 0x022fc5a8): (24, 34), ('01', 0x022fc5ec): (24, 30), 0x020c059c: (36, 62),
    0x020a458c: (42, 56), 0x020a4610: (42, 56), 0x020a46a8: (42, 56), 0x02059708: (36, 52), 0x020a494c: (36, 52), 0x020a4994: (36, 52)}       # call that clears a field: its width (old, new)
JOINBUF = 256; JOINED = {0x021dd814: 65, 0x021e2d8c: 2}      # buffers in which the game joins sentences (52 bytes each: too small for English, other data behind them) -> number of pointers
COMMAS = 0x0211ac60, 0x02170dc4        # Japanese comma alone ("HP, Morale dropped.", a list of names) -> ", "
CHANGES = [        # single instructions
    *(('01', x, 'mov r0, #50', 'mov r0, #62') for x in (0x0230a924, 0x0230a97c, 0x0230a9d4, 0x0230aa2c, 0x0230aa84, 0x0230aadc, 0x0230ab34, 0x0230ab8c)),      # help: descriptions behind longer labels
    *(('01', x, 'mov r0, #50', 'mov r0, #82') for x in (0x0230eb1c, 0x0230eba0, 0x0230ebf8, 0x0230ec7c, 0x0230ed00)),
    *(('A9', x, 'mov r0, #86', 'mov r0, #76') for x in (0x020d614c, 0x020d6394, 0x020d6608, 0x020d6850, 0x020d6a98, 0x020d6d0c, 0x020d70ec)),      # challenges: name of the player, "Level:" follows
    ('01', 0x022fc788, 'mov r0, #0x1e', 'mov r0, #29'), ('01', 0x022fc79c, 'mov r0, r4', 'mov r0, #29'), ('01', 0x022fc800, 'mov r0, #0x1e', 'mov r0, #29'), ('01', 0x022fc814, 'mov r0, r4', 'mov r0, #29'),      # battle: names of the rulers start at x 22
    ('01', 0x022fc710, 'asr r1, r0, #1', 'mov r1, r5'), ('01', 0x022fc714, 'mov r0, #0xc', 'mov r0, #6'),        # title of the battle: "Battle" stands behind the true width of the place
    ('A9', 0x020b16f0, 'add r0, r4, #0x2a', 'add r0, r4, #0x2e'),        # duel: "War" behind the name on the left
    ('A9', 0x02023cf4, 'bl 0x02015d70', 'mov r0, r0'),        # the game copies an empty name INTO the text "New Ruler" (arguments swapped; the only case: harmless there, here the text is shared)
    ('A9', 0x020c058c, 'mov r0, #0x9b', 'mov r0, #132'), ('A9', 0x020c05d0, 'mov r0, r5', 'mov r0, #132'),         # unit window: name starts at x 132
    ('A9', 0x0206a8b8, 'mov r2, r0', 'mov r3, r0'), ('A9', 0x0206a8c4, 'ldr r3, [sp, #0x20]', 'ldr r2, [sp, #0x20]'), ('A9', 0x0206a914, 'mov r2, r0', 'mov r3, r0'), ('A9', 0x0206a920, 'ldr r3, [sp, #0x20]', 'ldr r2, [sp, #0x20]'),      # "army" + verb + city
]
def fit_code(w, px, at):
    """narrow letters, stubs -> bytes, {entry: address}, narrow widths"""
    nw, nf = narrow.glyphs(px, w); lim = sorted(set(FIT.values())); stubs = '\n'.join(f'mov ip, #{v}\nb fitp\nmov ip, #{v}\nb fitd' for v in lim); src = lambda n: FITCODE.format(TAB=TAB, SPACE=SPACE, NUM=NUM, NUMC=NUM - 32, SKILLS=SKILLS, DRAWER=DRAWER, char=0x020297ac, stubs=stubs, ntable=at + n, wtable=at + n + 128, nfont=at + n + 256)
    n = len(asm(src(0x1000), at)); c = asm(src(n), at); assert len(c) == n; e = {x: at + 4 * i for i, x in enumerate(FITENTRIES)}; k = n - 16 * len(lim)
    for i, v in enumerate(lim): e[v, PRINTF], e[v, DRAWER] = at + k + 16 * i, at + k + 16 * i + 8
    return c + nw + w + nf, e, nw
ENTRIES = 'wrap advance gadv sadv gwidth print4 print0 rollw rollcol'.split()
assert CODE[:CODE.index('wrap:')].split() == [x for e in ENTRIES for x in ('b', e)]      # the branches at the start of CODE
def glyphs(a):
    """{character: 12 rows of 6 values} of the half-width letters"""
    f, l = HALF_FONT - B, HALF_LIST - B; out = {}
    for c in range(0x21, 0x7f):
        n = a.find(bytes([c]), l, l + 288) - l
        if n >= 0: g = a[f + 24 * n:][:24]; out[c] = n, [[g[y * 2 + x // 4] >> 6 - 2 * (x & 3) & 3 for x in range(6)] for y in range(12)]
    return out
def fonts(a):
    """"!" (glyph 0 = "nothing" for the drawers) moves to the unused glyph 281, ":" gets the dots of ".", all letters go to the left edge of their cell. -> (128 widths, 95 letters as full-width glyphs)"""
    f, l = HALF_FONT - B, HALF_LIST - B; assert a[l] == 0x21 and a[l + 281] == 0xa5 and not any(a[f + 24 * 281:f + 24 * 282])
    a[f + 24 * 281:f + 24 * 282] = a[f:f + 24]; a[l + 281] = 0x21; a[l] = 0
    dot, colon = (f + 24 * (a.find(c, l, l + 288) - l) for c in (b'.', b':')); assert a[colon:colon + 24].hex() == '0000000014002a0000000000000014002a00000000000000'
    a[colon:colon + 24] = a[dot:dot + 24]; a[colon + 8:colon + 14] = a[dot + 16:dot + 22]
    w = bytearray([6]) * 128; w[0x20] = SPACE; full = bytearray(36 * 95)
    for c, (n, px) in glyphs(a).items():
        cols = [x for x in range(6) if any(r[x] for r in px)]; assert cols, chr(c)
        x0, x1 = (0, 5) if 0x30 <= c <= 0x39 else (cols[0], cols[-1]); half = bytearray(24)
        for y in range(12):
            for x in range(x0, x1 + 1): i = x - x0; v = px[y][x] << 6 - 2 * (i & 3); half[y * 2 + i // 4] |= v; full[36 * (c - 32) + y * 3 + i // 4] |= v
        a[f + 24 * n:f + 24 * n + 24] = half; w[c] = x1 - x0 + 1
    return bytes(w), bytes(full)
def first(at):
    """(number of the glyph for the letter table if it stands near at, its address)"""
    n = -((FULL_FONT - at) // 36); assert n + 95 < 0xfff2; return n, FULL_FONT + 36 * n
def narrow_widths(a, w): return narrow.glyphs(glyphs(a), w)[0]
def letter_number(): return first(EXTRA)[0]            # the letters stand first in EXTRA, so that glyph texts can be encoded before anything else is placed
def head(full): n, at = first(EXTRA); return bytes(at - EXTRA) + full
def code(w, at, printbuf, narrow):
    """-> bytes, {entry: address}"""
    c = asm(CODE.format(TAB=TAB, SPACE=SPACE, PEN=PEN, EDGE=EDGE, FIRST=first(EXTRA)[0], GUIDE=GUIDE, PRINT=printbuf, NARROW=narrow), at); assert not any(c[-128:]); return c[:-128] + w, {e: at + 4 * i for i, e in enumerate(ENTRIES)}
def name_code(pairs, w, at, table, buf, check):
    """expander + dictionary -> bytes, {entry: address}, model"""
    d = namedict.build(pairs, set(), set(), set(), set(), w); src = lambda i: namedict.source(buf, i, table, check); size = len(asm(src(at), at)); c = asm(src(at + size), at); assert len(c) == size
    i = c.index(asm('push {r1, r2, r3, ip, lr}', at)); j = c.index(asm('push {r4, r5, r6, r7, r8, sb, sl, lr}', at), i); return c + namedict.pack(d), {'entry': at, 'measure': at + i, 'expand': at + j}, d
def name_entry(ovs, at, fitw):
    """tools/nameentry.py: hooks in overlay 00 -> code and texts of the cells"""
    b, d = ovs['00']; c, e = nameentry.code(asm, at, fitw, 'push {r3, r4, r5, r6, r7, r8, lr}')
    w32(d, 0x022fc188, word('push {r3, r4, r5, r6, r7, r8, lr}', 0), word(f'b {e["page"]}', 0x022fc188), b); w32(d, 0x02312918, word('push {r3, r4, r5, r6, r7, r8, sb, lr}', 0), word(f'b {e["printname"]}', 0x02312918), b)
    w32(d, 0x02312ae0, word('push {r0, r1, r2, r3}', 0), word(f'b {e["printread"]}', 0x02312ae0), b)
    for x in (0x02308e3c, 0x02309c08): w32(d, x, word('bl 0x023056b8', x), word(f'bl {e["okname"]}', x), b)
    for x in (0x023092dc, 0x02309f80): w32(d, x, word('mov r0, #1', 0), word('b 0x02307100', x), b)        # B on the letter page of a new officer: back to the menu, as on the kana page
    w32(d, 0x02311ea0, word('b 0x02311ec4', 0x02311ea0), word(f'b {e["edit"]}', 0x02311ea0), b); w32(d, 0x02312b2c, word('push {r4, lr}', 0), word(f'mov r0, #{nameentry.MAX}', 0), b); w32(d, 0x02312b30, word('mov r4, #7', 0), word('bx lr', 0), b)
    for t, x in (('A9', 0x020c6228), ('02', 0x0230efc4)): b2, d2 = ovs[t]; w32(d2, x, word('add r1, r1, #0xd', 0), word('add r1, r1, #0x14', 0), b2)      # list of saved games, exchange: record in a buffer that the lookup does not know -> its letters directly
    STUBS.update(e); return c + nameentry.cells(at + len(c), d, b)
def apply(a, ovs, tail, w, pairs):
    """Changes arm9 and the overlays {tag: (base, bytearray)}; fonts() was called before, tail = what already stands in EXTRA. Returns (data of EXTRA, zeroed bytes behind it)."""
    data = bytearray(tail); data += bytes(-len(data) % 4); fc, fe, _ = fit_code(w, glyphs(a), EXTRA + len(data)); data += fc + bytes(-len(fc) % 4); nar = fe['fitcheck'] + FITHEAD - 4; data += name_entry(ovs, EXTRA + len(data), nar - 4); at = EXTRA + len(data); size = len(code(w, at, 0, 0)[0]) + 3 & ~3; n = len(name_code(pairs, w, at + size, at, at, at)[0]); buf = at + size + n + 31 & ~31
    c, e = code(w, at, buf, nar); nc, ne, _ = name_code(pairs, w, at + size, at + len(c) - 128, buf + PRINTBUF, fe['fitcheck']); data += c + bytes(size - len(c)) + nc; data += bytes(buf - EXTRA - len(data)); roll = buf + PRINTBUF + namedict.CAP; joined = roll + 2 * ROLLBUF; zero = PRINTBUF + namedict.CAP + 2 * ROLLBUF + len(JOINED) * JOINBUF
    for x, old, op in ((0x02029868, 'cmp r5, #0xa', 'wrap'), (0x020299bc, 'add r0, r0, #6', 'advance'), (0x0208cd78, 'add r6, r6, r0', 'gadv'), (0x0208d2e0, 'add r6, r6, r0', 'gadv'), (0x0208ca34, 'add r6, r6, r0', 'gadv'),
                       (0x0208cf9c, 'add r6, r6, r0', 'gadv'), (0x0208ca24, 'cmp r7, #0xc', 'rollcol'), (0x0208cf8c, 'cmp r7, #0xc', 'rollcol'), (0x02018f98, 'add r5, r5, r7', 'sadv'), (0x02029c1c, 'add r4, sp, #0x21', 'print4'), (0x02029f8c, 'add r0, sp, #0x21', 'print0')): w32(a, x, word(old, x), word(f'bl {e[op]}', x))
    w32(a, 0x0202994c, word('bl 0x020297ac', 0x0202994c), word(f'bl {fe["nglyph"]}', 0x0202994c)); w32(a, 0x0208c228, word('push {r0, r1, r2, r3}', 0), word(f'b {fe["naddr"]}', 0x0208c228))
    for x, v in FIT.items():
        t, x = x if type(x) is tuple else ('A9', x); b, d = ovs[t]; old, = struct.unpack_from('<I', d, x - b); f = next(f for f in (PRINTF, DRAWER) if old == word(f'bl {f}', x)); w32(d, x, old, word(f'bl {fe[v, f]}', x), b)
    for x, (v, new) in CLEAR.items():
        t, x = x if type(x) is tuple else ('A9', x); b, d = ovs[t]; old = word(f'mov r2, #{v}', 0); y = next(y for y in range(x - 4, x - 24, -4) if struct.unpack_from('<I', d, y - b)[0] == old); w32(d, y, old, word(f'mov r2, #{new}', 0), b)
    # city in the date bar: ESC E ? = right text edge at 248 (a box shown before leaves a smaller one: "Beipin"); the text takes the place of two "%s"
    w32(ovs['A9'][1], 0x0216fb5c, 0x7325, 0x253f451b, ovs['A9'][0]); w32(ovs['A9'][1], 0x0216fb60, 0x7325, 0x73, ovs['A9'][0]); w32(ovs['A9'][1], 0x020a4a9c, 0x0216fb60, 0x0216fb5c, ovs['A9'][0])
    for x in COMMAS: w32(ovs['A9'][1], x, 0x4181, 0x202c, ovs['A9'][0])
    for t, x, old, new in CHANGES: b, d = ovs[t]; w32(d, x, word(old, x), word(new, x), b)
    for i, old in enumerate(JOINED):       # every pointer to the old buffer, in the program and the overlays
        n = 0
        for b, d in ovs.values():
            for o in range(0, len(d) - 3, 4):
                if d[o:o + 4] == struct.pack('<I', old): d[o:o + 4] = struct.pack('<I', joined + i * JOINBUF); n += 1
        assert n == JOINED[old], (hex(old), n)
    for x in NOKANA:
        t, x = x if type(x) is tuple else ('A9', x); b, d = ovs[t]; w32(d, x, word(f'bl {PRINTF}', x), word('mov r0, r0', 0), b)
    for t, x, get, end in (('A9', 0x0209b248, 'ldrh r0, [sp, #0x38]\nmov r1, #0', 0x0209b440), ('00', 0x02317504, 'mov r0, #0\nmov r1, #1', 0x023176d0)):
        b, d = ovs[t]; c2 = asm(f'{get}\nbl {fe["skills"]}\nb {end}', x); w32(d, x, word('mov r8, #0', 0), struct.unpack('<I', c2[:4])[0], b); d[x - b:x - b + len(c2)] = c2
    w32(a, 0x0201a6b0, word('push {r0, r1, r2, r3}', 0), word(f'b {e["gwidth"]}', 0x0201a6b0)); w32(a, namedict.DRAWER, word('push {r4, r5, r6, r7, r8, sb, sl, lr}', 0), word(f'b {ne["entry"]}', namedict.DRAWER))
    for t, x in CENTRED: b, d = ovs.get(t, (B, a)); w32(d, x, word(f'bl {STRLEN}', x), word(f'bl {ne["measure"]}', x), b)
    # officer roll at the end of the game: two buffers of 32 glyphs -> ROLLBUF bytes each; lines centred by their drawn width, the whole row is cleared (was x 16-233)
    for i, (old, lits, fill) in enumerate(((0x021fc1ea, (0x0208cac8, 0x0208ce0c), 0x0208cba4), (0x021fc18e, (0x0208d030, 0x0208d374), 0x0208d10c))):
        for x in lits: w32(a, x, old, roll + i * ROLLBUF)
        w32(a, fill, word('mov r2, #0x40', 0), word(f'mov r2, #{ROLLBUF}', 0))
    b, d = ovs['02']; w32(d, 0x0230e960, struct.unpack_from('<I', d, 0x0230e960 - b)[0], word(f'b {e["rollw"]}', 0x0230e960), b)
    for x in (0x0230ea0c, 0x0230ea6c, 0x0230eac4, 0x0230eb20): w32(d, x, word('mov r0, #0x10', 0), word('mov r0, #0', 0), b)
    for x in (0x0230ea18, 0x0230ea78, 0x0230ead0, 0x0230eb2c): w32(d, x, word('mov r2, #0xd9', 0), word('mov r2, #0x100', 0), b)
    STUBS.update(fe); STUBS.update(ne); w32(a, ARENA, EXTRA, buf + zero); return bytes(data), zero
def put(rom, a, extra):
    m = rom.loadArm9(); assert len(m.sections) == 3 and len(m.sections[0].data) <= len(a)
    m.sections[0].data = a[:len(m.sections[0].data)]
    m.sections.append(ndspy.code.MainCodeFile.Section(extra[0], EXTRA, extra[1])); rom.arm9 = m.save()
