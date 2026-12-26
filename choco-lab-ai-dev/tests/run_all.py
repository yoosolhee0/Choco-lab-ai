import subprocess,sys,re,json,os
here=os.path.dirname(os.path.abspath(__file__))
base=json.load(open(os.path.join(here,'baseline.json'),encoding='utf-8'))
res={};fail=False
for name,exp in base['suites'].items():
    p=subprocess.run([sys.executable,os.path.join(here,name)],capture_output=True,text=True)
    m=re.findall(r'TOTAL (\d+) FAIL (\d+)',p.stdout)
    if not m:
        print(f'{name}: 결과를 읽을 수 없음(실행 오류)');print(p.stdout[-600:],p.stderr[-600:]);fail=True;continue
    t,f=map(int,m[-1]);res[name]=t;ok=(t==exp and f==0)
    print(f"{name}: {t}개 중 실패 {f} (기준 {exp}) {'OK' if ok else 'NG'}")
    if not ok:
        fail=True;print('\n'.join(l for l in p.stdout.splitlines() if l.startswith('FAIL')))
tot=sum(res.values());print('합계',tot,'/ 기준',base['total'])
if tot!=base['total']:fail=True
print('결과:','실패 — 기존 기능이 보존되지 않았거나 테스트가 변경됨' if fail else '통과 — 기존 기능 보존 확인')
sys.exit(1 if fail else 0)
