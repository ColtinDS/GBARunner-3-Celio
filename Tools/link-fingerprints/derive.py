import os, glob, json
exec(open('link_scan.py').read().split("if __name__ == '__main__':")[0])

FAMS = {'RS': 'RS_EN', 'EFRLG': 'FRLG_EN0'}
def literal_offset(fam, func, value):
    ref = patterns[fam]['_rom']; addr = REFS[fam][1][func][0]; size = REFS[fam][1][func][1]
    _, _, lits = masked(ref, addr, size)
    offs = sorted(o for o, v in lits.items() if v == value)
    assert offs, (fam, func, hex(value))
    return offs

GL = {k: literal_offset(f, 'LinkMain1', REFS[f][2]['gLink']) for k, f in FAMS.items()}
WT = literal_offset('FRLG_EN0', 'GetMultiplayerId', REFS['FRLG_EN0'][2]['gWirelessCommType'])
rows = []
for p in sorted(glob.glob(os.path.join(DUMPS, '*', '*.gba'))):
    rom = open(p, 'rb').read(); code = rom[0xAC:0xB0].decode(); rev = rom[0xBC]
    kind = 'RS' if code.startswith('AX') else 'EFRLG'
    hits = find(rom, FAMS[kind])
    a = {k: v[0] for k, v in hits.items() if len(v) == 1}
    assert len(a) == 6, (p, hits)
    lm2p = a['LinkMain2'] + 0x3c
    ref = patterns[FAMS[kind]]['_rom']; raddr = REFS[FAMS[kind]][1]['LinkMain2'][0]
    _, rmask, _ = masked(ref, raddr, 0x78)
    assert all(rmask[0x3c:0x44]) and rom[lm2p:lm2p+8] == ref[raddr+0x3c:raddr+0x44], ('LinkMain2 patch bytes differ', p)
    gls = {u32(rom, a['LinkMain1'] + o) for o in GL[kind]}
    assert len(gls) == 1, ('gLink literals disagree', p, [hex(x) for x in gls])
    gl = gls.pop()
    row = dict(code=code, rev=rev, file=os.path.relpath(p, DUMPS), dis=a['DisableSerial'], ena=a['EnableSerial'],
               lm1=a['LinkMain1'], gmp=a['GetMultiplayerId'], lm2=lm2p, gsi=a['GetSioMultiSI'], gl=gl,
               dis_to_lm1=a['LinkMain1']-a['DisableSerial'])
    if kind == 'EFRLG':
        wts = {u32(rom, a['GetMultiplayerId'] + o) for o in WT}
        assert len(wts) == 1
        row['wt'] = wts.pop()
        t = bl_target(rom, a['GetMultiplayerId'] + 0x1c)
        row['rmp'] = 0x08000000 + t if t is not None else None
    rows.append(row)
json.dump(rows, open('hooks.json', 'w'), indent=1)
for r in rows:
    print(f"{r['code']} r{r['rev']} dis={r['dis']:#07x} ena={r['ena']:#07x} lm1={r['lm1']:#07x} gmp={r['gmp']:#07x} lm2={r['lm2']:#07x} gsi={r['gsi']:#07x} gLink={r['gl']:#010x}"
          + (f" wt={r['wt']:#010x} rmp={r['rmp']:#010x}" if 'wt' in r else ''))
