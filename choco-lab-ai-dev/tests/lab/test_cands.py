"""해외 후보 데이터(미검증) 시험 — 작업본 대상. [가상] 픽스처는 OFF/USDA 형식을 흉내 낸 합성 데이터이며 실제 OFF/USDA 자료가 아님.
확인: 형식 읽기, 단위 변환, 정보 없음≠0, 중복 방지, 바코드 일치/이름 유사 구분, 후보는 계산 제외, 등록 후에도 A 표시 전까지 제외, 외부 통신 없음."""
import os
from playwright.sync_api import sync_playwright
URL=os.environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-app-guide/index.html')
res=[]
def T(n,ok,d=''):
    res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:400] if (d and not ok) else ''))
H="code\tproduct_name\tbrands\tcountries_en\tquantity\tenergy-kcal_100g\tcarbohydrates_100g\tsugars_100g\tproteins_100g\tfat_100g\tsodium_100g\n"
TSV=H+"5901356050341\tMaltBalls\tTago\tPoland\t130 g\t480\t70\t50\t6\t18\t0.15\n"+"8595564511595\tChoco Balls\tBona Vita\tCzech Republic\t250 g\t380\t75\t\t7\t3\t\n"+"1111111111116\t이상한볼\t테스트\tKorea\t\t2000\t50\t60\t5\t5\t0.1\n"+"4260654781014\tCrispy Raspberry Balls\tKoRo\tGermany\t1 kg\t\t\t\t\t\t\n"
USDA="gtin_upc,description,brand_owner,energy,carbohydrate, by difference\n".replace("carbohydrate, by difference",'"carbohydrate, by difference"')+"010700024718,WHOPPERS MALTED MILK BALLS,THE HERSHEY COMPANY,467,76.67\n"
def new(b):
    ctx=b.new_context(viewport={'width':390,'height':900});pg=ctx.new_page();pg.errs=[];pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e)))
    pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.goto(URL);pg.wait_for_timeout(500);return ctx,pg
def imp(pg,text,src,name='c.tsv'):
    pg.fill('#c_date','2026-12-26');pg.select_option('#c_src',src)
    pg.set_input_files('#f_cand',files=[{'name':name,'mimeType':'text/plain','buffer':text.encode('utf-8')}]);pg.wait_for_timeout(600)
with sync_playwright() as p:
    b=p.chromium.launch();ctx,pg=new(b)
    pg.evaluate("document.getElementById('cbox').open=true")
    pg.set_input_files('#f_cand',files=[{'name':'x.tsv','mimeType':'text/plain','buffer':TSV.encode()}]);pg.wait_for_timeout(300)
    T('수집일 없으면 가져오기 거부','수집일' in pg.inner_text('#c_res') or '내려받은 날' in pg.inner_text('#c_res'))
    imp(pg,TSV,'Open Food Facts')
    r=pg.inner_text('#c_res');T('OFF TSV 4행 읽음·값 확인 필요 1건','읽은 행 4' in r and '새 후보 4' in r and '값 확인 필요 1' in r,r)
    c=pg.evaluate("CANDS.list.find(x=>x.barcode==='5901356050341')")
    T('나트륨 g→mg 환산(0.15g=150mg)',c['sodium_mg']==150,c)
    c2=pg.evaluate("CANDS.list.find(x=>x.barcode==='8595564511595')")
    T('빈 값은 null(정보 없음), 0 아님',c2['sugar_g'] is None and c2['sodium_mg'] is None,c2)
    c4=pg.evaluate("CANDS.list.find(x=>x.barcode==='4260654781014')")
    T('영양값이 전부 빈 제품도 0으로 채우지 않음',all(c4[k] is None for k in ['kcal','carb_g','sugar_g','protein_g','fat_g','sodium_mg']))
    T('범위 이상 값 표시(열량 2000)',any('열량' in f for f in pg.evaluate("CANDS.list.find(x=>x.name==='이상한볼')")['flags']))
    imp(pg,TSV,'Open Food Facts');T('같은 파일 재가져오기 시 중복 4건, 새 후보 0','중복 4' in pg.inner_text('#c_res') and '새 후보 0' in pg.inner_text('#c_res'),pg.inner_text('#c_res'))
    imp(pg,USDA,'USDA FoodData Central','u.csv');T('USDA 형식(gtin_upc/description/brand_owner) 읽음',pg.evaluate("CANDS.list.some(x=>x.barcode==='010700024718'&&x.kcal===467&&x.carb_g===76.67&&x.sugar_g===null)"),pg.inner_text('#c_res'))
    # 조회
    pg.fill('#c_q','5901356050341');pg.click('#c_go');pg.wait_for_timeout(200);t=pg.inner_text('#c_list')
    T('바코드 완전 일치 → "바코드 일치"','바코드 일치' in t and 'Tago' in t)
    pg.fill('#c_q','0010700024718');pg.click('#c_go');pg.wait_for_timeout(200)
    T('UPC-A와 EAN-13 앞자리 0 정규화로 일치','WHOPPERS' in pg.inner_text('#c_list'))
    pg.fill('#c_q','5901356050342');pg.click('#c_go');pg.wait_for_timeout(200);t=pg.inner_text('#c_list')
    T('바코드 한 자리 다르면 일치로 처리하지 않고 확인 불가','확인 불가' in t and 'MaltBalls' not in t,t)
    pg.fill('#c_q','Choco Balls');pg.click('#c_go');pg.wait_for_timeout(200);t=pg.inner_text('#c_list')
    T('이름 조회 결과에 100g당 기준·출처·정보 없음 표시','Bona Vita' in t and '정보 없음' in t and 'Open Food Facts' in t and '100g당' in t)
    pg.fill('#c_q','존재하지않는제품xyz');pg.click('#c_go');pg.wait_for_timeout(200)
    T('없는 제품은 확인 불가(임의 생성 없음)','확인 불가' in pg.inner_text('#c_list'))
    T('후보는 제품 DB에 들어가지 않음',pg.evaluate("products.length")==0)
    opts=pg.eval_on_selector_all('#g_prod option','o=>o.length');T('후보는 가이드 계산 대상에 없음',opts==1)
    # 등록
    pg.fill('#c_q','5901356050341');pg.click('#c_go');pg.wait_for_timeout(200);pg.click('#c_list button');pg.wait_for_timeout(200);pg.click('#dok');pg.wait_for_timeout(500)
    pr=pg.evaluate("products.map(p=>({n:p.name,s:p.source,k:p.kcal,na:p.sodium_mg,b:p.basis,bc:p.barcode,g:p.prov&&p.prov.grade}))")
    T('후보 등록: 출처 해외후보·100g 기준·값 그대로·등급 C',len(pr)==1 and pr[0]['s']=='해외후보' and pr[0]['b']=='per100' and pr[0]['k']==480 and pr[0]['na']==150 and pr[0]['g']=='C',pr)
    T('등록 후에도 가이드 계산 제외(사유 표시)',pg.eval_on_selector_all('#g_prod option','o=>o.length')==1 and '해외 후보 자료' in pg.text_content('#g_excl'))
    pg.click('#g_exc summary');pg.locator('#g_excl button',has_text='실제 포장과 대조함').first.click();pg.wait_for_timeout(200);pg.click('#dok');pg.wait_for_timeout(400)
    T('실제 포장 대조(A) 표시 후에만 계산 대상',pg.eval_on_selector_all('#g_prod option','o=>o.map(x=>x.textContent)').__len__()==2)
    pg.evaluate("t=>CANDS.list.length")  # noop
    # 같은 바코드 재등록 거부
    pg.fill('#c_q','5901356050341');pg.click('#c_go');pg.wait_for_timeout(200);pg.click('#c_list button');pg.wait_for_timeout(200);pg.click('#dok');pg.wait_for_timeout(400)
    T('같은 바코드 중복 등록 거부',pg.evaluate("products.length")==1)
    # 인식 카드 연동: 미등록 바코드 스캔 카드에 후보 조회 표시
    pg.evaluate("()=>{scans.unshift({id:'sb',name:'가상바코드',at:new Date().toISOString(),res:{},bc:{n:bcNorm('8595564511595'),raw:'8595564511595'},override:null,amt:null});drawAll()}");pg.wait_for_timeout(300)
    t=pg.inner_text('#results')
    T('미등록 바코드 카드에 후보 조회 결과(바코드 일치) 표시',('해외 후보 데이터 조회' in t) and ('바코드 일치' in t) and ('Bona Vita' in t),t[:500])
    pg.reload();pg.wait_for_timeout(700)
    T('새로고침 후 후보 유지',pg.evaluate("CANDS.list.length")==5,pg.evaluate("CANDS.list.length"))
    T('외부 통신 없음',pg.reqs==[],pg.reqs);T('페이지 오류 없음',pg.errs==[],pg.errs)
    b.close()
print(f'TOTAL {len(res)} FAIL {res.count(False)}')
