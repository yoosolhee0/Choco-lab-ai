"""245개 테스트를 실행하고 항목별 결과를 JSON·로그로 기록한다.
사용: APP_URL=file:///.../choco-lab-ai.html python3 -I record_results.py <라벨>
출력: ../results/<라벨>.json , ../results/<라벨>.log   (앱 코드는 읽기만 함)"""
import subprocess,sys,os,re,json,time,datetime,hashlib
here=os.path.dirname(os.path.abspath(__file__)); res_dir=os.path.join(os.path.dirname(here),'results'); os.makedirs(res_dir,exist_ok=True)
label=sys.argv[1] if len(sys.argv)>1 else 'run'
base=json.load(open(os.path.join(here,'baseline.json'),encoding='utf-8'))
app=os.environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai.html')
path=app.replace('file://','')
out={'label':label,'app_url':app,'app_sha256':hashlib.sha256(open(path,'rb').read()).hexdigest() if os.path.exists(path) else None,
     'started':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec='seconds'),'suites':{}}
log=[];allpass=True;total=0;failed=0
for name,exp in base['suites'].items():
    t0=time.time();p=subprocess.run([sys.executable,'-I',os.path.join(here,name)],capture_output=True,text=True,env=dict(os.environ))
    items=[];tot=fail=None
    for l in p.stdout.splitlines():
        m=re.match(r'^(PASS|FAIL) (.*)$',l)
        if m: items.append({'result':m.group(1),'name':m.group(2).split(' | ')[0].strip()})
        m=re.match(r'^TOTAL (\d+) FAIL (\d+)',l)
        if m: tot,fail=int(m.group(1)),int(m.group(2))
    ok=(tot==exp and fail==0 and len(items)==exp)
    out['suites'][name]={'expected':exp,'total':tot,'failed':fail,'items_parsed':len(items),'ok':ok,'seconds':round(time.time()-t0,1),'items':items}
    log.append(f'==== {name} (기준 {exp}) → {tot}개 중 실패 {fail} / 소요 {round(time.time()-t0,1)}초\n'+p.stdout+(('\n[stderr]\n'+p.stderr) if p.stderr.strip() else ''))
    allpass&=ok;total+=tot or 0;failed+=fail or 0
out.update({'total':total,'failed':failed,'baseline_total':base['total'],'all_pass':bool(allpass and total==base['total']),
            'finished':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec='seconds')})
json.dump(out,open(os.path.join(res_dir,label+'.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
open(os.path.join(res_dir,label+'.log'),'w',encoding='utf-8').write('\n'.join(log))
for n,s in out['suites'].items(): print(f"{n}: {s['total']}개 중 실패 {s['failed']} (기준 {s['expected']}, 항목 {s['items_parsed']}) {'OK' if s['ok'] else 'NG'} {s['seconds']}초")
print('합계',total,'/ 기준',base['total'],'/ 실패',failed,'→','통과' if out['all_pass'] else '실패')
sys.exit(0 if out['all_pass'] else 1)
