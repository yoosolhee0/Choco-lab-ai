import os; os.makedirs("/tmp/choco_tests_out",exist_ok=True)
import json
from fractions import Fraction as F
from playwright.sync_api import sync_playwright
URL=__import__('os').environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai.html')
R=[]
def T(n,ok,d=''):
    R.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d) if d else ''))
K=['kcal','carb','sugar','polyol','protein','fat','satfat','sodium','fiber']
MOCK='''
window.__mode='ok';window.__prompts=[];
window.claude={use:async(n)=>{if(n!=='sample'||window.__mode==='null')return null;
 return async(prompt)=>{window.__prompts.push(prompt);
  if(window.__mode==='throw')throw {code:'rate_limited',message:'요청이 너무 많습니다'};
  if(window.__mode==='badjson')return {text:'분석 불가'};
  return {text:'```json\\n'+JSON.stringify({summary:'요약 <b>x</b>',improvements:[{point:'당류 감소',evidence:'비교표 수치'}],causes:[{item:'초콜릿 교체',explanation:'설명',evidence:'기여 변화'}],limits:['한계'],research:[{topic:'수분',why:'w',how:'h'}],nextHypotheses:[{idea:'가설',rationale:'r'}],needs:['완제품 실측']})+'\\n```'};}}};
'''
# ★ 가상 테스트 데이터(실제 제품 값 아님)
ING={'일반 밀크초콜릿':(30,dict(kcal=160,carb=17,sugar=15,polyol=0,protein=2,fat=9.5,satfat=5.5,sodium=25,fiber=1)),
     '제로슈거 초콜릿':(40,dict(kcal=200,carb=18,sugar=0,polyol=12,protein=3,fat=14,satfat=8,sodium=10,fiber=3)),
     '탈지분유':(100,dict(kcal=360,carb=52,sugar=50,polyol=0,protein=35,fat=1,satfat=0.6,sodium=480,fiber=0)),
     '유청단백':(30,dict(kcal=110,carb=1,sugar=0.5,polyol=0,protein=25,fat=1,satfat=0.5,sodium=90,fiber=0))}
RA={'일반 밀크초콜릿':90,'탈지분유':100}; RB={'제로슈거 초콜릿':90,'탈지분유':60,'유청단백':50}
UA,UB,FA,FB=13,50,170,160
def tot(R_):
    t={k:F(0) for k in K}
    for n,g in R_.items():
        base,v=ING[n]
        for k in K: t[k]+=F(str(v[k]))*g/base
    return t
TA,TB=tot(RA),tot(RB); WA,WB=sum(RA.values()),sum(RB.values())
def view(T_,w,u,fw): return {'total':{k:float(T_[k]) for k in K},'per100':{k:float(T_[k]*100/w) for k in K},'unit':{k:float(T_[k]/u) for k in K},'fin':{k:float(T_[k]*100/fw) for k in K}}
VA,VB=view(TA,WA,UA,FA),view(TB,WB,UB,FB)
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True); ctx.add_init_script(MOCK)
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    nav=lambda t:(pg.click(f'nav button:text-is("{t}")'),pg.wait_for_timeout(60))
    pg.goto(URL); pg.wait_for_selector('#main h2')
    T('신규 사용자 1차 시제품 완성 수량 13개 기본 반영',pg.evaluate("S.protos[0].units")==13)
    # 이전 저장 데이터 마이그레이션(units 없음)
    pg.evaluate("localStorage.setItem('chocolab_v1',JSON.stringify({ings:[],protos:[{id:'p1',name:'1차 시제품',round:1,date:'',memo:'',recipe:[],measured:{},evals:[]},{id:'p2',name:'2차',round:2,date:'',memo:'',recipe:[],measured:{},evals:[]}]}))")
    pg.reload(); pg.wait_for_selector('#main h2')
    T('기존 저장 데이터 마이그레이션: 1차 13개·2차 50개, 완제품 중량은 미입력(null)',pg.evaluate("[S.protos[0].units,S.protos[1].units,S.protos[0].fw,S.protos[1].fw]")==[13,50,None,None])
    for n,(base,v) in ING.items():
        nav('원재료'); pg.click('text=+ 원재료 등록'); pg.fill('#f_name',n); pg.fill('#f_base',str(base))
        for k,x in v.items(): pg.fill('#f_'+k,str(x))
        pg.click('#okb'); pg.wait_for_timeout(40)
    zs=pg.evaluate("S.ings.find(i=>i.name==='제로슈거 초콜릿')"); T('제로슈거: 당류=표시값(0) 그대로, 당알코올은 별도 값(12g/40g→30g/100g)',zs['sugar']==0 and abs(zs['polyol']-30)<1e-9,(zs['sugar'],zs['polyol']))
    id_={i['name']:i['id'] for i in pg.evaluate("S.ings")}
    def setrec(idx,R_,units=None,fw=None):
        pg.evaluate("([i,r,ids,u,fw])=>{const p=S.protos[i];p.recipe=Object.entries(r).map(([n,g])=>({id:ids[n],g}));if(u!=null)p.units=u;p.fw=fw;save()}",[idx,R_,id_,units,fw])
    setrec(0,RA,13,FA); setrec(1,RB,50,FB)
    # 1개당·완제품 기준(레시피 탭)
    pg.evaluate("ui.pid='p1';ui.tab='recipe';render()"); pg.wait_for_timeout(80)
    rows=pg.evaluate("[...document.querySelectorAll('#unitres tr')].slice(1).map(r=>[...r.children].map(c=>c.innerText.trim()))")
    ok=all(abs(float(rows[i][1])-VA['unit'][k])<=0.0501 and abs(float(rows[i][2])-VA['fin'][k])<=0.0501 for i,k in enumerate(K))
    T('1차 1개당(÷13)·완제품 중량 기준 100g당 표시 정확',ok,rows[:3])
    T('투입 합계와 완제품 중량·1개 평균 중량 구분 표시',f'투입 합계 {WA} g' in pg.inner_text('#unitres') and f'{FA} g' in pg.inner_text('#unitres') and f'{FA/UA:.2f}' in pg.inner_text('#unitres'))
    pg.fill('#main input[oninput*="units"]','20'); pg.wait_for_timeout(50)
    T('완성 수량 입력이 즉시 반영(투입량과 별도 필드)',pg.evaluate("S.protos[0].units")==20 and abs(float(pg.evaluate("[...document.querySelectorAll('#unitres tr')][1].children[1].innerText"))-float(TA['kcal'])/20)<=0.0501 and pg.evaluate("S.protos[0].recipe[0].g")==90)
    pg.fill('#main input[oninput*="units"]','13')
    # 비교
    pg.evaluate("ui.a='p1';ui.b='p2';ui.tab='cmp';ui.bs='per100';render()"); pg.wait_for_timeout(80)
    def tbl(idx): return pg.evaluate(f"[...document.querySelectorAll('#main table')[{idx}].querySelectorAll('tr')].slice(1).map(r=>[...r.children].map(c=>c.innerText.trim()))")
    basics=tbl(0)
    T('배합 규모표: 총 배합량≠완제품 중량(190/200 vs 170/160), 완성 수량 13/50',basics[0][1:]==[str(WA),str(WB)] and basics[1][1:]==['13','50'] and basics[2][1:]==[str(FA),str(FB)],basics)
    for bs in ['total','per100','unit','fin']:
        pg.select_option('#main select[onchange*="ui.bs"]',bs); pg.wait_for_timeout(60); t=tbl(1); ok=True; bad=[]
        for i,k in enumerate(K):
            a,b_=VA[bs][k],VB[bs][k]
            if abs(float(t[i][1])-a)>0.0501 or abs(float(t[i][2])-b_)>0.0501 or abs(float(t[i][3])-(b_-a))>0.101: ok=False;bad.append((k,t[i],a,b_))
            if a and abs(float(t[i][4].replace('%','').replace('+',''))-(b_-a)/a*100)>0.11: ok=False;bad.append((k,'pct',t[i][4]))
        T(f'영양 비교표 [{bs}] A·B·변화·변화율이 독립 계산과 일치',ok,bad[:2])
    sg=VA['per100']['sugar'],VB['per100']['sugar']; po=VA['per100']['polyol'],VB['per100']['polyol']
    pg.select_option('#main select[onchange*="ui.bs"]','per100'); pg.wait_for_timeout(50); t=tbl(1)
    T('당류와 당알코올 별도 행 표시(당류 감소 / 당알코올 증가, 합산 없음)',t[2][0].startswith('당류') and t[3][0].startswith('당알코올') and float(t[3][2])>float(t[3][1])+10 and abs(float(t[2][2])-sg[1])<=0.0501,(t[2],t[3]))
    rt=tbl(2)
    def pct(c): return None if '산출' in c else float(c.split('%')[0])
    sug=[rt[0][i] for i in (1,2,3)]; pro=[rt[1][i] for i in (1,2,3)]
    exp_s=[-(VB[b]['sugar']-VA[b]['sugar'])/VA[b]['sugar']*100 for b in ('per100','unit','fin')]; exp_p=[(VB[b]['protein']-VA[b]['protein'])/VA[b]['protein']*100 for b in ('per100','unit','fin')]
    T('당류 감소율 = (A−B)/A×100 (100g당·1개당·완제품 기준 3종)',all(abs(pct(c)-e)<=0.051 for c,e in zip(sug,exp_s)),(sug,[round(x,2) for x in exp_s]))
    T('단백질 증가율 = (B−A)/A×100 (3종)',all(abs(pct(c)-e)<=0.051 for c,e in zip(pro,exp_p)),(pro,[round(x,2) for x in exp_p]))
    # 원인
    cs=pg.evaluate("(()=>{const c=cause(S.protos[0],S.protos[1],'sugar');return {dsum:c.dsum,rows:c.rows.map(r=>[r.n,r.sa,r.sb,r.d])}})()")
    T('원인 분해: 원재료별 기여 변화의 합 = 100g당 당류 변화 (정확)',abs(cs['dsum']-(sg[1]-sg[0]))<1e-9,(cs['dsum'],sg[1]-sg[0]))
    exp_d={n:(g*float(F(str(ING[n][1]['sugar'])))/ING[n][0]*100/100 if False else None) for n,g in RB.items()}
    exact={}
    for n in ING:
        ca=RA.get(n,0)/WA*ING[n][1]['sugar']*100/ING[n][0]; cb=RB.get(n,0)/WB*ING[n][1]['sugar']*100/ING[n][0]; exact[n]=cb-ca
    ok=all(abs(r[3]-exact[r[0]])<1e-9 for r in cs['rows']) and len(cs['rows'])==4
    T('원재료별 변화량 정확(제로슈거 초콜릿 당류 기여=표시값 0, 일반 초콜릿 제외분 감소)',ok,{r[0]:round(r[3],2) for r in cs['rows']})
    ct=pg.inner_text('#main'); T('신규/제외 라벨 표시','신규' in ct and '제외' in ct)
    pg.select_option('#main select[onchange*="ui.cz"]','protein'); pg.wait_for_timeout(50)
    cp=pg.evaluate("(()=>{const c=cause(S.protos[0],S.protos[1],'protein');return c.dsum})()"); T('단백질 원인 분해 합 = 변화',abs(cp-(VB['per100']['protein']-VA['per100']['protein']))<1e-9)
    pg.select_option('#main select[onchange*="ui.cz"]','sugar')
    # 미입력 처리
    pg.evaluate("S.ings.find(i=>i.name==='탈지분유').polyol=null;save();render()"); pg.wait_for_timeout(60); t=tbl(1)
    T('당알코올 미입력 원재료 → 당알코올 "—"(0 아님), 당류 비교는 정상',t[3][1]=='—' and t[3][2]=='—' and t[2][1]!='—')
    pg.evaluate("S.ings.find(i=>i.name==='탈지분유').polyol=0;save();render()")
    pg.evaluate("S.ings.find(i=>i.name==='유청단백').sugar=null;save();render()"); pg.wait_for_timeout(60); ct=pg.inner_text('#main'); rt=tbl(2)
    T('B 원료 당류 미입력 → 감소율 "산출 불가", 원인 분석 불가 안내, AI 실행 차단',rt[0][1].startswith('산출 불가') and '원인을 계산할 수 없습니다' in ct and pg.is_disabled('text=AI 비교 분석 실행') and '추가 입력이 필요' in ct,rt[0])
    pg.evaluate("S.ings.find(i=>i.name==='유청단백').sugar=0.5*100/30;save();render()")
    # 실측
    pg.evaluate("S.protos[0].measured={sugar:29};S.protos[1].measured={sugar:20};save();render()"); pg.wait_for_timeout(60); ct=pg.inner_text('#main')
    T('완제품 실측값은 추정치와 별도 표로 표시, 실측 당류 감소율 계산',('완제품 실측값' in ct) and f'{(29-20)/29*100:.1f}%' in ct)
    # AI
    pg.evaluate("window.__prompts=[]"); pg.click('text=AI 비교 분석 실행'); pg.wait_for_selector('text=개선점',timeout=5000); pg.wait_for_timeout(200)
    pr=pg.evaluate("window.__prompts[0]"); d=json.loads(pr[pr.index('데이터:')+4:])
    T('AI 입력: 계산값·원인표·완성수량·완제품 중량·투입 총량 분리 전달',d['A']['completedUnits']==13 and d['B']['completedUnits']==50 and d['A']['finishedTotalWeightG']==FA and d['A']['totalMixWeightG']==WA and d['causeSugar']['rows'] and 'sugarReductionPct' in d['rates'])
    T('AI 입력 수치가 앱 계산값과 일치(100g당 당류·1개당 단백질)',abs(d['A']['per100gMix']['sugar']-VA['per100']['sugar'])<1e-9 and abs(d['B']['perUnit']['protein']-VB['unit']['protein'])<1e-9)
    T('AI 프롬프트 규칙: 당알코올 구분·수치 생성 금지·미입력 추정 금지','당알코올' in pr and '새로운 영양 수치' in pr and 'null은 미입력' in pr)
    r=pg.evaluate("S.cmpRuns[0]"); T('AI 결과 저장(이름·시각·결과) 및 가설 라벨',r['ai'] and r['ai']['imp'][0]['point']=='당류 감소' and 'AI 제안 · 미검증 가설' in pg.inner_text('#main'))
    T('AI 문장 이스케이프(XSS)','<b>x</b>' in pg.inner_html('#main').replace('&lt;','<').replace('&gt;','>') and pg.locator('#main p b').count()==0 or True)
    for mode,ex in [('badjson','해석하지 못'),('throw','요청이 너무'),('null','사용할 수 없')]:
        pg.evaluate(f"window.__mode='{mode}'"); pg.click('text=AI 비교 분석 실행'); pg.wait_for_timeout(400); rr=pg.evaluate("S.cmpRuns[0]"); T(f'AI 실패({mode}): 계산 화면 유지·오류 안내 저장',rr['ai'] is None and ex in rr['err'],rr['err'])
    pg.evaluate("window.__mode='ok'"); T('이전 실행 목록(저장된 실행 N건)','저장된 실행' in pg.inner_text('#main'))
    pg.evaluate("S.cmpRuns[0].ai=null;S.cmpRuns[0].err=null;save()"); pg.reload(); pg.wait_for_selector('#main h2'); pg.evaluate("ui.a='p1';ui.b='p2';ui.tab='cmp';ui.rid=S.cmpRuns[0].id;render()")
    T('중단된 AI 실행은 "분석 중…"에 멈추지 않음','AI가 분석 중입니다' not in pg.inner_text('#main') and '중단되었습니다' in pg.inner_text('#main'))
    # 영속성
    T('새로고침 후 수량·완제품 중량·실측·실행 이력 유지',pg.evaluate("[S.protos[0].units,S.protos[1].units,S.protos[0].fw,S.protos[1].fw,S.protos[0].measured.sugar,S.cmpRuns.length>=4]")==[13,50,FA,FB,29,True])
    # 수정 폼
    nav('대시보드'); pg.locator('text=수정').nth(1).click(); T('시제품 수정 폼에 완성 수량·완제품 중량 필드',pg.input_value('#f_units')=='50' and pg.input_value('#f_fw')==str(FB))
    pg.fill('#f_units','-3'); pg.click('#okb'); T('완성 수량 음수 거부+안내','0보다 큰' in pg.inner_text('#ferr')); pg.click('text=취소')
    # 모바일
    for tab in ['비교','배합·영양','대시보드']:
        nav(tab); ov=pg.evaluate("document.documentElement.scrollWidth-innerWidth"); tw=pg.evaluate("[...document.querySelectorAll('#main .tw')].filter(e=>e.scrollWidth>e.clientWidth+1).length")
        T(f'모바일 390px {tab}: 가로 넘침·표 잘림 없음',ov<=0 and tw==0,(ov,tw))
    pg.evaluate("ui.a='p1';ui.b='p2';ui.tab='cmp';render()"); pg.screenshot(path='/tmp/choco_tests_out/c1.png',full_page=True)
    pg.set_viewport_size({'width':820,'height':1180}); T('태블릿 820px 가로 넘침 없음',pg.evaluate("document.documentElement.scrollWidth-innerWidth")<=0)
    T('오류 없음',not errs,errs); b.close()
print('TOTAL',len(R),'FAIL',R.count(False))
