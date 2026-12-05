import os, glob, json
exec(open('link_scan.py').read().split("if __name__ == '__main__':")[0])

FAMS = {'RS': 'RS_EN', 'EFRLG': 'FRLG_EN0'}
FUNCS = ['DisableSerial', 'EnableSerial', 'LinkMain1', 'GetMultiplayerId', 'LinkMain2', 'GetSioMultiSI']

def runs_from_mask(mask):
    runs = []; i = 0
    while i < len(mask):
        if not mask[i]:
            j = i
            while j < len(mask) and not mask[j]: j += 1
            runs.append((i, j - i)); i = j
        else: i += 1
    return runs

def fnv(code, size, runs):
    h = 2166136261; i = 0; n = 0
    while i < size:
        if n < len(runs) and i == runs[n][0]:
            i += runs[n][1]; n += 1
        else:
            h = ((h ^ code[i]) * 16777619) & 0xFFFFFFFF; i += 1
    return h

sigs = {}
for kind, fam in FAMS.items():
    ref = patterns[fam]['_rom']
    sigs[kind] = {}
    for f in FUNCS:
        addr, size = REFS[fam][1][f]
        code, mask, _ = masked(ref, addr, size)
        assert all(mask[:4]), (kind, f, 'prefix masked')
        runs = runs_from_mask(mask)
        sigs[kind][f] = dict(prefix=u32(code, 0), size=size, runs=runs, hash=fnv(code, size, runs))

def runner_search(rom, kind, f):
    s = sigs[kind][f]; hits = []
    pre = s['prefix'].to_bytes(4, 'little'); start = 0
    while True:
        o = rom.find(pre, start, LINEAR)
        if o < 0: break
        start = o + 1
        if o % 2 or o + s['size'] > LINEAR: continue
        if fnv(rom[o:o+s['size']], s['size'], s['runs']) == s['hash']: hits.append(o)
    return hits

ok = True
expected = {(r['code'], r['rev']): r for r in json.load(open('hooks.json'))}
for p in sorted(glob.glob(os.path.join(DUMPS, '*', '*.gba'))):
    rom = open(p, 'rb').read(); code = rom[0xAC:0xB0].decode(); rev = rom[0xBC]
    kind = 'RS' if code.startswith('AX') else 'EFRLG'
    e = expected[(code, rev)]
    want = dict(DisableSerial=e['dis'], EnableSerial=e['ena'], LinkMain1=e['lm1'], GetMultiplayerId=e['gmp'],
                LinkMain2=e['lm2'] - 0x3c, GetSioMultiSI=e['gsi'])
    for f in FUNCS:
        h = runner_search(rom, kind, f)
        if h != [want[f]]:
            ok = False; print('MISMATCH', code, rev, f, [hex(x) for x in h], hex(want[f]))
    # also: the other family's signatures must NOT match (no cross-family false positives)
    other = 'EFRLG' if kind == 'RS' else 'RS'
    for f in ['DisableSerial', 'EnableSerial', 'GetMultiplayerId']:
        if runner_search(rom, other, f): ok = False; print('CROSS MATCH', code, rev, other, f)
print('ALL 47 ROMS: runner search matches the analysis' if ok else 'FAILURES ABOVE')
json.dump({k: {f: dict(v, runs=[list(r) for r in v['runs']]) for f, v in d.items()} for k, d in sigs.items()}, open('sigs.json', 'w'), indent=1)
for k, d in sigs.items():
    for f, v in d.items():
        print(k, f, f"prefix={v['prefix']:#010x} size={v['size']:#x} runs={len(v['runs'])} hash={v['hash']:#010x}")
