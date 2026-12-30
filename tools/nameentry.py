"""Name of a created officer with Latin letters (overlay 00). Records of 36 bytes: name at +13 (3 double-byte characters), reading at +20 (15 bytes); the game shows the reading page (state 3), never the kana / kanji pages (states 1, 2):
its cells are letters now. The English name (up to MAX letters) stands in the reading; the name is a checksum of it (3 characters F1-F8 + 80-BF). While drawing (namedict.lookup, `token`) the record with that name gives the letters.
So names survive saves, link play and copies of the record, and fit wherever a name of three characters fits."""
import struct
MAX = 12; STATE, NAME, READING = 0x023190e0, 0x02319324, 0x02319bb4
CELLS, CODES = 0x02317c94, 0x023178e0                 # 89 pointers to the text of a cell, 90 x 2 bytes that it adds; cell 88 = delete, 89 = OK; cells SKIP cannot be chosen
ROWS = ("ABCDEFGHIJKLM'-", 'NOPQRSTUVWXYZ.,', 'abcdefghijklm  ', 'nopqrstuvwxyz  ', ' ' * 15, '0123456789     '); SKIP = (0x2b, 0x2c, 0x3a, 0x3b, 0x55, 0x56, 0x57)
TABLES = ((0x021c63ac, 68), (0x0221634c, 20), (0x02216a7c, 20), (0x022171ac, 20), (0x022178dc, 20), (0x02213810, 4))      # game in progress (saved), officers and rulers of the editor, their copies, received by Link Founding
ENTRY = 'okname page printname printread edit'.split()
CODE = '''
    b okname
    b page
    b printname
    b printread
    b edit
okname:                     @ instead of 0x023056b8 after OK: checksum of the reading -> name
    push {{r4, r5, r6, lr}}
    ldr r4, reading
    mov r1, #0
oklen:
    ldrb r2, [r4, r1]
    cmp r2, #0
    addne r1, r1, #1
    bne oklen
oktrim:                     @ no spaces at the end
    cmp r1, #0
    beq okempty
    sub r3, r1, #1
    ldrb r2, [r4, r3]
    cmp r2, #0x20
    bne okhash
    mov r2, #0
    strb r2, [r4, r3]
    mov r1, r3
    b oktrim
okempty:
    mov r2, #0x3f
    strb r2, [r4]
    strb r1, [r4, #1]
okhash:
    ldr r0, basis
    ldr r5, prime
oknext:
    ldrb r2, [r4], #1
    cmp r2, #0
    beq okdone
    eor r0, r0, r2
    mul r3, r0, r5
    mov r0, r3
    b oknext
okdone:
    eor r0, r0, r0, lsr #15
    ldr r4, name
    mov r5, #3
okput:
    and r1, r0, #0x3f
    add r1, r1, #0x80
    mov r2, r0, lsr #6
    and r2, r2, #7
    add r2, r2, #0xf1
    orr r1, r1, r2, lsl #8
    strh r1, [r4], #2
    mov r0, r0, lsr #9
    subs r5, r5, #1
    bne okput
    strh r5, [r4]
    pop {{r4, r5, r6, lr}}
    b 0x023056b8
page:                       @ entry of 0x022fc188 (builds the page of the state): state 1 -> 3, pen behind the last letter
    push {{r0, r1, r2, r3, lr}}
    ldr r1, state
    ldr r0, [r1, #4]
    cmp r0, #1              @ page 1 loads the upper screen, page 3 only the lower one: both, one after the other
    bne pgthree
    bl pgold
    ldr r1, state
    mov r0, #3
    str r0, [r1, #4]
pgthree:
    cmp r0, #3
    bne pgout
    ldr r2, reading
    mov r0, #0
    strb r0, [r2, #{MAX}]
pglen:
    ldrb r3, [r2, r0]
    cmp r3, #0
    addne r0, r0, #1
    bne pglen
    str r0, [r1, #0x54]
pgout:
    pop {{r0, r1, r2, r3, lr}}
pgold:
    {first}
    b 0x022fc18c
edit:                       @ first item of the edit menu: as the second one (0x02311f4c, letters typed anew), but the old name stays for changes
    ldr r2, state
    mov r0, #3
    str r0, [r2, #4]
    mov r0, #1
    str r0, [r2, #0x38]
    str r0, [r2, #0x10]
    mov r0, #0x1e
    str r0, [r2]
    str r0, [r2, #0xc]
    ldr r0, reading
    ldr r1, backup
    mov r2, #15
    bl 0x02006058
    b 0x02311fa8
printname:                  @ entry of 0x02312918(x, y, step, mode, count, characters)
    push {{r0, r1, r2, r3, lr}}
    ldr r0, [sp, #24]
    ldr r1, name
    cmp r0, r1
    bne pnold
    ldrb r0, [r1, #1]
    sub r0, r0, #0xf1
    cmp r0, #8
    bhs pnold
    pop {{r0, r1, r2, r3, lr}}
    mov r2, #{UPPER}
    b pnew
pnold:
    pop {{r0, r1, r2, r3, lr}}
    push {{r3, r4, r5, r6, r7, r8, sb, lr}}
    b 0x0231291c
printread:                  @ entry of 0x02312ae0(x, y, mode, ?): only on the line where it is typed
    cmp r0, #0x5d
    bxne lr
    mov r3, r2
    sub r0, r0, #{LEFT}
    mov r2, #{LINE}
pnew:                       @ r0 x, r1 y, r2 width, r3 mode: draws the letters
    push {{r4, lr}}
    sub sp, sp, #16
    ldr r4, fitw
    str r2, [r4]
    str r3, [sp]
    mov r3, #0
    str r3, [sp, #4]
    ldr r3, reading
    str r3, [sp, #8]
    mov r3, #12
    bl 0x020d457c
    add sp, sp, #16
    pop {{r4, pc}}
reading: .word {READING}
name: .word {NAME}
backup: .word 0x02319ba4
state: .word {STATE}
fitw: .word {FITW}
basis: .word 0x811c9dc5
prime: .word 16777619
'''
UPPER, LEFT, LINE = 90, 6, 58
def token(s):
    """model of okname: bytes of the name for the letters s"""
    h = 0x811c9dc5
    for c in s.encode(): h = (h ^ c) * 16777619 & 0xffffffff
    h ^= h >> 15; return b''.join(bytes([0xf1 + (h >> 9 * i + 6 & 7), 0x80 + (h >> 9 * i & 63)]) for i in range(3))
def code(asm, at, fitw, first): c = asm(CODE.format(MAX=MAX, READING=READING, NAME=NAME, STATE=STATE, FITW=fitw, UPPER=UPPER, LEFT=LEFT, LINE=LINE, first=first), at); return c + bytes(-len(c) % 4), {e: at + 4 * i for i, e in enumerate(ENTRY)}
DAYX = 0x95 + 16
def cells(at, d, base):
    """letters into the tables of the overlay; -> texts of the cells for address at"""
    pool, where = bytearray(), {}
    for k, c in enumerate(''.join(ROWS)[:88]):
        t = '_' if 63 <= k <= 71 else c      # the space bar
        if t not in where: where[t] = at + len(pool); pool += t.encode() + bytes(3)
        struct.pack_into('<I', d, CELLS - base + 4 * k, where[t]); d[CODES - base + 2 * k:CODES - base + 2 * k + 2] = c.encode() + b'\0'
    for x, old, new in ((0x02318c4c, '(１～１２)', '(1-12)'), (0x02318c80, '(１～　　)', '(1-'), (0x02318ca8, '(１～９９)', '(1-99)')):      # ranges of month, day (the game adds the last day), age
        o = old.encode('cp932'); assert d[x - base:x - base + len(o)] == o; d[x - base:x - base + len(o)] = new.encode('cp932').ljust(len(o), b'\0')
    for k, t in ((88, 'Del'), (89, 'OK')): struct.pack_into('<I', d, CELLS - base + 4 * k, at + len(pool)); pool += t.encode() + bytes(4 - len(t))
    # last day of the month: two digits drawn one by one from strings: our own "0".."9" and "0)".."9)" instead of the wide ones
    struct.pack_into('<I', d, 0x022fe124 - base, at + len(pool)); pool += b''.join(b'%d\0\0\0' % i for i in range(10)) + b''.join(b'%d)\0\0' % i for i in range(10))
    for x, off, px in ((0x022fdac0, 0, DAYX), (0x022fdb00, 40, DAYX + 6)):
        assert d[x - base:x - base + 8] == struct.pack('<II', 0xe280000a, 0xe1a01100); struct.pack_into('<I', d, x - base, 0xe1a01100); struct.pack_into('<I', d, x - base + 4, 0xe2811000 + off)       # lsl r1, r0, #2 / add r1, r1, #off
        struct.pack_into('<I', d, x - base + 12, 0xe0800001); assert d[x - base + 20:x - base + 24] in (struct.pack('<I', 0xe3a000b3), struct.pack('<I', 0xe3a000bf)); struct.pack_into('<I', d, x - base + 20, 0xe3a00000 + px)        # add r0, r0, r1 / mov r0, #px
    return bytes(pool)
