#!/usr/bin/env python3
"""Manuscript tables (markdown) written to MS/tables/, from 요약_합침/, 산출/05/ and the common covariate file only. Half-up rounding."""
import os, json, pandas as pd, numpy as np
from decimal import Decimal, ROUND_HALF_UP
def hu(x, d, comma=False):
    """half-up rounding of the shortest repr (not banker's rounding)."""
    q = Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    return f'{q:,}' if comma else f'{q}'
os.chdir(os.environ['LVJD_WORK_DIR']); T = 'MS/tables'; os.makedirs(T, exist_ok=True)
R = os.environ['LVJD_SHARED_DIR']
LAB = {'general_recipient_rate': 'Basic livelihood security recipients, %', 'university_graduate_share': 'University graduates, %',
 'high_risk_drinking': 'High-risk drinking, %', 'smoking_rate': 'Current smoking, %', 'obesity_rate': 'Obesity (self-reported), %',
 'clinics_per100k': 'Clinics per 100,000', 'walking_rate': 'Walking practice, %', 'moderate_pa_rate': 'Moderate physical activity, %',
 'public_sport_fac_per100k': 'Public sports facilities per 100,000', 'urban_population_share': 'Urban population, %',
 'physicians_per_1000': 'Physicians per 1,000', 'sex_ratio': 'Sex ratio (men per 100 women)', 'fiscal_autonomy': 'Fiscal autonomy, %', 'pop80_share': 'Residents aged ≥80 years, %'}
DESC = {'M0': 'Main model', 'L_bb': 'Beta-binomial likelihood', 'L_nb': 'Negative binomial likelihood', 'L_po': 'Poisson likelihood',
 'A2_typeI': 'Type I space-time interaction', 'A2_icar': 'ICAR spatial term', 'A2_iid': 'Unstructured spatial term only', 'A2_rw2': 'Second-order random walk', 'A2_ar1': 'AR(1) year term',
 'A2_sidoyear': 'Province-by-year effect', 'A3_crude': 'Crude expected counts', 'S_noYW': 'Excluding Yeongwol', 'S_noJeju': 'Excluding the 2 Jeju districts', 'S_no2020': 'Excluding 2020', 'S_1822': '2018–2022 only',
 'S_EB': 'Person-based expected counts (2020–2024)', 'S_EA_B': 'Main expected counts, same rows as person-based', 'S_b04': 'Suspected liver cancer only', 'S_h1': 'First half-year only',
 'S_h2': 'Second half-year only', 'S_edu_lvl': 'Education incl. current students', 'S_edu_2015': 'Education fixed at 2015', 'S_liver': 'Adding liver-test abnormality share',
 'S_uptake': 'Adding general screening uptake', 'K_KH2': 'Type II interaction', 'K_KH3': 'Type III interaction', 'K_KH4': 'Type IV interaction', 'K_nospatial': 'No spatial term',
 'N_fires_per_10000': 'Negative control, fires', 'N_hit_and_run_rate': 'Negative control, hit-and-run'}
HYP = list(LAB)[:9]; CTL = list(LAB)[9:]
P = pd.read_csv('키트/panel.csv', dtype={'sigungu_cd': str}); a = P[P.r_all == 1]
C = pd.read_csv(f'{R}/06_정정DB/공용공변량_v2.csv', dtype={'sigungu_cd': str}, encoding='utf-8-sig')
C = C.merge(a[['sigungu_cd', 'year']], on=['sigungu_cd', 'year'])
assert len(C) == 1603
f = lambda x, d=1: f'{hu(x,d,True)}'
ny = pd.read_csv('산출/05/national_year.csv')
a = a.assign(p=a.cases / a.n * 100, oe=a.cases / a.E_A)
# Table 1
L = ['**Table 1.** Judged examinations, recall and district characteristics, 229 districts, 2018–2024', '',
     '| Characteristic | 2018 | 2020 | 2022 | 2024 | All years |', '|---|---|---|---|---|---|']
def yr(col, fn):
    return [fn(a[a.year == y][col]) for y in (2018, 2020, 2022, 2024)] + [fn(a[col])]
nat = lambda c: [f(ny.loc[ny.year == y, c].iloc[0] * 100, 2) for y in (2018, 2020, 2022, 2024)] + [f(ny[c.replace('p_', '') if False else c].mul(ny.B01).sum() / ny.B01.sum() * 100, 2)]
L.append('| Judged examinations, national total | ' + ' | '.join([f(ny.loc[ny.year == y, 'B01'].iloc[0], 0) for y in (2018, 2020, 2022, 2024)] + [f(ny.B01.sum(), 0)]) + ' |')
L.append('| Recall, national % | ' + ' | '.join(nat('p_rec')) + ' |')
L.append('| Follow-up within 3 months, national % | ' + ' | '.join(nat('p_b03')) + ' |')
L.append('| Suspected liver cancer, national % | ' + ' | '.join(nat('p_b04')) + ' |')
mi = lambda s, d=1: f'{hu(s.median(),d,True)} ({hu(s.quantile(.25),d,True)}–{hu(s.quantile(.75),d,True)})'
L.append('| Judged examinations per district-year, median (IQR) | ' + ' | '.join(yr('n', lambda s: mi(s, 0))) + ' |')
L.append('| District recall, %, median (IQR) | ' + ' | '.join(yr('p', mi)) + ' |')
L.append('| District recall, %, 5th–95th percentile | ' + ' | '.join(yr('p', lambda s: f'{hu(s.quantile(.05),1)}–{hu(s.quantile(.95),1)}')) + ' |')
L.append('| Observed/expected recall, median (IQR) | ' + ' | '.join(yr('oe', lambda s: mi(s, 2))) + ' |')
L.append('| **District characteristics, median (IQR)** | | | | | |')
for v in HYP + CTL:
    s = C[v]
    L.append(f'| {LAB[v]} | ' + ' | '.join([mi(C[C.year == y][v]) for y in (2018, 2020, 2022, 2024)] + [mi(s)]) + ' |')
L += ['', 'Recall is follow-up required within 3 months plus suspected liver cancer, as a percentage of judged examinations; existing cancer patients are excluded from the total. National percentages are computed from the national totals. Expected counts apply the national proportion by year, sex and half-year (not age-standardized). IQR, interquartile range. Survey-based characteristics come from the Korea Community Health Survey. University graduate share was interpolated between the 2015 and 2020 censuses and carried forward from 2020.']
L[3] = L[3]  # noqa
open(f'{T}/table1.md', 'w').write('\n'.join(L).replace('| Recall, national %, |', '| Recall, national % |') + '\n')
X = pd.read_csv('요약_합침/모형별_계수.csv'); B = pd.read_csv('요약_합침/강건성_개수.csv')
g = lambda i, v: X[(X.id == i) & (X.variable == 'z_' + v)].iloc[0]
cell = lambda r: (f"{hu(r.irr,3)} ({hu(r.irr_lo,3)}–{hu(r.irr_hi,3)})" if (round(r.irr_lo, 2) == 1.0 or round(r.irr_hi, 2) == 1.0) else f"{hu(r.irr,2)} ({hu(r.irr_lo,2)}–{hu(r.irr_hi,2)})") + ('<sup>a</sup>' if r.credible == 1 else '')
L = ['**Table 2.** Effect estimates per standard deviation for district characteristics in the binomial main model, with fixed robustness counts, and in 3 models allowing overdispersion', '',
     '| Characteristic | Binomial (main) OR (95% CrI) | Alternatives, k/n | Sensitivity, k/n | Beta-binomial OR (95% CrI) | Negative binomial RR (95% CrI) | Type I OR (95% CrI) | Over-dispersion models, k/3 |', '|---|---|---|---|---|---|---|---|']
for v in HYP + CTL:
    m = g('M0', v); rb, rn, rt = g('L_bb', v), g('L_nb', v), g('A2_typeI', v)
    def kn(gr):
        q = B[(B.group == gr) & (B.variable == 'z_' + v)]
        return f"{int(q.n_credible_same.iloc[0])}/{int(q.n_models.iloc[0])}" if len(q) else '–'
    nret = sum(int(r.credible == 1 and np.sign(np.log(r.irr)) == np.sign(np.log(m.irr))) for r in (rb, rn, rt))
    ret = '–' if m.credible != 1 else f'{nret}/3'
    L.append(f'| {LAB[v]}{" †" if v in CTL else ""} | {cell(m)} | {kn("대안")} | {kn("민감도")} | {cell(rb)} | {cell(rn)} | {cell(rt)} | {ret} |')
W = pd.read_csv('요약_합침/적합도_전체.csv').set_index('id')
L += ['', f"Data: 229 districts, 2018–2024 (1,603 district-years). OR, odds ratio per standard deviation of the characteristic; RR, rate ratio per standard deviation (negative binomial model, log link with the expected count as offset); CrI, credible interval; WAIC, widely applicable information criterion; Type I, binomial model with a district-year random effect (Knorr-Held type I interaction). Intervals touching 1 at 2 decimals are shown to 3 decimals; judgments used unrounded values. <sup>a</sup>95% CrI excludes 1. †Variable included in every model. "
      f"k/n, number of models in which the 95% CrI excluded 1 in the same direction as the main model, over the number of models containing the variable (alternatives: one examined variable at a time, 6 space-time structures and crude expected counts; sensitivity analyses: Table S2). "
      f"A variable met the fixed rule when k/n ≥ 0.8 in both groups and the direction agreed in ≥80% of models; the word robust is used only when, in addition, the 95% CrI excluded 1 in all 3 overdispersion models. One sensitivity model (excluding the 2 Jeju districts) did not converge and was removed from the denominators. "
      "Model fit (WAIC, effective parameters): Table S1. "
      "Overdispersion models, k/3: number of the 3 overdispersion models (compared post hoc) in which the 95% CrI excluded 1 in the main-model direction; given only when the main-model CrI excluded 1. –, fixed characteristic not judged by the rule (k/n columns) or main-model CrI including 1 (k/3 column)."]
open(f'{T}/table2.md', 'w').write('\n'.join(L) + '\n')
NM = {'M0': 'Main: binomial, BYM2 + RW1 + year iid'}
L = ['**Table S1.** Model fit and convergence, all 39 fitted models', '', '| Model | Role | Likelihood | Structure | Rows | WAIC | pD | Converged |', '|---|---|---|---|---|---|---|---|']
RL = {'주모형': 'Main', '비교용 우도': 'Lik', '대안': 'Alt', '민감도': 'Sens', '구조': 'Str', '음성대조': 'NC'}
for i, r in W.iterrows():
    nm = ('One examined variable added: ' + LAB[i[3:]].replace(', %', '')) if i.startswith('A1_') else DESC.get(i, i)
    L.append(f"| {nm} | {RL[r.role]} | { {'binomial':'Binomial','betabinomial':'Beta-binomial','nbinomial':'Negative binomial','poisson':'Poisson'}[r.family]} | {'Main' if r.struct=='main' else {'typeI':'Type I','icar':'ICAR','iid':'IID','rw2':'RW2','ar1':'AR1','sidoyear':'Province-year','KH2':'Type II','KH3':'Type III','KH4':'Type IV','nospatial':'No spatial'}[r.struct]} | { {'r_all':1603,'r_noYW':1596,'r_no2020':1374,'r_1822':1145,'r_B':947,'r_b04':1542,'r_noJeju':1589}[r.rows]:,} | {'' if pd.isna(r.waic) else f'{hu(r.waic,0,True)}'} | {'' if pd.isna(r.p_eff) else f'{hu(r.p_eff,0,True)}'} | {'Yes' if r.status=='성공' else 'No'} |")
L += ['', 'Role: Lik, comparison likelihood; Alt, alternative model; Sens, sensitivity analysis; Str, structure model; NC, negative control. Structure: Main, BYM2 spatial term + first-order random walk over years + unstructured year effect; Type I–IV, Knorr-Held space-time interactions; ICAR, intrinsic conditional autoregressive; IID, unstructured spatial term; RW2, second-order random walk; AR1, first-order autoregressive year term. Rows, district-years used. WAIC, widely applicable information criterion; pD, effective number of parameters (pD exceeding the number of rows in binomial and Poisson models indicates overdispersion, and their WAIC values should be compared with caution). The model excluding the 2 Jeju districts stopped with INLA mode status 2 and was not refitted.']
open(f'{T}/tableS1.md', 'w').write('\n'.join(L) + '\n')
SH = {'general_recipient_rate': 'Livelihood recipients', 'university_graduate_share': 'University graduates', 'high_risk_drinking': 'High-risk drinking', 'smoking_rate': 'Current smoking', 'obesity_rate': 'Obesity', 'clinics_per100k': 'Clinics', 'walking_rate': 'Walking', 'moderate_pa_rate': 'Moderate activity', 'public_sport_fac_per100k': 'Sports facilities'}
L = ['**Table S2.** Effect estimates per standard deviation in every converged model (examined characteristics); odds ratios, except rate ratios for the negative binomial and Poisson models', '', '| Model | ' + ' | '.join(SH.get(v, LAB[v].replace(', %', '')) for v in HYP) + ' |', '|' + '---|' * (len(HYP) + 1)]
for i in W.index:
    if i not in set(X.id): continue
    row = []
    for v in HYP:
        q = X[(X.id == i) & (X.variable == 'z_' + v)]
        row.append(cell(q.iloc[0]) if len(q) else '–')
    L.append(f'| {i} | ' + ' | '.join(row) + ' |')
for k, v in DESC.items():
    if k.startswith('A1_'): continue
L = [l if not l.startswith('| ') or l.split(' | ')[0][2:] not in DESC else '| ' + DESC[l.split(' | ')[0][2:]] + ' | ' + ' | '.join(l.split(' | ')[1:]) for l in L]
L = [('| One examined variable added to the fixed set: ' + LAB[l.split(' | ')[0][5:]].replace(', %', '') + ' | ' + ' | '.join(l.split(' | ')[1:])) if l.startswith('| A1_') else l for l in L]
L += ['', '<sup>a</sup>95% credible interval excludes 1. –, variable not in the model. Column names are shortened (livelihood recipients, basic livelihood security recipients; clinics and sports facilities, per 100,000; moderate activity, moderate physical activity). All models include the 5 fixed characteristics; models with education defined differently replace the university-graduate share. Estimates are odds ratios, except rate ratios for the negative binomial and Poisson models. Intervals touching 1 at 2 decimals are shown to 3 decimals; judgments used unrounded values.']
open(f'{T}/tableS2.md', 'w').write('\n'.join(L) + '\n')
print(open(f'{T}/table2.md').read())
