"""Join the shared district covariate file (code join), VIF, write kit panel, model list and config.
No outcome-covariate relation is looked at. No fitting. Usage: python3 03_panel_vif_spec.py <N3 folder>
"""
import sys, os, json, hashlib, shutil
import pandas as pd, numpy as np
W = sys.argv[1]; J = lambda *p: os.path.join(W, *p); KR = os.path.join(W, '키트'); os.makedirs(KR, exist_ok=True); JK = lambda *p: os.path.join(KR, *p)
R = os.environ['LVJD_SHARED_DIR']; KIT = f'{R}/07_공통실행키트_261130'
PV, ST = f'{R}/06_정정DB/공용공변량_v2.csv', f'{R}/06_정정DB/공용공변량_v2_칸상태.csv'
for f, h in ((PV, 'adec47ba64bace12'), (ST, '40e2de1b5d6d4c4d')):
    assert not os.stat(f).st_flags & 0x40000000
    assert hashlib.sha256(open(f, 'rb').read()).hexdigest()[:16] == h, f
log = {}
FORCED = ['urban_population_share', 'physicians_per_1000', 'sex_ratio', 'fiscal_autonomy', 'pop80_share']
HYP = ['general_recipient_rate', 'university_graduate_share', 'high_risk_drinking', 'smoking_rate', 'obesity_rate',
       'clinics_per100k', 'walking_rate', 'moderate_pa_rate', 'public_sport_fac_per100k']
SENS = ['university_level_share_incl_enrolled', 'university_graduate_share_fixed2015', 'liver_suspected_share', 'screening_uptake']
NC = ['fires_per_10000', 'hit_and_run_rate']
c = pd.read_csv(PV, dtype={'sigungu_cd': str}, encoding='utf-8-sig'); c = c[c.year.between(2018, 2024)]
y = pd.read_csv(J('산출', '02_outcome_E_229x7.csv'), dtype={'sigungu_cd': str}, encoding='utf-8-sig')
d = y.merge(c[['sigungu_cd', 'year', 'population', 'excluded'] + FORCED + HYP + SENS + NC], on=['sigungu_cd', 'year'],
            how='outer', validate='one_to_one', indicator=True)
assert (d._merge == 'both').all() and len(d) == 229 * 7; d = d.drop(columns='_merge')
log['excluded_sum'] = int(d.excluded.sum())
log['blank_main_candidates'] = int(d[FORCED + HYP].isna().sum().sum())
log['blank_other'] = {k: int(v) for k, v in d[SENS + NC].isna().sum().items() if v}
s = pd.read_csv(ST, dtype={'sigungu_cd': str}, encoding='utf-8-sig')
s = s[s.year.between(2018, 2024) & s.variable.isin(FORCED + HYP + SENS + NC)]
fl = s.groupby(['variable', 'flag']).size().reset_index(name='n'); fl.to_csv(J('산출', '03_칸상태_집계.csv'), index=False, encoding='utf-8-sig')
log['non_observed_cells'] = {f'{a}|{b}': int(n) for a, b, n in fl[fl.flag != '관측'].values}

def vif(X):
    Z = (X - X.mean()) / X.std(); return pd.Series(np.diag(np.linalg.inv(Z.corr().values)), X.columns)
steps = []
def seq(cols):
    cols = list(cols); drop = []
    while True:
        q = vif(d[cols]); steps.append(q)
        if q.max() <= 10: return cols, drop
        k = q.idxmax(); drop.append((k, round(float(q.max()), 3))); cols.remove(k)
keep, drop = seq(FORCED + HYP)
log['vif_dropped'] = drop; log['vif_final'] = steps[-1].round(3).to_dict()
assert not [k for k, _ in drop if k in FORCED], 'forced variable would be dropped: stop and report'
hyp = [v for v in HYP if v in keep]
log['vif_by_year_max'] = {int(k): round(float(g[FORCED + hyp].pipe(vif).max()), 2) for k, g in d.groupby('year')}
for v in FORCED + HYP + SENS + NC:
    d['z_' + v] = (d[v] - d[v].mean()) / d[v].std()
# offsets and rows
d['off_A'] = np.log(d.E_A / (d.n - d.E_A))                    # qlogis(E/n)
d['off_crude'] = np.log(d.E_crude / (d.n - d.E_crude))
d['off_B'] = np.where(d.B_ok == 1, np.log(d.E_B / (d.n - d.E_B)), 0.0)
d['off_b04'] = np.log(d.E_b04 / (d.n - d.E_b04))
for h in ('h1', 'h2'): d[f'off_{h}'] = np.log(d[f'E_A_{h}'] / (d[f'n_{h}'] - d[f'E_A_{h}']))
d['r_b04'] = (d.cases_b04.notna() & d.E_b04.notna()).astype(int)
d['cases_b04'] = d.cases_b04.fillna(0).astype(int)
d['r_all'] = 1
d['r_noYW'] = (d.key != '강원도|영월군').astype(int)
d['r_no2020'] = (d.year != 2020).astype(int)
d['r_1822'] = (d.year <= 2022).astype(int)
d['r_B'] = d.B_ok.astype(int)
d['r_noJeju'] = (~d.key.isin(['제주도|제주시', '제주도|서귀포시'])).astype(int)
assert d.key.isin(['제주도|제주시', '제주도|서귀포시']).sum() == 14, d[d.key.str.contains('제주')].key.unique()
d['sido_year'] = (d.sigungu_cd.str[:2].astype(int) * 10000 + d.year).rank(method='dense').astype(int)
A = pd.read_csv(f'{KIT}/area_map_229.csv', dtype={'sigungu_cd': str})
d = d.merge(A[['sigungu_cd', 'area']], on='sigungu_cd')
for col in ('off_A', 'off_crude', 'off_b04', 'off_h1', 'off_h2'):
    assert np.isfinite(d[col]).all(), col
assert np.isfinite(d.loc[d.r_B == 1, 'off_B']).all()
assert d[['z_' + v for v in FORCED + hyp]].notna().all().all()
log['rows'] = {k: int(d[k].sum()) for k in ('r_all', 'r_noYW', 'r_no2020', 'r_1822', 'r_B', 'r_b04', 'r_noJeju')}
Z = lambda L: ['z_' + v for v in L]
MAINV = Z(hyp) + Z(FORCED)
rows = []
def add(i, batch, group, role, fam, yv, vars_, struct='main', rr='r_all', cpo=0, waic=1, nt='n', off='off_A', e='', note=''):
    if fam in ('binomial', 'betabinomial'): e2, nt2, off2 = '', nt, off
    else: e2, nt2, off2 = e, '', ''
    rows.append(dict(id=i, batch=batch, group=group, role=role, family=fam, y=yv, ecol=e2, ntcol=nt2, offcol=off2,
                     vars=';'.join(vars_), struct=struct, graph='g593', rows=rr, cpo=cpo, need_waic=waic, timeout=0, note=note))
add('M0', 'main', '', '주모형', 'binomial', 'cases', MAINV, cpo=1, note='A: 성x반기 E, 강제5+가설')
add('L_bb', 'lik', '', '비교용 우도', 'betabinomial', 'cases', MAINV, note='비교용 우도')
add('L_nb', 'lik', '', '비교용 우도', 'nbinomial', 'cases', MAINV, e='E_A', note='비교용 우도(E_A)')
add('L_po', 'lik', '', '비교용 우도', 'poisson', 'cases', MAINV, e='E_A', note='비교용 우도(E_A)')
for v in hyp: add('A1_' + v, 'alt', '대안', '대안', 'binomial', 'cases', Z([v]) + Z(FORCED), note='강제 + 1개')
for st in ('typeI', 'icar', 'iid', 'rw2', 'ar1', 'sidoyear'): add('A2_' + st, 'alt', '대안', '대안', 'binomial', 'cases', MAINV, struct=st, note='구조 대안')
add('A3_crude', 'alt', '대안', '대안', 'binomial', 'cases', MAINV, off='off_crude', note='조 E')
S = []
def sens(i, **kw): add(i, 'sens', '민감도', '민감도', 'binomial', kw.pop('yv', 'cases'), kw.pop('vars_', MAINV), **kw)
sens('S_noYW', rr='r_noYW', note='영월 제외')
sens('S_no2020', rr='r_no2020', note='2020 제외')
sens('S_1822', rr='r_1822', note='2023 하반기 단절 앞(2018-2022)')
sens('S_EB', rr='r_B', off='off_B', note='B: 2020-24 실수검자 연령x성 간접 E(연령 표준화라 부르지 않음)')
sens('S_EA_B', rr='r_B', note='A E를 B와 같은 행에서')
sens('S_b04', yv='cases_b04', rr='r_b04', off='off_b04', note='B04만')
sens('S_h1', yv='cases_h1', nt='n_h1', off='off_h1', note='상반기')
sens('S_h2', yv='cases_h2', nt='n_h2', off='off_h2', note='하반기')
sens('S_noJeju', rr='r_noJeju', note='제주 2곳 제외')
sens('S_edu_lvl', vars_=[x if x != 'z_university_graduate_share' else 'z_university_level_share_incl_enrolled' for x in MAINV], note='교육 정의: 재학 포함')
sens('S_edu_2015', vars_=[x if x != 'z_university_graduate_share' else 'z_university_graduate_share_fixed2015' for x in MAINV], note='교육 2015 고정')
sens('S_liver', vars_=MAINV + ['z_liver_suspected_share'], note='+일반검진 간장질환 의심 비율')
sens('S_uptake', vars_=MAINV + ['z_screening_uptake'], note='+일반검진 수검률')
if 'university_graduate_share' not in hyp: sens('S_edu_in', vars_=MAINV + ['z_university_graduate_share'], note='VIF로 빠진 교육을 넣음')
for st in ('KH2', 'KH3', 'KH4', 'nospatial'): add('K_' + st, 'struct', '', '구조', 'binomial', 'cases', MAINV, struct=st, note='구조 점검')
for v in NC: add('N_' + v, 'nc', '', '음성대조', 'binomial', 'cases', MAINV + ['z_' + v], note='음성대조 노출')
M = pd.DataFrame(rows)
# variables used by models but check blanks in rows used
for _, m in M.iterrows():
    sub = d[d[m.rows] == 1]
    assert sub[m.vars.split(';')].notna().all().all(), m.id
keepcols = ['sigungu_cd', 'key', 'year', 'area', 'sido_year', 'cases', 'n', 'E_A', 'E_crude', 'E_B', 'off_A', 'off_crude', 'off_B',
            'cases_b04', 'E_b04', 'off_b04', 'cases_h1', 'n_h1', 'off_h1', 'cases_h2', 'n_h2', 'off_h2',
            'r_all', 'r_noYW', 'r_no2020', 'r_1822', 'r_B', 'r_b04', 'r_noJeju'] + Z(FORCED + HYP + SENS + NC)
d[keepcols].sort_values(['year', 'area']).to_csv(JK('panel.csv'), index=False, encoding='utf-8', float_format='%.17g')
M.to_csv(JK('models.csv'), index=False, encoding='utf-8')
G = M[M.group != ''].group.value_counts().to_dict()
cfg = dict(ho='53', mock=False, panel='panel.csv', models='models.csv', area_map='area_map_229.csv', graphs={'g593': 'graph_593.graph'},
           n_area=229, year_start=2018, n_time=7, base_rows='r_all', base_n_rows=229 * 7, main_id='M0', hyp_vars=Z(hyp), control_vars=Z(FORCED),
           group_denominators=G, criteria=dict(credible_same_min=[8, 10], same_direction_min=[8, 10]),
           extra_files=['../02_사양_고정.md', '../스크립트/02_build_outcome.py', '../스크립트/03_panel_vif_spec.py', '../산출/02_outcome_E_229x7.csv',
                        '../산출/02_outcome_log.json', '../산출/03_panel_log.json', '../산출/03_칸상태_집계.csv'])
json.dump(cfg, open(JK('config.json'), 'w'), ensure_ascii=False, indent=1)
for f in ('area_map_229.csv', 'graph_593.graph'): shutil.copyfile(f'{KIT}/{f}', JK(f))
log['models'] = len(M); log['groups'] = G; log['hyp_after_vif'] = hyp
json.dump(log, open(J('산출', '03_panel_log.json'), 'w'), ensure_ascii=False, indent=1, default=float)
for k, v in log.items(): print(k, v)
