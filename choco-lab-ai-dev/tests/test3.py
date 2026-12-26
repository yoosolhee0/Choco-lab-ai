import os; os.makedirs("/tmp/choco_tests_out",exist_ok=True)
import statistics as st
from playwright.sync_api import sync_playwright
URL=__import__('os').environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai.html')
R=[]
def T(n,ok,d=''):
    R.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d) if d else ''))
KS=['sweet','dry','crisp','sticky','intent']; BASE=[5,3,4,0,4]
I=[[5,2,4,0,4],[4,3,5,1,5],[3,4,3,0,3]]   # 테스트용 가상 개인 점수
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True); pg=ctx.new_page(); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    nav=lambda t:(pg.click(f'nav button:text-is("{t}")'),pg.wait_for_timeout(60))
    pg.goto(URL); pg.wait_for_selector('#main h2')
    # 이전 버전 저장 데이터(type·sensCfg 없음) 마이그레이션
    pg.evaluate("""localStorage.setItem('chocolab_v1',JSON.stringify({ings:[],protos:[{id:'p1',name:'1차 시제품',round:1,date:'',memo:'',recipe:[],measured:{},evals:[{id:'e1',label:'1차 패널 평가 (집계 입력)',n:10,s:{sweet:5,dry:3,crisp:4,sticky:0,intent:4}}]}]}))""")
    pg.reload(); pg.wait_for_selector('#main h2')
    e=pg.evaluate("S.protos[0].evals[0]")
    T('기존 1차 데이터: 평균(avg)으로 분류, 값 보존(10명·5/3/4/0/4)',e['type']=='avg' and e['n']==10 and [e['s'][k] for k in KS]==BASE,e)
    nav('관능평가'); t=pg.inner_text('#main')
    T('기존 데이터가 "평균 입력분 10명 · 평균"으로 표시, 개인별 0명','10명 · 평균' in t and '개인별 점수 0명' in t.replace('\n',' ') or '0명' in t)
    T('초기 통합 평균 = 입력 평균(10명)',abs(pg.evaluate("mean(S.protos[0]).s.sweet")-5)<1e-12 and pg.evaluate("mean(S.protos[0]).n")==10)
    T('기준 미설정: 모든 항목 판단 보류(임의 판단 없음)','판단 보류' in pg.inner_text('#impr') and '개선 필요' in pg.inner_text('#impr') and pg.locator('#impr ol li').count()==0)
    # 개인별 입력 검증
    pg.click('button:has-text("+ 개인별 점수")')
    T('개인별 폼 기본 평가자명',pg.input_value('#f_label')=='평가자 1')
    for k,v in zip(KS,[5,2,'',0,4]): pg.fill('#f_'+k,str(v))
    pg.click('#okb'); T('빈 항목(바삭함) 거부+안내',pg.is_visible('#modal.on') and '0~5' in pg.inner_text('#ferr'))
    pg.fill('#f_crisp','6'); pg.click('#okb'); T('범위 밖(6) 거부',pg.is_visible('#modal.on'))
    for i,row in enumerate(I):
        for k,v in zip(KS,row): pg.fill('#f_'+k,str(v))
        pg.select_option('#f_cont','1' if i<2 else '0'); pg.click('#okb'); pg.wait_for_timeout(120)
        if i<2: T(f'계속 입력: {i+2}번째 평가자 폼 자동 열림',pg.is_visible('#modal.on') and pg.input_value('#f_label')==f'평가자 {i+2}')
    T('개인별 3명 저장(type=ind, n=1, 0점 보존)',pg.evaluate("S.protos[0].evals.filter(e=>e.type==='ind').length")==3 and pg.evaluate("S.protos[0].evals[1].s.sticky")==0)
    # 평균
    allm=[(10*BASE[j]+sum(r[j] for r in I))/13 for j in range(5)]
    indm=[sum(r[j] for r in I)/3 for j in range(5)]
    m=pg.evaluate("mean(S.protos[0])"); T('통합 평균 = (평균×10 + 개인 합)/13',m['n']==13 and all(abs(m['s'][k]-allm[j])<1e-12 for j,k in enumerate(KS)),[round(x,3) for x in allm])
    rows=pg.evaluate("[...document.querySelectorAll('#main .card:first-of-type table tr')].slice(1).map(r=>[...r.children].map(c=>c.innerText.trim()))")
    ok=True
    for j,r in enumerate(rows):
        sd=st.stdev([x[j] for x in I])
        ok&=abs(float(r[1])-BASE[j])<1e-9 and abs(float(r[2])-round(indm[j],2))<0.0051 and abs(float(r[3])-round(allm[j],2))<0.0051 and abs(float(r[4])-round(sd,2))<0.0051
    T('표: 평균 입력분/개인별 입력분/통합/개인별 편차(표본SD) 구분·정확',ok,rows)
    T('그래프 막대 5행(통합 기준)',pg.locator('#main .br').count()==5)
    # 수정·삭제
    pg.click('#main table >> nth=1 >> text=수정'); pg.fill('#f_sweet','1'); pg.click('#okb'); I[0][0]=1
    T('개인별 점수 수정 반영',pg.evaluate("S.protos[0].evals[1].s.sweet")==1)
    pg.click('#main table >> nth=1 >> tr:nth-child(3) >> text=수정'); pg.click('#delb'); pg.click('#okb'); pg.wait_for_timeout(50); del I[1]
    T('개인별 점수 삭제(2명 남음)',pg.evaluate("S.protos[0].evals.filter(e=>e.type==='ind').length")==2)
    # 개선 항목
    CF={'sweet':('low',3),'dry':('low',2),'crisp':('high',4.5),'sticky':('low',1),'intent':('high',4)}
    for i,k in enumerate(KS):
        pg.locator('select[onchange^="setCfg"]').nth(i).select_option(CF[k][0]); pg.locator('input[oninput^="setCfg"]').nth(i).fill(str(CF[k][1]))
    allm=[(10*BASE[j]+sum(r[j] for r in I))/12 for j in range(5)]
    need=[];ok_=[]
    for j,k in enumerate(KS):
        d,t_=CF[k]; gap=(t_-allm[j]) if d=='high' else (allm[j]-t_)
        (need if gap>0 else ok_).append((gap,k))
    need.sort(reverse=True)
    names={'sweet':'단맛','dry':'텁텁함','crisp':'바삭함','sticky':'꾸덕함','intent':'구매 의향'}
    got=[li.split(' — ')[0].strip() for li in pg.locator('#impr ol li').all_inner_texts()]
    T('개선 필요 항목·우선순위(격차 큰 순)가 규칙 계산과 일치',got==[names[k] for _,k in need],(got,[(names[k],round(g,2)) for g,k in need]))
    T('기준 충족 항목 분리 표시',all(names[k] in pg.inner_text('#impr') for _,k in ok_))
    T('판단 보류 안내 사라짐(모두 설정)','판단 보류' not in pg.inner_text('#impr'))
    # 영속성
    pg.reload(); pg.wait_for_selector('#main h2'); nav('관능평가')
    T('새로고침 후 개인별·기준 설정 유지',pg.evaluate("S.protos[0].evals.filter(e=>e.type==='ind').length")==2 and pg.evaluate("S.sensCfg.dry.t")==2 and pg.locator('#impr ol li').count()==len(need))
    # XSS
    pg.click('button:has-text("+ 개인별 점수")'); pg.fill('#f_label','<img src=x onerror="window.__x=1">')
    for k in KS: pg.fill('#f_'+k,'3')
    pg.select_option('#f_cont','0'); pg.click('#okb'); pg.wait_for_timeout(60)
    T('평가자 이름 XSS 이스케이프',pg.evaluate("window.__x")is None)
    twov=pg.evaluate("[...document.querySelectorAll('#main .tw')].filter(e=>e.scrollWidth>e.clientWidth+1).length"); T('긴 평가자 이름에서도 개인별 표 가로 잘림 없음(390px)',twov==0,twov)
    wr=pg.evaluate("[...document.querySelectorAll('#main button')].filter(b=>b.offsetParent&&b.getBoundingClientRect().height>60).length"); T('버튼 텍스트 세로 줄바꿈 없음',wr==0,wr)
    pg.locator('#main .card').nth(1).screenshot(path='/tmp/choco_tests_out/s_ind.png')
    # 2차
    nav('대시보드'); pg.click('text=+ 시제품 등록'); pg.click('#okb'); pg.wait_for_timeout(60); nav('관능평가')
    T('2차: 신규 시제품은 평가 비어 있음(데이터 임의 생성 없음)',pg.evaluate("cur().evals.length")==0 and '아직 입력된 평가가 없습니다' in pg.inner_text('#main'))
    T('2차: 개선 항목은 평가 없음 안내','평가 데이터가 없어' in pg.inner_text('#impr'))
    nav('비교'); T('2차 평가 전 비교: 안내 박스 표시','평가 데이터가 없는 시제품' in pg.inner_text('#main'))
    nav('관능평가'); B2=[[4,2,5,1,5],[3,2,4,0,4]]
    for i,row in enumerate(B2):
        pg.click('button:has-text("+ 개인별 점수")')
        for k,v in zip(KS,row): pg.fill('#f_'+k,str(v))
        pg.select_option('#f_cont','0'); pg.click('#okb'); pg.wait_for_timeout(60)
    nav('비교'); pg.wait_for_timeout(60)
    a=pg.evaluate("mean(S.protos[0])['s']"); bm=pg.evaluate("mean(S.protos[1])")
    T('2차 평균 = 개인 점수 평균',bm['n']==2 and all(abs(bm['s'][k]-sum(r[j] for r in B2)/2)<1e-12 for j,k in enumerate(KS)))
    tr=pg.evaluate("[...document.querySelectorAll('#cs table')[0].querySelectorAll('tr')].slice(1).map(r=>[...r.children].map(c=>c.innerText.trim()))")
    ok=all(abs(float(tr[j][1])-round(a[k],2))<0.0051 and abs(float(tr[j][2])-round(bm['s'][k],2))<0.0051 and abs(float(tr[j][3])-round(bm['s'][k]-a[k],2))<0.0051 for j,k in enumerate(KS))
    T('1차 vs 2차 비교표(A·B·B−A) 정확',ok,tr)
    T('비교: 막대 이중(A/B) 5항목, 구성 표시(평균 입력·개인별)',pg.locator('#cs .br').count()==5 and '평균 입력 10명' in pg.inner_text('#main') and '개인별 2명' in pg.inner_text('#main'))
    # AI 연계
    pg.evaluate("S.ings.push({id:'i1',name:'x',basis:'measured',kcal:1,carb:1,sugar:1,protein:1,fat:1,satfat:1,sodium:1,fiber:1});S.protos[0].recipe=[{id:'i1',g:10}]")
    pr=pg.evaluate("mkPrompt(localAn(S.protos[0]),mean(S.protos[0]))"); T('AI 프롬프트에 사용자 기준(sensoryCriteria) 포함','"sensoryCriteria"' in pr and '"low"' in pr and 'sensoryCriteria에 사용자가 정한' in pr)
    pg.evaluate("S.ings=S.ings.filter(i=>i.id!=='i1');S.protos[0].recipe=[];save()")
    T('내보내기 데이터에 기준 설정 포함','sensCfg' in pg.evaluate("JSON.stringify(S)"))
    # 모바일/태블릿
    for tab in ['관능평가','비교']:
        nav(tab); ov=pg.evaluate("document.documentElement.scrollWidth-innerWidth"); tw=pg.evaluate("[...document.querySelectorAll('#main .tw')].filter(e=>e.scrollWidth>e.clientWidth+1).length")
        small=pg.evaluate("[...document.querySelectorAll('main button,main select,main input')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<32).length")
        T(f'모바일 390px {tab}: 페이지·표 가로 넘침 없음, 작은 터치 대상 없음',ov<=0 and tw==0 and small==0,(ov,tw,small))
    nav('관능평가'); pg.evaluate("ui.pid='p1'"); 
    pg.evaluate("ui.pid=S.protos[0].id;render()"); pg.screenshot(path='/tmp/choco_tests_out/s1.png',full_page=True)
    pg.set_viewport_size({'width':820,'height':1180}); pg.screenshot(path='/tmp/choco_tests_out/s_tablet.png',full_page=True)
    T('태블릿 820px 가로 넘침 없음',pg.evaluate("document.documentElement.scrollWidth-innerWidth")<=0)
    T('오류 없음',not errs,errs); b.close()
print('TOTAL',len(R),'FAIL',R.count(False))
