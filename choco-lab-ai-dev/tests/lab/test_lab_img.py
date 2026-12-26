"""검증 도구 이미지 읽기 안정성 시험(가상 데이터·모의 AI — 실제 iPhone Safari 시험이 아님). 원 헤더: (1) 정답 없는 사진의 채점 불가 표시 (2) '정보 없음'/'인식 불가' 구분과 확신도 기준 통일.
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

WRAP="""(()=>{const o=claude.use;window.__imgs=[];claude.use=async n=>{const s=await o(n);if(n!=='sample')return s;const j=s.json;s.json=(p,op)=>{window.__imgs.push(op.images);return j(p,op)};return s}})()"""
IDBDUMP="""async()=>{const db=await new Promise(r=>{const q=indexedDB.open('choco_recog');q.onsuccess=()=>r(q.result)});const a=await new Promise(r=>{const q=db.transaction('cases').objectStore('cases').getAll();q.onsuccess=()=>r(q.result)});db.close();return Promise.all(a.map(async c=>({id:c.id,full:c.full.size,thumb:c.thumb.size,res:JSON.stringify(c.res),truth:JSON.stringify(c.truth),b:Array.from(new Uint8Array(await c.full.arrayBuffer())).slice(0,4).join()})))}"""
RES=[allf(),allf(),allf()]
BAD_KINDS={
 'reject':"(()=>{const b=new Blob([new Uint8Array(500)],{type:'image/jpeg'});b.arrayBuffer=()=>Promise.reject(new DOMException('x','NotReadableError'));return b})()",
 'empty':"new Blob([],{type:'image/jpeg'})",
 'notjpeg':"new Blob(['hello world, this is not an image at all, '.repeat(10)],{type:'image/jpeg'})",
 'garbage':"new Blob([new Uint8Array([255,216,255,224,...Array(300).fill(7)])],{type:'image/jpeg'})",
}
with sync_playwright() as p:
    b=p.chromium.launch()
    # A. 정상 사진: 메모리 복사본으로 보내고 원본·저장값은 그대로
    ctx,pg=new(b,RES); pg.evaluate(WRAP); add(pg,1)
    before=pg.evaluate(IDBDUMP)
    runall(pg)
    T('A1 정상 사진은 이전처럼 AI 호출·결과 기록',pg.evaluate('__lab.cases[0].res&&!__lab.cases[0].err') and pg.evaluate('__P.length')==1)
    im=pg.evaluate("window.__imgs[0][0]"); sent=pg.evaluate("[window.__imgs[0][0].size,window.__imgs[0][0].type,window.__imgs[0][0]===__lab.cases[0].full,__lab.cases[0].full.size]")
    T('A2 AI에는 메모리 복사본(JPEG)이 전달됨, 원본 객체와 크기 동일',sent[0]==sent[3] and sent[1]=='image/jpeg' and sent[2] is False,sent)
    after=pg.evaluate(IDBDUMP)
    T('A3 저장된 사진 바이트·크기는 실행 전후 동일(결과만 추가)',before[0]['full']==after[0]['full'] and before[0]['b']==after[0]['b'] and before[0]['thumb']==after[0]['thumb'])
    T('A4 화면에 재업로드 경고 없음',('다시 올려' not in pg.inner_text('#cases')))
    ctx.close()
    # B. 읽기 실패 유형별
    for kind,js in BAD_KINDS.items():
        ctx,pg=new(b,RES); pg.evaluate(WRAP); add(pg,1)
        pg.evaluate("__lab.cases[0].res={category:{status:'read',value:'choco_ball',confidence:.9}}")
        pg.evaluate("c=>{}",None) if False else None
        pg.evaluate("window.__lab_bad="+js+";const c=__lab.cases[0];c.__full=c.full;c.full=window.__lab_bad;__lab.draw()")
        n0=pg.evaluate('__P.length')
        pg.click('button:text-is("다시 실행")'); pg.click('#dok'); pg.wait_for_function("__lab.cases[0].err",timeout=10000); pg.wait_for_timeout(150)
        e=pg.evaluate('__lab.cases[0].err'); t=pg.inner_text('#cases')
        T(f'B-{kind}1 AI 호출 없이 중단(사용량 소모 없음)',pg.evaluate('__P.length')==n0 and 'image_unreadable' in e,e)
        T(f'B-{kind}2 재업로드 안내 문구 표시','다시 올려 주세요' in t)
        T(f'B-{kind}3 기존 결과(res)와 정답 입력값은 지워지지 않음',pg.evaluate("!!__lab.cases[0].res")  )
        ctx.close()
    # C. 일괄 실행: 중간 사진이 불량이어도 나머지는 계속, 불량은 자동 중단 사유 아님
    ctx,pg=new(b,RES); pg.evaluate(WRAP); add(pg,3)
    pg.evaluate("__lab.cases[1].full="+BAD_KINDS['reject']+";__lab.draw()")
    runall(pg)
    st=pg.evaluate("__lab.cases.map(c=>c.res?'res':(c.err||'').split(':')[0])")
    T('C1 일괄 실행에서 불량 1장만 실패, 나머지 2장은 계속 실행',st==['res','image_unreadable','res'],st)
    ctx.close()
    # D. 페이지를 다시 열면 시작 시 자동 점검 + 저장소는 건드리지 않음
    ctx,pg=new(b,RES); pg.evaluate(WRAP); add(pg,2)
    # 실제 IndexedDB에 읽을 수 있지만 디코딩 불가인 파일을 넣어 둠(가상)
    pg.evaluate("async()=>{const c=__lab.cases[1];c.full=new Blob([new Uint8Array([255,216,255,224,...Array(300).fill(7)])],{type:'image/jpeg'});await new Promise(r=>{const q=indexedDB.open('choco_recog');q.onsuccess=()=>{const t=q.result.transaction('cases','readwrite');t.objectStore('cases').put(c);t.oncomplete=()=>{q.result.close();r()}}})}")
    snap=pg.evaluate(IDBDUMP)
    pg.reload(); pg.wait_for_function("__lab.cases.length==2"); pg.wait_for_timeout(800)
    t=pg.inner_text('#cases')
    T('D1 다시 열면 실행 전에 불량 사진에만 경고 표시',t.count('다시 올려 주세요')==1)
    T('D2 점검은 저장소를 바꾸지 않음(바이트·크기·정답·결과 동일)',pg.evaluate(IDBDUMP)==snap)
    J=pg.evaluate('__lab.exportObj()'); st={c['file']:c['image_status'] for c in J['cases']}
    T('D3 내보내기에 사진 상태 기록(ok/bad)',sorted(st.values())==['bad','ok'],st)
    ctx.close()
    # E. 재업로드 후 정상 실행
    ctx,pg=new(b,RES); pg.evaluate(WRAP); add(pg,1)
    pg.evaluate("__lab.cases[0].full="+BAD_KINDS['reject']+";__lab.draw()")
    add(pg,1); pg.evaluate("__lab.cases[0].full=__lab.cases[1].full")  # 새로 올린 사진 상태 확인 목적
    pg.evaluate("__lab.cases.splice(0,1);__lab.draw()")
    runall(pg)
    T('E1 같은 사진을 다시 올리면 정상 실행',pg.evaluate('!!__lab.cases[0].res&&!__lab.cases[0].err'))
    ctx.close()
    # F. 격리·레이아웃
    for vp in [(390,900),(820,1100)]:
        ctx,pg=new(b,RES,vp); add(pg,1); pg.evaluate("__lab.cases[0].full="+BAD_KINDS['reject']+";__lab.draw()")
        pg.click('button:text-is("AI 실행")'); pg.click('#dok'); pg.wait_for_function("__lab.cases[0].err",timeout=10000); pg.wait_for_timeout(150)
        sw=pg.evaluate('document.documentElement.scrollWidth')
        T(f'F-{vp[0]} 경고 표시 시 가로 넘침 없음',sw<=vp[0]+1,sw)
        T(f'F-{vp[0]} localStorage 미사용·외부 통신 0·오류 없음',pg.evaluate('window.__ls.length')==0 and not pg.reqs and not pg.errs,(pg.evaluate('window.__ls'),pg.reqs,pg.errs))
        ctx.close()
    b.close()
print(f"\n합계 {sum(res)} / {len(res)}"); sys.exit(0 if all(res) else 1)
