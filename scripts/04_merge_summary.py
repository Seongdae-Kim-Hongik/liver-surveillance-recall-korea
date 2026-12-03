#!/usr/bin/env python3
"""Combine the summaries of the main fitting run (키트/, stopped at one non-converged model, 28 converged) and the continuation run (키트_이어_261203/).
Written and hashed before the results were seen. Values are not printed; output goes to 요약_합침/.
판정 규칙은 kit_summary.py와 같다(반올림 안 한 로그 계수, 정수 비교 k/n >= 8/10).
분모 = 적합 전에 고정한 분모 - 그 묶음에서 그 변수가 들어간 '적합 실패' 모형 수. 전후를 모두 적는다.
usage: python3 -I 스크립트/04_merge_summary.py <N3 폴더>
종료: 0 정상, 2 주모형 불일치(멈춤), 3 입력 불일치, 4 이미 있음"""
import sys, os, json, csv, math, hashlib, subprocess
KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit')
sys.dont_write_bytecode = True; sys.path.insert(0, KIT)
from kit_common import judge, credible, rd, wr, LIK
N3 = os.path.abspath(sys.argv[1]); A = os.path.join(N3, '키트'); B = os.path.join(N3, '키트_이어_261203')
OUT = os.path.join(N3, '요약_합침')
def die(c, m): print('[합침] 중단:', m); sys.exit(c)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def st(root, i): return json.load(open(os.path.join(root, '결과', i, 'status.json')))
if os.path.exists(OUT): die(4, '이미 있음')
if not os.path.isfile(os.path.join(B, '기록/완료.json')): die(3, '이어 실행 완료 기록 없음')
MA = rd(os.path.join(A, '목록/고정_모형.csv')); MB = rd(os.path.join(B, '목록/고정_모형.csv'))
SA = {r['id']: r for r in rd(os.path.join(A, '목록/고정_서명.csv'))}; SB = {r['id']: r for r in rd(os.path.join(B, '목록/고정_서명.csv'))}
main = MA[0]['id']
if MB[0]['id'] != main: die(3, '주모형 id 다름')
# 1) 이어 실행 모형이 원래 목록과 같은 사양인지(서명·목록 행)
cols = ['id','batch','group','role','family','y','ecol','ntcol','offcol','vars','struct','graph','rows','cpo','need_waic','timeout','note','formula']
ida = {m['id']: m for m in MA}
for m in MB:
    if m['id'] not in ida or any(m[c] != ida[m['id']][c] for c in cols): die(3, '모형 행 다름: ' + m['id'])
    if SA[m['id']] != SB[m['id']]: die(3, '서명 다름: ' + m['id'])
# 2) 원래 실행: 상태와 결과 파일 해시 목록
ra = []
for m in MA:
    i = m['id']; d = os.path.join(A, '결과', i)
    s = st(A, i) if os.path.isfile(os.path.join(d, 'status.json')) else {'status': '미실행', 'reason': 'all이 92로 멈춰 실행 안 됨'}
    h = {f: (sha(os.path.join(d, f)) if os.path.isfile(os.path.join(d, f)) else '') for f in ('fixed.csv', 'fit.csv', 'cpo.csv', 'model.rds', 'status.json')}
    ra.append(dict(id=i, group=m['group'], role=m['role'], status=s['status'], reason=s.get('reason', ''), mode_status=s.get('mode_status', ''), **{'sha256_' + k: v for k, v in h.items()}))
okA = {r['id'] for r in ra if r['status'] == 'OK'}
if len(okA) != 28 or main not in okA: die(3, '원래 실행 성공 수가 28이 아님: %d' % len(okA))
# 3) 이어 실행 상태
okB = {m['id'] for m in MB if st(B, m['id'])['status'] == 'OK'}
if main not in okB: die(2, '이어 실행 주모형 실패')
# 4) 주모형 동일성: fixed.csv 값(반올림 전, 문자열 그대로)과 초모수 요약(R에서 전체 자리 비교)
fa = rd(os.path.join(A, '결과', main, 'fixed.csv')); fb = rd(os.path.join(B, '결과', main, 'fixed.csv'))
fixed_same = fa == fb
rcode = ('a<-readRDS("%s");b<-readRDS("%s");' % (os.path.join(A,'결과',main,'model.rds'), os.path.join(B,'결과',main,'model.rds')) +
         'h<-identical(rownames(a$summary.hyperpar),rownames(b$summary.hyperpar));' +
         'd<-max(abs(as.matrix(a$summary.hyperpar[,c(1,2,3,5)])-as.matrix(b$summary.hyperpar[,c(1,2,3,5)])));' +
         'f<-max(abs(as.matrix(a$summary.fixed[,c(1,2,3,5)])-as.matrix(b$summary.fixed[,c(1,2,3,5)])));cat(h,format(d,digits=17),format(f,digits=17))')
o = subprocess.run(['Rscript', '-e', rcode], capture_output=True, text=True).stdout.split()
hyper_names_same, hyper_maxabs, fixed_maxabs = o[0] == 'TRUE', float(o[1]), float(o[2])
cmp = dict(fixed_csv_identical=fixed_same, hyper_names_identical=hyper_names_same, hyper_max_abs_diff=hyper_maxabs, fixed_rds_max_abs_diff=fixed_maxabs,
           sha_fixed_A=sha(os.path.join(A,'결과',main,'fixed.csv')), sha_fixed_B=sha(os.path.join(B,'결과',main,'fixed.csv')))
os.mkdir(OUT); json.dump(cmp, open(os.path.join(OUT, '주모형_동일성.json'), 'w'), ensure_ascii=False, indent=1)
wr(os.path.join(OUT, '원래실행_상태_해시.csv'), ra, list(ra[0]))
if not (fixed_same and hyper_names_same and hyper_maxabs == 0 and fixed_maxabs == 0): die(2, '주모형이 원래 실행과 다름(주모형_동일성.json)')
# 5) 합친 모형 집합: 원래 성공 + 이어 실행 성공(주모형 제외). 실패 = 원래 FAILED + 이어 실행 실패
src = {i: A for i in okA}; src.update({i: B for i in okB if i != main})
failed = {r['id']: r['reason'] for r in ra if r['status'] == 'FAILED'}
for m in MB:
    if m['id'] != main and m['id'] not in okB: failed[m['id']] = st(B, m['id']).get('reason', '')
notrun = [m['id'] for m in MA if m['id'] not in src and m['id'] not in failed]
if notrun: die(3, '어느 실행에도 없는 모형: %s' % notrun)
C = json.load(open(os.path.join(A, 'config.json'))); crit = C['criteria']
X = {i: {r['variable']: {k: float(r[k]) for k in ('mean', 'sd', 'lo', 'hi')} for r in rd(os.path.join(src[i], '결과', i, 'fixed.csv'))} for i in src}
sign = lambda v: (v > 0) - (v < 0)
S0 = {v: sign(X[main][v]['mean']) for v in X[main]}
def row(i, v):
    x = X[i][v]; return dict(x, credible=int(credible(x['lo'], x['hi'])), same_direction=int(S0[v] != 0 and sign(x['mean']) == S0[v]) if v in S0 else '', irr=math.exp(x['mean']), irr_lo=math.exp(x['lo']), irr_hi=math.exp(x['hi']))
R = [dict(id=m['id'], role=m['role'], group=m['group'], run='원래' if src[m['id']] == A else '이어', variable=v, **row(m['id'], v)) for m in MA if m['id'] in src for v in m['vars'].split(';')]
Bq = []; den = []
for r0 in rd(os.path.join(A, '목록/고정_분모.csv')):
    g, v, n0 = r0['group'], r0['variable'], int(r0['n_models'])
    nf = sum(1 for m in MA if m['id'] in failed and m['group'] == g and v in m['vars'].split(';'))
    n = n0 - nf; q = [r for r in R if r['group'] == g and r['variable'] == v]
    if len(q) != n: die(3, '%s %s: 모형 수 %d가 분모 %d와 다름' % (g, v, len(q), n))
    c = sum(r['credible'] for r in q); s = sum(r['same_direction'] for r in q); k = sum(r['credible'] * r['same_direction'] for r in q)
    den.append(dict(group=g, variable=v, n_fixed=n0, n_failed=nf, n_used=n))
    Bq.append(dict(group=g, variable=v, n_models=n, n_models_fixed=n0, n_credible=c, n_same_direction=s, n_credible_same=k, n_credible_not_same=c - k, main_credible=row(main, v)['credible'],
                   meets='해당 없음' if n == 0 else int(judge(k, n, crit['credible_same_min']) and judge(s, n, crit['same_direction_min']))))
W = []
for m in MA:
    i = m['id']; f = rd(os.path.join(src[i], '결과', i, 'fit.csv'))[0] if i in src else dict(waic='', p_eff='')
    W.append(dict(id=i, role=m['role'], family=m['family'], struct=m['struct'], rows=m['rows'], run=('원래' if src.get(i) == A else '이어' if i in src else ''), waic=f['waic'], p_eff=f['p_eff'], status='성공' if i in src else '적합 실패: ' + failed[i]))
Q = []
for m in MA:
    if m['cpo'] != '1' or m['id'] not in src: continue
    fl = lambda t: float(t) if t not in ('NA', 'NaN', '') else math.nan
    c = [(fl(r['cpo']), fl(r['pit']), fl(r['failure'])) for r in rd(os.path.join(src[m['id']], '결과', m['id'], 'cpo.csv'))]
    good = [(a, b) for a, b, f in c if math.isfinite(a) and a > 0 and math.isfinite(b) and f == 0]; u = [min(max(b - a / 2, 0.0), 1.0) for a, b in good]
    Q.append(dict(id=m['id'], n_rows=len(c), n_used=len(good), n_failure_or_missing=len(c) - len(good), mean_neg_log_cpo=-sum(math.log(a) for a, _ in good) / len(good) if good else '', **{'pit_bin%02d' % (b + 1): sum(min(int(t * 10), 9) == b for t in u) for b in range(10)}))
cl = lambda r: list(r[0])
wr(os.path.join(OUT, '주모형.csv'), [r for r in R if r['id'] == main], cl(R)); wr(os.path.join(OUT, '모형별_계수.csv'), R, cl(R))
wr(os.path.join(OUT, '강건성_개수.csv'), Bq, cl(Bq)); wr(os.path.join(OUT, '분모_전후.csv'), den, cl(den))
wr(os.path.join(OUT, '적합도_전체.csv'), W, cl(W)); wr(os.path.join(OUT, '비교용우도.csv'), [w for w in W if w['id'] == main or w['role'] == LIK], cl(W))
wr(os.path.join(OUT, '예측점검_CPO_PIT.csv'), Q, cl(Q))
json.dump(dict(n_models=len(MA), n_ok=len(src), failed=failed), open(os.path.join(OUT, '실패_목록.json'), 'w'), ensure_ascii=False, indent=1)
print('합침 저장: 모형 %d개, 성공 %d, 실패 %d, 판정 %d줄. 값은 출력하지 않음' % (len(MA), len(src), len(failed), len(Bq)))
