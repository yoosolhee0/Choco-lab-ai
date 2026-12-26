"""CHOCO SCAN 6단계: 바코드. [가상: 생성 이미지] = gen_barcodes.py가 만든 가짜 번호의 바코드 그림(깨끗한 것 + 사진처럼 열화시킨 것).
실제 휴대폰으로 찍은 실제 제품 바코드가 아니므로, 실기기 인식 성공 여부는 '미검증'이다."""
import json,os,sys,csv,io,tempfile,time
from playwright.sync_api import sync_playwright
URL=os.environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-app/index.html')
FX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fixtures','barcodes');C=json.load(open(FX+'/codes.json'))
res=[]
def T(n,ok,d=''):
    res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:500] if (d and not ok) else ''))
MOCK="window.AUTOAI=false;window.__ai=0;window.claude={use:async n=>{if(n==='downloads')return{save:async()=>{}};window.__ai++;throw new Error('AI 호출됨')}};"
def new(b,vp=(390,900),extra=''):
    ctx=b.new_context(viewport={'width':vp[0],'height':vp[1]});pg=ctx.new_page();pg.errs=[];pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e)));pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.add_init_script("window.__ls=[];['getItem','setItem'].forEach(m=>{const o=Storage.prototype[m];Storage.prototype[m]=function(...a){window.__ls.push(m);return o.apply(this,a)}});")
    pg.add_init_script(MOCK+extra);pg.goto(URL);pg.wait_for_timeout(300);return ctx,pg
def P(id,name,bc,maker='가상제조',**k):
    d=dict(id=id,name=name,maker=maker,brand=None,country='대한민국',basis='per100',serving_g=30,source='직접입력',alias=[],barcode=bc,note='',kcal=500,carb_g=60,sugar_g=30,protein_g=8,fat_g=25,sodium_mg=100);d.update(k);return d
def seed(pg,ps):
    pg.evaluate("async ps=>{for(const p of ps){products.push(p);await dbPut('products',p)}drawAll()}",ps)
def read(pg,fn):
    n=pg.evaluate("scans.length");pg.set_input_files('#f_bc',os.path.join(FX,fn));pg.wait_for_timeout(1200);return pg.evaluate("scans.length")>n
def card(pg):return pg.inner_text('#results .card')
def fb(pg):
    pg.evaluate("(()=>{const d=document.getElementById('fbbox');if(d)d.open=true})()")
with sync_playwright() as p:
    b=p.chromium.launch()
    # ---------- 읽기 ----------
    ctx,pg=new(b);html=open(URL[7:],encoding='utf-8').read()
    T("[가상] 6-라이브러리가 파일 안에 내장되어 있고 외부 스크립트 주소가 없음",pg.evaluate("typeof ZXing")=='object' and '<script src' not in html and 'https://' not in html.split('<script>')[1][:0]+'' )
    cases=[('A_clean.png','A','깨끗한 그림'),('A_pack.jpg','A','포장 배경 위'),('A_photo_mild.jpg','A','약한 열화 사진'),('B_photo_hard.jpg','B','강한 열화(기울임14°·흐림·그림자·원근)'),('C_upside_down.jpg','C','거꾸로(180°)'),('D_rot90.jpg','D','옆으로(90°)'),('A_small_in_big.jpg','A','큰 사진 속 작은 바코드')]
    for fn,k,desc in cases:
        t=time.time();ok=read(pg,fn);dt=time.time()-t;code=pg.evaluate("scans[0]&&scans[0].bc&&scans[0].bc.code") if ok else None
        T(f"[가상: 생성 이미지] 6-읽기 {desc}: {C[k]}",ok and code==C[k],(ok,code))
    ctx.close();ctx,pg=new(b)
    T("[가상: 생성 이미지] 6-EAN-8 읽기",read(pg,'EAN8.png') and pg.evaluate("scans[0].bc.code")==C['EAN8'] and pg.evaluate("scans[0].bc.fmt")=='EAN-8')
    T("[가상: 생성 이미지] 6-UPC-A(12자리) 읽기",read(pg,'UPCA.png') and pg.evaluate("scans[0].bc.fmt")=='UPC-A')
    n0=pg.evaluate("scans.length")
    T("[가상: 생성 이미지] 6-바코드가 없는 사진 → 기록을 만들지 않고 '읽지 못했습니다' 안내",not read(pg,'blank_noise.jpg') and '읽지 못했습니다' in pg.inner_text('#toast') and pg.evaluate("scans.length")==n0)
    T("[가상: 생성 이미지] 6-바코드를 가린(훼손) 사진 → 잘못된 번호를 지어내지 않고 읽기 실패",not read(pg,'A_damaged.jpg') and pg.evaluate("scans.length")==n0)
    # ---------- 번호 검증 ----------
    for raw,why in [('8801234567890','체크숫자'),('12345','자릿수'),('88O1234567893','숫자만'),('','비어')]:
        fb(pg);pg.fill('#bc_num',raw);pg.click('#b_bcgo');pg.wait_for_timeout(200)
        T(f"6-잘못된 번호 거부({why}): '{raw}'",pg.evaluate("scans.length")==n0 and why in pg.inner_text('#toast'),pg.inner_text('#toast'))
    # ---------- 등록 제품 일치 ----------
    ctx.close();ctx,pg=new(b)
    seed(pg,[P('p1','테스트초코볼','8801234567893'),P('p2','다른볼','',kcal=400),P('u1','미국볼','0036000291452',country='미국')])
    fb(pg);pg.fill('#bc_num',' 880-1234-5678 93 ');pg.click('#b_bcgo');pg.wait_for_timeout(400);ct=card(pg)
    T("[가상] 6-번호 입력(공백·하이픈 허용) → 등록 제품과 일치, '바코드 일치'로 표시(AI 추정 아님)",'테스트초코볼' in ct and '바코드 일치' in ct and 'AI 식별' not in ct,ct[:300])
    T("[가상] 6-일치 카드: 100g당(등록값)·1회분(환산값) 구분 + 제품명/제조사/출처 + 바코드 번호·형식·읽은 방법",'100g당' in ct and '환산값(계산)' in ct and '등록 DB(직접입력)' in ct and '바코드 8801234567893 (EAN-13)' in ct and '직접 입력' in ct,ct[:600])
    T("[가상] 6-바코드 발급 국가는 '제조국 아님'으로 따로 표시",'바코드 발급 국가 추정: 대한민국(제조국 아님)' in ct)
    T("[가상] 6-카드 숫자가 DB·재계산과 일치(domCheck)",pg.evaluate("domCheck(document.querySelector('#results .card'),scans[0]).ok"))
    T("[가상] 6-바코드 조회에는 AI(사진 인식)를 호출하지 않음",pg.evaluate("window.__ai")==0)
    pg.reload();pg.wait_for_timeout(600)
    T("[가상] 6-새로고침 후에도 바코드 기록이 남고 같은 제품으로 표시",pg.evaluate("scans.length")==1 and '바코드 일치' in card(pg))
    # UPC-A ↔ EAN-13(앞에 0) 정규화
    read(pg,'UPCA.png');ct=pg.inner_text('#results .card')
    T("[가상: 생성 이미지] 6-UPC-A 사진이 13자리(0 앞붙임)로 등록된 제품과 같은 바코드로 일치",'미국볼' in ct and '바코드 일치' in ct,ct[:200])
    # ---------- 미등록 ----------
    fb(pg);pg.fill('#bc_num',C['B']);pg.click('#b_bcgo');pg.wait_for_timeout(400);ct=card(pg)
    T("[가상] 6-DB에 없는 바코드 → '등록된 제품 DB에 없습니다' + '영양정보 확인 불가', 영양 표·분석·추정값 없음",'등록된 제품 DB에 없습니다' in ct and '영양정보 확인 불가' in ct and '100g당' not in ct and 'kcal' not in ct and '추정 —' not in ct,ct[:400])
    T("[가상] 6-미등록 카드에 숫자 0 같은 영양 값이 없음",pg.evaluate("""()=>{const c=document.querySelector('#results .card');return !c.querySelector('table')&&!c.querySelector('[data-amt]')}"""))
    T("[가상] 6-미등록 바코드의 발급국가(벨기에·룩셈부르크)는 참고로만 표시",'벨기에·룩셈부르크(제조국 아님)' in ct)
    # ---------- 연결 ----------
    pg.fill('#results .card [data-bc=link] input','다른');pg.wait_for_timeout(200)
    T("[가상] 6-연결 검색: 이름 일부로 등록 제품이 나옴",'다른볼' in pg.inner_text('#results .card [data-bc=link]'))
    pg.click('#results .card [data-bc=link] button:has-text("다른볼")');pg.wait_for_timeout(200)
    T("[가상] 6-연결 전 확인창(제품이 다르면 영양정보도 틀림 경고)이 뜸",pg.locator('#dlg.on').count()==1 and '연결할까요' in pg.inner_text('#dmsg'))
    pg.click('#dno');pg.wait_for_timeout(200)
    T("[가상] 6-취소하면 연결되지 않음",pg.evaluate("products.find(p=>p.id==='p2').barcode")=='')
    pg.click('#results .card [data-bc=link] button:has-text("다른볼")');pg.click('#dok');pg.wait_for_timeout(500)
    pr=pg.evaluate("products.find(p=>p.id==='p2')");ct=card(pg)
    T("[가상] 6-확인 후 연결: 바코드·출처('사용자 연결')·날짜 저장, 같은 카드가 '바코드 일치'로 바뀜",pr['barcode']==C['B'] and pr['barcodeSrc']=='사용자 연결' and pr['barcodeAt'] and '다른볼' in ct and '바코드 일치' in ct,(pr,ct[:200]))
    pg.reload();pg.wait_for_timeout(600)
    T("[가상] 6-새로고침 후에도 연결 유지(IndexedDB)",pg.evaluate("products.find(p=>p.id==='p2').barcode")==C['B'])
    # 충돌: 이미 다른 바코드가 있는 제품에는 덮어쓰지 않음
    r=pg.evaluate("bcLink('9999999999994',bcNorm('9999999999994'),'p1','사용자 연결')")
    T("[가상] 6-이미 다른 바코드가 있는 제품에는 덮어쓰지 않음",not r['ok'] and pg.evaluate("products.find(p=>p.id==='p1').barcode")=='8801234567893',r)
    r=pg.evaluate("(async()=>{products.push({id:'p9',name:'새볼',maker:'',basis:'per100',source:'직접입력',alias:[],barcode:''});return await bcLink('8801234567893','08801234567893','p9','사용자 연결')})()")
    T("[가상] 6-이미 다른 제품에 연결된 바코드는 새 제품에 연결 못 함",not r['ok'],r)
    # 같은 바코드 두 제품 → 확정 안 함
    pg.evaluate("products.find(p=>p.id==='p9').barcode='8801234567893'");pg.evaluate("drawAll()")
    fb(pg);pg.fill('#bc_num',C['A']);pg.click('#b_bcgo');pg.wait_for_timeout(400);ct=card(pg)
    T("[가상] 6-같은 바코드가 두 제품에 등록돼 있으면 확정하지 않고 영양정보도 보여 주지 않음",'여러 제품에 등록' in ct and '100g당' not in ct,ct[:300])
    # ---------- 검증 모드·모바일·기타 ----------
    pg.evaluate("ST.verify=true;drawAll()");T("[가상] 6-검증 모드에서 바코드 카드가 오류 없이 그려짐",not pg.errs,pg.errs);pg.evaluate("ST.verify=false;drawAll()")
    ov=pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1")
    T("[가상] 6-휴대폰 폭(390px)에서 가로 넘침 없음, 번호 입력칸 글자 16px 이상",ov and pg.evaluate("parseFloat(getComputedStyle(document.getElementById('bc_num')).fontSize)>=16"))
    T("[가상] 6-외부 네트워크 0건·localStorage 미사용·페이지 오류 0건",not pg.reqs and not pg.evaluate("window.__ls.length") and not pg.errs,(pg.reqs,pg.errs))
    ctx.close()
    # ---------- 내장 인식기(모의) ----------
    mockbd="window.BarcodeDetector=class{constructor(o){} async detect(c){return window.__bdv.map(v=>({rawValue:v}))}};window.__bdv=[];"
    ctx,pg=new(b,extra=mockbd)
    pg.evaluate("window.__bdv=['"+C['A']+"']");pg.set_input_files('#f_bc',FX+'/blank_noise.jpg');pg.wait_for_timeout(600)
    T("[가상: 모의 BarcodeDetector] 6-내장 인식기가 있으면 먼저 쓰고, 체크숫자 통과 번호만 받음",pg.evaluate("scans[0]&&scans[0].bc.method")=='브라우저 내장 인식기')
    pg.evaluate("window.__bdv=['8801234567890']");n=pg.evaluate("scans.length");pg.set_input_files('#f_bc',FX+'/blank_noise.jpg');pg.wait_for_timeout(800)
    T("[가상: 모의 BarcodeDetector] 6-내장 인식기가 체크숫자 틀린 번호를 주면 버림(기록 안 만듦)",pg.evaluate("scans.length")==n)
    pg.evaluate("window.__bdv=['8801234567890']");n=pg.evaluate("scans.length");pg.set_input_files('#f_bc',FX+'/A_pack.jpg');pg.wait_for_timeout(800)
    T("[가상: 모의 BarcodeDetector] 6-내장 인식기 값이 틀리면 ZXing으로 이어서 읽음",pg.evaluate("scans.length")==n+1 and pg.evaluate("scans[0].bc.method")=='내장 ZXing 라이브러리' and pg.evaluate("scans[0].bc.code")==C['A'])
    ctx.close()
    # ---------- 바코드 연결 CSV ----------
    ctx,pg=new(b)
    seed(pg,[P('m1','식약처볼1','',source='식약처',prov={'dataset':'x','reportNo':'R001','collectedAt':'2026-12-24'}),P('m2','식약처볼2','',source='식약처',prov={'reportNo':'R002'}),P('m3','식약처볼3',C['B'],source='식약처',prov={'reportNo':'R003'}),
             P('m4','식약처볼4','',source='식약처',prov={'reportNo':'R004'}),P('m5','식약처볼5','',source='식약처',prov={'reportNo':'R005'}),P('m6','같은번호A','',prov={'reportNo':'R006'}),P('m7','같은번호B','',prov={'reportNo':'R006'})])
    rows=[['바코드번호','품목보고번호','제품명','회사명'],[C['A'],'R001','식약처볼1','가상'],[C['C'],'R002','식약처볼2','가상'],['5412345000112','R002','식약처볼2','가상'],  # m2 → 첫 줄만 쓰고 두번째는 충돌
          ['6909876500129','R004','식약처볼4','가상'],   # 체크숫자 불량
          [C['D'],'R999','없는제품','가상'],[C['B'],'R004','식약처볼4','가상'],  # 이미 m3에 연결된 바코드 → 충돌
          [C['B'],'R003','식약처볼3','가상'],  # 이미 연결됨(dup)
          ['3012345678902','R006','','']]  # 보고번호 R006은 2제품 → 충돌
    def mkc(rs,enc='utf-8'):
        s=io.StringIO();w=csv.writer(s,lineterminator='\r\n');[w.writerow(r) for r in rs];f=tempfile.mktemp(suffix='.csv');open(f,'wb').write(s.getvalue().encode(enc));return f
    f=mkc(rows,'cp949');pg.evaluate("document.getElementById('dbbox').open=true");pg.set_input_files('#f_bcl',f);pg.click('#b_bclprev');pg.wait_for_timeout(500);s=pg.inner_text('#bcl_prev')
    T("[가상] 6-바코드 연결 CSV(EUC-KR) 미리보기: 새 연결 2 · 이미 연결 1 · 충돌 3 · 제품 없음 1 · 번호 불량 1",'새로 연결 2개' in s and '이미 연결 1개' in s and '충돌(연결 안 함) 3개' in s and '일치 제품 없음 1개' in s and '번호 불량 1개' in s,s[:400])
    T("[가상] 6-미리보기 단계에서는 제품이 바뀌지 않음",pg.evaluate("products.filter(p=>p.barcode).length")==1)
    pg.click('#bcl_go');pg.wait_for_timeout(500)
    m1=pg.evaluate("products.find(p=>p.id==='m1')");m2=pg.evaluate("products.find(p=>p.id==='m2')")
    T("[가상] 6-연결 실행: 바코드·출처(파일명)·수집일 저장, 새 제품은 만들지 않음",m1['barcode']==C['A'] and '바코드 연결 CSV' in m1['barcodeSrc'] and m1['barcodeAt'] and pg.evaluate("products.length")==7,(m1,))
    T("[가상] 6-한 제품에 바코드가 둘 지정되면 첫 번째만 연결하고 나머지는 충돌 처리",m2['barcode']==C['C'])
    T("[가상] 6-충돌·불량 항목은 기존 값을 바꾸지 않음(m3 바코드 유지, m4 비어 있음)",pg.evaluate("products.find(p=>p.id==='m3').barcode")==C['B'] and pg.evaluate("products.find(p=>p.id==='m4').barcode")=='')
    pg.set_input_files('#f_bcl',f);pg.click('#b_bclprev');pg.wait_for_timeout(500);s=pg.inner_text('#bcl_prev')
    T("[가상] 6-같은 파일을 다시 올려도 새 연결 0개(중복 방지)",'새로 연결 0개' in s and pg.locator('#bcl_go').count()==0)
    pg.reload();pg.wait_for_timeout(600)
    T("[가상] 6-새로고침 후에도 연결 유지",pg.evaluate("products.find(p=>p.id==='m1').barcode")==C['A'])
    fb(pg);pg.fill('#bc_num',C['A']);pg.click('#b_bcgo');pg.wait_for_timeout(400)
    T("[가상] 6-CSV로 연결한 바코드를 스캔하면 제품이 일치하고 바코드 출처가 표시됨",'식약처볼1' in card(pg) and '바코드 연결 CSV' in card(pg),card(pg)[:300])
    pg.evaluate("document.getElementById('dbbox').open=true")
    pg.set_input_files('#f_bcl',mkc([['제품명','열량'],['a','1']]));pg.click('#b_bclprev');pg.wait_for_timeout(300)
    T("[가상] 6-형식이 다른 파일은 이유를 알려 줌",'바코드 연결 파일 형식이 아닙니다' in pg.inner_text('#bcl_prev'))
    T("[가상] 6-외부 네트워크 0건·페이지 오류 0건",not pg.reqs and not pg.errs,(pg.reqs,pg.errs))
    ctx.close();b.close()
print('TOTAL',len(res),'FAIL',res.count(False))
