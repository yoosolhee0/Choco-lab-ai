"""사진 결과 카드의 'AI 영양 분석 및 섭취 가이드 받기' 버튼: 표시 → 실제 클릭 → (모의)AI 호출 → 결과 출력 → 실패·재시도.
[실제 AI 응답 재처리] 식별 단계는 이전 실제 사진 AI 응답 재생. [가상] AI 분석 응답은 모의. 모바일은 iPhone 13 에뮬레이션(실제 기기 아님). 새 실제 AI 호출 아님."""
import json,os
from playwright.sync_api import sync_playwright
URL=os.environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-app-guide/index.html')
FX=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fixtures/real_export_6photos.json'),encoding='utf-8'));RP=FX['products'];RC=FX['cases']
res=[]
def T(n,ok,d=''):
    res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:600] if (d and not ok) else ''))
MOCK="""window.AUTOAI=false;window.__calls=[];window.__P=[];window.__plan=null;window.__explain=null;window.__fail=false;
window.claude={use:async n=>{if(n==='downloads')return{save:async()=>{}};if(n!=='sample')throw new Error('no cap');
 return{limits:async()=>({images:true,webSearch:window.__ws!==false}),json:async(p,o)=>{if(p.includes('[설명 방식]')){window.__calls.push('explain');window.__P.push(p);if(window.__fail)throw new Error('network down');return JSON.parse(JSON.stringify(window.__explain))}
  const m=p.includes('[열린 방식]')?'open':'closed';window.__calls.push(m);const f=window.__plan&&window.__plan[m];if(!f)throw{code:'error',message:'plan 없음'};return JSON.parse(JSON.stringify(f.raw))}}}};"""
GOOD={'summary':['열량이 높은 편인 초코볼 간식입니다.'],'sugarfat':['당류와 지방이 함께 들어 있어 양 조절이 필요합니다.'],'protein':['단백질도 일부 들어 있습니다.'],'pros':['간편하게 먹을 수 있습니다.'],'cons':['당류가 낮은 간식은 아닙니다.'],
 'guide':['정한 간식 예산 안에서 참고 섭취량만큼 드세요.'],'watch':['나트륨은 정보 없음이라 확인할 수 없습니다.','하루 9999 mg 이하로 드세요.'],'balance':['다른 끼니에서는 채소와 단백질을 챙겨 보세요.'],'pairing':['달걀이나 무가당 요거트를 곁들여 보세요.']}
with sync_playwright() as p:
    b=p.chromium.launch();dev=p.devices['iPhone 13'];ctx=b.new_context(**{k:v for k,v in dev.items() if k!='default_browser_type'});pg=ctx.new_page();pg.errs=[];pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e)));pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.add_init_script(MOCK);pg.goto(URL);pg.wait_for_timeout(500)
    pg.evaluate("p=>{products.length=0;p.forEach(x=>{products.push(x);dbPut('products',x)})}",RP)
    c=RC[0];pg.evaluate("([c,o])=>{window.__plan={closed:c,open:o}}",[{'raw':c['modes']['closed']['ai_raw']},{'raw':c['modes']['open']['ai_raw']}])
    pg.evaluate("""async()=>{const cv=document.createElement('canvas');cv.width=640;cv.height=480;const x=cv.getContext('2d');x.fillStyle='#7a4a2a';x.fillRect(0,0,640,480);const b=await new Promise(r=>cv.toBlob(r,'image/jpeg',.9));window.__file=new File([b],'t.jpg',{type:'image/jpeg'})}""")
    r=pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);await analyzeScan(s,false);drawAll();const v=decide(s);return{pid:v.pid}}""");pid=r['pid']
    btn=pg.locator('#results [data-aibtn]')
    T('1) 인식 결과 카드에 "AI 영양 분석 및 섭취 가이드 받기" 버튼 표시',btn.count()==1 and btn.is_visible() and 'AI 영양 분석 및 섭취 가이드 받기' in btn.inner_text())
    bb=btn.bounding_box();T('2) 모바일(iPhone 13 에뮬레이션)에서 버튼이 화면 안·터치 크기(높이 44px↑)',bb and bb['x']>=0 and bb['x']+bb['width']<=pg.viewport_size['width']+1 and bb['height']>=44,bb)
    # 프로필 없음
    btn.tap();pg.wait_for_timeout(300)
    pg.wait_for_timeout(500);fin=pg.locator('#results [data-final]')
    T('3) [변경됨: 프로필 선택 사항] 프로필이 없어도 영양 분석 최종 결과가 바로 나오고, 맞춤 가이드는 "선택" 안내만 표시',fin.count()==1 and pg.locator('#results [data-lite]').count()==1 and '관리 목표' not in fin.inner_text() and '영양성분 표' in fin.inner_text() and pg.locator('#results [data-step]').count()==4,(fin.count(),pg.locator('#results [data-lite]').count(),pg.locator('#results [data-step]').count(),pg.inner_text('#results [data-aibox]')[:400]))
    pg.fill('#g_age','30');pg.select_option('#g_sex','m');pg.fill('#g_h','175');pg.fill('#g_w','70');pg.select_option('#g_act','a3');pg.select_option('#g_goal','lose');pg.fill('#g_budget','300');pg.click('#g_save');pg.wait_for_timeout(300)
    pg.evaluate("g=>{window.__explain=g}",GOOD)
    # 나트륨 정보 없음 상태로 만들기(기존 값 변경 아님: 메모리에서만, 이후 reload 안 함)
    pg.evaluate("p=>{prodById(p).sodium_mg=null}",pid)
    pg.evaluate("()=>{for(const k of Object.keys(GAI))delete GAI[k];window.__calls=window.__calls.filter(x=>x!=='explain')}")  # [변경됨] 프로필 저장 시 맞춤 결과로 자동 갱신되므로 캐시·호출 기록을 비우고 직접 누른 1회만 센다
    pg.locator('#results [data-aibtn]').tap();pg.wait_for_timeout(1500)
    # 실제 클릭 → AI → 결과
    T('5) 미검증 제품도 막지 않고 "미확정 참고 계산"으로 AI 호출 1회 실행(확정값 표시 아님)',pg.evaluate("window.__calls.filter(x=>x==='explain').length")==1,pg.evaluate("window.__calls"))
    out=pg.inner_text('#results [data-aibox]')
    for i,t in enumerate(['영양학적 특징','당류와 지방의 장단점','단백질의 장단점','제품의 장점','제품의 아쉬운 점','내 목표를 고려한 섭취 가이드','섭취 시 주의할 점','다른 식사·간식과 균형','음식 조합']):
        T(f'6.{i+1}) AI 결과에 "{t}" 출력',t in out,out[-600:])
    T('7a) 미확정 표시','미확정 참고 계산' in out)
    T('7) 같은 결과 화면에 영양성분 표·개인 가이드·대체 제품 항목 포함','영양성분 표' in out and '개인 맞춤 섭취 가이드' in out and '대체 제품' in out)
    T('8) 계산 근거에 없는 숫자(9999 mg) 문장은 제외','9999' not in out and '제외' in out)
    pr=pg.evaluate("window.__P.at(-1)");T('9) AI 입력: 검증 영양값·프로필 파생값만, 정보 없음은 null로 전달·추측 금지 규칙','"sodium_mg":null' in pr and 'null인 영양소' in pr and '"age"' not in pr and '175' not in pr,pr[-700:])
    T('10) 정보 없음 항목은 표에 "정보 없음", 0으로 표시 안 함','정보 없음' in pg.inner_text('#results [data-aibox] table'))
    # 실패 → 안내 → 재시도
    pg.evaluate("()=>{for(const k of Object.keys(GAI))delete GAI[k];window.__fail=true}")
    pg.locator('#results [data-aibtn]').tap();pg.wait_for_timeout(1200)
    T('11) AI 호출 실패 시 오류 안내와 "다시 시도" 버튼',pg.locator('#results [data-aierr]').count()==1 and pg.locator('#results [data-retry]').is_visible() and '잠시 후 다시 시도' in pg.inner_text('#results [data-aierr]'),pg.inner_text('#results [data-aibox]')[-300:])
    T('12) 실패해도 앱 계산 결과(영양 표)는 유지','영양성분 표' in pg.inner_text('#results [data-aibox]'))
    pg.evaluate("()=>{window.__fail=false}");n0=pg.evaluate("window.__calls.filter(x=>x==='explain').length")
    pg.locator('#results [data-retry]').tap();pg.wait_for_timeout(1200)
    T('13) 다시 시도 → AI 재호출 → 결과 출력',pg.evaluate("window.__calls.filter(x=>x==='explain').length")==n0+1 and '영양학적 특징' in pg.inner_text('#results [data-aibox]') and pg.locator('#results [data-aierr]').count()==0)
    T('14) 모바일 가로 넘침 없음',pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"),pg.evaluate("[document.documentElement.scrollWidth,document.documentElement.clientWidth]"))
    T('15) 기존 사진·바코드·성분표 입력 유지',all(pg.locator(s).count()==1 for s in ['#f_cam','#f_pick','#f_bc','#f_lab']))
    T('16) 외부 통신 없음',pg.reqs==[],pg.reqs);T('17) 페이지 오류 없음',pg.errs==[],pg.errs)
    b.close()
print(f'TOTAL {len(res)} FAIL {res.count(False)}')
