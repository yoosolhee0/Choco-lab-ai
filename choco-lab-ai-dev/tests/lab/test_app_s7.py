"""CHOCO SCAN 7단계: 성분표 사진 읽기. [가상: 모의 AI 응답] = 시험이 AI의 응답(JSON)을 직접 만들어 넣음. 실제 AI가 실제 성분표 사진을 얼마나 정확히 읽는지는 '미검증'(실제 성분표 사진·실제 AI 호출로 확인 전).
앱이 하는 일(검산·확인 요구·무생성·미확정/확정 분리)만 검증한다."""
import json,os,copy
from playwright.sync_api import sync_playwright
URL=os.environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-app/index.html')
FX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fixtures','barcodes');C=json.load(open(FX+'/codes.json'))
IMG=FX+'/A_pack.jpg'
res=[]
def T(n,ok,d=''):
    res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:500] if (d and not ok) else ''))
MOCK="""window.__ai=0;window.__prompts=[];window.__next=null;window.claude={use:async n=>{if(n==='downloads')return{save:async()=>{}};return{limits:async()=>({images:true}),json:async(p,o)=>{window.__ai++;window.__prompts.push(p);const r=window.__next;if(r&&r.__err)throw Object.assign(new Error(r.__err),{code:r.code||'error'});return JSON.parse(JSON.stringify(r))}}}};"""
def nut(v,u):return {'value':v,'unit':u,'conf':.9}
def label(basis='per_100g',raw='100g당',amt=None,kcal=500,carb=60,sug=30,pro=8,fat=25,na=100,name='라벨초코볼',maker='라벨제조',country='대한민국',bc=None,**x):
    d={'legible':True,'product_name':{'text':name,'conf':.9},'maker':{'text':maker,'conf':.9},'country':{'text':country,'conf':.8},'barcode_digits':{'text':bc,'conf':.8},
       'basis':{'type':basis,'raw_text':raw,'amount_g':amt,'conf':.9},'nutrients':{'kcal':nut(kcal,'kcal'),'carb_g':nut(carb,'g'),'sugar_g':nut(sug,'g'),'protein_g':nut(pro,'g'),'fat_g':nut(fat,'g'),'sodium_mg':nut(na,'mg')},'notes':None}
    d.update(x);return d
def new(b,vp=(390,900)):
    ctx=b.new_context(viewport={'width':vp[0],'height':vp[1]});pg=ctx.new_page();pg.errs=[];pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e)));pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.add_init_script("window.__ls=[];['getItem','setItem'].forEach(m=>{const o=Storage.prototype[m];Storage.prototype[m]=function(...a){window.__ls.push(m);return o.apply(this,a)}});")
    pg.add_init_script(MOCK);pg.goto(URL);pg.wait_for_timeout(300);return ctx,pg
def go(pg,resp,via='#f_lab'):
    pg.evaluate("r=>{window.__next=r}",resp);pg.set_input_files(via,IMG);pg.wait_for_timeout(1500)
def card(pg):return pg.inner_text('#results .card')
def okbtn(pg):return not pg.locator('#lab_ok').is_disabled()
def confirm(pg):
    pg.click('#lab_ok');pg.wait_for_timeout(150);pg.click('#dok');pg.wait_for_timeout(400)
def fb(pg):
    pg.evaluate("(()=>{const d=document.getElementById('fbbox');if(d)d.open=true})()")
with sync_playwright() as p:
    b=p.chromium.launch()
    # ===== 정상 100g 기준 =====
    ctx,pg=new(b);go(pg,label(bc=C['B']));ct=card(pg);n0=pg.evaluate("products.length")
    T("[가상: 모의 AI] 7-읽은 직후는 '미확정'이고 AI가 옮겨 적은 값이 입력칸에 채워짐",'미확정' in ct and pg.input_value('[data-lab-f=kcal]')=='500' and pg.input_value('[data-lab-f=name]')=='라벨초코볼' and pg.input_value('[data-lab-f=sugar_g]')=='30')
    T("[가상: 모의 AI] 7-확정 전에는 영양 분석·비교·막대가 없음(표·분석 목록 없음)",'영양 분석: 확정 전' in ct and pg.locator('#results .card table').count()==0 and pg.locator('#results .card .ins').count()==0)
    T("[가상: 모의 AI] 7-확정 전에는 제품 DB에 아무것도 저장되지 않음",pg.evaluate("products.length")==0)
    T("[가상: 모의 AI] 7-AI 요청문에 '계산·추정 금지, 못 읽으면 null' 규칙이 들어 있고 호출은 1회",'계산·추정·반올림·단위 변환·상식 보충을 하지 마세요' in pg.evaluate("window.__prompts[0]") and 'null' in pg.evaluate("window.__prompts[0]") and pg.evaluate("window.__ai")==1)
    T("[가상: 모의 AI] 7-읽은 바코드(체크숫자 통과)가 바코드 칸에 들어감",pg.input_value('[data-lab-f=barcode]')==C['B'])
    T("[가상: 모의 AI] 7-검산 경고 없음 → 바로 확정 가능",okbtn(pg) and '⛔' not in card(pg) and '⚠' not in card(pg))
    confirm(pg);ct=card(pg)
    T("[가상: 모의 AI] 7-확정 후: 100g당(등록값 기준) 표·분석·출처 '성분표 사진(사용자 확인)'",'확정(사용자가 사진과 대조해 확인)' in ct and '성분표 사진(사용자 확인)' in ct and '100g당' in ct and pg.locator('#results .card table').count()>=1 and pg.locator('#results .card .ins li').count()>=3,ct[:400])
    T("[가상: 모의 AI] 7-표의 숫자가 확정값과 일치(열량 500·당류 30·단백질 8)",pg.evaluate("""()=>{const t=document.querySelector('#results .card table').innerText;return /500/.test(t)&&/\\b30\\b/.test(t)&&/\\b8\\b/.test(t)}"""))
    T("[가상: 모의 AI] 7-분석용 임시 제품이 DB 목록에 남지 않음",pg.evaluate("products.length")==0 and pg.evaluate("products.some(p=>String(p.id).startsWith('lab-'))")==False)
    pg.reload();pg.wait_for_timeout(600)
    T("[가상: 모의 AI] 7-새로고침 후에도 확정 상태·값 유지",'확정(사용자가 사진과 대조해 확인)' in card(pg) and pg.evaluate("scans[0].lab.draft.kcal")==500)
    # 수정하기 → 미확정으로
    pg.click('#results .card button:has-text("수정하기")');pg.wait_for_timeout(300)
    T("[가상: 모의 AI] 7-'수정하기'를 누르면 다시 미확정이 되고 분석이 사라짐",'미확정' in card(pg) and pg.locator('#results .card table').count()==0)
    pg.fill('[data-lab-f=sugar_g]','12.5');pg.press('[data-lab-f=sugar_g]','Tab');pg.wait_for_timeout(300);confirm(pg)
    T("[가상: 모의 AI] 7-사용자가 고친 값(당류 12.5)이 AI 원본(30) 대신 분석에 쓰임, AI 원본은 raw에 보존",pg.evaluate("scans[0].lab.draft.sugar_g")==12.5 and pg.evaluate("scans[0].lab.raw.nutrients.sugar_g.value")==30 and '12.5' in pg.inner_text('#results .card table'))
    # 등록
    pg.click('#lab_reg');pg.wait_for_timeout(200);pg.click('#dok');pg.wait_for_timeout(500)
    pr=pg.evaluate("products[0]")
    T("[가상: 모의 AI] 7-등록: 출처 '표시사항'·기준·수집일·성분표 기록 연결·바코드 출처 저장",len(pg.evaluate("products"))==1 and pr['source']=='표시사항' and pr['basis']=='per100' and pr['prov']['collectedAt'] and pr['prov']['labelScan'] and pr['barcode']==C['B'] and pr['barcodeSrc']=='성분표 사진(사용자 확인)' and pr['sugar_g']==12.5 and pr['sodium_mg']==100,pr)
    T("[가상: 모의 AI] 7-등록 후 카드에 '등록되었습니다' 표시",'제품 DB에 등록되었습니다' in card(pg))
    pg.reload();pg.wait_for_timeout(600)
    T("[가상: 모의 AI] 7-새로고침 후에도 등록 제품 유지",pg.evaluate("products.length")==1 and pg.evaluate("products[0].name")=='라벨초코볼')
    fb(pg);pg.fill('#bc_num',C['B']);pg.click('#b_bcgo');pg.wait_for_timeout(500)
    T("[가상: 모의 AI] 7-등록 뒤 같은 바코드를 스캔하면 방금 등록한 제품이 '바코드 일치'로 나옴",'바코드 일치' in card(pg) and '라벨초코볼' in card(pg))
    # 중복 등록 방지
    go(pg,label(bc=None));confirm(pg);pg.click('#lab_reg');pg.wait_for_timeout(500)
    T("[가상: 모의 AI] 7-같은 제품명·제조사는 다시 등록하지 않음(덮어쓰지 않음)",pg.evaluate("products.length")==1 and '이미 등록된 제품' in pg.inner_text('#toast'),pg.inner_text('#toast'))
    ctx.close()
    # ===== 기준 종류 =====
    ctx,pg=new(b);go(pg,label(basis='per_serving',raw='1회 제공량 30g',amt=30,kcal=150,carb=18,sug=9,pro=3,fat=7.5,na=40));confirm(pg);ct=card(pg)
    T("[가상: 모의 AI] 7-1회 제공량 30g 성분표: 기준=1회 제공량 30g, 100g당은 '환산값(계산)', 1회분은 '등록값'",'1회 제공량 30g' in ct and '환산값(계산)' in ct and '성분표 사진(사용자 확인)' in ct and pg.evaluate("scans[0].lab.draft.basis")=='serving' and pg.evaluate("scans[0].lab.draft.serving_g")==30,ct[:400])
    T("[가상: 모의 AI] 7-100g당 환산값이 산술로 맞음(열량 150×100/30=500, 당류 30)",pg.evaluate("""()=>{const t=document.querySelector('#results .card table').innerText;return /\\b500\\b/.test(t)&&/\\b30\\b/.test(t)}"""))
    ctx.close();ctx,pg=new(b);go(pg,label(basis='per_total',raw='총 내용량당',amt=80,kcal=400,carb=48,sug=24,pro=6.4,fat=20,na=80));confirm(pg)
    T("[가상: 모의 AI] 7-총 내용량(80g) 기준 성분표는 '총 내용량 80g'으로 구분 표시(1회 제공량이 아님)",'총 내용량 80g' in card(pg) and '(총 내용량)' in card(pg),card(pg)[:400])
    ctx.close()
    # ===== 검산 =====
    ctx,pg=new(b);go(pg,label(basis='unknown',raw=None,amt=None));ct=card(pg)
    T("[가상: 모의 AI] 7-기준량을 못 읽으면 ⛔ 안내가 뜨고 확정 버튼이 막힘(0·100g 등으로 가정하지 않음)",'기준량(100g당 / 1회 제공량)을 선택해 주세요' in ct and not okbtn(pg) and pg.input_value('[data-lab-f=basis]')=='')
    pg.select_option('[data-lab-f=basis]','per100');pg.wait_for_timeout(300)
    T("[가상: 모의 AI] 7-사용자가 기준을 고르면 확정 가능",okbtn(pg))
    pg.select_option('[data-lab-f=basis]','serving');pg.wait_for_timeout(300)
    T("[가상: 모의 AI] 7-1회 제공량을 고르고 g을 비우면 다시 막힘",not okbtn(pg) and '1회 제공량(g)을 입력' in card(pg))
    ctx.close()
    ctx,pg=new(b);go(pg,label(kcal=900))   # 계산값 4*60+4*8+9*25=497
    T("[가상: 모의 AI] 7-열량(900)이 성분 계산값(497)과 크게 다르면 경고 + 체크 전에는 확정 불가",'열량(900)이 성분 계산값(497)과 크게 다름' in card(pg) and not okbtn(pg))
    pg.check('#lab_warnok');pg.wait_for_timeout(300)
    T("[가상: 모의 AI] 7-경고 확인 체크 후에만 확정 가능",okbtn(pg));ctx.close()
    ctx,pg=new(b);go(pg,label(sug=70,carb=60,kcal=None))
    T("[가상: 모의 AI] 7-당류>탄수화물·열량 없음 경고 표시, 열량 칸은 비어 있음(0 아님)",'당류가 탄수화물보다 큼' in card(pg) and '열량 정보 없음' in card(pg) and pg.input_value('[data-lab-f=kcal]')=='' and pg.evaluate("scans[0].lab.draft.kcal")is None)
    pg.check('#lab_warnok');confirm(pg);ct=card(pg)
    T("[가상: 모의 AI] 7-열량이 없으면 확정 후에도 '정보 없음'으로 표시(0 아님)",'정보 없음' in pg.inner_text('#results .card table'))
    ctx.close()
    ctx,pg=new(b);go(pg,label(fat=150))
    T("[가상: 모의 AI] 7-지방 150g(100g 기준)처럼 불가능한 값은 ⛔ 오류로 확정 불가",'기준량 100g보다 큽니다' in card(pg) and not okbtn(pg));ctx.close()
    ctx,pg=new(b);go(pg,label(carb=70,pro=20,fat=30,kcal=700,sug=10))
    T("[가상: 모의 AI] 7-탄수화물+단백질+지방 합(120g)이 100g을 넘으면 오류",'합(120g)이 기준량 100g보다' in card(pg) and not okbtn(pg));ctx.close()
    # ===== 읽기 품질 =====
    r=label();r['nutrients']['sodium_mg']=nut(0.1,'g')
    ctx,pg=new(b);go(pg,r)
    T("[가상: 모의 AI] 7-단위가 기대와 다르면(나트륨 g) 변환하지 않고 버림 + 사유 표시",pg.evaluate("scans[0].lab.draft.sodium_mg")is None and '단위가 "g"로 읽혀' in card(pg));ctx.close()
    r=label(bc='8801234567890');r['estimated_nutrients']={'kcal':999};r['nutrients']['kcal']['conf']=.3
    ctx,pg=new(b);go(pg,r)
    T("[가상: 모의 AI] 7-허용되지 않은 항목(estimated_nutrients)은 저장하지 않음",'estimated_nutrients' not in pg.evaluate("scans[0].lab.raw"))
    T("[가상: 모의 AI] 7-체크숫자가 틀린 바코드 숫자는 버리고 사유 표시",pg.input_value('[data-lab-f=barcode]')=='' and '체크숫자 검증에 실패해 버렸습니다' in card(pg))
    T("[가상: 모의 AI] 7-확신이 낮은 항목(열량 0.3)은 '읽기 불확실'로 표시",'열량 (kcal) (읽기 불확실)' in card(pg));ctx.close()
    ctx,pg=new(b);go(pg,{'legible':False,'product_name':{'text':None,'conf':0},'nutrients':{}})
    ct=card(pg)
    T("[가상: 모의 AI] 7-읽을 수 없으면 '영양정보 확인 불가'(값을 지어내지 않음), 확정 버튼 막힘",'성분표를 읽을 수 없습니다' in ct and '영양정보 확인 불가' in ct and not okbtn(pg) and pg.evaluate("LAB_FIELDS.every(f=>scans[0].lab.draft[f[0]]===null)"))
    pg.fill('[data-lab-f=name]','손입력볼');pg.press('[data-lab-f=name]','Tab');pg.select_option('[data-lab-f=basis]','per100')
    for k,v in [('kcal','480'),('carb_g','58'),('sugar_g','20'),('protein_g','9'),('fat_g','21.2'),('sodium_mg','90')]:
        pg.fill(f'[data-lab-f={k}]',v);pg.press(f'[data-lab-f={k}]','Tab');pg.wait_for_timeout(150)
    T("[가상: 모의 AI] 7-읽지 못해도 성분표를 보고 직접 입력해 확정하면 분석 가능(사용자 입력 값만 사용)",okbtn(pg));
    confirm(pg);T("[가상: 모의 AI] 7-직접 입력 후 확정 → 분석 표시",'확정(사용자가 사진과 대조해 확인)' in card(pg) and pg.locator('#results .card table').count()>=1,card(pg)[:300]);ctx.close()
    # ===== 오류 =====
    ctx,pg=new(b);go(pg,{'__err':'한도 초과','code':'rate_limited'});ct=card(pg)
    T("[가상: 모의 AI] 7-AI 오류 시 '성분표를 읽지 못했습니다' 안내, 영양 값은 만들지 않음",'성분표를 읽지 못했습니다' in ct and pg.locator('#results .card table').count()==0)
    pg.click('#results .card button:has-text("직접 입력하기")');pg.wait_for_timeout(300)
    T("[가상: 모의 AI] 7-오류 후 '직접 입력하기'로 빈 입력칸이 열림(값은 모두 비어 있음)",pg.input_value('[data-lab-f=kcal]')=='' and pg.locator('[data-lab-f=sugar_g]').count()==1);ctx.close()
    # ===== 바코드 미등록 → 성분표 흐름 =====
    ctx,pg=new(b);fb(pg);pg.fill('#bc_num',C['C']);pg.click('#b_bcgo');pg.wait_for_timeout(400)
    T("[가상: 모의 AI] 7-미등록 바코드 카드에 '성분표 사진으로 분석' 선택지가 있음",pg.locator('#results .card [data-bc=lab]').count()==1)
    pg.evaluate("r=>{window.__next=r}",label(name='바코드연결볼',maker='연결제조',bc=None));pg.locator('#results .card [data-bc=lab] input').set_input_files(IMG);pg.wait_for_timeout(1500)
    T("[가상: 모의 AI] 7-그 바코드가 성분표 기록에 미리 채워짐(사용자가 확인·수정 가능)",pg.input_value('#results .card:first-child [data-lab-f=barcode]')==C['C'],pg.evaluate("scans.map(s=>s.name)"))
    confirm(pg);pg.click('#lab_reg');pg.wait_for_timeout(200);pg.click('#dok');pg.wait_for_timeout(600)
    pgtxt=pg.inner_text('#results')
    T("[가상: 모의 AI] 7-성분표로 등록하면 원래 미등록이던 바코드 카드가 자동으로 '바코드 일치'+영양정보로 바뀜",'바코드 일치' in pgtxt and '바코드연결볼' in pgtxt and '등록된 제품 DB에 없습니다' not in pgtxt,pgtxt[:300]);ctx.close()
    # ===== 기타 =====
    ctx,pg=new(b);go(pg,label());confirm(pg)
    T("[가상: 모의 AI] 7-휴대폰 폭에서 가로 넘침 없음·입력칸 글자 16px 이상",pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1") and pg.evaluate("[...document.querySelectorAll('[data-lab-f]')].every(e=>parseFloat(getComputedStyle(e).fontSize)>=16)"))
    pg.evaluate("ST.verify=true;drawAll()");T("[가상: 모의 AI] 7-검증 모드에서도 성분표 카드가 오류 없이 그려짐",not pg.errs,pg.errs)
    T("[가상: 모의 AI] 7-외부 네트워크 0건·localStorage 미사용·페이지 오류 0건",not pg.reqs and not pg.evaluate("window.__ls.length") and not pg.errs,(pg.reqs,pg.errs));ctx.close()
    b.close()
print('TOTAL',len(res),'FAIL',res.count(False))
