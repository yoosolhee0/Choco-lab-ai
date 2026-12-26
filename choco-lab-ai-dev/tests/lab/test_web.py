"""등록되지 않은 제품: 버튼 → AI 웹 검색(webSearch) → 값·출처 표시(미확정) → 분석/가이드. [가상] 웹 검색·AI 응답은 모의(새 실제 AI·실제 웹 검색 호출 아님). 실제 기기 아님(iPhone 13 에뮬레이션)."""
import json,os,copy
from playwright.sync_api import sync_playwright
URL=os.environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-app-guide/index.html')
FX=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fixtures/real_export_6photos.json'),encoding='utf-8'));RP=FX['products'];RC=FX['cases']
res=[]
def T(n,ok,d=''):
    res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:600] if (d and not ok) else ''))
MOCK="""window.AUTOAI=false;window.__calls=[];window.__P=[];window.__plan=null;window.__explain=null;window.__web=null;window.__alt=null;window.__webopts=[];window.__ws=true;window.__fail=false;window.__webfail=false;
window.claude={use:async n=>{if(n==='downloads')return{save:async()=>{}};if(n!=='sample')throw new Error('no cap');
 return{limits:async()=>({images:true,webSearch:window.__ws}),json:async(p,o)=>{
  if(p.includes('[웹검색 방식]')){window.__calls.push('web');window.__P.push(p);window.__webopts.push(o);if(window.__webfail)throw new Error('search down');return JSON.parse(JSON.stringify(window.__web))}
  if(p.includes('[대안검색 방식]')){window.__calls.push('alt');window.__P.push(p);if(window.__alt&&window.__alt.__err)throw new Error('alt down');return JSON.parse(JSON.stringify(window.__alt))}
  if(p.includes('[설명 방식]')){window.__calls.push('explain');window.__P.push(p);if(window.__fail)throw new Error('x');return JSON.parse(JSON.stringify(window.__explain))}
  const m=p.includes('[열린 방식]')?'open':'closed';window.__calls.push(m);const f=window.__plan&&window.__plan[m];if(!f)throw{code:'error',message:'plan 없음'};return JSON.parse(JSON.stringify(f.raw))}}}};"""
GOOD={'summary':['달콤한 초코볼 간식입니다.'],'sugarfat':['당류와 지방이 함께 들어 있습니다.'],'protein':['단백질은 많지 않습니다.'],'pros':['간편합니다.'],'cons':['당류가 많은 편입니다.'],'guide':['예산 안에서 참고 섭취량만 드세요.'],'watch':['영양값이 확정 전이라 포장 표시를 확인하세요.'],'balance':['다른 끼니에서 채소를 챙기세요.'],'pairing':['무가당 요거트와 함께 드세요.']}
WEB={'found':True,'name':'가상브랜드 초코볼','maker':'가상제과','barcode':'','basis':'per100','serving_g':None,'nutrition':{'kcal':480,'carb_g':62,'sugar_g':40,'protein_g':6,'fat_g':22,'sodium_mg':None},'match_confidence':0.8,'sources':[{'url':'https://example.com/choco/nutrition','title':'공식'}],'reason':''}
unreg={'category':{'status':'read','value':'choco_ball','confidence':.9},'appearance':{'status':'read','value':'둥근 초코볼','confidence':.8},'candidates':[{'name':'가상브랜드 초코볼','maker':'가상제과','confidence':.7,'reason':'로고'}],'decision':{'status':'identified','confidence':.7}}
def mk(b,plan):
    dev=p.devices['iPhone 13'];ctx=b.new_context(**{k:v for k,v in dev.items() if k!='default_browser_type'});pg=ctx.new_page();pg.errs=[];pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e)));pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.add_init_script(MOCK);pg.goto(URL);pg.wait_for_timeout(500)
    pg.evaluate("p=>{products.length=0;p.forEach(x=>{products.push(x);dbPut('products',x)})}",RP)
    pg.evaluate("([c,o])=>{window.__plan={closed:c,open:o}}",[{'raw':RC[5]['modes']['closed']['ai_raw']},{'raw':plan}])
    pg.evaluate("""async()=>{const cv=document.createElement('canvas');cv.width=640;cv.height=480;const x=cv.getContext('2d');x.fillStyle='#7a4a2a';x.fillRect(0,0,640,480);const b=await new Promise(r=>cv.toBlob(r,'image/jpeg',.9));window.__file=new File([b],'t.jpg',{type:'image/jpeg'})}""")
    r=pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);await analyzeScan(s,false);drawAll();const v=decide(s);return{st:v.status,name:v.name}}""")
    return ctx,pg,r
def prof(pg):
    pg.fill('#g_age','30');pg.select_option('#g_sex','m');pg.fill('#g_h','175');pg.fill('#g_w','70');pg.select_option('#g_act','a3');pg.select_option('#g_goal','lose');pg.fill('#g_budget','300');pg.click('#g_save');pg.wait_for_timeout(300)
def n(pg,k):return pg.evaluate("k=>window.__calls.filter(x=>x===k).length",k)
with sync_playwright() as p:
    b=p.chromium.launch()
    ctx,pg,r=mk(b,unreg)
    T('W1) 등록 제품이 아닌 사진(미등록 식별)에도 버튼 표시',r['st']=='unreg' and pg.locator('#results [data-aibtn]').is_visible(),r)
    pg.evaluate("g=>{window.__explain=g;window.__web=WEBX}".replace('WEBX',json.dumps(WEB)),GOOD) if False else None
    pg.evaluate("([g,w])=>{window.__explain=g;window.__web=w}",[GOOD,WEB])
    pg.locator('#results [data-aibtn]').tap();pg.wait_for_timeout(400)
    pg.wait_for_timeout(1200);o2=pg.inner_text('#results [data-aibox]')
    T('W2) [변경됨: 프로필 선택 사항] 프로필이 없어도 웹 검색·분석이 실행되고 맞춤 가이드는 선택 안내만 표시',n(pg,'web')==1 and pg.locator('#results [data-lite]').count()==1 and '일반 성인 기준' in o2 and '관리 목표' not in o2 and '가상브랜드 초코볼' in o2,o2[:300])
    prof(pg);np=pg.evaluate("products.length")
    pg.locator('#results [data-aibtn]').tap();pg.wait_for_timeout(2000)
    T('W3) 클릭 → 웹 검색 1회(webSearch:true) 실행',n(pg,'web')==1 and pg.evaluate("window.__webopts[0].webSearch")==True,pg.evaluate("window.__calls"))
    pr=pg.evaluate("window.__P.at(-2)");T('W4) 검색 요청에 제품 단서·추측 금지 규칙 포함, 프로필 정보 없음','가상브랜드 초코볼' in pr and '추측' in pr and '175' not in pr and '"age"' not in pr,pr[:300])
    out=pg.inner_text('#results [data-aibox]')
    T('W5) 찾은 제품명·값·기준(100g)·출처 링크 표시(미확정)','AI가 웹에서 찾은 제품 정보 (미확정)' in out and '가상브랜드 초코볼' in out and '열량 480kcal' in out and '100g당' in out)
    T('W6) 출처는 https 링크로 표시',pg.locator('#results [data-webfound] a[href^="https://example.com"]').count()==1)
    T('W7) 찾지 못한 나트륨은 정보 없음(0 아님)','나트륨 정보 없음' in out)
    T('W8) 확정값이 아니라는 배너와 신뢰 등급 "미확정"','미확정 참고 계산' in out and '신뢰 등급 미확정' in out)
    T('W9) 이어서 AI 분석(설명) 자동 실행·9개 항목 출력(프로필 저장 시 맞춤 버전으로 1회 더 갱신될 수 있음)',n(pg,'explain')>=1 and all(t in out for t in ['영양학적 특징','당류와 지방의 장단점','단백질의 장단점','제품의 장점','제품의 아쉬운 점','내 목표를 고려한 섭취 가이드','섭취 시 주의할 점','균형','음식 조합']),out[-500:])
    T('W10) 영양 표·개인 가이드·대체 제품 항목 포함','영양성분 표' in out and '개인 맞춤 섭취 가이드' in out and '대체 제품' in out)
    T('W11) 웹 값은 제품 DB에 자동 저장되지 않음',pg.evaluate("products.length")==np)
    T('W12) 개수·열량 자동 계산(480 kcal/100g, 1단위 10g → 48 kcal)','48' in out)
    pg.locator('#results [data-webfound] button').tap();pg.wait_for_timeout(300);pg.click('#dok');pg.wait_for_timeout(500)
    sv=pg.evaluate("products.filter(x=>x.source==='웹검색(AI)').map(x=>({n:x.name,e:gEligible(x),g:gGrade(x)}))")
    T('W13) 사용자가 저장하면 출처 웹검색(AI)·미확정으로 저장, 검증 제품 풀에는 들어가지 않음',len(sv)==1 and sv[0]['e']==False and sv[0]['g'] is None,sv)
    ov=pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1");T('W14) 모바일 가로 넘침 없음',ov)
    T('W15) 외부 통신 없음(앱 자체 fetch 없음)',pg.reqs==[],pg.reqs)
    ctx.close()
    # 실패·거부 케이스
    def case(web,label,expect,extra=None,ws=True):
        ctx,pg,_=mk(b,unreg);prof(pg);pg.evaluate("([g,w,s])=>{window.__explain=g;window.__web=w;window.__ws=s}",[GOOD,web,ws]);pg.locator('#results [data-aibtn]').tap();pg.wait_for_timeout(1500)
        t=pg.inner_text('#results [data-aibox]');ok=expect in t and n(pg,'explain')==0 and pg.locator('#results [data-final]').count()==0
        T(label,ok,t[:400]);return ctx,pg,t
    c,pg2,t=case({'found':False,'reason':'동일 제품 못 찾음'},'W16) 웹에서 못 찾으면 "확인 불가", 값·가이드 만들지 않음','확인 불가');T('W16b) 다시 시도 버튼 제공',pg2.locator('#results [data-retry]').count()==1);c.close()
    w=copy.deepcopy(WEB);w['sources']=[]
    c,pg2,t=case(w,'W17) 출처 링크가 없는 값은 사용하지 않음','출처 링크가 없어');c.close()
    w=copy.deepcopy(WEB);w['sources']=[{'url':'http://insecure.example.com/x'}]
    c,pg2,t=case(w,'W18) https가 아닌 출처는 사용하지 않음','출처 링크가 없어');c.close()
    c,pg2,t=case(WEB,'W19) 환경이 웹 검색을 허용하지 않으면 사실을 안내(호출 없음)','웹 검색을 허용하지 않아',ws=False);T('W19b) 웹 검색 호출 안 함',n(pg2,'web')==0);c.close()
    # 비정상 값 표시
    w=copy.deepcopy(WEB);w['nutrition']['sugar_g']=70;w['nutrition']['kcal']=5000
    ctx,pg3,_=mk(b,unreg);prof(pg3);pg3.evaluate("([g,w])=>{window.__explain=g;window.__web=w}",[GOOD,w]);pg3.locator('#results [data-aibtn]').tap();pg3.wait_for_timeout(2000);t=pg3.inner_text('#results [data-aibox]')
    T('W20) 범위 밖 열량(5000)은 제외·당류>탄수화물은 경고, 열량 없으면 계산 안 함','범위를 벗어나' in t and '당류가 탄수화물보다 큼' in t and ('열량 정보가 확인되지 않아' in t) and pg3.locator('#results [data-final]').count()==0,t[:700]);ctx.close()
    # 검색 오류 → 재시도
    ctx,pg4,_=mk(b,unreg);prof(pg4);pg4.evaluate("([g,w])=>{window.__explain=g;window.__web=w;window.__webfail=true}",[GOOD,WEB]);pg4.locator('#results [data-aibtn]').tap();pg4.wait_for_timeout(1200)
    T('W21) 웹 검색 호출 오류 → 오류 안내 + 다시 시도 버튼','영양정보를 찾아오지 못했습니다' in pg4.inner_text('#results [data-aibox]') and pg4.locator('#results [data-retry]').is_visible())
    pg4.evaluate("()=>{window.__webfail=false}");pg4.locator('#results [data-retry]').tap();pg4.wait_for_timeout(2000)
    T('W22) 다시 시도 → 웹 검색 → 결과 출력',n(pg4,'web')==2 and '영양학적 특징' in pg4.inner_text('#results [data-aibox]'));ctx.close()
    # AI 설명 실패해도 계산 유지
    ctx,pg5,_=mk(b,unreg);prof(pg5);pg5.evaluate("([g,w])=>{window.__explain=g;window.__web=w;window.__fail=true}",[GOOD,WEB]);pg5.locator('#results [data-aibtn]').tap();pg5.wait_for_timeout(2000)
    T('W23) AI 설명만 실패해도 찾은 값·가이드는 유지, 다시 시도 제공','영양성분 표' in pg5.inner_text('#results [data-aibox]') and pg5.locator('#results [data-aierr]').count()==1);ctx.close()
    # 식별 실패(이름 없음) → 이름 입력
    nm={'category':{'status':'read','value':'choco_ball','confidence':.9},'appearance':{'status':'read','value':'둥근 초코볼','confidence':.6},'candidates':[],'decision':{'status':'unknown','confidence':.4}}
    ctx,pg6,r=mk(b,nm);prof(pg6);pg6.evaluate("([g,w])=>{window.__explain=g;window.__web=w}",[GOOD,WEB])
    T('W24) 식별 실패 카드에도 버튼 표시',pg6.locator('#results [data-aibtn]').is_visible(),r)
    pg6.locator('#results [data-aibtn]').tap();pg6.wait_for_timeout(400)
    T('W25) [변경됨] 이름 단서가 없으면 다시 찍기·바코드·성분표 버튼을 먼저 안내하고 제품명 입력창은 숨김(웹 검색 아직 안 함)',n(pg6,'web')==0 and pg6.locator('#results [data-retake]').count()==3 and pg6.locator('#results [data-aibox] input').count()==0 and pg6.locator('#results [data-namego]').count()==1)
    pg6.locator('#results [data-namego]').tap();pg6.wait_for_timeout(200)
    pg6.locator('#results [data-aibox] input').fill('가상제과 초코볼');pg6.locator('#results [data-nameok]').tap();pg6.wait_for_timeout(2000)
    T('W26) 입력한 제품명으로 웹 검색 → 결과 출력',n(pg6,'web')==1 and '가상제과 초코볼' in pg6.evaluate("window.__P.filter(x=>x.includes('[웹검색 방식]')).at(-1)") and '영양학적 특징' in pg6.inner_text('#results [data-aibox]'));ctx.close()
    # ---- 출처 대조 / 웹 대안 / 자동 실행 / 캐시 / 진단 ----
    two=copy.deepcopy(WEB);two['sources']=[{'url':'https://maker.example.com/a','kind':'manufacturer','nutrition':{'kcal':480,'sugar_g':40,'protein_g':6,'fat_g':22,'carb_g':62}},{'url':'https://world.openfoodfacts.org/product/1','kind':'off','nutrition':{'kcal':482,'sugar_g':39.5,'protein_g':6,'fat_g':22,'carb_g':62}}]
    ALT={'items':[{'name':'저당가상볼','maker':'가상A','basis':'per100','serving_g':None,'nutrition':{'kcal':430,'carb_g':55,'sugar_g':12,'protein_g':9,'fat_g':18,'sodium_mg':120},'match_confidence':0.8,'sources':[{'url':'https://alt.example.com/lowsugar','kind':'manufacturer','nutrition':{}}]},
      {'name':'고단백가상볼','maker':'가상B','basis':'per100','serving_g':None,'nutrition':{'kcal':400,'carb_g':35,'sugar_g':20,'protein_g':30,'fat_g':14,'sodium_mg':200},'match_confidence':0.7,'sources':[{'url':'https://alt.example.com/hiprotein'}]},
      {'name':'출처없는볼','maker':'가상C','basis':'per100','nutrition':{'kcal':300,'carb_g':40,'sugar_g':1,'protein_g':40,'fat_g':5,'sodium_mg':50},'sources':[]},
      {'name':'이상한볼','maker':'가상D','basis':'per100','nutrition':{'kcal':5000,'carb_g':40,'sugar_g':1,'protein_g':40,'fat_g':5},'sources':[{'url':'https://alt.example.com/x'}]}]}
    ctx,pg,_=mk(b,unreg);prof(pg);pg.evaluate("([g,w,a])=>{window.__explain=g;window.__web=w;window.__alt=a}",[GOOD,two,ALT])
    pg.locator('#results [data-aibtn]').tap();pg.wait_for_timeout(3000)
    t=pg.inner_text('#results [data-aibox]')
    T('X1) 두 출처 값이 일치하면 "여러 출처 일치(2곳)" 표시','여러 출처 일치(2곳)' in t,t[:500])
    T('X2) 웹 대안 검색이 실제로 호출됨(분석 후 자동)',n(pg,'alt')==1)
    alt=pg.inner_text('#results [data-sec^="6."]')
    T('X3) 웹으로 확인된 대안만 표시(저당가상볼·고단백가상볼), 출처 링크 포함','저당가상볼' in alt and '고단백가상볼' in alt and '웹 확인·미확정' in alt and pg.locator('#results [data-sec^="6."] a[href^="https://alt.example.com"]').count()>=2,alt[:900])
    T('X4) 출처 없는 제품·범위 밖 값 제품은 대안에서 제외','출처없는볼' not in alt and '이상한볼' not in alt)
    T('X5) 대안에 현재 제품과 비교 수치(100g당 당류·단백질) 표시','100g당 당류 12' in alt and '현재 40' in alt and '100g당 단백질 30' in alt,alt[:700])
    T('X6) AI 설명 결과가 대안 갱신 후에도 유지','영양학적 특징' in pg.inner_text('#results [data-aibox]'))
    nw=n(pg,'web');pg.evaluate("drawAll()");pg.wait_for_timeout(800)
    T('X7) 화면이 다시 그려져도 결과 유지·웹 재검색 없음',n(pg,'web')==nw and pg.locator('#results [data-final]').count()==1 and '저당가상볼' in pg.inner_text('#results [data-aibox]'))
    ctx.close()
    # 불일치
    mm=copy.deepcopy(WEB);mm['sources']=[{'url':'https://a.example.com','nutrition':{'kcal':480}},{'url':'https://b.example.com','nutrition':{'kcal':600}}]
    ctx,pg,_=mk(b,unreg);prof(pg);pg.evaluate("([g,w])=>{window.__explain=g;window.__web=w}",[GOOD,mm]);pg.locator('#results [data-aibtn]').tap();pg.wait_for_timeout(2000)
    T('X8) 출처 간 열량이 다르면 불일치 경고',('출처 간 값 불일치' in pg.inner_text('#results [data-webfound]')) and ('확인 필요' in pg.inner_text('#results [data-reliab]')));ctx.close()
    # 자동 실행(버튼 안 눌러도)
    ctx,pg,_=mk(b,unreg);pg.evaluate("()=>{window.AUTOAI=true}");prof(pg);pg.evaluate("([g,w,a])=>{window.__explain=g;window.__web=w;window.__alt=a}",[GOOD,WEB,ALT])
    pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);await analyzeScan(s,false);drawAll()}""");pg.wait_for_timeout(3500)
    T('X9) 프로필이 있으면 사진만 올려도 자동으로 웹 검색→분석 실행(버튼 클릭 없음), 화면이 다시 그려져도 진행 유지',n(pg,'web')>=1 and n(pg,'explain')>=1 and pg.locator('#results [data-final]').count()>=1,pg.evaluate("window.__calls"));ctx.close()
    # 진단
    ctx,pg,_=mk(b,unreg);pg.evaluate("()=>{window.__web={url:'https://www.mfds.go.kr',found:true};window.__plan={closed:{raw:{ok:true}},open:{raw:{ok:true}}}}")
    pg.evaluate("document.getElementById('dgbox').open=true");pg.click('#dg_go');pg.wait_for_timeout(1000);d=pg.inner_text('#dg_out')
    T('X10) 연결 진단: AI 연결·웹 검색 허용·응답 결과 표시','AI 기능 연결됨' in d and '웹 검색 허용' in d,d)
    pg.evaluate("()=>{window.__ws=false}");pg.evaluate("document.getElementById('dgbox').open=true");pg.click('#dg_go');pg.wait_for_timeout(800)
    T('X11) 웹 검색 불가 환경이면 진단에서 불가 표시','웹 검색 불가' in pg.inner_text('#dg_out'));ctx.close()
    b.close()
print(f'TOTAL {len(res)} FAIL {res.count(False)}')
