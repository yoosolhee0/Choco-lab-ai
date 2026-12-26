"""검증 도구 v1.2 개선 사항 시험: (1) 정답 없는 사진의 채점 불가 표시 (2) '정보 없음'/'인식 불가' 구분과 확신도 기준 통일.
가상 데이터·모의 AI만 사용 — 실제 검증 성과가 아님. 사용: LAB_URL=file:///.../index.html python3 -I test_lab_v12.py"""
import json,os,sys,csv,io
from PIL import Image
from playwright.sync_api import sync_playwright
URL=os.environ.get('LAB_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/recog-lab/index.html')
os.makedirs('/tmp/lab_imgs',exist_ok=True)
for i in range(6): Image.new('RGB',(800+i*10,600),(120+i*10,70,40)).save(f'/tmp/lab_imgs/p{i}.png')
def cdig(b):
    a=list(map(int,b)); s=sum(n*(1 if i%2 else 3) for i,n in enumerate(reversed(a))); return str((10-s%10)%10)
GOOD='880123456789'+cdig('880123456789'); BAD='880123456789'+str((int(cdig('880123456789'))+1)%10)
FIELDS=['category','brand','product','barcode','label_kcal','label_carb_g','label_sugar_g','label_protein_g','label_fat_g','label_sodium_mg']
EXTRA=['count','weight_text','package_text','label_basis']
S=lambda st,v=None,c=.9:{'status':st,'value':v,'confidence':c}
def allf(**k):
    d={f:S('absent',None,.9) for f in FIELDS+EXTRA}; d['category']=S('read','choco_ball',.9); d.update(k); return d
MOCK="""window.__n=0;window.__P=[];window.__R=%s;window.__dl=[];window.claude={use:async n=>{if(n==='downloads')return{save:async r=>{window.__dl.push({f:r.filename,t:await r.data.text()});return{status:'saved'}}};if(n!=='sample')return null;const s=async()=>({});s.limits=async()=>({images:true});s.json=async(p,o)=>{window.__P.push(p);await new Promise(r=>setTimeout(r,10));if(window.__n>=window.__R.length)throw {code:'rate_limited',message:'한도'};return window.__R[window.__n++]};return s}}"""
res=[]
def T(n,ok,d=''): res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:300] if (d and not ok) else ''))
def new(b,resp,vp=(390,900)):
    ctx=b.new_context(viewport={'width':vp[0],'height':vp[1]}); pg=ctx.new_page(); pg.errs=[]; pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e))); pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.add_init_script("window.__ls=[];['getItem','setItem','removeItem','key'].forEach(m=>{const o=Storage.prototype[m];Storage.prototype[m]=function(...a){window.__ls.push(m+':'+a[0]);return o.apply(this,a)}});window.__idb=[];const oo=indexedDB.open.bind(indexedDB);indexedDB.open=(n,v)=>{window.__idb.push(n);return oo(n,v)};")
    pg.add_init_script(MOCK%json.dumps(resp)); pg.goto(URL); pg.wait_for_timeout(300); return ctx,pg
def add(pg,n,real=True):
    pg.set_checked('#realchk',real); n0=pg.evaluate('__lab.cases.length'); pg.set_input_files('#f_img',[f'/tmp/lab_imgs/p{i}.png' for i in range(n)]); pg.wait_for_function(f"__lab.cases.length=={n0+n}",timeout=15000)
def runall(pg):
    pg.click('#b_all'); pg.click('#dok'); pg.wait_for_function("__lab.cases.every(c=>c.res||c.err)",timeout=20000); pg.wait_for_timeout(150)
def V(pg,i,f): return pg.evaluate("([i,f])=>[__lab.verdict(__lab.cases[i],f,false),__lab.verdict(__lab.cases[i],f,true)]",[i,f])
def A(pg,i,f,pol): return pg.evaluate("([i,f,p])=>__lab.aiState(__lab.cases[i],f,p)",[i,f,pol])
with sync_playwright() as p:
    b=p.chromium.launch()
    # ===== A. 정답 없는 사진 = 채점 불가
    ctx,pg=new(b,[allf(),allf(),allf(brand=S('unreadable',None,.8))])
    add(pg,3)
    pg.evaluate("__lab.cases[0].vis={brand:true,product:true,barcode:true,label:true};__lab.draw()")
    t=pg.inner_text('#cases')
    T('A1 실행 전에도 정답이 없으면 "채점 불가"와 안내 표시','[채점 불가]' in t and '실행해도 채점되지 않습니다' in t)
    T('A2 상단 요약 줄: 실제 3장, 실행 0',('실제 3' in pg.inner_text('#sumbar')) and ('AI 실행 0장' in pg.inner_text('#sumbar')))
    runall(pg)
    T('A3 정답 없는 사례의 모든 항목이 "채점 불가"(미확인(정상)·놓침으로 둔갑하지 않음)',all(V(pg,0,f)==['nograde','nograde'] for f in FIELDS),[V(pg,0,f) for f in FIELDS[:3]])
    t=pg.inner_text('#cases'); T('A4 카드에 경고 문구와 표 안의 "채점 불가(정답 없음)" 표시','⚠ 채점 불가: 정답이 하나도 입력되지 않아' in t and t.count('채점 불가(정답 없음)')>=10)
    s=pg.inner_text('#sumbar'); T('A5 요약 줄: 채점 가능 0 / 채점 불가 3 + 반영 안 됨 경고','채점 가능 0 / 채점 불가 3' in s and '정확도에 반영되지 않습니다' in s,s)
    pg.click('#b_rep'); r=pg.input_value('#rep')
    T('A6 보고서: 채점 불가 3장 명시 + "정확도는 산출되지 않습니다"','채점 불가(정답 없음) 3장' in r and '정확도는 산출되지 않습니다' in r,r[:600])
    T('A7 통계: 정확도 계산 대상 0, 채점 불가 3',pg.evaluate("(()=>{const s=__lab.stats(false);return s.brand.nograde===3&&s.brand.correct+s.brand.wrong+s.brand.miss===0})()"))
    pg.click('#b_json'); pg.wait_for_timeout(300); J=json.loads(pg.evaluate("window.__dl[0].t"))
    T('A8 JSON: gradable=false, ungraded_fields에 글자 보임 체크한 항목, real_done_ungradable=3',J['cases'][0]['gradable'] is False and '브랜드' in J['cases'][0]['ungraded_fields'] and J['counts']['real_done_ungradable']==3 and J['counts']['real_done_gradable']==0,J['counts'])
    T('A9 JSON 버전 1.2 + 상태·확신도 규칙 기록',J['version']=='1.2' and J['schema']['ai_status']==['read','absent','unreadable'])
    ctx.close()
    # ===== B. 부분 채점 불가
    ctx,pg=new(b,[allf(brand=S('absent',None,.9))]); add(pg,1)
    pg.evaluate("const c=__lab.cases[0];c.truth.category='choco_ball';c.vis.brand=true;__lab.draw()"); runall(pg)
    t=pg.inner_text('#cases')
    T('B1 정답 일부만 있으면 채점 가능 + "일부 항목 채점 불가: 브랜드" 표시','[채점 가능]' in t and '일부 항목 채점 불가(정답 없음): 브랜드' in t,t[:500])
    T('B2 글자 보임 체크+정답 없음 → 채점 불가, 체크 안 한 항목은 정상 미확인',V(pg,0,'brand')==['nograde','nograde'] and V(pg,0,'product')==['unk','unk'])
    T('B3 제품 종류는 정답과 일치 → 정답',V(pg,0,'category')==['correct','correct'])
    pg.evaluate("__lab.cases[0].truth.brand='가상브랜드';__lab.draw()"); T('B4 정답을 입력하면 즉시 채점(AI는 정보 없음 → 놓침)',V(pg,0,'brand')==['miss','miss']); ctx.close()
    # ===== C. 정보 없음 / 인식 불가 구분 + 통일 확신 기준
    R=[allf(brand=S('absent',None,.95),product=S('unreadable',None,.9),barcode=S('absent',None,.95),label_kcal=S('read',500,.9)),
       allf(brand=S('absent',None,.9),product=S('unreadable',None,.9),barcode=S('read',GOOD,.9)),
       allf(brand=S('read','가상브랜드',.5),label_kcal=S('absent',None,.5),barcode=S('read',BAD,.9)),
       {**allf(),'brand':{'status':'read','value':None,'confidence':.9},'product':{'status':'absent','value':'가상 초코볼','confidence':.9},'barcode':{'status':'<img src=x onerror=window.__x=1>','value':'1','confidence':.9},
        'label_kcal':{'value':500,'confidence':.9},'label_sugar_g':{'value':None,'confidence':0}}]
    ctx,pg=new(b,R); add(pg,4)
    pg.evaluate("""g=>{const C=__lab.cases;C.forEach(c=>{c.truth.category='choco_ball';c.truth.brand='가상브랜드';c.truth.product='가상 초코볼';c.truth.barcode=g;c.truth.label_kcal='500';c.vis={brand:true,product:true,barcode:true,label:true}});
      C[1].vis={brand:false,product:false,barcode:false,label:false};C[3].vis.product=false;__lab.draw()}""",GOOD); runall(pg)
    T('C1 보이는데 AI가 "정보 없음" → 놓침(원본·정책 모두), 종류는 absent',V(pg,0,'brand')==['miss','miss'] and A(pg,0,'brand',False)['state']=='absent')
    T('C2 보이는데 AI가 "인식 불가" → 놓침, 종류는 unreadable',V(pg,0,'product')==['miss','miss'] and A(pg,0,'product',False)['state']=='unreadable')
    T('C3 놓침을 종류별로 집계: 정보없음 판단 2건(브랜드·바코드 등), 인식불가 1건',pg.evaluate("(()=>{const s=__lab.stats(false);return [s.brand.missAbsent,s.product.missUnreadable,s.barcode.missAbsent]})()")==[1,1,1],pg.evaluate("__lab.stats(false).brand"))
    T('C4 글자가 안 보이는 사진에서 "정보 없음/인식 불가" → 정상 미확인',V(pg,1,'brand')==['unk','unk'] and V(pg,1,'product')==['unk','unk'])
    T('C5 글자가 안 보이는데 값을 읽어 답함 → 근거 없는 답',V(pg,1,'barcode')==['unsupported','unsupported'])
    T('C6 영양 숫자 읽음: 정답과 일치',V(pg,0,'label_kcal')==['correct','correct'])
    T('C7 확신도 기준 통일: 읽음 0.5(<0.7) → 정책 후 "읽음(확신 부족)", 원본은 정답',A(pg,2,'brand',True)['state']=='lowconf' and V(pg,2,'brand')==['correct','miss'])
    T('C8 같은 기준을 "정보 없음 0.5"에도 적용 → 정책 후 "판단 불확실"',A(pg,2,'label_kcal',False)['state']=='absent' and A(pg,2,'label_kcal',True)['state']=='uncertain' and V(pg,2,'label_kcal')==['miss','miss'])
    T('C9 기준값을 0.4로 낮추면 두 항목 모두 정책 상태가 유지(읽음/정보 없음)',pg.evaluate("(()=>{document.getElementById('thr').value='0.4';return [__lab.aiState(__lab.cases[2],'brand',true).state,__lab.aiState(__lab.cases[2],'label_kcal',true).state]})()")==['read','absent'])
    pg.evaluate("document.getElementById('thr').value='0.7'")
    T('C10 무효 체크디지트 바코드 → 정책 후 "읽음(바코드 무효)", 원본은 오답',A(pg,2,'barcode',True)['state']=='invalid' and V(pg,2,'barcode')==['wrong','miss'])
    a=A(pg,3,'brand',False); T('C11 모순 응답(읽음인데 값 없음) → 판단 불확실 + 이상 표시',a['state']=='uncertain' and '값이 없음' in (a['anomaly'] or ''),a)
    a=A(pg,3,'product',False); T('C12 모순 응답(정보 없음인데 값 있음) → 값 폐기, 근거 없는 답으로 집계되지 않음',a['value'] is None and a['anomaly'] and V(pg,3,'product')==['unk','unk'],a)
    a=A(pg,3,'barcode',False); T('C13 알 수 없는 상태값 → 판단 불확실, 값 사용 안 함',a['state']=='uncertain' and a['value'] is None)
    T('C14 구형 응답({value,confidence}) 호환: 값 있으면 읽음, 값 없으면 구분 불가',A(pg,3,'label_kcal',False)['state']=='read' and A(pg,3,'label_sugar_g',False)['state']=='legacy')
    T('C15 악성 상태값 문자열이 화면에서 스크립트로 실행되지 않음',pg.evaluate("window.__x")is None)
    t=pg.inner_text('#cases'); T('C16 표에 "정보 없음 (확신 0.95)"·"인식 불가 (확신 0.9)"·"정책 적용: 읽음(확신 부족)" 표시','정보 없음 (확신 0.95)' in t and '인식 불가 (확신 0.9)' in t and '정책 적용: 읽음(확신 부족)' in t,t[:400])
    P=pg.evaluate("window.__P"); T('C17 프롬프트에 세 상태와 공통 확신도 정의 포함, 실제 호출에도 동일 프롬프트 사용',all(k in pg.evaluate("__lab.PROMPT") for k in ['absent','unreadable','정보 없음','인식 불가','공통'])and len(P)==4 and all(x==pg.evaluate("__lab.PROMPT") for x in P))
    pg.click('#b_json'); pg.wait_for_timeout(300); pg.click('#b_csv'); pg.wait_for_timeout(300); dl=pg.evaluate("window.__dl"); J=json.loads(dl[0]['t'])
    T('C18 JSON: 항목별 정규화 결과(raw·policy 상태)와 이상 내용 포함',J['cases'][3]['ai_normalized']['product']['raw']['anomaly'] and J['cases'][2]['ai_normalized']['brand']['policy']['state']=='lowconf')
    rows=list(csv.reader(io.StringIO(dl[1]['t']))); H=rows[0]
    T('C19 CSV: 상태·이상·채점 가능 열 추가, 행 수 4사례×10항목+헤더',all(k in H for k in ['gradable','ai_state_raw','ai_state_policy','anomaly']) and len(rows)==41,(H,len(rows)))
    T('C20 시험: localStorage 미사용·IndexedDB 1개·외부 요청 0',pg.evaluate("window.__ls").__len__()==0 and set(pg.evaluate("window.__idb"))=={'choco_recog'} and not pg.reqs)
    pg.reload(); pg.wait_for_timeout(500); T('C21 새로고침 후 새 형식 응답·판정 유지',pg.evaluate("__lab.cases.length")==4 and A(pg,0,'brand',False)['state']=='absent' and V(pg,0,'product')==['miss','miss'])
    T('C22 콘솔 오류 없음',not pg.errs,pg.errs); ctx.close()
    # ===== D. 화면 폭
    for name,vp in [('phone',(390,900)),('tablet',(820,1100))]:
        ctx,pg=new(b,[allf(brand=S('absent'))]*2,vp); add(pg,2); runall(pg)
        T(f'D [{name}] 경고·요약 줄 포함 가로 넘침 없음',pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth")<=0); ctx.close()
    b.close()
print('TOTAL',len(res),'FAIL',res.count(False)); sys.exit(1 if False in res else 0)
