#!/usr/bin/env python3
"""Supplementary Tables S3 (variable definitions), S4 (data checks), S5 (STROBE) and S6 (variation and diagnostics); assembles the supplementary markdown."""
import json, csv, os, collections
W = os.environ['LVJD_WORK_DIR']; J = lambda *p: os.path.join(W, *p)
log = json.load(open(J('산출/03_panel_log.json')))
st = collections.defaultdict(dict)
for r in csv.DictReader(open(J('산출/03_칸상태_집계.csv'), encoding='utf-8-sig')): st[r['variable']][r['flag']] = int(r['n'])
FL = {'관측': 'observed', '관측(코드 변경)': 'observed under a former code', '관측(이전 지역·이름)': 'observed under a former name',
      '합계(일반구)': 'sum of general districts', '제주특별자치도 값': 'provincial value (Jeju)', '합산(이전·새 이름 행)': 'sum of former and new name rows',
      '보간(2018 조사 없음)': 'interpolated (no 2018 survey)', '보간(2019 조사 없음)': 'interpolated (no 2019 survey)',
      '보간(2015–2020)': 'interpolated between censuses', '이월(2020 값)': 'carried forward from 2020'}
V = [('urban_population_share', 'Urban population share', '%', 'Fixed'), ('physicians_per_1000', 'Physicians', 'per 1,000 population', 'Fixed'),
     ('sex_ratio', 'Sex ratio', 'men per 100 women', 'Fixed'), ('fiscal_autonomy', 'Fiscal autonomy', '%', 'Fixed'),
     ('pop80_share', 'Residents aged ≥80 years', '% of population', 'Fixed'),
     ('general_recipient_rate', 'Basic livelihood security recipients (general)', '% of population', 'Examined'),
     ('university_graduate_share', 'University graduates', '% of adults', 'Examined'),
     ('high_risk_drinking', 'High-risk drinking', '% of adults (survey)', 'Examined'), ('smoking_rate', 'Current smoking', '% of adults (survey)', 'Examined'),
     ('obesity_rate', 'Obesity, self-reported', '% of adults (survey)', 'Examined'), ('clinics_per100k', 'Clinics', 'per 100,000 population', 'Examined'),
     ('walking_rate', 'Walking practice', '% of adults (survey)', 'Examined'), ('moderate_pa_rate', 'Moderate physical activity', '% of adults (survey)', 'Examined'),
     ('public_sport_fac_per100k', 'Public sports facilities', 'per 100,000 population', 'Examined')]
import pandas as pd
PN = pd.read_csv(J('키트/panel.csv'), dtype={'sigungu_cd': str}, usecols=['sigungu_cd', 'year'])
CV = pd.read_csv(os.path.join(os.environ['LVJD_SHARED_DIR'], '06_정정DB/공용공변량_v2.csv'), dtype={'sigungu_cd': str}, encoding='utf-8-sig')
CV = PN.merge(CV, on=['sigungu_cd', 'year'], how='left'); assert len(CV) == 1603
SD = {k: CV[k].std() for k, *_ in V}
rows = ['**Table S3.** Definitions, roles and data status of district characteristics, 1,603 district-years', '',
        '| Characteristic | Unit | Role | 1 SD | VIF, all district-years | Data status, district-years |', '|---|---|---|---|---|---|']
for k, lab, u, role in V:
    s = st.get(k, {}); desc = '; '.join(f"{FL.get(f, f)} {n:,}" for f, n in sorted(s.items(), key=lambda x: -x[1])) if s else 'observed 1,603'
    rows.append(f"| {lab} | {u} | {role} | {SD[k]:.2f} | {log['vif_final'][k]:.2f} | {desc} |")
rows += ['', 'Fixed characteristics entered every model; examined characteristics were assessed with the fixed robustness rule. Survey characteristics come from the Korea Community Health Survey. All characteristics were standardized before modeling; effect estimates are per 1 SD (standard deviation over 1,603 district-years). VIF, variance inflation factor. Maximum VIF within single years: ' +
         ', '.join(f"{y} {v:.2f}" for y, v in log['vif_by_year_max'].items()) + '.', '']
nat = json.load(open(J('산출/01_denominator_audit.json')))
S4 = ['**Table S4.** Data checks before model fitting', '', '| Check | Result |', '|---|---|',
      '| District sums of judged examinations and recalls against national totals, by year, sex and half-year | Equal in every year, sex and half-year (maximum absolute difference 0; e.g., 2018: 734,195 examinations and 85,466 recalls) |',
      '| Districts linked by code to 229 current municipalities | 229 of 229; 1,603 district-years, none missing |',
      '| Suppressed recall categories | Recall obtained from the total minus the other categories; no suppressed value set to zero |',
      '| Year-to-year change in judged examinations above 10% | 362 of 1,374 transitions in 195 districts (largest 43.9%); values kept, abrupt fall in Yeongwol examined in a sensitivity analysis |',
      '| Ratio of person-based to examination-based expected counts | 0.910–1.156 (median 1.012), 947 district-years |',
            '| Suppressed ("-") suspected-liver-cancer cells in the district table | 639 half-year cells; recall obtained by subtraction, 61 district-years excluded only from the suspected-liver-cancer-only analysis |',
      '| Code variant added to the code table | 1 (Yeoju) |',
      '| General districts of large cities | Combined into their city before analysis |',
      '| National judged examinations, age-by-sex table (DT_350007N_002) against district sums | Equal in every year and half-year (maximum absolute difference 0) |',
      '| District-years excluded from the person-based sensitivity analysis | 198 of 1,145 (Michuhol-gu and suppressed age cells) |',
      '| Boundary file against the code table | 229 = 229 codes, identical sets |',
      '| Adjacency graph components | 2 (227 mainland and island districts; 2 Jeju districts); 6 island links without a land boundary; no isolated district |',
      '| Covariate cells blank or set to zero | 0 |',
      '| Michuhol-gu in the person-based release | Not linked (name lookup kept the former name); excluded from that sensitivity analysis only |', '']
S5 = ['**Table S5.** STROBE checklist for ecological cross-sectional time-series studies', '', '| Item | Recommendation | Location in manuscript |', '|---|---|---|']
for it in [('1', 'Title and abstract: design indicated; informative, balanced summary', 'Title page; Abstract'),
           ('2', 'Background and rationale', 'Introduction, paragraphs 1–3'), ('3', 'Objectives', 'Introduction, last paragraph'),
           ('4', 'Study design', 'Materials and Methods, Data and outcome; Statistical analysis'),
           ('5', 'Setting, locations, periods', 'Materials and Methods, Data and outcome (229 districts, 2018–2024)'),
           ('6', 'Participants (units of analysis)', 'Materials and Methods, Data and outcome; Districts'),
           ('7', 'Variables: outcome, exposures, confounders', 'Materials and Methods, Data and outcome; Covariates; Table S3'),
           ('8', 'Data sources and measurement', 'Materials and Methods, Data and outcome; Expected counts; Covariates; Table S3'),
           ('9', 'Bias', 'Materials and Methods, Statistical analysis (sensitivity analyses, negative controls); Discussion, limitations'),
           ('10', 'Study size', 'Materials and Methods, Districts (1,603 district-years); Results'),
           ('11', 'Quantitative variables', 'Materials and Methods, Covariates (standardization, interpolation)'),
           ('12', 'Statistical methods, missing data, sensitivity analyses', 'Materials and Methods, Statistical analysis; Table S4'),
           ('13', 'Numbers of units at each stage', 'Materials and Methods, Districts; Expected counts (947 of 1,145 district-years)'),
           ('14', 'Descriptive data', 'Table 1; Results, Recall over time'), ('15', 'Outcome data', 'Table 1; Figure 1'),
           ('16', 'Main results with precision', 'Results; Table 2; Figure 2'),
           ('17', 'Other analyses', 'Results, Model fit; District characteristics; Tables S1 and S2'),
           ('18', 'Key results', 'Discussion, paragraph 1'), ('19', 'Limitations', 'Discussion, limitations paragraph'),
           ('20', 'Interpretation', 'Discussion'), ('21', 'Generalizability', 'Discussion, limitations paragraph'),
           ('22', 'Funding', 'Acknowledgments, Funding')]:
    S5.append('| ' + ' | '.join(it) + ' |')
S5 += ['', 'STROBE, Strengthening the Reporting of Observational Studies in Epidemiology.', '']
nb = json.load(open(J('산출/05/numbers.json'))); pit = list(csv.DictReader(open(J('요약_합침/예측점검_CPO_PIT.csv'))))[0]
pc = lambda x, d=2: f"{100 * x:.{d}f}"
H = {'상반기': 'first', '하반기': 'second'}
LBW = {'M0': 'binomial main', 'L_bb': 'beta-binomial', 'L_nb': 'negative binomial', 'A2_typeI': 'type I interaction', 'K_KH2': 'type II interaction', 'K_KH3': 'type III interaction', 'K_KH4': 'type IV interaction'}
HY = [r for r in csv.DictReader(open(J('산출/05/m0_hyper.csv'))) if r['name'] == 'Phi for area'][0]; HY = {k: float(HY[k]) for k in ('mean', 'lo', 'hi')}
SPU = CV['public_sport_fac_per100k'].corr(CV['urban_population_share'], method='spearman'); SP80 = CV['public_sport_fac_per100k'].corr(CV['pop80_share'], method='spearman')
S6 = ['**Table S6.** Suspected liver cancer by half-year, district variation and main-model diagnostics', '', '| Quantity | Value |', '|---|---|']
S6 += [f"| Suspected liver cancer, % of judged examinations, {h['year']} {H[h['half']]} half | {pc(h['p_b04'])} |" for h in nb['national']['by_half']]
CO = pd.read_csv(J('요약_합침/모형별_계수.csv')); NC = {r.variable: r for r in CO[CO.id.str.startswith('N_')].itertuples() if r.variable in ('z_fires_per_10000', 'z_hit_and_run_rate')}
FT = pd.read_csv(J('요약_합침/적합도_전체.csv')); nok = int((FT.status == '성공').sum())
p1, p10 = int(pit['pit_bin01']), int(pit['pit_bin10'])
S6 = [S6[0], S6[1], S6[2], S6[3], f"| Recalls, national total 2018–2024 | {nb['national']['total_recalls']:,} of {nb['national']['total_exams']:,} judged examinations |"] + S6[4:]
S6 += [f"| District-year recall, %, 5th and 95th percentiles (1,603 district-years) | {pc(nb['p_all']['5%'], 1)} and {pc(nb['p_all']['95%'], 1)} |",
       f"| Observed/expected recall pooled over 2018–2024, 5th and 95th percentiles (229 districts) | {nb['oe_pooled']['5%']:.2f} and {nb['oe_pooled']['95%']:.2f} |",
       f"| Districts with pooled observed/expected recall above 1.5 / below 0.67 | {nb['oe_pooled_above_1.5']} / {nb['oe_pooled_below_0.67']} |",
       '| Spearman correlation of district observed/expected recall, consecutive years | ' + ', '.join(f"{k.replace('-', '–')} {v:.2f}" for k, v in nb['spearman_adjacent'].items()) + ' |',
       f"| Spearman correlation, 2018 vs 2024 | {nb['spearman_2018_2024']:.2f} |",
       f"| District effect OR, main model, 5th and 95th percentiles; districts with 95% CrI above / below 1 | {nb['area_M0']['or_p05']:.2f} and {nb['area_M0']['or_p95']:.2f}; {nb['area_M0']['n_cred_above']} / {nb['area_M0']['n_cred_below']} (total {nb['area_M0']['n_cred_above'] + nb['area_M0']['n_cred_below']}) |",
       f"| District effect OR, beta-binomial model, 5th and 95th percentiles; districts with 95% CrI above / below 1 | {nb['area_L_bb']['or_p05']:.2f} and {nb['area_L_bb']['or_p95']:.2f}; {nb['area_L_bb']['n_cred_above']} / {nb['area_L_bb']['n_cred_below']} (total {nb['area_L_bb']['n_cred_above'] + nb['area_L_bb']['n_cred_below']}) |",
       f"| Spearman correlation of district effects, main vs beta-binomial | {nb['spearman_area_M0_Lbb']:.2f} |",
       '| Leave-one-out PIT values of the main model by decile (expected 160 each) | ' + ', '.join(pit[f'pit_bin{k:02d}'] for k in range(1, 11)) + ' |',
       f"| PIT values in the lowest / highest decile, % of 1,603 | {100 * p1 / 1603:.1f} / {100 * p10 / 1603:.1f} |",
       f"| Models converged | {nok} of {len(FT)} |",
       f"| Negative-control exposures, OR (95% CrI): fires per 10,000; hit-and-run collisions | {NC['z_fires_per_10000'].irr:.3f} ({NC['z_fires_per_10000'].irr_lo:.3f}–{NC['z_fires_per_10000'].irr_hi:.3f}); {NC['z_hit_and_run_rate'].irr:.3f} ({NC['z_hit_and_run_rate'].irr_lo:.3f}–{NC['z_hit_and_run_rate'].irr_hi:.3f}) |",
       f"| Mean negative log CPO, main model | {float(pit['mean_neg_log_cpo']):.2f} |",
] + [f"| WAIC difference, {LBW[r['ref']]} minus {LBW[r['cmp']]} (SE) | {float(r['diff']):,.0f} ({float(r['se']):,.0f}) |" for r in csv.DictReader(open(J('산출/05/waic_diff.csv')))] + [
       f"| BYM2 mixing parameter, main model, mean (95% CrI) | {HY['mean']:.2f} ({HY['lo']:.2f}–{HY['hi']:.2f}) |",
       f"| Spearman correlation of public sports facilities per 100,000 with urban population share / residents aged ≥80 years (1,603 district-years) | {SPU:.2f} / {SP80:.2f} |".replace('| -', '| −'),
       'PIT, probability integral transform; CPO, conditional predictive ordinate; OR, odds ratio; CrI, credible interval; BYM2, scaled Besag–York–Mollié model.', '']
open(J('MS/tables/tableS6.md'), 'w').write('\n'.join(S6))
open(J('MS/tables/tableS3.md'), 'w').write('\n'.join(rows)); open(J('MS/tables/tableS4.md'), 'w').write('\n'.join(S4)); open(J('MS/tables/tableS5.md'), 'w').write('\n'.join(S5))
title = open(J('MS/LVJD_manuscript.md')).readline().lstrip('# ').strip()
head = ['# Supplementary material', '', title, '',
        'Code: https://github.com/Seongdae-Kim-Hongik/liver-surveillance-recall-korea (archived at https://doi.org/10.5281/zenodo.24773970). Contents: Table S1, model fit and convergence of all 39 fitted models. Table S2, effect estimates of the examined characteristics in every converged model. Table S3, definitions, roles and data status of district characteristics. Table S4, data checks before model fitting. Table S5, STROBE checklist. Table S6, suspected liver cancer by half-year, district variation and main-model diagnostics.', '']
body = [open(J(f'MS/tables/tableS{i}.md')).read().strip() + '\n' for i in range(1, 7)]
ab = ['**Abbreviations**', '', 'AR1, first-order autoregressive; BYM2, scaled Besag–York–Mollié model; CPO, conditional predictive ordinate; CrI, credible interval; ICAR, intrinsic conditional autoregressive; IID, independent and identically distributed; INLA, integrated nested Laplace approximation; OR, odds ratio; pD, effective number of parameters; PIT, probability integral transform; RW1/RW2, first/second-order random walk; SD, standard deviation; STROBE, Strengthening the Reporting of Observational Studies in Epidemiology; VIF, variance inflation factor; WAIC, widely applicable information criterion.', '']
open(J('MS/build/supp.md'), 'w').write('\n'.join(head) + '\n' + '\n'.join(body) + '\n' + '\n'.join(ab)); print('ok')
