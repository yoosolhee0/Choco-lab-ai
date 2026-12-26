"""검증 도구(recog-lab) 자체 시험. 기존 CHOCO-LAB-AI 245개 테스트와 별개. 가상 데이터·모의 AI만 사용(실제 검증 성과 아님).
사용: LAB_URL=file:///.../spikes/recog-lab/index.html python3 -I test_lab.py"""
import json,os,sys,csv,io
from PIL import Image
from playwright.sync_api import sync_playwright
URL=os.environ.get('LAB_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/recog-lab/index.html')
os.makedirs('/tmp/lab_imgs',exist_ok=True)
for i in range(8): Image.new('RGB',(800+i*10,600),(120+i*10,70,40)).save(f'/tmp/lab_imgs/p{i}.png')
def cdig(b):
    a=list(map(int,b)); s=sum(n*(1 if i%2 else 3) for i,n in enumerate(reversed(a))); return str((10-s%10)%10)
GOOD='880123456789'+cdig('880123456789'); BAD='880123456789'+str((int(cdig('880123456789'))+1)%10)
F=lambda v,c=.9:{'value':v,'confidence':c}
base=lambda **k:{**{x:F(None,0) for x in ['count','brand','product','weight_text','barcode','label_kcal','label_carb_g','label_sugar_g','label_protein_g','label_fat_g','label_sodium_mg','label_basis']},'category':F('choco_ball'),'package_text':F(['가상'],.8),**k}
MOCK="""window.__n=0;window.__R=%s;window.__dl=[];window.claude={use:async n=>{if(n==='downloads')return{save:async r=>{window.__dl.push({f:r.filename,t:await r.data.text(),b:Array.from(new Uint8Array(await r.data.arrayBuffer()).slice(0,3))});return{status:'saved'}}};if(n!=='sample')return null;const s=async()=>({});s.limits=async()=>({images:true});s.json=async(p,o)=>{await new Promise(r=>setTimeout(r,10));if(window.__n>=window.__R.length)throw {code:'rate_limited',message:'한도'};return window.__R[window.__n++]};return s}}"""
res=[];
def T(n,ok,d=''): res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d) if (d and not ok) else ''))
def new(b,resp,vp=(390,900)):
    ctx=b.new_context(viewport={'width':vp[0],'height':vp[1]}); pg=ctx.new_page(); pg.errs=[]; pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e))); pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.add_init_script("window.__ls=[];['getItem','setItem','removeItem','key'].forEach(m=>{const o=Storage.prototype[m];Storage.prototype[m]=function(...a){window.__ls.push(m+':'+a[0]);return o.apply(this,a)}});window.__idb=[];const oo=indexedDB.open.bind(indexedDB);indexedDB.open=(n,v)=>{window.__idb.push(n);return oo(n,v)};")
    pg.add_init_script(MOCK%json.dumps(resp)); pg.goto(URL); pg.wait_for_timeout(300); return ctx,pg
def add(pg,files,real):
    pg.set_checked('#realchk',real); n0=pg.evaluate('__lab.cases.length'); pg.set_input_files('#f_img',files); pg.wait_for_function(f"__lab.cases.length=={n0+len(files)}",timeout=15000)
with sync_playwright() as p:
    b=p.chromium.launch()
    RESP=[base(brand=F('가상브랜드')),base(brand=F('다른브랜드')),base(),base(brand=F('가상브랜드')),base(barcode=F(BAD)),base(brand=F('가상브랜드',.4),kcal=999,evil=1)]
    ctx,pg=new(b,RESP)
    # 시험용(체크 안 함) 3장 → 통계 제외
    add(pg,[f'/tmp/lab_imgs/p{i}.png' for i in range(3)],False)
    T('실제 체크 없이 추가한 사진은 시험용(real=false)',pg.evaluate("__lab.cases.every(c=>c.real===false)"))
    add(pg,[f'/tmp/lab_imgs/p{i}.png' for i in range(3,9-0)][:5],True)
    T('실제 체크하고 추가한 사진은 real=true',pg.evaluate("__lab.cases.filter(c=>c.real).length")==5)
    # 정답 입력: 시험용 3장 + 실제 5장
    pg.evaluate("""g=>{const C=__lab.cases;C.forEach(c=>{c.truth.category='choco_ball';c.truth.brand='가상브랜드';c.vis.brand=true});
      C[6].vis.brand=false;C[7].truth.brand='';C[7].vis.brand=false;C[7].truth.barcode=g;C[7].vis.barcode=true;
      C[4].truth.product='가상 초코볼';C[4].truth.label_kcal='500';C[4].truth.label_sugar_g='12';C[4].vis.label=true;__lab.draw()}""",GOOD)
    pg.evaluate("window.__R.length=0;window.__R.push(...%s)"%json.dumps([base(brand=F('가상브랜드'))]*3+[base(brand=F('가상브랜드')),base(brand=F('다른브랜드'),label_kcal=F(500),label_sugar_g=F(13)),base(),base(brand=F('가상브랜드')),base(barcode=F(BAD))]))
    pg.click('#b_all'); pg.click('#dok'); pg.wait_for_function("__lab.cases.every(c=>c.res||c.err)",timeout=20000)
    V=pg.evaluate("__lab.cases.map(c=>({real:c.real,b:[__lab.verdict(c,'brand',false),__lab.verdict(c,'brand',true)],bc:[__lab.verdict(c,'barcode',false),__lab.verdict(c,'barcode',true)],k:__lab.verdict(c,'label_kcal',false),s:__lab.verdict(c,'label_sugar_g',false),x:c.extra}))")
    T('정답 판정',V[3]['b']==['correct','correct'])
    T('확신 오답 판정(정책 후에도 오답)',V[4]['b']==['wrong','wrong'])
    T('놓침 판정',V[5]['b']==['miss','miss'])
    T('근거 없는 답(글자 안 보이는데 답함)',V[6]['b']==['unsupported','unsupported'])
    T('무효 체크디지트 바코드: 원본 오답 → 정책 후 미확인(놓침)',V[7]['bc']==['wrong','miss'],V[7])
    T('영양표 숫자: 실제 입력과 일치 → 정답',V[4]['k']=='correct',V[4])
    T('영양표 숫자: 입력과 다름(13 vs 12) → 오답',V[4]['s']=='wrong',V[4])
    T('허용 밖 항목(evil, kcal) 폐기',pg.evaluate("__lab.cases.every(c=>!c.res||!('evil' in c.res))"))
    pg.click('#b_rep'); rep=pg.input_value('#rep')
    S=pg.evaluate("__lab.stats(false)")
    T('통계는 실제 사진만 집계(시험용 3장 제외): 브랜드 정답1·오답1·놓침1·근거없음1',(S['brand']['correct'],S['brand']['wrong'],S['brand']['miss'],S['brand']['unsupported'])==(1,1,1,1),S['brand'])
    T('보고서에 시험용 제외 문구',('시험용(통계 제외) 3장' in rep) and ('실제 사진 5장' in rep),rep[:200])
    T('보고서 사례별 목록에 시험용 구분 표시',rep.count('시험용(통계 제외)')>=4)
    # 내보내기
    pg.click('#b_json'); pg.wait_for_timeout(300); pg.click('#b_csv'); pg.wait_for_timeout(300)
    dl=pg.evaluate("window.__dl"); T('내보내기 파일 2개(JSON·CSV) 저장 요청',[d['f'] for d in dl]==['choco-recog-lab-results.json','choco-recog-lab-results.csv'],[d['f'] for d in dl])
    J=json.loads(dl[0]['t']); T('JSON: 실제 5·시험용 3 구분, 사진 데이터 미포함',J['counts']['real']==5 and J['counts']['test_only']==3 and 'full' not in json.dumps(J) and all('real' in c for c in J['cases']),J['counts'])
    T('JSON: 사례별 항목 채점 포함',all('brand' in c['verdict'] for c in J['cases']) and 'policy_applied' in J['summary'])
    C=list(csv.reader(io.StringIO(dl[1]['t']))); T('CSV: 헤더+사례×항목 행, BOM 포함',len(C)==1+8*10 and dl[1]['b']==[239,187,191],len(C))
    T('CSV: real 열이 시험용 3장에서 0',sum(1 for r in C[1:] if r[1]=='0')==3*10)
    # 독립성
    ls=pg.evaluate("window.__ls"); idb=pg.evaluate("window.__idb")
    T('localStorage를 전혀 사용하지 않음(기존 앱 저장 키 접근 0)',len(ls)==0,ls)
    T('IndexedDB는 choco_recog 하나만 열림',set(idb)=={'choco_recog'},idb)
    T('외부 네트워크 요청 0',len(pg.reqs)==0,pg.reqs)
    # 새로고침 유지
    pg.reload(); pg.wait_for_timeout(500); T('새로고침 후 사례·실제/시험용 구분·결과 유지',pg.evaluate("__lab.cases.length==8&&__lab.cases.filter(c=>c.real).length==5&&__lab.cases.filter(c=>c.res).length==8"))
    T('콘솔 오류 없음',not pg.errs,pg.errs); ctx.close()
    # 한도 오류 시 일괄 실행 중단
    ctx,pg=new(b,[base(brand=F('가'))]*2); add(pg,[f'/tmp/lab_imgs/p{i}.png' for i in range(5)],True)
    pg.click('#b_all'); pg.click('#dok'); pg.wait_for_function("document.getElementById('b_all').disabled===false&&document.getElementById('allinfo').textContent.includes('종료')",timeout=20000)
    T('한도 오류 → 일괄 실행 중단(성공 2건, 나머지 3건 미실행·재시도 없음)',pg.evaluate("[__lab.cases.filter(c=>c.res).length,__lab.cases.filter(c=>!c.res&&!c.err).length,__lab.cases.filter(c=>c.err).length,window.__n]")==[2,2,1,2],pg.evaluate("[__lab.cases.filter(c=>c.res).length,__lab.cases.filter(c=>!c.res&&!c.err).length,__lab.cases.filter(c=>c.err).length,window.__n]")); ctx.close()
    # XSS + DB 비교 + 가로 넘침(폰·태블릿)
    for name,vp in [('phone',(390,900)),('tablet',(820,1100))]:
        ctx,pg=new(b,[base(brand=F('<img src=x onerror=window.__x=1>'),product=F('가상 초코볼',.95),label_kcal=F(500))],vp)
        add(pg,['/tmp/lab_imgs/p0.png'],True)
        pg.evaluate("g=>{const c=__lab.cases[0];c.truth.product='가상 초코볼';c.vis.product=true;c.truth.label_kcal='500';c.truth.label_sugar_g='12';c.vis.label=true;__lab.draw()}",0)
        csvp='/tmp/lab_imgs/db.csv'; open(csvp,'w',encoding='utf-8').write('식품명,제조사명,에너지(kcal),탄수화물(g),당류(g),단백질(g),지방(g),나트륨(mg)\n가상 초코볼,가상제조사,500,60,12,8,20,100\n다른 과자,다른제조사,300,40,5,3,10,50\n')
        pg.set_input_files('#f_csv',csvp); pg.wait_for_timeout(300)
        pg.click('button:text-is("AI 실행")'); pg.click('#dok'); pg.wait_for_function("__lab.cases[0].res",timeout=10000); pg.wait_for_timeout(200)
        t=pg.inner_text('#cases')
        T(f'[{name}] AI 값 XSS 이스케이프(텍스트로 표시, 스크립트 미실행)','<img src=x' in t and pg.evaluate("window.__x")is None)
        T(f'[{name}] DB 후보 3·정답 포함·영양 비교(열량 일치, 당류는 DB 12=입력 12)','정답이 상위3에 있음' in t and '열량 DB 500 / 입력 500 일치' in t and '당류 DB 12 / 입력 12 일치' in t,t[-400:])
        T(f'[{name}] 가로 넘침 없음',pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth")<=0)
        ctx.close()
    b.close()
print('TOTAL',len(res),'FAIL',res.count(False)); sys.exit(1 if False in res else 0)
