"""Find the Pokemon Gen 3 link-cable functions in every ROM by masked code patterns.

References: English (and German RS) ROMs with addresses from pret's .sym files.
Masks: both halves of every BL, and every literal-pool word an LDR Rd,[PC,#imm] loads.
"""
import os, re, sys, glob

DUMPS = os.environ.get('GBA_DUMPS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dumps'))
LINEAR = 0x200000

# name -> (address, size) per reference build, from pret symbols
REFS = {
 'RS_EN': ('Ruby/ENG_1.2_Ruby.gba', dict(LinkMain2=(0x75f0,0x78), GetMultiplayerId=(0x7e5c,0x10), GetSioMultiSI=(0x86bc,0x10),
           DisableSerial=(0x871c,0x60), EnableSerial=(0x877c,0xbc), LinkMain1=(0x8848,0x12a)), dict(gLink=0x03003070)),
 'RS_DE': ('Ruby/GER_1.1_Ruby.gba', dict(LinkMain2=(0x7750,0x78), GetMultiplayerId=(0x8028,0x10), GetSioMultiSI=(0x8888,0x10),
           DisableSerial=(0x88e8,0x60), EnableSerial=(0x8948,0xbc), LinkMain1=(0x8a14,0x12a)), dict(gLink=0x03003080)),
 'FRLG_EN0': ('FireRed/ENG_1.0_FireRed.gba', dict(LinkMain2=(0x9ab0,0x78), GetMultiplayerId=(0xa404,0x28), GetSioMultiSI=(0xb054,0x10),
           DisableSerial=(0xb29c,0x58), EnableSerial=(0xb2f4,0x94), LinkMain1=(0xb398,0x12a)), dict(gLink=0x03003fb0, gWirelessCommType=0x03003f3c)),
 'FRLG_EN1': ('FireRed/ENG_1.1_FireRed.gba', dict(LinkMain2=(0x9ac4,0x78), GetMultiplayerId=(0xa418,0x28), GetSioMultiSI=(0xb068,0x10),
           DisableSerial=(0xb2b0,0x58), EnableSerial=(0xb308,0x94), LinkMain1=(0xb3ac,0x12a)), dict(gLink=0x03003fb0, gWirelessCommType=0x03003f3c)),
 'E_EN': ('Emerald/ENG_1.0_Emerald.gba', dict(LinkMain2=(0x99e0,0x78), GetMultiplayerId=(0xa468,0x28), GetSioMultiSI=(0xb2e8,0x10),
           DisableSerial=(0xb53c,0x58), EnableSerial=(0xb594,0x94), LinkMain1=(0xb638,0x12a)), dict(gLink=0x03003170, gWirelessCommType=0x030030fc)),
}

def u16(b, o): return b[o] | b[o+1] << 8
def u32(b, o): return b[o] | b[o+1] << 8 | b[o+2] << 16 | b[o+3] << 24

def masked(rom, start, size):
    """Bytes of a Thumb function with relocatable parts masked. Returns (bytes, mask list, literal map)."""
    code = bytearray(rom[start:start+size]); mask = [True]*size; literals = {}
    i = 0
    while i + 2 <= size:
        h = u16(code, i)
        if (h & 0xF800) == 0xF000 and i + 4 <= size and (u16(code, i+2) & 0xF800) == 0xF800:
            for k in range(4): mask[i+k] = False
            i += 4; continue
        if (h & 0xF800) == 0x4800:                      # ldr rd, [pc, #imm]
            lit = ((start + i + 4) & ~3) + (h & 0xFF) * 4 - start
            if 0 <= lit and lit + 4 <= size:
                literals[lit] = u32(code, lit)
                for k in range(4): mask[lit+k] = False
        i += 2
    # Switch jump tables: words that point back into this same function move with it.
    base = 0x08000000 + start
    for o in range(0, size - 3, 2):
        w = u32(code, o)
        if base <= (w & ~1) < base + size:
            for k in range(4): mask[o+k] = False
    return bytes(code), mask, literals

def regex_for(code, mask):
    return re.compile(b''.join(re.escape(code[i:i+1]) if mask[i] else b'.' for i in range(len(code))), re.DOTALL)

def bl_target(rom, at):
    hi, lo = u16(rom, at), u16(rom, at+2)
    if (hi & 0xF800) != 0xF000 or (lo & 0xF800) != 0xF800: return None
    off = ((hi & 0x7FF) << 12) | ((lo & 0x7FF) << 1)
    if off & (1 << 22): off -= 1 << 23
    return at + 4 + off

def load(path): return open(os.path.join(DUMPS, path), 'rb').read()

patterns = {}   # family -> func -> (regex, size, literals)
for fam, (path, funcs, data) in REFS.items():
    rom = load(path)
    patterns[fam] = {}
    for name, (addr, size) in funcs.items():
        code, mask, lits = masked(rom, addr, size)
        patterns[fam][name] = (regex_for(code, mask), size, lits, addr)
    # sanity: references must hit their own symbol addresses
    for name, (rx, size, lits, addr) in patterns[fam].items():
        hits = [m.start() for m in rx.finditer(rom[:LINEAR])]
        if addr not in hits:
            print(f'!! {fam} {name}: own address not matched'); sys.exit(1)
    patterns[fam]['_data'] = data
    patterns[fam]['_rom'] = rom

def find(rom, fam):
    out = {}
    for name, v in patterns[fam].items():
        if name.startswith('_'): continue
        rx = v[0]
        hits = [m.start() for m in rx.finditer(rom[:LINEAR]) if m.start() % 2 == 0]
        out[name] = hits
    return out

if __name__ == '__main__':
    roms = sorted(glob.glob(os.path.join(DUMPS, '*', '*.gba')))
    for p in roms:
        rom = open(p, 'rb').read()
        code = rom[0xAC:0xB0].decode(); rev = rom[0xBC]
        line = f'{code} r{rev} {os.path.relpath(p, DUMPS):34s}'
        results = []
        for fam in patterns:
            r = find(rom, fam)
            n = sum(1 for h in r.values() if len(h) == 1)
            results.append((n, fam, r))
        results.sort(key=lambda t: -t[0])
        n, fam, r = results[0]
        summary = ' '.join(f"{k[:6]}={'x' if not h else (hex(h[0]) if len(h)==1 else str(len(h))+'!')}" for k, h in r.items())
        print(f'{line} best={fam:8s} {n}/6  {summary}')
