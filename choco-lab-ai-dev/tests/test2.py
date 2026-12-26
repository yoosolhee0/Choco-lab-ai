import os; os.makedirs("/tmp/choco_tests_out",exist_ok=True)
import json
from fractions import Fraction as F
from playwright.sync_api import sync_playwright
URL=__import__('os').environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai.html')
R=[]
def T(n,ok,d=''):
    R.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d) if d else ''))
K=['kcal','carb','sugar','polyol','protein','fat','satfat','sodium','fiber']
# ★ 가상(테스트용) 값 — 실제 제품 값이 아님. 표시 기준량을 서로 다르게 설정
ING={'TEST 노브랜드 밀크초콜릿':(30,dict(kcal=160,carb=17,sugar=15,protein=2,fat=9.5,satfat=5.5,sodium=25,fiber=1,polyol=0)),
     'TEST 탈지분유':(100,dict(kcal=360,carb=52,sugar=50,protein=35,fat=1,satfat=0.6,sodium=480,fiber=0,polyol=0)),
     'TEST 코코아파우더':(5,dict(kcal=15,carb=1.5,sugar=0.1,protein=1,fat=0.8,satfat=0.5,sodium=1,fiber=0.9,polyol=0)),
     'TEST 오트밀':(40,dict(kcal=150,carb=26,protein=5,fat=2.5,satfat=0.5,sodium=0,fiber=4,polyol=0))}  # 당류 미입력
G=[90,100,70,20]; W=sum(G)
def expect(oat_sugar=None):
    tot={k:F(0) for k in K}; miss=set()
    for (name,(base,v)),g in zip(ING.items(),G):
        v=dict(v)
        if name.endswith('오트밀') and oat_sugar is not None: v['sugar']=oat_sugar
        for k in K:
            if k in v: tot[k]+=F(str(v[k]))*F(g)/F(base)
            else: miss.add(k)
    return tot,miss
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True)
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    pg.goto(URL); pg.wait_for_selector('#main h2')
    nav=lambda t:(pg.click(f'nav button:text-is("{t}")'),pg.wait_for_timeout(60))
    # 기존 DB(기준량 필드 이전 형식) 보존 시나리오
    legacy=dict(id='legacy',name='기존 등록 원재료',basis='measured',kcal=100,carb=10,sugar=5,protein=7,fat=3,satfat=1,sodium=50,fiber=2,note='이전 등록')
    pg.evaluate("l=>{S.ings.push(l);save();render()}",legacy)
    nav('배합·영양'); pg.click('text=1차 배합 불러오기'); 
    T('DB에 없을 때 불러오기: 누락 원재료 안내(임의 생성 안 함)', '밀크초콜릿' in pg.inner_text('#modal') and pg.evaluate("S.protos[0].recipe.length")==0)
    pg.click('#modal >> text=취소')
    def add(name,base,v):
        nav('원재료'); pg.click('text=+ 원재료 등록'); pg.fill('#f_name',name); pg.select_option('#f_basis','estimated'); pg.fill('#f_base',str(base))
        for k,x in v.items(): pg.fill('#f_'+k,str(x))
        pg.click('#okb'); pg.wait_for_timeout(40)
    for n,(base,v) in ING.items(): add(n,base,v)
    ings=pg.evaluate("S.ings")
    ok=True; det=[]
    for n,(base,v) in ING.items():
        i=[x for x in ings if x['name']==n][0]
        for k in K:
            if k in v and abs(i[k]-float(F(str(v[k]))*100/base))>1e-9: ok=False; det.append((n,k))
            if k not in v and i[k] is not None: ok=False; det.append((n,k,'미입력이 값으로 저장됨'))
    T('표시 기준량(30g/100g/5g/40g)→100g 환산 저장 정확',ok,det)
    T('미입력 값은 null(0 아님)',[x for x in ings if x['name'].endswith('오트밀')][0]['sugar'] is None and [x for x in ings if x['name'].endswith('오트밀')][0]['sodium']==0)
    # 기존 원재료 유지 + 수정 폼 호환
    nav('원재료'); pg.click('.ing:has-text("기존 등록 원재료") >> text=수정')
    T('기존 원재료 편집 폼: 기준량 100g, 기존 값 그대로 표시',pg.input_value('#f_base')=='100' and pg.input_value('#f_protein')=='7'); pg.click('#okb')
    lg=pg.evaluate("S.ings.find(x=>x.id==='legacy')"); T('기존 원재료 데이터 유지(재저장 후 값 불변)',all(lg[k]==legacy[k] for k in K if k in legacy) and lg['note']=='이전 등록' and lg['polyol'] is None)
    # 1차 배합 불러오기
    nav('배합·영양'); pg.click('text=1차 배합 불러오기'); pg.wait_for_timeout(100)
    rec=pg.evaluate("S.protos[0].recipe.map(r=>[S.ings.find(i=>i.id===r.id).name,r.g])")
    T('1차 배합 4종 투입량 90/100/70/20g 입력',[x[1] for x in rec]==G and '밀크초콜릿' in rec[0][0] and '오트밀' in rec[3][0],rec)
    T('총 배합 중량 280 g 자동 계산','280 g' in pg.inner_text('#tw'),pg.inner_text('#tw'))
    tot,miss=expect()
    c=pg.evaluate("(()=>{const c=calc(cur());return {w:c.w,t:Object.fromEntries(Object.entries(c.t).map(([k,x])=>[k,[x.v,x.m]]))}})()")
    bad=[k for k in K if k not in miss and abs(c['t'][k][0]-float(tot[k]))>1e-9]
    T('총량(열량·탄수·단백질·지방 등) 독립 계산과 일치',not bad and c['w']==W,bad)
    T('당류: 오트밀 미입력 → 미입력 플래그, 합계·100g당 "—" (0 처리 안 함)',c['t']['sugar'][1] and pg.inner_text('#res tr:nth-child(4) td:nth-child(2)')=='—' and pg.inner_text('#res tr:nth-child(4) td:nth-child(3)')=='—')
    cells=pg.evaluate("[...document.querySelectorAll('#ires tr')].map(r=>[...r.children].map(c=>c.innerText.trim()))")
    T('원재료별 표: 오트밀 당류 칸 "—", 합계 당류 "—"',cells[4][4]=='—' and cells[5][4]=='—',cells[4])
    # 원재료별 값 검증
    ok=True;rows=[]
    for r,((name,(base,v)),g) in zip(cells[1:5],zip(ING.items(),G)):
        for j,k in enumerate(['kcal','carb','sugar','protein','fat']):
            if k in v:
                e=float(F(str(v[k]))*g/base)
                if abs(float(r[2+j])-e)>0.0501: ok=False; rows.append((name,k,r[2+j],e))
    T('원재료별 열량·영양성분 기여량이 기준량 환산 계산과 일치',ok,rows)
    T('배지 "영양성분 추정치"·실측 열 구분','영양성분 추정치' in pg.inner_text('#tw') and '실측' in pg.inner_text('#res') and '영양성분 추정치' in pg.inner_text('#main'))
    T('⚠ 및 사유 툴팁(미입력)','⚠' in pg.inner_text('#res') and pg.get_attribute('#res span.neg','title').startswith('미입력'))
    T('그래프: 미입력 성분 기여 비율은 "산출 불가" 표시','산출 불가' in pg.inner_text('#cht'))
    # 오트밀 당류 입력 후 완전 계산
    nav('원재료'); pg.click('.ing:has-text("TEST 오트밀") >> text=수정'); T('수정 폼에 원본 라벨 값(기준량 40g 기준) 표시',pg.input_value('#f_base')=='40' and pg.input_value('#f_kcal')=='150')
    pg.fill('#f_sugar','1'); pg.click('#okb')
    nav('배합·영양'); tot,miss=expect(1)
    c=pg.evaluate("(()=>{const c=calc(cur());return {w:c.w,t:Object.fromEntries(Object.entries(c.t).map(([k,x])=>[k,[x.v,x.m]]))}})()")
    T('오트밀 당류 입력 후 8개 성분 합계 전부 산출·일치',not miss and all(not c['t'][k][1] and abs(c['t'][k][0]-float(tot[k]))<1e-9 for k in K),{k:round(float(tot[k]),3) for k in K})
    per={k:float(tot[k])/W*100 for k in K}
    shown={r.split('\t')[0].split(' ')[0]:r for r in []}
    rows=pg.evaluate("[...document.querySelectorAll('#res tr')].slice(1).map(r=>[...r.querySelectorAll('td')].map(c=>c.innerText.trim()))")
    ok=all(abs(float(rows[i][2])-round(per[k],1))<=0.051 and abs(float(rows[i][1])-round(float(tot[k]),1))<=0.051 for i,k in enumerate(K))
    T('100g당 추정치 표시 = 총량÷280×100 (8개 성분)',ok,{k:round(v,2) for k,v in per.items()})
    T('배지: 추정값 포함','추정값 포함' in pg.inner_text('#tw'))
    # 그래프
    T('그래프: 100g당 막대 6행 + 기여 비율 누적막대 5개',pg.locator('#cht .br').count()==6 and pg.locator('#cht .stk').count()==5)
    fl=pg.evaluate("[...document.querySelectorAll('#cht .stk')][2].children.length"); 
    flex=pg.evaluate("[...document.querySelectorAll('#cht .stk')][2].querySelectorAll('i')").__class__ if False else None
    fx=pg.evaluate("[...document.querySelectorAll('#cht .stk')][2] && [...[...document.querySelectorAll('#cht .stk')][2].children].map(e=>+e.style.flexGrow)")
    exs=[float(F(str(v.get('sugar',1 if n.endswith('오트밀') else 0)))*g/base) for (n,(base,v)),g in zip(ING.items(),G)]
    T('당류 기여 누적막대 비율이 계산과 일치',all(abs(a-b)<1e-9 for a,b in zip(fx,exs)),fx)
    # 저장
    T('저장 전: 저장 기록 없음 표시','저장 기록 없음' in pg.inner_text('#snap'))
    pg.click('button:has-text("배합 저장")'); pg.wait_for_timeout(50)
    sn=pg.evaluate("S.protos[0].snap"); T('배합 저장: 배합·총량·100g당 추정치 기록',sn and abs(sn['w']-W)<1e-9 and abs(sn['per']['protein']-per['protein'])<1e-9 and len(sn['recipe'])==4)
    T('저장 상태 "현재 배합과 동일"','현재 배합과 동일' in pg.inner_text('#snap'))
    pg.fill('.rr >> nth=0 >> input','95'); pg.wait_for_timeout(50); T('변경 시 "저장 후 변경됨"','저장 후 변경됨' in pg.inner_text('#snap'))
    pg.fill('.rr >> nth=0 >> input','90'); pg.wait_for_timeout(50); T('원복 시 다시 동일','현재 배합과 동일' in pg.inner_text('#snap'))
    # 재시작
    pg.reload(); pg.wait_for_selector('#main h2'); nav('배합·영양'); pg.wait_for_timeout(100)
    T('새로고침 후 배합·저장 기록·원재료 DB 유지',pg.evaluate("S.protos[0].snap.recipe.length")==4 and '280 g' in pg.inner_text('#tw') and pg.evaluate("S.ings.length")==5)
    T('자동 저장된 배합 위에 불러오기 버튼 숨김(덮어쓰기 방지)','1차 배합 불러오기' not in pg.inner_text('#main'))
    # 대시보드 라벨
    nav('대시보드'); T('대시보드 100g당(추정치) 표기','100g당(추정치)' in pg.inner_text('#main'))
    # 모바일
    nav('배합·영양'); ov=pg.evaluate("(()=>{const t=document.querySelector('#ires');return t.scrollWidth-t.clientWidth})()"); ov2=pg.evaluate("document.documentElement.scrollWidth-innerWidth")
    T('모바일: 원재료별 표 가로 스크롤 없이 표시, 페이지 넘침 없음',ov<=0 and ov2<=0,(ov,ov2))
    pg.screenshot(path='/tmp/choco_tests_out/r1.png',full_page=True)
    T('오류 없음',not errs,errs)
    b.close()
print('TOTAL',len(R),'FAIL',R.count(False))
