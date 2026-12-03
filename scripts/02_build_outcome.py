"""Outcome, denominator and E panel (no model fitting, covariates not joined here).
A (main, 2018-2024): sex x half-year E from DT_350007N_001 (district x sex x half), code join only.
B (sensitivity, 2020-2024): age x sex indirect E from NHIS 15126846 persons (name-only source);
   names are linked to codes only through the official code table (검진_코드대응_검토용.csv names);
   rows that would need any other name rule are dropped and counted.
Usage: python3 02_build_outcome.py <N3 folder>
"""
import sys, os, json, collections
import pandas as pd, numpy as np
W = sys.argv[1]
RAW = os.environ['LVJD_RAW_DIR']
R = os.environ['LVJD_SHARED_DIR']
MAP = f'{R}/02_경계/검진_코드대응_검토용.csv'; K229 = f'{R}/02_경계/DB_229코드.csv'
for f in (MAP, K229): assert not os.stat(f).st_flags & 0x40000000, ('dataless', f)
log = {}
Y = range(2018, 2025)
m = pd.read_csv(MAP, dtype=str).dropna(subset=['t']).drop_duplicates(['C1', 't', 'role'])
assert not m.C1.duplicated().any()
cmap = m.set_index('C1')[['t', 'role', 'n']]
# This table writes 여주시 as C1 '15350AC400H140_1' in every year. The code table already lists other
# per-table variants of the same district (H140A, H14010, H14011 -> 31280). Add this one code explicitly.
assert '15350AC400H140_1' not in cmap.index and set(cmap.loc[['15350AC400H140A', '15350AC400H14010', '15350AC400H14011'], 't']) == {'31280'}
cmap.loc['15350AC400H140_1'] = ['31280', '시군구', '여주시']
log['A_added_code_alias'] = ['15350AC400H140_1 -> 31280 (여주시)']
K = pd.read_csv(K229, dtype=str); assert len(K) == 229

# ---------- A: judgment table ----------
rows = []
name_diff = set()
for y in Y:
    d = json.load(open(f'{RAW}/DT_350007N_001_{y}_raw.json'))
    for r in d:
        rows.append(dict(year=y, C1=r['C1'], nm=r['C1_NM'].replace(' ', ''), sex=r['C2_NM'], half=r['C4_NM'], cat=r['C3'], v=r['DT']))
D = pd.DataFrame(rows)
assert not D.duplicated(['year', 'C1', 'sex', 'half', 'cat']).any()
w = D.pivot_table(index=['year', 'C1', 'nm', 'sex', 'half'], columns='cat', values='v', aggfunc='first').reset_index()
for c in ('B01', 'B02', 'B05'):
    assert w[c].str.fullmatch(r'\d+').all(), c
    w[c] = w[c].astype(int)
w['pos'] = w.B01 - w.B02 - w.B05                                   # B03+B04 by complement ('-' never set to 0)
direct = w.B03.str.fullmatch(r'\d+') & w.B04.str.fullmatch(r'\d+')
assert (w.loc[direct, 'pos'] == w.loc[direct, 'B03'].astype(int) + w.loc[direct, 'B04'].astype(int)).all()
assert ((w.pos >= 0) & (w.pos <= w.B01)).all()
w['b04'] = pd.to_numeric(w.B04, errors='coerce')                    # '-' stays missing
log['A_dash_B04_cells'] = int(w.b04.isna().sum())
x = w.merge(cmap, left_on='C1', right_index=True, how='left')
unl = x[x.t.isna()][['C1', 'nm']].drop_duplicates()
log['A_unlinked_codes'] = unl.values.tolist()
assert (unl.C1.str.len() == 12).all()                               # only 시도·전국 rows unlinked
nd = x[x.t.notna() & (x.nm != x.n)][['C1', 'nm', 'n']].drop_duplicates()
log['A_code_name_differs_from_table'] = nd.values.tolist()
x = x[x.t.notna()].copy()
# city row + 일반구 rows in the same district-year -> keep the city row only
r = x[(x.sex == '합계')].groupby(['t', 'year']).role.agg(set)
both = [i for i, s in r.items() if '일반구' in s and len(s) > 1]
log['A_city_and_gu_overlap_cells'] = len(both)
x = x[~(pd.MultiIndex.from_frame(x[['t', 'year']]).isin(both) & (x.role == '일반구'))]
g = x.groupby(['t', 'year', 'sex', 'half'])[['B01', 'pos', 'b04']].sum(min_count=1).reset_index()
nat = w[w.C1 == '15350AC400Z1'].groupby(['year', 'sex', 'half'])[['B01', 'pos']].sum()
chk = g.groupby(['year', 'sex', 'half'])[['B01', 'pos']].sum() - nat
log['A_district_minus_national_maxabs'] = int(chk.abs().max().max())
assert chk.abs().max().max() == 0
T = g[g.sex == '합계']; S = g[g.sex != '합계'].copy()
assert set(T.t) == set(K.sigungu_cd) and len(T) == 229 * 7 * 2
ms = S.groupby(['t', 'year', 'half'])[['B01', 'pos']].sum().sort_index() - T.set_index(['t', 'year', 'half'])[['B01', 'pos']].sort_index()
assert ms.abs().max().max() == 0
# E_A: national sex x half rate
rate = S.groupby(['year', 'sex', 'half']).pos.sum() / S.groupby(['year', 'sex', 'half']).B01.sum()
S['E'] = S.B01 * S.set_index(['year', 'sex', 'half']).index.map(rate).values
# B04-only E (sex x half), B04 cells with '-' make district-year missing
S04 = S.copy(); r4 = S04.groupby(['year', 'sex', 'half']).b04.sum() / S04[S04.b04.notna()].groupby(['year', 'sex', 'half']).B01.sum()
S04['E4'] = S04.B01 * S04.set_index(['year', 'sex', 'half']).index.map(r4).values
P = T.groupby(['t', 'year']).agg(cases=('pos', 'sum'), n=('B01', 'sum')).reset_index()
P = P.merge(S.groupby(['t', 'year']).E.sum().rename('E_A').reset_index(), on=['t', 'year'])
tb = T.groupby(['t', 'year']).b04.agg(lambda s: s.sum() if s.notna().all() else np.nan).rename('cases_b04')
P = P.merge(tb.reset_index(), on=['t', 'year'])
P = P.merge(S04.groupby(['t', 'year']).E4.sum().rename('E_b04').reset_index(), on=['t', 'year'])
for h, tag in (('상반기', 'h1'), ('하반기', 'h2')):
    th = T[T.half == h].set_index(['t', 'year']); eh = S[S.half == h].groupby(['t', 'year']).E.sum()
    P = P.merge(pd.DataFrame({f'cases_{tag}': th.pos, f'n_{tag}': th.B01, f'E_A_{tag}': eh}).reset_index(), on=['t', 'year'])
nr = P.groupby('year').cases.transform('sum') / P.groupby('year').n.transform('sum')
P['E_crude'] = P.n * nr
log['A_sum_cases_minus_E_by_year'] = (P.groupby('year').cases.sum() - P.groupby('year').E_A.sum()).abs().max()
log['A_b04_missing_district_years'] = int(P.cases_b04.isna().sum())

# ---------- B: persons by age (2020-2024) ----------
import openpyxl
SIDO = {'서울특별시': 'A', '부산광역시': 'B', '대구광역시': 'C', '인천광역시': 'D', '광주광역시': 'E', '대전광역시': 'F',
        '울산광역시': 'G', '경기도': 'H', '강원도': 'I', '강원특별자치도': 'I', '충청북도': 'J', '충청남도': 'K', '전라북도': 'L',
        '전북특별자치도': 'L', '전라남도': 'M', '경상북도': 'N', '경상남도': 'O', '제주특별자치도': 'P', '세종특별자치시': 'Q'}
# verify the letter->시도 assumption from the judgment table's own 12-digit header rows
hdr = D[D.C1.str.len() == 12][['C1', 'nm']].drop_duplicates()
log['A_sido_header_rows'] = hdr.values.tolist()
name_idx = collections.defaultdict(list)
for c1, row in cmap.iterrows():
    name_idx[(c1[10], row.n)].append(row.t)
wb = openpyxl.load_workbook(f'{RAW}/NHIS_15126846_age_screening.xlsx', read_only=True)
pr = []
for ws in wb:
    it = ws.iter_rows(values_only=True); h = list(next(it))
    ix = lambda *names: [h.index(c) for c in names if c in h][0]
    iy, isd, isg = ix('건강검진사업년도'), ix('시도'), ix('시군구')
    isx, iag, isc = ix('성별코드', '성별'), ix('연령대(5세단위)', '연령'), ix('간암_수검자수', '간암수검자수')
    for r in it:
        if r[iy] is None: continue
        pr.append(dict(year=int(str(r[iy])[:4]), sido=r[isd], sgg=str(r[isg]).replace(' ', ''), sex=r[isx],
                       age=str(r[iag]).replace('세', '').replace('-', '~').replace(' ', '').replace('이상', '+'), persons=r[isc]))
B = pd.DataFrame(pr)
B = B[B.age.isin(['40~44', '45~49', '50~54', '55~59', '60~64', '65~69', '70~74', '75~79', '80~84', '85+'])].copy()
def link(row):
    L = SIDO.get(row.sido)
    if L is None: return None
    if row.sido == '세종특별자치시': return '29010'
    hit = name_idx.get((L, row.sgg), [])
    return hit[0] if len(set(hit)) == 1 else None
key = B[['sido', 'sgg']].drop_duplicates()
key['t'] = key.apply(link, axis=1)
B = B.merge(key, on=['sido', 'sgg'])
log['B_name_rows_total'] = len(key)
log['B_name_rows_unlinked'] = key[key.t.isna()][['sido', 'sgg']].values.tolist()
log['B_cells_unlinked'] = int(B.t.isna().sum())
log['B_persons_missing_cells'] = int(B.persons.isna().sum())
# national age-sex rate: positives (both halves) from DT_350007N_002 / all persons in the person table (all rows, linked or not)
nat2 = []
for y in range(2020, 2025):
    for r in json.load(open(f'{RAW}/DT_350007N_002_{y}_raw.json')):
        if r['C1_NM'] == '계' or r['C2_NM'] == '합계': continue
        nat2.append(dict(year=y, sex=r['C2_NM'], age=r['C1_NM'].replace(' ', '').replace('세', '').replace('이상', '+'), cat=r['C3'], v=int(r['DT'])))
N2 = pd.DataFrame(nat2); N2 = N2[N2.cat.isin(['B03', 'B04'])].groupby(['year', 'sex', 'age']).v.sum().rename('pos')
pers_nat = B.groupby(['year', 'sex', 'age']).persons.sum()
rateB = (N2 / pers_nat).dropna(); assert len(rateB) == 5 * 2 * 10, len(rateB)
Bl = B[B.t.notna()].copy()
# a district-year is usable for B only if every age-sex cell is present and every name row of that district linked
bad = set(map(tuple, B[B.t.isna()][['year']].assign(t='?').values))  # placeholder, unlinked rows have no code
miss = Bl[Bl.persons.isna()].groupby(['t', 'year']).size()
Bl['E'] = Bl.persons * Bl.set_index(['year', 'sex', 'age']).index.map(rateB).values
EB = Bl.groupby(['t', 'year']).agg(E_B=('E', 'sum'), persons=('persons', 'sum')).reset_index()
EB['B_ok'] = 1
EB.loc[EB.set_index(['t', 'year']).index.isin(miss.index), 'B_ok'] = 0
cnt = Bl.groupby(['t', 'year']).size()
EB.loc[EB.set_index(['t', 'year']).index.isin(cnt[cnt != 20].index), 'B_ok'] = 0
P = P.merge(EB, on=['t', 'year'], how='left')
P['B_ok'] = P.B_ok.fillna(0).astype(int)
P.loc[P.year < 2020, 'B_ok'] = 0
log['B_usable_district_years'] = int(P.B_ok.sum())
log['B_dropped_district_years_2020_2024'] = int(((P.year >= 2020) & (P.B_ok == 0)).sum())
log['B_dropped_list'] = P[(P.year >= 2020) & (P.B_ok == 0)].merge(K, left_on='t', right_on='sigungu_cd')[['key', 'year']].values.tolist()
log['B_persons_over_judgments_ratio_range'] = [float((P.persons / P.n)[P.B_ok == 1].min()), float((P.persons / P.n)[P.B_ok == 1].max())]
P = P.rename(columns={'t': 'sigungu_cd'}).merge(K[['sigungu_cd', 'key']], on='sigungu_cd')
for k in ('창원시', '청주시', '세종시', '제주시', '서귀포시', '부천시', '군위군', '영월군'):
    log['check_' + k] = P[P.key.str.contains(k)][['year', 'cases', 'n']].astype(int).values.tolist()
P.sort_values(['sigungu_cd', 'year']).to_csv(f'{W}/산출/02_outcome_E_229x7.csv', index=False, encoding='utf-8-sig', float_format='%.17g')
json.dump(log, open(f'{W}/산출/02_outcome_log.json', 'w'), ensure_ascii=False, indent=1, default=float)
for k, v in log.items(): print(k, v if not isinstance(v, list) or len(v) < 12 else (len(v), v[:12]))
