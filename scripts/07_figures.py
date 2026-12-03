#!/usr/bin/env python3
"""Figure 1 (maps: observed/expected recall 2018-2024; main-model district odds ratio; 600 dpi RGB) and Figure 2 (odds ratios in four models)."""
import os, numpy as np, pandas as pd, geopandas as gpd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm, LogNorm
os.chdir(os.environ['LVJD_WORK_DIR']); F = 'MS/figures'; os.makedirs(F, exist_ok=True)
plt.rcParams.update({'font.family': 'Arial', 'font.size': 9})
G = gpd.read_file(os.environ['LVJD_SHP']).set_crs(5179, allow_override=True)
A = pd.read_csv('키트/area_map_229.csv', dtype={'sigungu_cd': str})
pool = pd.read_csv('산출/05/oe_pooled.csv', dtype={'sigungu_cd': str})
m0 = pd.read_csv('산출/05/area_M0.csv').merge(A[['sigungu_cd', 'area']], on='area')
D = G.merge(pool, on='sigungu_cd').merge(m0[['sigungu_cd', 'mean']], on='sigungu_cd'); assert len(D) == 229
D['or'] = np.exp(D['mean'])
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Rectangle, Polygon
from PIL import Image
BIN = [0.25, 0.5, 0.67, 0.8, 1.0, 1.25, 1.5, 2.0, 4.0]
CM = ListedColormap(['#2166ac', '#4393c3', '#92c5de', '#d1e5f0', '#fddbc7', '#f4a582', '#d6604d', '#b2182b'])
NB = BoundaryNorm(BIN, CM.N)
plt.rcParams.update({'font.size': 11})
def save(fig, stem):
    fig.savefig(f'{F}/{stem}.png', dpi=600, metadata={'Software': None}, bbox_inches='tight', pad_inches=0.05)
    im = Image.open(f'{F}/{stem}.png').convert('RGB'); im.save(f'{F}/{stem}.tif', dpi=(600, 600), compression='tiff_lzw'); im.save(f'{F}/{stem}.png', dpi=(600, 600))
CAP = D[D.sigungu_cd.str[:2].isin(['11', '23', '31']) & (D.sigungu_cd != '23310')]   # excludes Ongjin-gun (western islands)
fig, ax = plt.subplots(1, 2, figsize=(7.2, 4.6))
for k, (col, lab) in enumerate((('oe', 'Observed/expected recall'), ('or', 'District odds ratio, main model'))):
    a = ax[k]; D.plot(column=col, cmap=CM, norm=NB, linewidth=0.15, edgecolor='0.35', ax=a); a.set_axis_off()
    x0, y0, x1, y1 = D.total_bounds; a.set_xlim(x0 - 10000, x1 + 10000); a.set_ylim(y0 - 10000, y1 + 10000)
    sm = plt.cm.ScalarMappable(cmap=CM, norm=NB); cb = fig.colorbar(sm, ax=a, orientation='horizontal', fraction=0.045, pad=0.02, ticks=BIN, spacing='uniform')
    cb.ax.set_xticklabels(['0.25', '0.5', '0.67', '0.8', '1', '1.25', '1.5', '2', '4'], fontsize=9); cb.set_label(lab, fontsize=11)
    # 방위표: 채운 삼각형
    ax_x, ax_y = x1 - 30000, y1 - 60000
    a.add_patch(Polygon([[ax_x - 22000, ax_y], [ax_x + 22000, ax_y], [ax_x, ax_y + 75000]], closed=True, color='black'))
    a.text(ax_x, ax_y - 12000, 'N', ha='center', va='top', fontsize=22, fontweight='bold')
    # 축척 막대 0-50-100 km
    sx, sy = x0 + 20000, y0 + 15000
    for j in range(2): a.add_patch(Rectangle((sx + j * 50000, sy), 50000, 9000, facecolor='black' if j == 0 else 'white', edgecolor='black', lw=0.6))
    for j, t in enumerate(['0', '50', '100 km']): a.text(sx + j * 50000, sy + 14000, t, ha='left' if j == 2 else 'center', fontsize=8)
    # 수도권 확대
    ins = a.inset_axes([0.62, 0.02, 0.36, 0.30]); CAP.plot(column=col, cmap=CM, norm=NB, linewidth=0.15, edgecolor='0.35', ax=ins)
    ins.set_xticks([]); ins.set_yticks([]); [sp.set_linewidth(0.6) for sp in ins.spines.values()]
    cx0, cy0, cx1, cy1 = CAP.total_bounds; a.add_patch(Rectangle((cx0, cy0), cx1 - cx0, cy1 - cy0, fill=False, lw=0.6, ls='--'))
for k in range(2): ax[k].text(-0.02, 1.02, 'AB'[k], transform=ax[k].transAxes, fontsize=36, fontweight='bold', va='top')
fig.subplots_adjust(left=0.03, right=0.97, top=0.99, bottom=0.10, wspace=0.12)
save(fig, 'Figure1')
# Fig2
X = pd.read_csv('요약_합침/모형별_계수.csv')
V = ['university_graduate_share', 'high_risk_drinking', 'walking_rate', 'clinics_per100k', 'public_sport_fac_per100k', 'general_recipient_rate', 'smoking_rate', 'obesity_rate', 'moderate_pa_rate',
     'urban_population_share', 'physicians_per_1000', 'sex_ratio', 'fiscal_autonomy', 'pop80_share']
LB = {'university_graduate_share': 'University graduates', 'high_risk_drinking': 'High-risk drinking', 'walking_rate': 'Walking practice', 'clinics_per100k': 'Clinics',
      'public_sport_fac_per100k': 'Public sports facilities', 'general_recipient_rate': 'Livelihood security recipients', 'smoking_rate': 'Current smoking', 'obesity_rate': 'Obesity',
      'moderate_pa_rate': 'Moderate physical activity', 'urban_population_share': 'Urban population (fixed)', 'physicians_per_1000': 'Physicians (fixed)', 'sex_ratio': 'Sex ratio (fixed)',
      'fiscal_autonomy': 'Fiscal autonomy (fixed)', 'pop80_share': 'Aged ≥80 years (fixed)'}
MS = [('M0', 'Binomial (main)', '#222222', 'o'), ('L_bb', 'Beta-binomial', '#d95f02', 's'), ('L_nb', 'Negative binomial', '#1b9e77', '^'), ('A2_typeI', 'Binomial + type I interaction', '#7570b3', 'D')]
fig, ax = plt.subplots(figsize=(6.5, 6.8))
for j, (mid, lab, c, mk) in enumerate(MS):
    for i, v in enumerate(V):
        r = X[(X.id == mid) & (X.variable == 'z_' + v)].iloc[0]; y = i + (j - 1.5) * 0.18
        ax.plot([r.irr_lo, r.irr_hi], [y, y], color=c, lw=1.2); ax.plot(r.irr, y, mk, color=c, ms=4.5, mfc=c if r.credible == 1 else 'white')
ax.axvline(1, color='0.5', lw=0.8, ls='--'); ax.set_xscale('log'); ax.set_xticks([0.8, 0.9, 1, 1.1, 1.25, 1.5]); ax.set_xticklabels(['0.8', '0.9', '1.0', '1.1', '1.25', '1.5'])
ax.set_yticks(range(len(V))); ax.set_yticklabels([LB[v] for v in V], fontsize=10); ax.tick_params(axis='x', labelsize=10); ax.invert_yaxis(); ax.set_xlabel('Odds ratio per standard deviation (95% credible interval)')
from matplotlib.lines import Line2D
H = [Line2D([], [], color=c, marker=mk, ms=5, lw=1.2, label=lab) for _, lab, c, mk in MS] + [Line2D([], [], color='0.3', marker='o', mfc='white', ms=5, lw=0, label='Open symbol: 95% CrI includes 1')]
ax.legend(handles=H, loc='lower center', bbox_to_anchor=(0.4, 1.0), ncol=2, frameon=False, fontsize=9); ax.spines[['top', 'right']].set_visible(False)
fig.tight_layout(); save(fig, 'Figure2')
print('ok')
