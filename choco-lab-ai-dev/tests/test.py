import os; os.makedirs("/tmp/choco_tests_out",exist_ok=True)
import json, sys, re
from playwright.sync_api import sync_playwright
URL=__import__('os').environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai.html')
R=[]
def T(name,ok,detail=''):
    R.append((name,bool(ok),detail)); print(('PASS ' if ok else 'FAIL ')+name+(' | '+str(detail) if detail else ''))
MOCK='''
window.__mode='ok';window.__prompts=[];
window.claude={use:async(n)=>{ if(n!=='sample'||window.__mode==='null')return null;
 const s=async(prompt,o)=>{window.__prompts.push(prompt);
  if(window.__mode==='throw'){throw {code:'rate_limited',message:'요청이 너무 많습니다'}}
  if(window.__mode==='denied'){throw {code:'not_granted',message:'x'}}
  if(window.__mode==='badjson')return {text:'죄송합니다 분석 불가'};
  const d=JSON.parse(prompt.slice(prompt.indexOf('데이터:')+4));
  const ids=d.registeredIngredientsPer100g.map(i=>i.id);
  const j={nutritionStrengths:['단백질 계산값 '+d.calculatedPer100g.protein.toFixed(1)+'g'],nutritionWeaknesses:['당류 높음'],recipeObservations:['관찰'],sensorySummary:'단맛 강함',
   priorities:[{attr:'dry',reason:'r1',basis:'텁텁함 3'},{attr:'bogus',reason:'x',basis:'x'},{attr:'sweet',reason:'r2',basis:'단맛 5'}],
   candidates:[{name:'후보A',hypothesis:'가설A',changes:[{ingredientId:ids[0],newGrams:60},{ingredientId:'nope',newGrams:5},{ingredientId:ids[1],newGrams:-5},{ingredientId:ids[1],newGrams:'80'}],expectedPros:['p'],expectedCons:['c'],verify:'v'}],
   newIngredientIdeas:[{name:'알룰로스',why:'당 저감'}],needs:['식이섬유 값']};
  return {text:'```json\\n'+JSON.stringify(j)+'\\n```'};};
 return s;}};
'''
with sync_playwright() as p:
    b=p.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    ctx.add_init_script(MOCK)
    pg=ctx.new_page(); errs=[]
    pg.on('pageerror',lambda e:errs.append('pageerror:'+str(e)))
    pg.on('console',lambda m:errs.append('console:'+m.text) if m.type=='error' else None)
    pg.goto(URL); pg.wait_for_selector('#main h2')
    nav=lambda t:(pg.click(f'nav button:text-is("{t}")'),pg.wait_for_timeout(50))
    st=lambda:pg.evaluate("JSON.parse(localStorage.getItem('chocolab_v1')||'null')")
    # 1 seed
    T('초기 로드 오류 없음',not errs,errs)
    txt=pg.inner_text('#main')
    T('1차 시제품 시드 존재',  '1차 시제품' in txt and '관능평가 10명' in txt and '단맛 5' in txt and '바삭함 4' in txt and '구매 의향 4' in txt, txt[:200].replace('\n',' '))
    T('원재료 영양값 미리 채워지지 않음',pg.evaluate("S.ings.length")==0)
    def add_ing(name,basis,vals,note=''):
        nav('원재료'); pg.click('text=+ 원재료 등록'); pg.fill('#f_name',name); pg.select_option('#f_basis',basis)
        for k,v in vals.items(): pg.fill('#f_'+k,str(v))
        pg.click('#okb'); pg.wait_for_timeout(50)
    A=dict(kcal=380,carb=5,sugar=1,protein=80,fat=3,satfat=1,sodium=100,fiber=0)
    B=dict(kcal=550,carb=55,sugar=45,protein=6,fat=33,satfat=20,sodium=20,fiber=5)
    add_ing('테스트 단백질 분리물','measured',A); add_ing('테스트 초콜릿','estimated',B)
    add_ing('<img src=x onerror="window.__xss=1">','estimated',dict(kcal=100))  # 일부 값 미입력 + XSS
    T('원재료 3종 등록',pg.evaluate("S.ings.length")==3)
    T('XSS 이스케이프',pg.evaluate("window.__xss")is None and '&lt;img' in pg.inner_html('#main'))
    T('값 0(섬유 0) 보존',pg.evaluate("S.ings[0].fiber")==0 and pg.evaluate("S.ings[2].sugar")is None)
    # 수정
    pg.click('.ing >> nth=0 >> text=수정'); pg.fill('#f_note','성적서 No.1'); pg.click('#okb')
    T('원재료 수정 저장',pg.evaluate("S.ings[0].note")=='성적서 No.1')
    # 배합
    nav('배합·영양')
    pg.click('text=+ 원재료 추가'); pg.click('text=+ 원재료 추가')
    pg.select_option('.rr >> nth=1 >> select',index=1)
    pg.fill('.rr >> nth=0 >> input','50'); pg.fill('.rr >> nth=1 >> input','100')
    pg.wait_for_timeout(100)
    # expected independent calc
    w=150; exp={k:(0.5*A[k]+1.0*B[k])/w*100 for k in A}
    rows={}
    for tr in pg.query_selector_all('#res tr')[1:]:
        tds=tr.query_selector_all('td'); rows[tds[0].inner_text().split()[0]]=tds[2].inner_text().strip()
    names={'kcal':'열량','carb':'탄수화물','sugar':'당류','protein':'단백질','fat':'지방','satfat':'포화지방','sodium':'나트륨','fiber':'식이섬유'}
    bad=[]
    for k,n in names.items():
        shown=float(rows[n]); 
        if abs(shown-round(exp[k],1))>0.051: bad.append((n,shown,round(exp[k],1)))
    T('100g당 계산 정확(독립 계산과 일치, 150g 배합)',not bad,bad or {names[k]:round(v,2) for k,v in exp.items()})
    T('총 배합량 150g 표시','150 g' in pg.inner_text('#tw'),pg.inner_text('#tw'))
    T('추정값 포함 배지','추정값 포함' in pg.inner_text('#tw'))
    # 총량
    tot=pg.query_selector_all('#res tr')[3].query_selector_all('td')[1].inner_text()
    T('총량(당류) 계산',abs(float(tot)-(0.5*1+1.0*45))<0.051,tot)
    # 측정값 입력/차이
    pg.fill('#res tr:nth-child(4) input','28'); 
    d=pg.inner_text('#d_sugar'); T('실측 입력 후 차이 표시(실측−계산)',abs(float(d)-(28-(0.5*1+45)/1.5))<0.051,d)
    # 미입력 경고
    pg.click('text=+ 원재료 추가'); pg.select_option('.rr >> nth=2 >> select',index=2); pg.fill('.rr >> nth=2 >> input','10'); pg.wait_for_timeout(100)
    T('미입력 성분 ⚠ 표시','⚠' in pg.inner_text('#res'))
    # 음수/0 입력
    pg.fill('.rr >> nth=2 >> input','-50'); pg.wait_for_timeout(100)
    tw=pg.inner_text('#tw'); T('음수 배합량 무시(총량 150g 유지)','150 g' in tw,tw)
    pg.fill('.rr >> nth=2 >> input','abc') if False else None
    pg.click('.rr >> nth=2 >> button'); 
    # 저장/불러오기
    s=st(); T('localStorage 저장됨',s and len(s['ings'])==3 and len(s['protos'][0]['recipe'])==2)
    pg.reload(); pg.wait_for_selector('#main h2'); nav('배합·영양'); pg.wait_for_timeout(100)
    T('새로고침 후 배합 유지',pg.input_value('.rr >> nth=1 >> input')=='100' and '150 g' in pg.inner_text('#tw'))
    T('새로고침 후 실측값 유지',pg.input_value('#res tr:nth-child(4) input')=='28')
    # 관능평가
    nav('관능평가'); t=pg.inner_text('#main')
    T('1차 평가 평균 표시(10명)','통합 10명' in t)
    pg.click('button:has-text("+ 평균 점수")'); 
    pg.fill('#f_n','0'); pg.click('#okb'); T('인원 0 입력 거부(모달 유지)',pg.is_visible('#modal.on'))
    msg=pg.inner_text('#modal'); T('입력 오류 안내 메시지 표시', pg.locator('#modal #ferr').count()>0 and '1명 이상' in pg.inner_text('#ferr'), pg.inner_text('#ferr') if pg.locator('#modal #ferr').count() else '(없음)')
    for k,v in dict(sweet=6,dry=1,crisp=1,sticky=1,intent=1).items(): pg.fill('#f_'+k,str(v))
    pg.fill('#f_n','5'); pg.click('#okb'); T('점수 6(범위 초과) 거부',pg.is_visible('#modal.on'))
    pg.fill('#f_sweet','3'); pg.click('#okb'); pg.wait_for_timeout(100)
    m=pg.evaluate("mean(S.protos[0])"); T('가중평균 계산(단맛 (5*10+3*5)/15=4.333)',abs(m['s']['sweet']-65/15)<1e-9 and m['n']==15,m)
    T('평가 기록 2건',pg.locator('#main .ing').count()==2)
    pg.click('.ing >> nth=1 >> text=수정'); pg.click('#delb'); pg.click('#okb'); pg.wait_for_timeout(50)
    T('평가 삭제',pg.evaluate("S.protos[0].evals.length")==1)
    # 시제품 추가 + 비교
    nav('대시보드'); pg.click('text=+ 시제품 등록'); pg.select_option('#f_copy',index=1); pg.click('#okb'); pg.wait_for_timeout(50)
    T('2차 시제품 등록(배합 복사)',pg.evaluate("S.protos.length")==2 and len(pg.evaluate("S.protos[1].recipe"))==2 and pg.evaluate("S.protos[1].evals.length")==0)
    nav('배합·영양'); pg.fill('.rr >> nth=0 >> input','70'); pg.wait_for_timeout(50)
    T('2차 배합 수정이 1차에 영향 없음',pg.evaluate("S.protos[0].recipe[0].g")in('50',50))
    nav('비교'); t=pg.inner_text('#main')
    T('비교 탭: 2차 평가 없음 → "—" 표시', '—' in t)
    exp2=(0.7*1+1.0*45)/1.7
    cmp_sugar=[tr for tr in pg.query_selector_all('#main table')[1].query_selector_all('tr') if tr.inner_text().startswith('당류')][0].inner_text().split()
    T('비교 탭 당류 A/B/차이 계산',abs(float(cmp_sugar[-4])-(0.5+45)/1.5)<0.051 and abs(float(cmp_sugar[-3])-exp2)<0.051,cmp_sugar)
    # AI
    nav('AI 분석'); t=pg.inner_text('#main')
    T('AI 탭: 배합 정상·누락 없음 → 분석 실행 가능',pg.is_enabled('text=분석 실행'))
    pg.fill('input >> nth=-1','1') if False else None
    # 목표 입력
    pg.fill('.fg label:has-text("당류 상한") input','20'); pg.fill('.fg label:has-text("단백질 하한") input','25'); pg.dispatch_event('.fg label:has-text("단백질 하한") input','change'); pg.dispatch_event('.fg label:has-text("당류 상한") input','change')
    # 누락(당류) 원재료 배합 시 차단
    nav('배합·영양'); pg.click('text=+ 원재료 추가'); pg.select_option('.rr >> nth=2 >> select',index=2); pg.fill('.rr >> nth=2 >> input','10'); nav('AI 분석')
    T('당류 미입력 원재료 → 분석 차단·추가 입력 요청',pg.is_disabled('text=분석 실행') and '추가 입력이 필요' in pg.inner_text('#main'))
    nav('배합·영양'); pg.click('.rr >> nth=2 >> button'); nav('AI 분석')
    pg.click('text=분석 실행'); pg.wait_for_selector('text=② AI 해석',timeout=5000); pg.wait_for_timeout(300)
    t=pg.inner_text('#main'); a=pg.evaluate("S.analyses[0]")
    T('분석 저장됨(계산+AI)',a and a['ai'] and not a['err'])
    T('개선 우선순위: 유효 항목만(bogus 제외)',[x['attr'] for x in a['ai']['pri']]==['dry','sweet'],[x['attr'] for x in a['ai']['pri']])
    c=a['ai']['cands'][0]
    T('후보 변경: 잘못된 id·음수 무시, 문자열 숫자 허용',len(c['list'])==2 and c['list'][0]['to']==60 and c['list'][1]['to']==80,c['list'])
    exp_c={k:(0.6*A[k]+0.8*B[k])/140*100 for k in A}
    T('후보 영양값은 앱이 계산(독립 계산 일치)',all(abs(c['per'][k]-exp_c[k])<1e-6 for k in A),{k:round(c['per'][k],2) for k in A})
    T('목표 대비 표시', '목표 초과' in t and '목표 이상' in t, re.findall(r'당류[^\n]*목표[^\n]*',t)[:1])
    T('AI·계산 구분 라벨','① 실제 계산' in t and '미검증 가설' in t)
    pr=pg.evaluate("window.__prompts[0]")
    T('프롬프트에 입력 데이터·금지 규칙 포함','새로운 영양 수치' in pr and '"calculatedPer100g"' in pr and '"proteinMin":25' in pr)
    T('프롬프트에 원재료 개인정보/타 데이터 없음(필요 필드만)', 'note' not in pr.split('데이터:')[1])
    # 가설 시제품 등록
    pg.click('text=가설 시제품으로 등록'); pg.wait_for_timeout(100)
    T('가설 시제품 등록·배합 이동',pg.evaluate("S.protos[2].hypo")==True and pg.evaluate("S.protos[2].recipe.length")==2 and pg.evaluate("S.protos[2].evals.length")==0)
    nav('대시보드'); T('대시보드 가설 라벨','가설·미검증' in pg.inner_text('#main'))
    # 두 번째 분석 + 비교
    nav('AI 분석'); pg.click('text=분석 실행'); pg.wait_for_selector('text=저장된 분석 2건',timeout=5000); pg.wait_for_timeout(300)
    T('분석 2건 저장, 이전 분석 비교 표시','이전 분석과 비교' in pg.inner_text('#main'))
    # 오류 경로
    for mode,expect in [('badjson','해석하지 못'),('throw','요청이 너무'),('denied','권한'),('null','사용할 수 없')]:
        pg.evaluate(f"window.__mode='{mode}'"); pg.click('text=분석 실행'); pg.wait_for_timeout(500)
        a=pg.evaluate("S.analyses[0]"); T(f'AI 실패 경로({mode}): 계산 결과 저장+오류 안내',a['ai'] is None and expect in (a['err'] or ''),a['err'])
    pg.evaluate("window.__mode='ok'")
    # 중단된 분석 복구
    pg.evaluate("S.analyses[0].err=null;S.analyses[0].ai=null;save()"); pg.reload(); pg.wait_for_selector('#main h2'); nav('AI 분석')
    pg.evaluate("ui.pid=S.analyses[0].pid;ui.aid=S.analyses[0].id;render()"); pg.wait_for_timeout(100)
    tt=pg.inner_text('#main'); T('중단된 분석: "분석 중…"에 멈추지 않고 재실행 안내','분석 중입니다' not in tt and '중단되었습니다' in tt)
    # 삭제
    n0=pg.evaluate("S.analyses.length"); pg.click('text=삭제 >> nth=0'); pg.click('#okb'); T('분석 삭제',pg.evaluate("S.analyses.length")==n0-1)
    # 내보내기/가져오기
    nav('대시보드'); pg.click('button:text-is("내보내기")'); js=pg.input_value('#f_d'); pg.click('text=취소')
    o=json.loads(js); d=o['data']; T('내보내기 JSON 유효(봉투 형식·데이터 3개 시제품)',o['app']=='CHOCO-LAB-AI' and len(d['protos'])==3 and 'analyses' in d)
    pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_selector('#main h2')
    T('초기화 후 시드 복귀',pg.evaluate("S.protos.length")==1)
    pg.click('button:text-is("가져오기")'); pg.fill('#f_d',js); pg.click('#okb'); pg.wait_for_timeout(150); pg.select_option('#f_mode','replace'); pg.click('#okb'); pg.wait_for_timeout(100)
    T('가져오기 복원',pg.evaluate("S.protos.length")==3 and pg.evaluate("S.ings.length")==3)
    pg.click('button:text-is("가져오기")'); pg.fill('#f_d','not json'); pg.click('#okb'); T('잘못된 가져오기 거부(모달 유지)',pg.is_visible('#modal.on')); pg.click('text=취소')
    # 삭제 무결성
    nav('원재료'); rl=pg.evaluate("S.protos.map(p=>p.recipe.length)"); pg.click('.ing >> nth=1 >> text=수정'); pg.click('#delb'); pg.wait_for_timeout(50)
    T('[변경된 사양] 사용 중 원재료 삭제는 차단되고 배합은 그대로 보존',('삭제할 수 없습니다' in pg.inner_text('#modal')) and pg.evaluate("S.protos.map(p=>p.recipe.length)")==rl and pg.evaluate("S.ings.length")==3,rl); pg.click('#modal >> text=취소')
    pg.evaluate("S.protos.forEach(p=>p.recipe=[]);save();render()"); nav('원재료'); pg.click('.ing >> nth=1 >> text=수정'); pg.click('#delb'); pg.click('#okb'); pg.wait_for_timeout(50)
    T('배합에서 제거한 원재료는 삭제 가능',pg.evaluate("S.ings.length")==2)
    # 시제품 삭제
    nav('대시보드'); pg.click('.card >> nth=-3 >> text=수정') if False else None
    pg.evaluate("S.protos[0].recipe=[{id:S.ings[0].id,g:50}];ui.pid=S.protos[0].id;ui.tab='recipe';render()"); pg.wait_for_timeout(50)
    T('실측 원재료만 사용 시 "원재료 실측값 기반" 배지',  '원재료 실측값 기반' in pg.inner_text('#tw') and '추정값 포함' not in pg.inner_text('#tw'))
    nav('배합·영양'); pg.evaluate("S.protos[0].recipe=[{id:S.ings[0].id,g:50}];render()")
    ov=pg.evaluate("(()=>{const t=document.querySelector('#res');return t.scrollWidth-t.clientWidth})()"); T('모바일 영양표 가로 스크롤 없이 5열 표시',ov<=0,f'overflow={ov}')
    # 모바일 레이아웃
    for tab in ['대시보드','배합·영양','원재료','관능평가','비교','AI 분석']:
        nav(tab); pg.wait_for_timeout(80)
        ov=pg.evaluate("document.documentElement.scrollWidth-innerWidth")
        small=pg.evaluate("[...document.querySelectorAll('main button,main select,main input')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<32).length")
        T(f'모바일(390px) 가로 넘침 없음: {tab}',ov<=0,f'overflow={ov}')
        if small: T(f'모바일 터치 영역(<32px) {tab}',False,f'{small}개')
        pg.screenshot(path=f'/tmp/choco_tests_out/m_{tab}.png',full_page=False)
    navw=pg.evaluate("[...document.querySelectorAll('nav button')].map(b=>b.scrollWidth>b.clientWidth)")
    T('하단 탭 6개 라벨 잘림 없음',not any(navw),navw)
    # 태블릿
    pg.set_viewport_size({'width':820,'height':1180}); nav('대시보드'); pg.screenshot(path='/tmp/choco_tests_out/tablet.png')
    T('태블릿(820px) 가로 넘침 없음',pg.evaluate("document.documentElement.scrollWidth-innerWidth")<=0)
    # 저장 차단 환경
    c2=b.new_context(viewport={'width':390,'height':844}); c2.add_init_script("Storage.prototype.setItem=function(){throw new Error('blocked')}"+MOCK)
    p2=c2.new_page(); p2.goto(URL); p2.wait_for_selector('#main h2')
    T('저장 차단 환경: 경고 배너 표시','저장이 차단' in p2.inner_text('#main'))
    c3=b.new_context(viewport={'width':390,'height':844},color_scheme='dark'); p3=c3.new_page(); p3.goto(URL); p3.wait_for_selector('#main h2'); p3.screenshot(path='/tmp/choco_tests_out/dark.png')
    print('ERRORS',errs)
    T('콘솔/페이지 오류 없음',not errs,errs)
    b.close()
f=[r for r in R if not r[1]]; print('\nTOTAL',len(R),'FAIL',len(f))
for r in f: print('  FAIL:',r[0],'|',r[2])
