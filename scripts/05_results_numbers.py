#!/usr/bin/env python3
"""Manuscript numbers (descriptives, district variation, stability, model summaries) written to 산출/05/. Run after 04_merge_summary.py."""
import json, os, numpy as np, pandas as pd
from scipy.stats import spearmanr
os.chdir(os.environ['LVJD_WORK_DIR']); O = '산출/05'
P = pd.read_csv('키트/panel.csv', dtype={'sigungu_cd': str})
N = json.load(open('산출/01_denominator_audit.json'))['national_half']
out = {}
nh = pd.DataFrame(N); nh['b03'] = nh.share_B03 * nh.B01; nh['b04'] = nh.share_B04 * nh.B01
ny = nh.groupby('year').agg(B01=('B01', 'sum'), rec=('pos_B03_B04', 'sum'), b03=('b03', 'sum'), b04=('b04', 'sum')).reset_index()
ny['p_rec'] = ny.rec / ny.B01; ny['p_b03'] = ny.b03 / ny.B01; ny['p_b04'] = ny.b04 / ny.B01
ny.to_csv(f'{O}/national_year.csv', index=False)
out['national'] = dict(total_exams=int(ny.B01.sum()), total_recalls=int(ny.rec.sum()), p_rec_overall=float(ny.rec.sum() / ny.B01.sum()),
    by_half=[dict(year=int(r.year), half=r.half, B01=int(r.B01), p_b03=r.share_B03, p_b04=r.share_B04) for r in nh.itertuples()])
a = P[P.r_all == 1].copy(); a['oe'] = a.cases / a.E_A; a['p'] = a.cases / a.n
out['panel'] = dict(rows=len(a), sum_cases=int(a.cases.sum()), sum_n=int(a.n.sum()), n_median=float(a.n.median()), n_min=int(a.n.min()), n_max=int(a.n.max()))
oy = a.groupby('year').oe.describe(percentiles=[.05, .25, .5, .75, .95]); oy.to_csv(f'{O}/oe_by_year.csv')
out['oe_all'] = {k: float(v) for k, v in a.oe.describe(percentiles=[.05, .25, .5, .75, .95]).items()}
out['p_all'] = {k: float(v) for k, v in a.p.describe(percentiles=[.05, .5, .95]).items()}
pool = a.groupby('sigungu_cd').agg(cases=('cases', 'sum'), E=('E_A', 'sum'), n=('n', 'sum')).reset_index(); pool['oe'] = pool.cases / pool.E
pool.to_csv(f'{O}/oe_pooled.csv', index=False)
out['oe_pooled'] = {k: float(v) for k, v in pool.oe.describe(percentiles=[.05, .25, .5, .75, .95]).items()}
out['oe_pooled_above_1.5'] = int((pool.oe > 1.5).sum()); out['oe_pooled_below_0.67'] = int((pool.oe < 1 / 1.5).sum())
w = a.pivot(index='sigungu_cd', columns='year', values='oe')
out['spearman_adjacent'] = {f'{y}-{y+1}': float(spearmanr(w[y], w[y + 1]).correlation) for y in range(2018, 2024)}
out['spearman_2018_2024'] = float(spearmanr(w[2018], w[2024]).correlation)
# 주모형 지역 효과(BYM2 전체 효과)
m = pd.read_csv(f'{O}/area_M0.csv'); b = pd.read_csv(f'{O}/area_L_bb.csv')
for nm, d in (('M0', m), ('L_bb', b)):
    out[f'area_{nm}'] = dict(or_p05=float(np.exp(d['mean'].quantile(.05))), or_p95=float(np.exp(d['mean'].quantile(.95))), or_min=float(np.exp(d['mean'].min())), or_max=float(np.exp(d['mean'].max())),
                             n_cred_above=int((d.lo > 0).sum()), n_cred_below=int((d.hi < 0).sum()))
out['spearman_area_M0_Lbb'] = float(spearmanr(m['mean'], b['mean']).correlation)
json.dump(out, open(f'{O}/numbers.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1)[:4000])
