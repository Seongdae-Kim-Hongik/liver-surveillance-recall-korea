"""Denominator audit (no model fitting).
Inputs: official KOSIS/NHIS downloads in $LVJD_RAW_DIR (not included).
Checks
 1) judgment table DT_350007N_001 (district x sex x half, unit = persons judged per half)
 2) NHIS data.go.kr 15126846 (district x sex x 5y age, unit = deduplicated persons per year, 2020-2024)
 3) whether (2) can serve as a district age denominator for (1)
 4) national structural breaks by half (B03, B04, B05 shares)
 5) Yeongwol series
"""
import os
import json, sys, collections
from pathlib import Path
import openpyxl
RAW = Path(os.environ['LVJD_RAW_DIR'])
OUT = Path(sys.argv[1])
res = {}
NAT = '15350AC400Z1'

# 1) national judgment by half and category shares
nat = {}
for y in range(2018, 2025):
    d = json.loads((RAW / f'DT_350007N_001_{y}_raw.json').read_text())
    for h in ['상반기', '하반기']:
        v = {r['C3']: int(r['DT']) for r in d if r['C1'] == NAT and r['C2_NM'] == '합계' and r['C4_NM'] == h}
        nat[(y, h)] = v
res['national_half'] = [dict(year=y, half=h, B01=v['B01'], B06=v['B06'],
                             pos_B03_B04=v['B03'] + v['B04'],
                             share_B03=round(v['B03'] / v['B01'], 5), share_B04=round(v['B04'] / v['B01'], 5),
                             share_B05_other=round(v['B05'] / v['B01'], 5), share_B02_none=round(v['B02'] / v['B01'], 5))
                        for (y, h), v in nat.items()]

# 2) person-unit table
wb = openpyxl.load_workbook(RAW / 'NHIS_15126846_age_screening.xlsx', read_only=True)
pers = {}
for ws in wb:
    rows = ws.iter_rows(values_only=True)
    hdr = list(next(rows))
    iy = hdr.index('건강검진사업년도'); isd = hdr.index('시도'); isg = hdr.index('시군구')
    isex = [i for i, c in enumerate(hdr) if c in ('성별코드', '성별')][0]
    iage = [i for i, c in enumerate(hdr) if c in ('연령대(5세단위)', '연령')][0]
    it = [i for i, c in enumerate(hdr) if c in ('간암_대상자수', '간암대상자수')][0]
    isc = [i for i, c in enumerate(hdr) if c in ('간암_수검자수', '간암수검자수')][0]
    n = 0; none_sc = 0; ages = set(); regions = set()
    tot_sc = collections.Counter(); tot_t = collections.Counter()
    for r in rows:
        if r[iy] is None: continue
        if r[it] is None and r[isc] is None: continue
        n += 1
        if r[isc] is None: none_sc += 1; continue
        ages.add(r[iage]); regions.add((r[isd], r[isg]))
        tot_sc[r[isex]] += r[isc]; tot_t[r[isex]] += r[it] or 0
    pers[ws.title] = dict(rows_with_liver=n, rows_liver_screened_missing=none_sc, n_regions=len(regions),
                          ages=sorted(map(str, ages)), screened_by_sex=dict(tot_sc), target_by_sex=dict(tot_t))
res['person_table'] = pers

# 3) unit comparison
comp = []
for y in range(2020, 2025):
    p = pers.get(str(y))
    if not p: continue
    ps = sum(p['screened_by_sex'].values())
    h1, h2 = nat[(y, '상반기')], nat[(y, '하반기')]
    comp.append(dict(year=y, persons_year=ps, judged_H1=h1['B01'], judged_H2=h2['B01'],
                     judged_H1_plus_H2=h1['B01'] + h2['B01'],
                     incl_existing_cancer_H1_plus_H2=h1['B01'] + h1['B06'] + h2['B01'] + h2['B06'],
                     ratio_judgments_per_person=round((h1['B01'] + h2['B01']) / ps, 4),
                     persons_ge_max_half=ps >= max(h1['B01'], h2['B01'])))
res['unit_comparison'] = comp

# 5) Yeongwol
yw = json.loads((RAW / 'LVJD_yeongwol_jump_source.json').read_text())
ser = collections.defaultdict(dict)
for r in yw:
    ser[(r['PRD_DE'], r['C4_NM'])][r['C3']] = r['DT']
res['yeongwol'] = [dict(year=k[0], half=k[1], **v) for k, v in sorted(ser.items())]

(OUT / '01_denominator_audit.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
for c in comp: print(c)
for k, v in pers.items(): print(k, {kk: vv for kk, vv in v.items() if kk != 'ages'}, v['ages'][:3], '...', v['ages'][-2:])
for r in res['national_half']: print(r)
