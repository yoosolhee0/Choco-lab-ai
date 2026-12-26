"""사용자 관점 자동 분석 흐름 시험: 사진 업로드(실제 파일 입력)만으로 → AI 제품 식별 → 영양정보 자동 조회 → 영양 분석 → (내 정보가 있으면) 맞춤 가이드.
사용자는 아무 것도 입력·클릭하지 않는다(시험도 업로드 외에는 누르지 않음).
[가상] AI 식별·웹 검색·설명 응답은 모의 응답이다(실제 AI·실제 웹 검색·실제 기기 아님, iPhone 13 에뮬레이션). 앱이 하는 일(자동 연결·단계 표시·확인 불가 처리·무생성)만 검증한다."""
import json,os,copy
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__))
URL=os.environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-app-guide/index.html')
FX=json.load(open(HERE+'/fixtures/real_export_6photos.json',encoding='utf-8'));RP=FX['products'];RC=FX['cases']
IMG=HERE+'/fixtures/barcodes/A_pack.jpg'
res=[]
def T(n,ok,d=''):
    res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:700] if (d and not ok) else ''))
MOCK="""window.__calls=[];window.__P=[];window.__plan=null;window.__explain=null;window.__web=null;window.__alt=null;window.__ws=true;window.__webfail=false;
window.claude={use:async n=>{if(n==='downloads')return{save:async()=>{}};if(n!=='sample')throw new Error('no cap');
 return{limits:async()=>({images:true,webSearch:window.__ws}),json:async(p,o)=>{
  if(p.includes('[웹검색 방식]')){window.__calls.push('web');window.__P.push(p);if(window.__webfail)throw new Error('search down');return JSON.parse(JSON.stringify(window.__web))}
  if(p.includes('[대안검색 방식]')){window.__calls.push('alt');window.__P.push(p);return JSON.parse(JSON.stringify(window.__alt))}
  if(p.includes('[설명 방식]')){window.__calls.push('explain');window.__P.push(p);return JSON.parse(JSON.stringify(window.__explain))}
  const m=p.includes('[열린 방식]')?'open':'closed';window.__calls.push(m);const f=window.__plan&&window.__plan[m];if(!f)throw{code:'error',message:'plan 없음'};return JSON.parse(JSON.stringify(f.raw))}}}};"""
GOOD={'summary':['달콤한 초코볼 간식입니다.'],'sugarfat':['당류와 지방이 함께 들어 있습니다.'],'protein':['단백질은 많지 않습니다.'],'pros':['간편합니다.'],'cons':['당류가 많은 편입니다.'],'guide':['내 정보를 입력하면 맞춤 섭취 가이드를 받을 수 있습니다.'],'watch':['영양값이 확정 전이라 포장 표시를 확인하세요.'],'balance':['다른 끼니에서 채소를 챙기세요.'],'pairing':['무가당 요거트와 함께 드세요.']}
WEB={'found':True,'name':'가상브랜드 초코볼','maker':'가상제과','barcode':'','basis':'per100','serving_g':None,'nutrition':{'kcal':480,'carb_g':62,'sugar_g':40,'protein_g':6,'fat_g':22,'sodium_mg':None},'match_confidence':0.8,'sources':[{'url':'https://example.com/choco/nutrition','title':'공식'}],'reason':''}
ALT={'items':[{'name':'저당가상볼','maker':'가상A','basis':'per100','serving_g':None,'nutrition':{'kcal':430,'carb_g':55,'sugar_g':12,'protein_g':9,'fat_g':18,'sodium_mg':120},'match_confidence':0.8,'sources':[{'url':'https://alt.example.com/lowsugar','kind':'manufacturer','nutrition':{}}]}]}
UNREG={'category':{'status':'read','value':'choco_ball','confidence':.9},'appearance':{'status':'read','value':'둥근 초코볼','confidence':.8},'candidates':[{'name':'가상브랜드 초코볼','maker':'가상제과','confidence':.7,'reason':'로고'}],'decision':{'status':'identified','confidence':.7}}
NOID={'category':{'status':'read','value':'choco_ball','confidence':.9},'appearance':{'status':'read','value':'둥근 초코볼','confidence':.6},'candidates':[],'decision':{'status':'unknown','confidence':.4}}
def mk(b,closed,opn,seed=True,web=WEB):
    dev=p.devices['iPhone 13'];ctx=b.new_context(**{k:v for k,v in dev.items() if k!='default_browser_type'});pg=ctx.new_page();pg.errs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e)));pg.add_init_script(MOCK);pg.goto(URL);pg.wait_for_timeout(500)
    if seed:pg.evaluate("p=>{products.length=0;p.forEach(x=>{products.push(x);dbPut('products',x)});drawAll()}",RP)
    pg.evaluate("([c,o,w,e,a])=>{window.__plan={closed:c,open:o};window.__web=w;window.__explain=e;window.__alt=a}",[closed,opn,web,GOOD,ALT])
    return ctx,pg
def up(pg):pg.set_input_files('#f_pick',IMG)
def prof(pg):
    pg.fill('#g_age','30');pg.select_option('#g_sex','m');pg.fill('#g_h','175');pg.fill('#g_w','70');pg.select_option('#g_act','a3');pg.select_option('#g_goal','lose');pg.fill('#g_budget','300');pg.click('#g_save');pg.wait_for_timeout(300)
def n(pg,k):return pg.evaluate("k=>window.__calls.filter(x=>x===k).length",k)
def steps(pg):return pg.evaluate("[...document.querySelectorAll('#results [data-step]')].map(e=>e.getAttribute('data-state'))")
def vis_text_inputs(pg):return pg.locator('#results input[type=text]:visible').count()
def final(pg,t=20000):pg.wait_for_selector('#results [data-final]',timeout=t);pg.wait_for_timeout(600)
CL=lambda i:{'raw':RC[i]['modes']['closed']['ai_raw']}
with sync_playwright() as p:
    b=p.chromium.launch()
    # ===== 첫 화면 =====
    ctx,pg=mk(b,CL(5),{'raw':UNREG},seed=False)
    T('[자동] 첫 화면: 사진 찍기·앨범 버튼이 보이고, 필수 입력칸이 없음',pg.is_visible('label:has-text("사진 찍기")') and pg.is_visible('label:has-text("앨범에서 고르기")') and pg.locator('#upbox input[type=text]:visible, #upbox input[type=number]:visible').count()==0)
    T('[자동] 첫 화면: 제품 DB 비어도 "먼저 등록하세요"가 아니라 "사진만 올리면 바로 분석" 안내',pg.is_visible('#emptydb') and '사진만 올리면 바로 분석' in pg.inner_text('#emptydb') and '먼저' not in pg.inner_text('#emptydb'))
    T('[자동] 보조 입력(바코드·성분표·제품명)·제품 DB 관리·해외 후보·검증 모드는 접혀 있음(관리자·개발용 구분)',pg.evaluate("['fbbox','dbbox','cbox','vbox'].every(i=>!document.getElementById(i).open)") and pg.is_visible('h2.adm'))
    T('[자동] 검증 모드가 꺼진 상태(기본)',pg.evaluate("!ST.verify")and not pg.is_checked('#s_verify'))
    ov=pg.evaluate("document.documentElement.scrollWidth-innerWidth");T('[자동] 모바일 폭 가로 넘침 없음(첫 화면)',ov<=0,ov);ctx.close()
    # ===== A. 미등록 제품 + 내 정보 없음 + 검증 모드 꺼짐: 업로드만으로 끝까지 =====
    ctx,pg=mk(b,CL(5),{'raw':UNREG})
    up(pg);final(pg)
    t=pg.inner_text('#results [data-aibox]');ft=pg.inner_text('#results [data-final]')
    T('[자동A] 사진 업로드만으로(클릭·입력 0회) 최종 분석 결과 카드까지 자동 도달',pg.locator('#results [data-final]').count()==1)
    T('[자동A] 단계 표시: 인식 ✔ → 조회 ✔ → 분석 ✔ → 맞춤 가이드는 선택(건너뜀)',steps(pg)==['ok','ok','ok','skip'],steps(pg))
    T('[자동A] 웹 조회 1회·AI 설명 자동 실행·웹 대안 검색 자동 실행',n(pg,'web')==1 and n(pg,'explain')>=1 and n(pg,'alt')==1,pg.evaluate("window.__calls"))
    T('[자동A] 6개 영양소(열량·탄수화물·당류·단백질·지방·나트륨) 표시, 못 찾은 나트륨은 "정보 없음"(0 아님)',all(x in ft for x in ['열량','탄수화물','당류','단백질','지방','나트륨']) and '480' in ft and '정보 없음' in ft)
    T('[자동A] 출처 링크와 "미확정 참고 계산" 표시(확정값 아님)',pg.locator('#results [data-webfound] a[href^="https://example.com"]').count()==1 and '미확정 참고 계산' in ft)
    T('[자동A] 내 정보가 없으므로 맞춤 가이드는 "선택" 안내만(개인 계산 없음)',pg.locator('#results [data-lite]').count()==1 and '관리 목표' not in ft and '내 정보' in ft)
    T('[자동A] 실제 대체 제품(웹 확인) 표시 + 출처 링크',('저당가상볼' in t) and pg.locator('#results a[href^="https://alt.example.com"]').count()>=1)
    T('[자동A] 입력창만 뜨는 문제 없음: 결과 화면에 보이는 텍스트 입력칸 0개',vis_text_inputs(pg)==0,vis_text_inputs(pg))
    T('[자동A] 검증 모드 없이도 결과 확인 가능(검증 UI 없음)',pg.locator('#results [data-verify]').count()==0)
    ov=pg.evaluate("document.documentElement.scrollWidth-innerWidth");T('[자동A] 결과 화면 모바일 폭 가로 넘침 없음',ov<=0,ov)
    T('[자동A] 페이지 오류 없음',not pg.errs,pg.errs)
    # D. 내 정보를 나중에 저장하면 이미 나온 결과가 맞춤 가이드로 자동 갱신(재검색 없음)
    w0=n(pg,'web');prof(pg);pg.wait_for_timeout(1500);ft2=pg.inner_text('#results [data-final]')
    T('[자동D] 내 정보를 나중에 저장하면 같은 결과가 맞춤 가이드로 자동 갱신(참고 섭취량·관리 목표 표시)',pg.locator('#results [data-lite]').count()==0 and '관리 목표' in ft2 and '참고 섭취량' in ft2 and steps(pg)==['ok','ok','ok','ok'],(steps(pg),ft2[:200]))
    T('[자동D] 갱신 시 제품 웹 검색을 다시 하지 않음',n(pg,'web')==w0,(w0,n(pg,'web')))
    T('[자동D] AI 요청에는 나이·성별·키·몸무게가 들어가지 않음',all('"age"' not in x and '175' not in x for x in pg.evaluate("window.__P.filter(x=>x.includes('[설명 방식]'))")))
    # 내 정보 삭제하면 다시 선택 안내
    pg.evaluate("window.confirm=()=>true");pg.click('#g_del');pg.wait_for_timeout(300)
    if pg.is_visible('#dok'):pg.click('#dok')
    pg.wait_for_timeout(1500)
    T('[자동D] 내 정보를 지워도 영양 분석은 유지되고 맞춤 가이드만 선택 안내로 돌아감',pg.locator('#results [data-final]').count()==1 and pg.locator('#results [data-lite]').count()==1)
    # 검증 모드를 켰다 꺼도 분석 결과 유지
    pg.click('#vbox summary');pg.check('#s_verify');pg.wait_for_timeout(300)
    T('[자동H] 검증 모드를 켜면 카드에 검증 UI가 추가되지만 분석 결과는 그대로',pg.locator('#results [data-verify]').count()==1 and pg.locator('#results [data-final]').count()==1)
    pg.uncheck('#s_verify');pg.wait_for_timeout(300)
    T('[자동H] 검증 모드를 끄면 다시 일반 화면',pg.locator('#results [data-verify]').count()==0 and pg.locator('#results [data-final]').count()==1);ctx.close()
    # ===== A2. 제품 DB가 비어 있어도(등록 0개) 동일하게 동작 =====
    ctx,pg=mk(b,CL(5),{'raw':UNREG},seed=False)
    up(pg);final(pg)
    T('[자동A2] 등록 제품 0개여도 업로드만으로 식별→웹 조회→분석 완료',pg.locator('#results [data-final]').count()==1 and n(pg,'web')==1 and steps(pg)==['ok','ok','ok','skip'],(steps(pg),pg.evaluate("window.__calls")));ctx.close()
    # ===== B. 등록 제품(DB) + 내 정보 없음 =====
    c=RC[0];ctx,pg=mk(b,{'raw':c['modes']['closed']['ai_raw']},{'raw':c['modes']['open']['ai_raw']})
    up(pg);final(pg);ft=pg.inner_text('#results [data-final]')
    T('[자동B] 등록 제품은 웹 검색 없이 DB 값으로 자동 분석(조회 단계 "등록 DB 값")',pg.locator('#results [data-final]').count()==1 and n(pg,'web')==0 and 'DB' in pg.inner_text('#results [data-step="1"]') and steps(pg)[:3]==['ok','ok','ok'],(steps(pg),pg.evaluate("window.__calls")))
    T('[자동B] 내 정보 없이도 영양 분석·장단점·대체 제품 항목 표시',all(x in ft for x in ['영양성분 표','쉬운 영양 분석','대체 제품']) and pg.locator('#results [data-lite]').count()==1);ctx.close()
    # ===== C. 내 정보가 먼저 저장된 경우: 자동으로 맞춤 가이드까지 =====
    ctx,pg=mk(b,CL(5),{'raw':UNREG});prof(pg)
    up(pg);final(pg);ft=pg.inner_text('#results [data-final]')
    T('[자동C] 내 정보가 있으면 업로드만으로 맞춤 가이드(참고 섭취량·관리 목표)까지 자동 표시',pg.locator('#results [data-lite]').count()==0 and '관리 목표' in ft and '참고 섭취량' in ft and steps(pg)==['ok','ok','ok','ok'],(steps(pg),ft[:200]));ctx.close()
    # ===== E. 웹에서 찾지 못함 → 확인 불가(추측 없음) =====
    ctx,pg=mk(b,CL(5),{'raw':UNREG},web={'found':False,'reason':'공식 자료 없음'})
    up(pg);pg.wait_for_selector('#results [data-aimsg]',timeout=20000);pg.wait_for_timeout(400);t=pg.inner_text('#results [data-aibox]')
    T('[자동E] 출처가 확인된 정보가 없으면 "확인 불가"로 표시하고 분석·수치를 만들지 않음',('확인 불가' in t) and pg.locator('#results [data-final]').count()==0 and '480' not in t and steps(pg)==['ok','no','skip','skip'],(steps(pg),t[:300]))
    T('[자동E] 추측하지 않았다는 안내와 "다시 시도" 버튼, 입력창은 뜨지 않음',('추측해 채우지 않았습니다' in t) and pg.locator('#results [data-retry]').count()==1 and vis_text_inputs(pg)==0)
    T('[자동E] 못 찾으면 다른 검색어로 자동 재검색(웹 2회) 후 성분표·바코드 사진 버튼을 안내(입력 불필요)',n(pg,'web')==2 and pg.locator('#results [data-retake="lab"]').count()==1 and pg.locator('#results [data-retake="bc"]').count()==1);ctx.close()
    # ===== E2. 웹 검색 연결 실패 =====
    ctx,pg=mk(b,CL(5),{'raw':UNREG});pg.evaluate("window.__webfail=true");up(pg);pg.wait_for_selector('#results [data-aimsg]',timeout=20000);pg.wait_for_timeout(300)
    T('[자동E2] 웹 검색 실패는 "찾아오지 못했습니다"로 명시하고 수치 없이 재시도 제공',pg.locator('#results [data-final]').count()==0 and pg.locator('#results [data-retry]').count()==1 and steps(pg)[1]=='no');ctx.close()
    # ===== F. 식별 실패: 입력창만 뜨지 않음 → 다시 찍기·바코드·성분표 먼저, 제품명은 마지막 수단 =====
    ctx,pg=mk(b,CL(5),{'raw':NOID})
    up(pg);pg.wait_for_selector('#results [data-retake]',timeout=20000);pg.wait_for_timeout(300)
    T('[자동F] 제품을 특정하지 못하면 다시 찍기·바코드·성분표 버튼을 먼저 안내(입력창만 뜨지 않음)',pg.locator('#results [data-retake]').count()==3 and vis_text_inputs(pg)==0 and steps(pg)[0]=='no',(steps(pg),pg.locator('#results [data-retake]').count()))
    T('[자동F] 이 상태에서 웹 검색·수치 생성 없음',n(pg,'web')==0 and pg.locator('#results [data-final]').count()==0)
    pg.locator('#results [data-namego]').tap();pg.wait_for_timeout(200);pg.locator('#results [data-aibox] input').fill('가상제과 초코볼');pg.locator('#results [data-nameok]').tap();final(pg)
    T('[자동F] 마지막 수단으로 제품명을 입력해도 곧바로 웹 조회→분석까지 자동 진행',n(pg,'web')==1 and pg.locator('#results [data-final]').count()==1);ctx.close()

    # ===== J. 입력 없이도 나오는 섭취 가이드(몇 개·무엇과 함께) =====
    W2=copy.deepcopy(WEB);W2['piece_g']=3.0
    ctx,pg=mk(b,CL(5),{'raw':UNREG},web=W2);up(pg);final(pg);ft=pg.inner_text('#results [data-final]')
    T('[자동J] 내 정보 없이도 "몇 개 먹는 게 좋은지"(일반 성인 기준 참고 섭취량)가 자동 표시',pg.locator('#results [data-lite]').count()==1 and '섭취 가이드 — 일반 성인 기준' in ft and '참고량: 13.5개' in ft and '200 kcal' in ft,ft[ft.find('5. 섭취'):ft.find('5. 섭취')+300])
    T('[자동J] 포장·웹에 표시된 1개당 g(3g)을 사용하고 근거(1단위=개당 3g)를 보여줌',pg.evaluate("DONE[Object.keys(DONE)[0]].p.piece_g")==3 and '개당 3' in ft)
    T('[자동J] 6개 영양소의 권장량 합계와 하루 기준치 대비 %가 표로 표시, 정보 없는 나트륨은 "정보 없음"',all(x in ft for x in ['하루 기준치 대비','열량','탄수화물','당류','단백질','지방','나트륨']) and '%' in ft and ft.count('정보 없음')>=2)
    T('[자동J] 공식 성인 기준이 아니라 앱의 일반 참고값이라는 근거·한계를 표시하고 내 정보 입력 시 재계산 안내',('성인 간식의 공식 기준은 따로 없어' in ft) and ('다시 계산' in ft))
    T('[자동J] "뭐랑 먹으면 좋은지"가 AI 호출과 무관하게 앱 안내로 항상 표시',pg.locator('#results [data-sec="함께 먹으면 좋은 음식(앱의 일반 안내)"]').count()==1 and ('무가당' in ft))
    # 당류 계산 검증: 13.5개×3g=40.5g, 100g당 당류 40 → 16.2g, 기준치 100g의 16%
    T('[자동J] 수치 검산: 권장량 합계(13.5개×3g)의 당류 16.2g, 열량 194.4kcal(앱 산술)',('16.2' in ft) and ('194.4' in ft),ft[ft.find('권장 13.5'):ft.find('권장 13.5')+200]);ctx.close()
    # 1개당 g 표시가 없으면 10g 단위로 계산(개수를 지어내지 않음)
    ctx,pg=mk(b,CL(5),{'raw':UNREG});up(pg);final(pg);ft=pg.inner_text('#results [data-final]')
    T('[자동J2] 1개당 g 표시가 없으면 "개수"를 지어내지 않고 10g 단위로 안내',('×10g' in ft) and ('1단위 = 10g' in ft),ft[ft.find('5. 섭취'):ft.find('5. 섭취')+260]);ctx.close()
    # AI 설명이 실패해도 앱 계산 가이드와 함께 먹을 음식은 유지
    ctx,pg=mk(b,CL(5),{'raw':UNREG});pg.evaluate("window.__explain=undefined");up(pg);final(pg);pg.click('#results [data-aibtn]');pg.wait_for_timeout(800);ft=pg.inner_text('#results [data-final]')
    T('[자동J3] AI 설명이 실패해도 일반 성인 기준 가이드·함께 먹을 음식은 유지되고 다시 시도 제공',pg.locator('#results [data-aierr]').count()==1 and '섭취 가이드 — 일반 성인 기준' in ft and '함께 먹으면 좋은 음식' in ft,(pg.locator('#results [data-aierr]').count(),'AI 분석을 가져오지 못했습니다' in ft,ft[-300:]));ctx.close()
    # 프로필을 저장하면 같은 자리에서 내 기준으로 대체(일반 안내 사라짐)
    ctx,pg=mk(b,CL(5),{'raw':UNREG});up(pg);final(pg);prof(pg);pg.wait_for_timeout(1500);ft=pg.inner_text('#results [data-final]')
    T('[자동J4] 내 정보 저장 시 일반 성인 기준 가이드가 내 기준(관리 목표·간식 예산)으로 대체',pg.locator('#results [data-lite]').count()==0 and '관리 목표' in ft and '일반 성인 기준' not in ft);ctx.close()
    # ===== G. AI 사용 불가 환경 =====
    dev=p.devices['iPhone 13'];ctx=b.new_context(**{k:v for k,v in dev.items() if k!='default_browser_type'});pg=ctx.new_page();pg.errs=[];pg.on('pageerror',lambda e:pg.errs.append(str(e)));pg.goto(URL);pg.wait_for_timeout(500)
    up(pg);pg.wait_for_timeout(1500)
    T('[자동G] AI 사용 불가 환경: 오류를 명시하고 "다시 분석" 제공, 수치·분석 없음, 페이지 오류 없음',pg.locator('#results [data-st="error"]').count()==1 and pg.locator('#results [data-final]').count()==0 and not pg.errs,pg.errs);ctx.close()
print("TOTAL",len(res),"FAIL",res.count(False))
