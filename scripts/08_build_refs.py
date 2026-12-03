#!/usr/bin/env python3
"""Replace [key] citations in the manuscript markdown by numbers in order of first citation, build the numbered reference list (PubMed esummary, otherwise fixed entries) and fill word counts. Output: MS/LVJD_numbered.md"""
import csv, re, json, urllib.request, os, time
os.chdir(os.path.join(os.environ['LVJD_WORK_DIR'], 'MS'))
s = open('LVJD_manuscript.md').read()
keys = []
for g in re.findall(r'\[([a-z0-9]+(?:; ?[a-z0-9]+)*)\]', s):
    for k in g.split(';'):
        k = k.strip()
        if k not in keys: keys.append(k)
R = {r['key']: r for r in csv.DictReader(open('refs/manifest/ALL_refs.csv'))}
DATA = {'kosis2026liver': '[dataset] National Health Insurance Service. Statistics on liver cancer screening diagnoses by district and gender (table DT_350007N_001). Korean Statistical Information Service (KOSIS); 2026. https://kosis.kr. Accessed November 28, 2026.',
        'kosis2026national': '[dataset] National Health Insurance Service. Statistics on liver cancer screening diagnoses by age and gender, national (table DT_350007N_002). Korean Statistical Information Service (KOSIS); 2026. https://kosis.kr. Accessed November 28, 2026.',
        'rue2009approximate': 'Rue H, Martino S, Chopin N. Approximate Bayesian inference for latent Gaussian models by using integrated nested Laplace approximations. J R Stat Soc Series B Stat Methodol 2009; 71:319–392.',
        'nhis2025persons': '[dataset] National Health Insurance Service. Cancer screening target and screened persons by district and sex, as of December 31, 2024 (dataset 15126846). Public Data Portal; 2026. https://www.data.go.kr/data/15126846/fileData.do. Accessed November 28, 2026.'}
pm = [R[k]['pmid'] for k in keys if k in R and R[k]['pmid']]
S = json.load(urllib.request.urlopen('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id=' + ','.join(pm)))['result']
def auth(a):
    c = [x['name'] for x in a if x.get('authtype') == 'CollectiveName']
    a = [x['name'] for x in a if x.get('authtype', 'Author') == 'Author'] or c
    return ', '.join(a) if len(a) <= 6 else ', '.join(a[:3]) + ', et al'
def fmt_ref(r):
    t = r['title'].rstrip('.'); y = r['pubdate'][:4]; v = r.get('volume', ''); pg = r.get('pages', '')
    if pg and '-' in pg:
        a, b = pg.split('-', 1)
        if len(b) < len(a) and b.isdigit(): b = a[:len(a) - len(b)] + b
        pg = f'{a}–{b}'
    tail = f'{y}; {v}:{pg}.' if v and pg else (f'{y}; {v}:{r.get("elocationid","")}.' if v else f'{y}. {r.get("elocationid","")}.')
    return f"{auth(r['authors'])}. {t}. {r['source']} {tail}"
out = []
for n, k in enumerate(keys, 1):
    if k in DATA: ref = DATA[k]
    elif R[k]['pmid']: ref = fmt_ref(S[R[k]['pmid']])
    else:
        c = json.load(urllib.request.urlopen('https://api.crossref.org/works/' + R[k]['doi']))['message']
        au = c['author']; a = [f"{x['family']} {''.join(p[0] for p in x['given'].replace('-', ' ').split())}" for x in au]
        a = ', '.join(a) if len(a) <= 6 else ', '.join(a[:3]) + ', et al'
        pg = c.get('page', '').replace('-', '–')
        ref = f"{a}. {c['title'][0]}. {c.get('short-container-title', c['container-title'])[0]} {c['issued']['date-parts'][0][0]}; {c.get('volume','')}:{pg}."
    ref = ref.replace('Support Care Cancer 2026; 34:doi: 10.1007/s00520-026-10559-4.', 'Support Care Cancer 2026; 34:362.').replace('J Clin Med 2021; 10:doi: 10.3390/jcm10163535.', 'J Clin Med 2021; 10:3535.')
    out.append(dict(n=n, key=k, ref=ref))
num = {o['key']: o['n'] for o in out}
def rep(m):
    ns = sorted(num[k.strip()] for k in m.group(1).split(';'))
    parts = []; i = 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1: j += 1
        parts.append(f'{ns[i]}–{ns[j]}' if j - i >= 2 else (f'{ns[i]},{ns[j]}' if j == i + 1 else f'{ns[i]}'))
        i = j + 1
    return '<sup>' + ','.join(parts) + '</sup>'
s2 = re.sub(r' ?\[([a-z0-9]+(?:; ?[a-z0-9]+)*)\]', rep, s)
s2 = s2.replace('[AUTHOR_CONTRIB]', 'Seongdae Kim: conceptualization, methodology, formal analysis, visualization, writing – original draft, writing – review and editing.')
_abs = re.sub(r'\*\*\w+\*\*', '', s2[s2.index('## Abstract') + 11:s2.index('Key words')])
_txt = re.sub(r'<sup>[^<]*</sup>', '', s2[s2.index('## Introduction'):s2.index('## Acknowledgments')]); _txt = re.sub(r'^#+ .*$', '', _txt, flags=re.M)
s2 = s2.replace('[WC_ABS]', str(len(_abs.split()))).replace('[WC_TEXT]', f'{len(_txt.split()):,}')
s2 = s2.replace('[[REFERENCES]]', '\n\n'.join(f"{o['n']}. {o['ref']}" for o in out))
for t, f in (('[[TABLE1]]', 'tables/table1.md'), ('[[TABLE2]]', 'tables/table2.md')): s2 = s2.replace(t, open(f).read().strip())
open('LVJD_numbered.md', 'w').write(s2); json.dump(out, open('refs/manifest/references_numbered.json', 'w'), ensure_ascii=False, indent=1)
print(len(out), 'refs')
