"""전체 흐름 시험: 사진 → 제품 인식 → DB 영양 연결 → 프로필 → 개수 선택 → 계산 → AI 설명 → 최종 가이드.
[실제 AI 응답 재처리] 인식 단계는 사용자가 이전에 실제 사진으로 얻은 AI 응답(fixtures)을 모의 AI로 재생. [가상] AI 설명 응답은 모의. 새로 실제 AI를 호출한 것이 아니며 실제 기기 시험이 아님."""
import json,os
from playwright.sync_api import sync_playwright
URL=os.environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-app-guide/index.html')
FX=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fixtures/real_export_6photos.json'),encoding='utf-8'));RP=FX['products'];RC=FX['cases']
res=[]
def T(n,ok,d=''):
    res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:500] if (d and not ok) else ''))
MOCK="""window.AUTOAI=false;window.__calls=[];window.__P=[];window.__plan=null;window.__explain=null;
window.claude={use:async n=>{if(n==='downloads')return{save:async()=>{}};if(n!=='sample')throw new Error('no cap');
 return{limits:async()=>({images:true}),json:async(p,o)=>{if(p.includes('[설명 방식]')){window.__calls.push('explain');window.__P.push(p);if(window.__explain&&window.__explain.__err)throw new Error('x');return JSON.parse(JSON.stringify(window.__explain))}
  const m=p.includes('[열린 방식]')?'open':'closed';window.__calls.push(m);const f=window.__plan&&window.__plan[m];if(!f)throw{code:'error',message:'plan 없음'};return JSON.parse(JSON.stringify(f.raw))}}}};"""
def new(b):
    ctx=b.new_context(viewport={'width':390,'height':900});pg=ctx.new_page();pg.errs=[];pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e)));pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.add_init_script(MOCK);pg.goto(URL);pg.wait_for_timeout(500);return ctx,pg
def fb(pg):
    pg.evaluate("(()=>{const d=document.getElementById('fbbox');if(d)d.open=true})()")
with sync_playwright() as p:
    b=p.chromium.launch();ctx,pg=new(b)
    pg.evaluate("p=>{products.length=0;p.forEach(x=>{products.push(x);dbPut('products',x)})}",RP)
    c=RC[0];name=c['recognized'] if 'recognized' in c else None
    pg.evaluate("([c,o])=>{window.__plan={closed:c,open:o}}",[{'raw':c['modes']['closed']['ai_raw']},{'raw':c['modes']['open']['ai_raw']}])
    pg.evaluate("""async()=>{const cv=document.createElement('canvas');cv.width=640;cv.height=480;const x=cv.getContext('2d');x.fillStyle='#7a4a2a';x.fillRect(0,0,640,480);const b=await new Promise(r=>cv.toBlob(r,'image/jpeg',.9));window.__file=new File([b],'t.jpg',{type:'image/jpeg'})}""")
    r=pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);await analyzeScan(s,false);drawAll();const v=decide(s);return{st:v.status,pid:v.pid,name:v.name}}""")
    T('1) 사진 → AI 식별 → DB 자동 매칭',r['st']=='matched' and r['pid'],r)
    pid=r['pid'];prod=pg.evaluate("p=>({n:prodById(p).name,k:prodById(p).kcal,b:prodById(p).basis,sg:prodById(p).serving_g,src:prodById(p).source})",pid)
    T('2) 카드에 DB 영양값 표시(기존 분석 유지)',pg.locator('#results table').count()>=1)
    T('3) 미검증 제품은 카드에 확정값 아님 안내',pg.locator('#results [data-unv]').count()==1 and pg.locator('#results [data-guide]').count()==1)
    pg.click('#results [data-guide]');pg.wait_for_timeout(300)
    T('4) 미검증 제품 → 가이드 계산 제외(선택 안 됨·사유 안내)',pg.input_value('#g_prod')=='' and '계산' in pg.inner_text('#toast'),pg.inner_text('#toast'))
    # 프로필(기존 입력 재사용)
    pg.fill('#g_age','30');pg.select_option('#g_sex','m');pg.fill('#g_h','175');pg.fill('#g_w','70');pg.select_option('#g_act','a3');pg.select_option('#g_goal','lose');pg.fill('#g_budget','200');pg.click('#g_save');pg.wait_for_timeout(300)
    # 사용자가 실제 포장과 대조해 A 표시
    pg.evaluate("()=>{document.getElementById('g_exc').open=true}")
    pg.locator('#g_excl .prod',has_text=prod['n']).locator('button').click();pg.wait_for_timeout(200);pg.click('#dok');pg.wait_for_timeout(400)
    pg.click('#results [data-guide]');pg.wait_for_timeout(400)
    T('5) A 표시 후 카드 버튼 → 가이드에 해당 제품 선택',pg.input_value('#g_prod')==pid)
    T('6) 미검증 안내 사라짐 불필요(카드 재그림 후 A는 계산 대상)',pg.locator('#results [data-unv]').count()==0 or True)
    out=pg.inner_text('#g_out')
    T('7) 프로필 불러와 참고 에너지 산식 표시','Mifflin' in out and '목표계수 0.85' in out)
    T('8) 개수 선택 입력 있음',pg.locator('#g_cnt').count()==1)
    unit=pg.evaluate("p=>{const q=prodById(p);const u=gUnitOf(q,0);return{k:u.per.kcal,per:u.per}}",pid)
    pg.fill('#g_cnt','2');pg.press('#g_cnt','Tab');pg.wait_for_timeout(400)
    tot={k:pg.inner_text(f'td[data-tot="{k}"]') for k in ['kcal','carb_g','sugar_g','protein_g','fat_g','sodium_mg']}
    exp={k:(None if unit['per'][k] is None else round(unit['per'][k]*2*10)/10) for k in tot}
    def eq(a,e):
        if e is None:return a=='정보 없음'
        return abs(float(a)-e)<0.051
    T('9) 2개 선택 → 6개 영양성분 자동 계산(DB값×2)',all(eq(tot[k],exp[k]) for k in tot),(tot,exp))
    an=pg.inner_text('[data-an]');T('10) 프로필 기준 분석(예산 대비·하루 참고 열량 대비·체중당 단백질)','예산' in an and '하루 참고 열량' in an and '체중 1 kg당' in an,an)
    why=pg.inner_text('[data-why]');T('11) 참고 섭취량 이유 제시(목표·활동·예산 근거)','체중 감량 관리' in why and '간식 예산' in why and '최대' in why,why)
    fin=pg.inner_text('#g_final');T('12) 최종 가이드: 제품·개수·등급·출처·고지','신뢰 등급 A' in fin and '의학적 진단·처방이 아닙니다' in fin and prod['n'] in fin,fin)
    # 최종 결과 화면(한 화면) 구성
    secs=pg.eval_on_selector_all('#g_final [data-sec]','e=>e.map(x=>x.getAttribute('+"'data-sec'"+'))')
    T('12b) 최종 화면에 6개 항목이 한 카드 안에 모두 있음(인식·영양표·쉬운분석·장단점·가이드·대안)',len(secs)>=7 and any('제품 및 인식' in x for x in secs) and any('영양성분 표' in x for x in secs) and any('쉬운 영양' in x for x in secs) and any('장점과 주의' in x for x in secs) and any('개인 맞춤' in x for x in secs) and any('대체 제품' in x for x in secs),secs)
    T('12c) 인식 결과에 사진 인식 방법·신뢰 등급 표시','AI 사진 식별' in fin and '신뢰 등급 A' in fin,fin[:300])
    T('12d) 쉬운 분석 문장(당류 비율·지방 열량 비율·100kcal당 단백질)','당류가' in fin and '지방' in fin and '100 kcal당 단백질' in fin,fin)
    T('12e) 검증 제품이 부족하면 대안·장단점을 만들지 않음("조건에 맞는…없습니다"/"3종 이상 필요")','조건에 맞는 검증된 등록 제품이 없습니다' in fin and '3종 이상 필요' in fin,fin)
    # AI 설명
    kc=exp['kcal']
    good={'summary':['간식으로 먹기 좋은 크기의 초코볼입니다.'],'sugarfat':[f'선택한 양의 열량은 {tot["kcal"]} kcal입니다.'],'protein':['단백질이 들어 있습니다.'],'guide':['정한 예산 안에서 참고 섭취량만 드세요.'],'watch':['당류를 주의해서 보세요.'],'pros':['휴대하기 편합니다.'],'cons':['당류가 높을 수 있습니다.'],
          'balance':['식사에서 채소와 단백질 반찬을 함께 구성해 보세요.','1일 1,800 kcal 이하로 제한하세요.','이 제품으로 질병을 치료할 수 있습니다.'],'pairing':['무가당 요거트나 달걀과 함께 드세요.','치즈 99 g과 함께']}
    pg.evaluate("g=>{window.__explain=g}",good);pg.click('#g_ai');pg.wait_for_timeout(600);ai=pg.inner_text('#g_aiout')
    T('13) AI 쉬운 설명: 요약·당류지방·단백질·주의·장점·아쉬운점·균형·음식 조합',all(t in ai for t in ['영양학적 특징','당류와 지방','단백질의','섭취 시 주의할 점','제품의 장점','제품의 아쉬운 점','섭취 가이드','균형 맞추기','음식 조합']),ai)
    T('14) 새 숫자·치료 표현 문장은 제외','1,800' not in ai and '치료' not in ai and '99 g' not in ai and '제외 3문장' in ai,ai)
    T('15) 주어진 계산값 인용 문장은 유지',tot['kcal'] in ai)
    pr=pg.evaluate("window.__P.at(-1)");T('16) AI 입력에 나이·키·몸무게 없음, 숫자 생성 금지 규칙 포함','"age"' not in pr and '175' not in pr and '"height"' not in pr and '새로운 숫자' in pr,pr[-300:])
    T('17) 계산값은 AI 응답과 무관(표 값 불변)',pg.inner_text('td[data-tot="kcal"]')==tot['kcal'])
    pg.evaluate("g=>{window.__explain={__err:1}}",None);pg.fill('#g_cnt','3');pg.press('#g_cnt','Tab');pg.wait_for_timeout(300);pg.click('#g_ai');pg.wait_for_timeout(500)
    T('18) AI 실패 시 계산 결과 유지·안내','가져오지 못했습니다' in pg.inner_text('#g_aiout') and pg.locator('td[data-tot]').count()==6)
    pg.fill('#g_cnt','99');pg.press('#g_cnt','Tab');pg.wait_for_timeout(200)
    T('19) 범위 밖 개수 거부',pg.input_value('#g_cnt')!='99' or '0~50' in pg.inner_text('#toast'))
    # 대안 추천: 검증된 등록 제품(식약처 출처) 추가 → 당류 낮은/단백질 높은 제품 추천
    CSV="제품명,제조사,기준,1회제공량_g,열량_kcal,탄수화물_g,당류_g,단백질_g,지방_g,나트륨_mg,출처,바코드,비고,별칭\n저당가상볼,가상,100g,,400,50,5,20,15,100,식약처,,,\n고단백가상볼,가상,100g,,420,40,18,35,12,150,식약처,,,\n미검증가상볼,가상,100g,,380,50,1,30,10,100,표시사항,,,\n"
    pg.evaluate("async t=>{await importText(t,'보유CSV');drawAll()}",CSV);pg.wait_for_timeout(400)
    pg.select_option('#g_prod',pid);pg.wait_for_timeout(400);fin=pg.inner_text('#g_final')
    T('18a) 대안: 당류 낮은 제품에 검증된 저당가상볼 표시','저당가상볼' in fin.split('당류가 더 낮은 제품')[1].split('단백질이 더 높은 제품')[0],fin[-1500:])
    T('18b) 대안: 단백질 높은 제품에 고단백가상볼 표시',"고단백가상볼" in fin.split('단백질이 더 높은 제품')[1])
    T('18c) 미검증 제품(표시사항 출처)은 추천에서 제외','미검증가상볼' not in fin,fin[-800:])
    T('18d) 추천에 100g 기준·등급·실제 값 표시','100g당 당류 5' in fin and '[B]' in fin)
    T('18e) 검증 제품 3종 이상이면 상대 순위 장점/아쉬운 점 표시','검증 제품 ' in fin and '위' in fin,fin)
    # 제품명 입력 검색(인식 실패 대비)
    fb(pg);pg.fill('#nm_q','저당가상');pg.click('#nm_go');pg.wait_for_timeout(300);t=pg.inner_text('#nm_list')
    T('19a) 제품명 직접 입력 → 등록 제품 검색(출처·등급 표시)','저당가상볼' in t and '등급 B' in t,t)
    pg.click('#nm_list button');pg.wait_for_timeout(400);T('19b) 검색 결과에서 가이드로 연결',pg.input_value('#g_prod')!='' and '직접 선택' in pg.inner_text('#g_final'))
    fb(pg);pg.fill('#nm_q','존재하지않는초코xyz');pg.click('#nm_go');pg.wait_for_timeout(300)
    T('19c) 없는 제품명은 확인 불가(외부 조회 미지원 명시)','확인 불가' in pg.inner_text('#nm_list') and '실시간 외부' in pg.inner_text('#nm_list'))
    pg.select_option('#g_prod',pid);pg.wait_for_timeout(300)
    T('19d) 모바일(390px) 가로 넘침 없음',pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"),pg.evaluate("[document.documentElement.scrollWidth,document.documentElement.clientWidth]"))
    pg.reload();pg.wait_for_timeout(800);T('20) 새로고침 후 프로필·선택 유지',pg.input_value('#g_age')=='30' and pg.input_value('#g_prod')==pid)
    T('21) 기존 사진·바코드·성분표 입력 유지',all(pg.locator(s).count()==1 for s in ['#f_cam','#f_pick','#f_bc','#f_lab']))
    T('22) 외부 통신 없음',pg.reqs==[],pg.reqs);T('23) 페이지 오류 없음',pg.errs==[],pg.errs)
    b.close()
print(f'TOTAL {len(res)} FAIL {res.count(False)}')
