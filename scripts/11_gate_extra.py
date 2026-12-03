#!/usr/bin/env python3
"""Extra data checks (no refitting): year-to-year changes over 10%, national age-by-sex table against district sums, boundary codes, adjacency graph components and links, run environment."""
import os, json, csv, platform, subprocess, collections
import pandas as pd, geopandas as gpd
W = os.environ['LVJD_WORK_DIR']; J = lambda *p: os.path.join(W, *p); O = J('산출/11_gate'); os.makedirs(O, exist_ok=True); R = {}
d = pd.read_csv(J('산출/02_outcome_E_229x7.csv'), dtype={'sigungu_cd': str}, encoding='utf-8-sig').sort_values(['sigungu_cd', 'year'])
d['n_prev'] = d.groupby('sigungu_cd').n.shift(); d['chg'] = d.n / d.n_prev - 1
t = d[d.chg.abs() > 0.10][['sigungu_cd', 'key', 'year', 'n_prev', 'n', 'chg']]; t.to_csv(f'{O}/n_change_over10pct.csv', index=False, encoding='utf-8-sig')
R['n_change_over10pct'] = {'transitions': int(len(t)), 'districts': int(t.sigungu_cd.nunique()), 'all_transitions': int(d.chg.notna().sum()), 'max_abs': round(float(t.chg.abs().max()), 3)}
nat2 = {}
for y in range(2018, 2025):
    for r in json.load(open(os.path.join(os.environ['LVJD_RAW_DIR'], f'DT_350007N_002_{y}_raw.json'))):
        if r['C1_NM'] == '계' and r['C2_NM'] == '합계' and r['C3'] == 'B01': nat2[(y, r['C4_NM'])] = nat2.get((y, r['C4_NM']), 0) + int(r['DT'])
s1 = d.groupby('year')[['n_h1', 'n_h2']].sum()
R['national_002_vs_001'] = {str(y): {'002_h1': nat2.get((y, '상반기')), '001_h1': int(s1.loc[y, 'n_h1']), '002_h2': nat2.get((y, '하반기')), '001_h2': int(s1.loc[y, 'n_h2'])} for y in range(2018, 2025)}
R['national_002_vs_001_maxabs'] = max(abs(v['002_h1'] - v['001_h1']) + abs(v['002_h2'] - v['001_h2']) for v in R['national_002_vs_001'].values())
# shp vs area map
am = pd.read_csv(J('키트/area_map_229.csv'), dtype={'sigungu_cd': str}, encoding='utf-8-sig')
sh = gpd.read_file(os.environ['LVJD_SHP']); sh = sh.set_crs(5179) if sh.crs is None else sh; sh['sigungu_cd'] = sh.sigungu_cd.astype(str)
R['shp'] = {'n_shp': len(sh), 'n_map': len(am), 'codes_equal': set(sh.sigungu_cd) == set(am.sigungu_cd), 'codes_equal_panel': set(sh.sigungu_cd) == set(d.sigungu_cd), 'crs': str(sh.crs), 'area_km2_min': round(float(sh.to_crs(5179).area.min() / 1e6), 1), 'area_km2_max': round(float(sh.to_crs(5179).area.max() / 1e6), 1)}
# graph components and neighbor comparison
G = {}
L = open(J('키트/graph_593.graph')).read().split('\n'); n = int(L[0])
for ln in L[1:]:
    if ln.strip(): x = list(map(int, ln.split())); G[x[0]] = set(x[2:2 + x[1]])
seen, comp = set(), 0
for v in G:
    if v in seen: continue
    comp += 1; st = [v]
    while st:
        u = st.pop()
        if u in seen: continue
        seen.add(u); st += list(G[u] - seen)
R['graph'] = {'nodes': n, 'edges': sum(len(v) for v in G.values()) // 2, 'components': comp, 'isolated': sum(1 for v in G.values() if not v), 'symmetric': all(u in G[w] for u in G for w in G[u])}
idx = dict(zip(am.sigungu_cd, am.area)); sh['area'] = sh.sigungu_cd.map(idx); sh = sh.set_index('area')
touch = {a: set(sh.index[sh.geometry.touches(g) | sh.geometry.intersects(g)]) - {a} for a, g in sh.geometry.items()}
R['graph_vs_shp'] = {'graph_edges_not_touching': sum(1 for u in G for w in G[u] if w not in touch[u]) // 2, 'shp_touching_not_in_graph': sum(1 for u in touch for w in touch[u] if w not in G[u]) // 2}
R['env'] = {'python': platform.python_version(), 'platform': platform.platform(), 'R': subprocess.run(['Rscript', '-e', 'cat(R.version.string, as.character(packageVersion("INLA")), as.character(packageVersion("Matrix")))'], capture_output=True, text=True).stdout.strip(),
            'seed': 'no random seed is set for INLA fits (the INLA approximation is deterministic; kit_fit.R has no set.seed)', 'commands': 'kit_prepare -> kit_drive first -> kit_drive all -> kit_check complete -> kit_summary'}
json.dump(R, open(f'{O}/gate_extra.json', 'w'), ensure_ascii=False, indent=1); print(json.dumps(R, ensure_ascii=False, indent=1)[:2500])
