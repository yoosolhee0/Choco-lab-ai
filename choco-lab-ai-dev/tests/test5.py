import os; os.makedirs("/tmp/choco_tests_out",exist_ok=True)
import json, re
from playwright.sync_api import sync_playwright
NEW=__import__('os').environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai.html')
OLD=__import__('os').environ.get('LEGACY_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/golden/legacy-app.pre-reliability.html')
R=[]
def T(n,ok,d=''):
    R.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:230] if d else ''))
MOCK='''
window.__mode='ok';window.__prompts=[];
window.claude={use:async(n)=>{if(n!=='sample')return null;return async(prompt)=>{window.__prompts.push(prompt);
 if(prompt.includes('비교 분석하세요'))return {text:JSON.stringify({summary:'s',improvements:[],causes:[],limits:[],research:[],nextHypotheses:[],needs:[]})};
 return {text:JSON.stringify({nutritionStrengths:[],nutritionWeaknesses:[],recipeObservations:[],sensorySummary:'',priorities:[],candidates:[{name:'동일배합',hypothesis:'h',changes:[],expectedPros:[],expectedCons:[],verify:''}],newIngredientIdeas:[],needs:[]})};}}};
'''
SEED="""(()=>{const I=(id,n,o)=>Object.assign({id,name:n,basis:'measured',base:100,kcal:400,carb:50,sugar:20,polyol:0,protein:10,fat:15,satfat:6,sodium:100,fiber:3},o||{});
S.ings=[I('a','초콜릿A',{sugar:40,carb:55}),I('b','분유B',{sugar:50,carb:52,protein:35,fat:1,satfat:.6,kcal:360,sodium:400,fiber:0}),I('c','단백질C',{sugar:1,carb:2,protein:80,fat:3,satfat:1,kcal:380,sodium:900,fiber:0})];
const P=(id,n,r,rd)=>({id,name:n,round:rd,date:'',memo:'',recipe:r,measured:{},evals:[],units:rd===1?13:50,fw:null});
S.protos=[P('p1','1차',[{id:'a',g:90},{id:'b',g:100}],1),P('p2','2차',[{id:'a',g:60},{id:'b',g:60},{id:'c',g:50}],2)];S.analyses=[];S.cmpRuns=[];S.targets={};S.sensCfg={};S.meta={};save();render()})()"""
def per_sugar(rec,ing):  # 독립 계산: 100g당 당류
    w=sum(g for _,g in rec); return sum(g*ing[i]/100 for i,g in rec)/w*100
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True); ctx.add_init_script(MOCK)
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    nav=lambda t:(pg.click(f'nav button:text-is("{t}")'),pg.wait_for_timeout(60))
    st=lambda:pg.evaluate("localStorage.getItem('chocolab_v1')")
    # ============ [기존 데이터 보존] 변경 전 앱으로 만든 실제 저장 형식 ============
    po=ctx.new_page(); po.goto(OLD); po.wait_for_selector('#main h2')
    po.evaluate(SEED.replace("S.meta={};",""))
    po.evaluate("ui.pid='p1';saveSnap();S.protos[0].evals=[{id:'e1',label:'1차 패널',n:10,type:'avg',s:{sweet:5,dry:3,crisp:4,sticky:0,intent:4}}];S.protos[0].measured={sugar:33};save()")
    po.evaluate("ui.pid='p1';ui.tab='ai';render()"); po.click('text=분석 실행'); po.wait_for_selector('text=② AI',timeout=5000); po.wait_for_timeout(300)
    old_raw=po.evaluate("localStorage.getItem('chocolab_v1')"); old=json.loads(old_raw)
    old_calc=po.evaluate("S.protos.map(p=>{const x=pinfo(p);return [x.per100,x.unit,x.total]})")
    T('(준비) 변경 전 앱 형식 데이터: 확정본에 원재료 값 없음, 분석 1건 저장','ings' not in old['protos'][0]['snap'] and len(old['analyses'])==1)
    po.close()
    pg.goto(NEW); pg.wait_for_selector('#main h2'); pg.evaluate("raw=>localStorage.setItem('chocolab_v1',raw)",old_raw); pg.reload(); pg.wait_for_selector('#main h2')
    new=pg.evaluate("S")
    same=all(json.dumps(new['ings'],sort_keys=True)==json.dumps(old['ings'],sort_keys=True) for _ in [0]) and json.dumps(new['analyses'],sort_keys=True)==json.dumps(old['analyses'],sort_keys=True)
    prot_same=all(all(json.dumps(new['protos'][i].get(k),sort_keys=True)==json.dumps(old['protos'][i].get(k),sort_keys=True) for k in old['protos'][i]) for i in range(2))
    T('기존 데이터 보존: 원재료·분석 기록·시제품 모든 기존 필드가 변경 없이 로드',same and prot_same)
    new_calc=pg.evaluate("S.protos.map(p=>{const x=pinfo(p);return [x.per100,x.unit,x.total]})")
    T('기존 계산 결과 불변: 변경 전/후 앱의 100g당·1개당·총량이 완전히 동일',json.dumps(old_calc,sort_keys=True)==json.dumps(new_calc,sort_keys=True))
    T('기존 저장 기록(원재료 값 없음)은 그대로 유지, 확정본 없음 표시·재저장 안내',pg.evaluate("S.protos[0].snap.ings===undefined") and '확정본 없음' in pg.inner_text('#main'))
    pg.evaluate("ui.pid='p1';ui.tab='recipe';render()"); pg.wait_for_timeout(80); T('이전 방식 저장 기록 안내 문구','당시 원재료 값이 없습니다' in pg.inner_text('#snap'))
    # ============ 1. 중복 원재료 원인 분해 ============
    pg.evaluate(SEED)
    pg.evaluate("S.protos[0].recipe=[{id:'a',g:50},{id:'a',g:40},{id:'b',g:100}];S.protos[1].recipe=[{id:'a',g:30},{id:'a',g:30},{id:'b',g:60},{id:'c',g:50},{id:'c',g:10}];save()")
    ok=True;det=[]
    for k in ['sugar','protein','kcal','carb','fat']:
        r=pg.evaluate(f"(()=>{{const A=S.protos[0],B=S.protos[1],c=cause(A,B,'{k}'),a=pinfo(A).per100['{k}'],b=pinfo(B).per100['{k}'];return {{ds:c.dsum,d:b-a,ca:c.ca,cb:c.cb,a,b,n:c.rows.length}}}})()")
        if abs(r['ds']-r['d'])>1e-9 or abs(r['ca']-r['a'])>1e-9 or abs(r['cb']-r['b'])>1e-9 or r['n']!=3: ok=False;det.append((k,r))
    T('중복 원재료: 모든 성분에서 원인 분해 합 = 실제 100g당 변화, A·B 기여 합 = 각 100g당 값 (1e-9)',ok,det)
    rows=pg.evaluate("cause(S.protos[0],S.protos[1],'sugar').rows.map(r=>[r.n,r.sa,r.sb])")
    T('중복 원재료는 한 행으로 합산(초콜릿A 90→60g 비율)',len([r for r in rows if r[0]=='초콜릿A'])==1 and abs([r for r in rows if r[0]=='초콜릿A'][0][1]-90/190*100)<1e-9,rows)
    pg.evaluate("ui.a='p1';ui.b='p2';ui.tab='cmp';render()"); pg.wait_for_timeout(80)
    T('비교 화면 원인표에도 중복 합산 반영(합계 변화=표시 변화)',pg.locator('#main td:has-text("초콜릿A")').count()>=1)
    # ============ 2. 확정본(원재료 값 고정) ============
    pg.evaluate(SEED)
    ING0={'a':40,'b':50,'c':1}; fr1=per_sugar([('a',90),('b',100)],ING0)
    pg.evaluate("ui.pid='p1';ui.tab='recipe';render()"); pg.wait_for_timeout(80); pg.click('button:has-text("배합 저장")'); pg.wait_for_timeout(60)
    sn=pg.evaluate("S.protos[0].snap"); T('배합 저장: 사용한 원재료 값 전체를 확정본에 복사(v2)',sn['v']==2 and set(sn['ings'])=={'a','b'} and sn['ings']['a']['sugar']==40 and sn['ings']['b']['protein']==35)
    T('확정본은 원재료 객체의 깊은 복사(참조 공유 없음)',pg.evaluate("S.protos[0].snap.ings.a!==S.ings[0]"))
    # DB 수정 (UI): 초콜릿A 당류 40 → 20
    nav('원재료'); pg.click('.ing:has-text("초콜릿A") >> text=수정'); pg.fill('#f_sugar','20'); pg.click('#okb'); pg.wait_for_timeout(60)
    T('(조건) 원재료 DB 값이 실제로 수정됨',pg.evaluate("S.ings[0].sugar")==20)
    T('확정본의 원재료 값은 DB 수정 후에도 불변(당류 40)',pg.evaluate("S.protos[0].snap.ings.a.sugar")==40)
    live1=per_sugar([('a',90),('b',100)],{'a':20,'b':50,'c':1})
    r=pg.evaluate("[pinfo(effP(S.protos[0])).per100.sugar,pinfo(S.protos[0]).per100.sugar]")
    T('확정본 기준 계산은 저장 당시 값 유지, 작업본 계산은 수정값 반영 (독립 계산 일치)',abs(r[0]-fr1)<1e-9 and abs(r[1]-live1)<1e-9 and abs(r[0]-r[1])>1,(r,fr1,live1))
    pg.evaluate("ui.a='p1';ui.b='p2';ui.tab='cmp';ui.src=undefined;render()"); pg.wait_for_timeout(80)
    t=pg.evaluate("[...document.querySelectorAll('#main table')[1].querySelectorAll('tr')].map(r=>[...r.children].map(c=>c.innerText.trim()))")
    rowS=[x for x in t if x[0].startswith('당류')][0]
    T('비교 탭: 1차(확정본) 값 불변, 2차(확정본 없음)는 현재 값 사용',abs(float(rowS[1])-round(fr1,1))<=0.0501,rowS)
    T('비교 탭: 계산 기준 안내(확정본 / 확정본 없음) 표시','확정본 (' in pg.inner_text('#main') and '확정본 없음' in pg.inner_text('#main'))
    pg.select_option('#main select[onchange*="ui.src"]','live'); pg.wait_for_timeout(60)
    t=pg.evaluate("[...document.querySelectorAll('#main table')[1].querySelectorAll('tr')].map(r=>[...r.children].map(c=>c.innerText.trim()))"); rowS=[x for x in t if x[0].startswith('당류')][0]
    T('작업본 기준으로 전환하면 수정된 값(당류 반영)으로 계산',abs(float(rowS[1])-round(live1,1))<=0.0501,rowS); pg.select_option('#main select[onchange*="ui.src"]','snap')
    nav('대시보드'); T('대시보드: 확정본 값 유지·태그 표시', ('확정본 있음' in pg.inner_text('#main')) and f'{fr1:.1f}' in pg.inner_text('#main') and f'{live1:.1f}' not in pg.inner_text('#main'))
    # AI 분석이 확정본 기준인지
    pg.evaluate("window.__prompts=[];ui.pid='p1';ui.tab='ai';render()"); pg.click('text=분석 실행'); pg.wait_for_selector('text=② AI',timeout=5000); pg.wait_for_timeout(300)
    pr=pg.evaluate("window.__prompts[0]"); d=json.loads(pr[pr.index('데이터:')+4:]); a=pg.evaluate("S.analyses[0]")
    T('AI 분석 입력·저장 결과 모두 확정본 기준(당류)',abs(d['calculatedPer100g']['sugar']-fr1)<1e-9 and abs(a['per']['sugar']-fr1)<1e-9)
    T('AI 후보 비교 기준도 확정본과 일관(변경 없는 후보 = 기존 값)',abs(a['ai']['cands'][0]['per']['sugar']-fr1)<1e-9,a['ai']['cands'][0]['per']['sugar'])
    # 이후 DB 재수정해도 저장된 분석 불변
    pg.evaluate("S.ings[1].sugar=10;save()"); T('저장된 분석 결과는 이후 DB 수정에도 불변',abs(pg.evaluate("S.analyses[0].per.sugar")-fr1)<1e-9)
    pg.evaluate("S.ings[1].sugar=50;save()")
    pg.evaluate("ui.pid='p1';ui.tab='recipe';render()"); pg.wait_for_timeout(80); T('작업본(배합 탭)은 수정값 반영 + 저장 후 변경 항목 안내',('초콜릿A' in pg.inner_text('#snap')) and '확정본은 저장 당시 값' in pg.inner_text('#snap'))
    pg.click('button:has-text("배합 저장")'); pg.wait_for_timeout(60); T('다시 저장하면 현재 값으로 재확정되고 변경 안내 해소',pg.evaluate("S.protos[0].snap.ings.a.sugar")==20 and '확정본은 저장 당시 값' not in pg.inner_text('#snap'))
    pg.reload(); pg.wait_for_selector('#main h2'); T('새로고침 후 확정본(원재료 값 포함) 유지',pg.evaluate("S.protos[0].snap.ings.a.sugar")==20)
    # ============ 3. 원재료 삭제 보호 ============
    pg.evaluate(SEED); pg.evaluate("S.protos[1].name='<b>X</b>2차';save();render()")
    nav('원재료'); pg.click('.ing:has-text("초콜릿A") >> text=수정'); pg.click('#delb'); pg.wait_for_timeout(60)
    mt=pg.inner_text('#modal'); T('사용 중 원재료 삭제 차단: 사용 시제품 목록 안내',('삭제할 수 없습니다' in mt) and '1차' in mt and '2차' in mt)
    T('차단 모달에 삭제 확인 버튼 없음, 이름 이스케이프(XSS)',pg.locator('#modal #okb').count()==0 and pg.locator('#modal b').count()==0)
    pg.click('#modal >> text=취소'); T('차단 후 원재료·배합 불변',pg.evaluate("S.ings.length")==3 and pg.evaluate("S.protos[0].recipe.length")==2)
    # 확정본에만 사용: 경고 후 삭제 허용, 과거 결과 불변
    pg.evaluate("S.protos[1].name='2차';ui.pid='p2';ui.tab='recipe';render()"); pg.click('button:has-text("배합 저장")'); pg.wait_for_timeout(60)
    before=pg.evaluate("pinfo(effP(S.protos[1])).per100")
    pg.evaluate("S.protos.forEach(p=>p.recipe=p.recipe.filter(r=>r.id!=='c'));save()")
    nav('원재료'); pg.click('.ing:has-text("단백질C") >> text=수정'); pg.click('#delb'); pg.wait_for_timeout(60)
    T('작업 배합에서 빠졌고 확정본에만 있는 원재료는 경고 후 삭제 가능(과거 값 보관 안내)','확정본에는 당시 값' in pg.inner_text('#modal') and pg.locator('#modal #okb').count()==1); pg.click('#okb'); pg.wait_for_timeout(60)
    after=pg.evaluate("pinfo(effP(S.protos[1])).per100")
    T('삭제 후에도 2차 확정본 계산 결과 불변(단백질 포함 전 성분)',json.dumps(before,sort_keys=True)==json.dumps(after,sort_keys=True) and pg.evaluate("S.ings.length")==2,'c' in [i['id'] for i in pg.evaluate("S.ings")])
    # ============ 5. 입력값 경고 ============
    def add(vals,base=100,name='검증',twice=False):
        nav('원재료'); pg.click('text=+ 원재료 등록'); pg.fill('#f_name',name); pg.fill('#f_base',str(base))
        for k in ['kcal','carb','sugar','polyol','protein','fat','satfat','sodium','fiber']: pg.fill('#f_'+k,str(vals[k]) if k in vals else '')
        pg.click('#okb'); pg.wait_for_timeout(50)
    def tryw(vals,base=100):
        n0=pg.evaluate("S.ings.length"); add(vals,base)
        warned=pg.locator('#modal #ferr').count()>0 and '값 확인 필요' in pg.inner_text('#ferr'); saved1=pg.evaluate("S.ings.length")>n0; msg=pg.inner_text('#ferr') if warned else ''
        if warned: pg.click('#okb'); pg.wait_for_timeout(50)
        return warned,saved1,pg.evaluate("S.ings.length")>n0,msg
    w,s1,s2,m=tryw(dict(kcal=300,carb=5,sugar=10,protein=5,fat=2)); T('당류>탄수화물: 첫 저장 시 경고·미저장, 재확인 시 저장',w and not s1 and s2 and '당류가 탄수화물보다 큼' in m,m)
    w,s1,s2,m=tryw(dict(kcal=300,carb=30,protein=5,fat=3,satfat=9)); T('포화지방>지방 경고',w and not s1 and s2 and '포화지방이 지방보다 큼' in m,m)
    w,s1,s2,m=tryw(dict(carb=60,protein=40,fat=30)); T('탄수+단백+지방 합 100g 초과 경고',w and '100g당 100g 초과' in m,m)
    w,s1,s2,m=tryw(dict(kcal=1000)); T('열량 900kcal 초과 경고',w and '900kcal' in m,m)
    w,s1,s2,m=tryw(dict(kcal=50,carb=10,protein=10,fat=30)); T('열량 vs 4·4·9 계산 25% 이상 차이 경고',w and '4·4·9' in m,m)
    w,s1,s2,m=tryw(dict(carb=10,fiber=15)); T('식이섬유>탄수화물 경고',w and '식이섬유가 탄수화물보다 큼' in m,m)
    w,s1,s2,m=tryw(dict(carb=10,sugar=6,polyol=6)); T('당류+당알코올>탄수화물 경고(당류 단독은 정상)',w and '당알코올' in m and '당류가 탄수화물보다 큼' not in m,m)
    w,s1,s2,m=tryw(dict(sodium=40000)); T('나트륨 과대 경고',w and '나트륨' in m,m)
    w,s1,s2,m=tryw(dict(kcal=400,carb=55,sugar=40,protein=10,fat=15,satfat=6,sodium=100,fiber=3),100); T('정상 값은 경고 없이 한 번에 저장',(not w) and s1,m)
    w,s1,s2,m=tryw(dict(carb=5,sugar=5.9)); T('라벨 반올림 허용치(±1g) 이내는 경고 없음',(not w) and s1,m)
    w,s1,s2,m=tryw(dict(carb=5,sugar=6.5)); T('허용치 초과 시 경고',w,m)
    w,s1,s2,m=tryw(dict(kcal=160,carb=17,sugar=15,protein=2,fat=9.5),30); T('기준량 30g 값도 100g 환산 후 판정(정상)',(not w) and s1,m)
    w,s1,s2,m=tryw(dict(carb=4,sugar=5.5),30); T('기준량 30g: 허용치(100/30g) 초과 시 경고',w and '당류가 탄수화물보다 큼' in m,m)
    # 수정 후 다른 위반 → 다시 경고
    nav('원재료'); pg.click('text=+ 원재료 등록'); pg.fill('#f_name','재경고'); pg.fill('#f_carb','5'); pg.fill('#f_sugar','10'); pg.click('#okb'); first=pg.inner_text('#ferr'); pg.fill('#f_fat','3'); pg.fill('#f_satfat','9'); pg.click('#okb')
    T('경고 확인 후 값을 바꾸면 새 경고가 다시 표시(자동 통과 안 됨)',pg.locator('#modal.on').count()==1 and '포화지방이 지방보다 큼' in pg.inner_text('#ferr')); pg.click('#okb'); pg.wait_for_timeout(50)
    # 기존(이전) 데이터는 수정 없이 목록에서 경고 표시, 값은 변경되지 않음
    pg.evaluate("S.ings.push({id:'legacy1',name:'기존위반',basis:'estimated',kcal:300,carb:5,sugar:9,polyol:null,protein:5,fat:2,satfat:1,sodium:10,fiber:0});save();render()")
    nav('원재료'); card=pg.locator('.ing:has-text("기존위반")').inner_text()
    T('기존에 저장된 비정상 값도 수정 없이 목록에서 경고, 값 불변','값 확인 필요' in card and pg.evaluate("S.ings.find(i=>i.id==='legacy1').sugar")==9)
    pg.evaluate("S.protos[0].recipe=[{id:'legacy1',g:50},{id:'a',g:50}];save();ui.pid='p1';ui.tab='recipe';render()"); pg.wait_for_timeout(80)
    T('배합 탭: 사용 중 원재료의 값 확인 경고 박스','값 확인이 필요한 원재료' in pg.inner_text('#ires') and '기존위반' in pg.inner_text('#ires'))
    exp_c=(0.5*9+0.5*40)  # 경고 있어도 계산 방식 불변: 100g 배합 기준 당류
    T('경고가 있어도 계산 결과는 기존 공식 그대로(독립 계산 일치)',abs(pg.evaluate("pinfo(S.protos[0]).per100.sugar")-exp_c)<1e-9,exp_c)
    # ============ 4. 백업 ============
    pg.evaluate(SEED); pg.evaluate("ui.pid='p1';ui.tab='recipe';render()"); pg.click('button:has-text("배합 저장")'); nav('대시보드')
    T('내보낸 적 없음: 대시보드 백업 권장 안내','아직 내보낸 적이 없습니다' in pg.inner_text('#main'))
    pg.click('button:text-is("내보내기")'); txt=pg.input_value('#f_d'); o=json.loads(txt); pg.click('text=취소')
    T('내보내기: 앱·스키마·시각·건수·체크섬·데이터 포함',o['app']=='CHOCO-LAB-AI' and o['schema']==2 and 'T' in o['exportedAt'] and o['counts']['protos']==2 and o['counts']['ings']==3 and bool(o['checksum']))
    T('내보낸 데이터에 확정본(원재료 값)·분석 기록 포함',o['data']['protos'][0]['snap']['ings']['a']['sugar']==40)
    T('체크섬이 데이터와 일치(앱 내부 해시로 재계산)',pg.evaluate("t=>{const o=JSON.parse(t);return hsh(JSON.stringify(o.data))===o.checksum}",txt))
    nav('대시보드'); T('내보낸 뒤 마지막 내보내기 시각 표시·경고 해소','마지막 내보내기:' in pg.inner_text('#main') and '아직 내보낸 적이 없습니다' not in pg.inner_text('#main'))
    pg.evaluate("S.meta.lastExportAt=new Date(Date.now()-9*864e5).toISOString();save();render()"); T('7일 초과 시 재백업 권장','9일 전' in pg.inner_text('#main'))
    base_raw=st()
    def imp_try(text):
        pg.click('button:text-is("가져오기")'); pg.fill('#f_d',text); pg.click('#okb'); pg.wait_for_timeout(120)
        return pg.inner_text('#modal'), pg.locator('#ferr').count()>0
    bad=json.loads(txt); bad['data']['ings'][0]['sugar']=99
    m,err=imp_try(json.dumps(bad)); T('체크섬 불일치(내용 변조) 거부·데이터 불변','체크섬' in m and err and st()==base_raw); pg.click('#modal >> text=취소')
    m,err=imp_try(txt[:len(txt)//2]); T('일부만 복사(잘린 JSON) 거부·데이터 불변',err and '읽을 수 없습니다' in m and st()==base_raw); pg.click('#modal >> text=취소')
    def mk(mut):
        d=json.loads(json.dumps(o['data'])); mut(d); return json.dumps(d)
    for name,mut,key in [('관능 점수 범위(9)',lambda d:d['protos'][0].__setitem__('evals',[{'id':'e','n':3,'type':'avg','s':{'sweet':9,'dry':1,'crisp':1,'sticky':1,'intent':1}}]),'점수'),('원재료 음수',lambda d:d['ings'][0].__setitem__('sugar',-3),'음수'),('id 중복',lambda d:d['ings'].append(dict(d['ings'][0])),'중복'),('시제품 없음',lambda d:d.__setitem__('protos',[]),'시제품'),('배합 행 형식',lambda d:d['protos'][0]['recipe'].append({'g':5}),'배합 행')]:
        m,err=imp_try(mk(mut)); T(f'구조 검증 거부: {name} → 사유 표시·데이터 불변',err and key in m and st()==base_raw,m[:90]); pg.click('#modal >> text=취소')
    # 병합: 현재 유지 + 새 항목만 추가, 충돌은 현재 값 유지
    other=json.loads(json.dumps(o['data'])); other['ings'][0]['sugar']=77; other['ings'].append({'id':'zz','name':'신규원재료','basis':'estimated','kcal':100,'carb':10,'sugar':2,'polyol':None,'protein':1,'fat':1,'satfat':0,'sodium':5,'fiber':0})
    other['protos'].append({'id':'p9','name':'3차','round':3,'date':'','memo':'','recipe':[{'id':'zz','g':10}],'measured':{},'evals':[],'units':None,'fw':None})
    other['analyses']=[{'id':'an1','pid':'p9','pname':'3차','at':'2026-01-01T00:00:00Z','per':{},'sens':{'n':0,'s':{}},'recipe':[],'contrib':{},'miss':[],'ai':None,'err':'x'}]
    m,err=imp_try(json.dumps(other)); T('가져오기 전 검사: 건수 비교·충돌 경고 표시(데이터 아직 불변)','가져오기 확인' in m and '같은 id인데 내용이 다른 항목 1건' in m and st()==base_raw,m[:200].replace('\n',' '))
    pg.click('#okb'); pg.wait_for_timeout(100)  # 기본 = 병합
    S2=pg.evaluate("S"); T('병합: 기존 항목·값 그대로 유지(충돌은 현재 값), 새 시제품·원재료·분석만 추가',S2['ings'][0]['sugar']==40 and any(i['id']=='zz' for i in S2['ings']) and len(S2['protos'])==3 and len(S2['analyses'])==1 and S2['protos'][0]['snap']['ings']['a']['sugar']==40)
    prev=pg.evaluate("localStorage.getItem('chocolab_v1_prev')"); T('가져오기 직전 상태 자동 백업 저장(병합 전 데이터와 동일)',json.loads(prev)['protos'][0]['id']=='p1' and len(json.loads(prev)['protos'])==2 and len(json.loads(prev)['ings'])==3)
    nav('대시보드'); T('복구 버튼(가져오기 직전 상태) 표시','가져오기 직전 상태' in pg.inner_text('#main'))
    pg.click('button:has-text("가져오기 직전 상태")'); pg.click('#okb'); pg.wait_for_timeout(100)
    S3=pg.evaluate("S"); T('복구: 병합 이전 데이터로 정확히 복원',len(S3['protos'])==2 and len(S3['ings'])==3 and not any(i['id']=='zz' for i in S3['ings']) and S3['ings'][0]['sugar']==40)
    # 교체
    m,err=imp_try(json.dumps(other)); pg.select_option('#f_mode','replace'); pg.click('#okb'); pg.wait_for_timeout(100)
    T('교체: 백업 데이터로 대체(충돌 값 77 반영)',pg.evaluate("S.ings[0].sugar")==77 and pg.evaluate("S.protos.length")==3)
    # 이전 형식(봉투 없는 raw) 호환
    pg.evaluate(SEED); legacy=pg.evaluate("JSON.stringify(S)")
    m,err=imp_try(legacy); T('이전 형식(봉투·체크섬 없음) 백업도 가져오기 가능(형식 표시)','이전 형식' in m and '가져오기 확인' in m); pg.click('#modal >> text=취소')
    # 자동 백업
    pg.evaluate(SEED); pg.evaluate("localStorage.removeItem('chocolab_v1_auto');localStorage.removeItem('chocolab_v1_autoAt')"); pg.reload(); pg.wait_for_selector('#main h2')
    a1=pg.evaluate("localStorage.getItem('chocolab_v1_auto')"); T('자동 백업: 세션 시작 시 기존 저장 데이터를 백업 키에 보관',a1 is not None and json.loads(a1)['protos'][0]['id']=='p1')
    pg.evaluate("S.protos[0].name='변경됨';save()"); pg.reload(); pg.wait_for_selector('#main h2'); a2=pg.evaluate("localStorage.getItem('chocolab_v1_auto')")
    T('6시간 이내 재시작 시 자동 백업 덮어쓰지 않음',a2==a1)
    pg.evaluate("localStorage.setItem('chocolab_v1_autoAt',String(Date.now()-7*36e5))"); pg.reload(); pg.wait_for_selector('#main h2'); a3=pg.evaluate("localStorage.getItem('chocolab_v1_auto')")
    T('6시간 경과 후 재시작 시 최신 상태로 갱신',json.loads(a3)['protos'][0]['name']=='변경됨')
    # 손상된 저장 데이터 보호
    pg.evaluate("localStorage.setItem('chocolab_v1','{\"ings\":[BROKEN')"); pg.reload(); pg.wait_for_selector('#main h2')
    T('손상된 저장 데이터: 원본을 별도 키에 보존하고 안내 배너 표시(저장 차단 오해 없음)',pg.evaluate("localStorage.getItem('chocolab_v1_corrupt')")=='{"ings":[BROKEN' and '읽지 못해' in pg.inner_text('#main') and '저장이 차단' not in pg.inner_text('#main'))
    pg.evaluate("S.ings.push({id:'n1',name:'새',basis:'estimated',kcal:1,carb:1,sugar:0,polyol:null,protein:1,fat:0,satfat:0,sodium:0,fiber:0});save()")
    T('이후 정상 저장이 일어나도 손상 원본은 유지',pg.evaluate("localStorage.getItem('chocolab_v1_corrupt')")=='{"ings":[BROKEN')
    nav('대시보드'); pg.click('button:has-text("읽지 못한 원본")'); T('손상 원본 보기 화면',pg.input_value('#f_d')=='{"ings":[BROKEN'); pg.click('text=취소')
    # 모바일/태블릿
    pg.evaluate(SEED); pg.evaluate("S.ings[0].sugar=90;S.ings[0].carb=10;save()"); pg.evaluate("localStorage.setItem('chocolab_v1_prev',localStorage.getItem('chocolab_v1'));localStorage.setItem('chocolab_v1_prevAt',String(Date.now()))")
    for tab in ['대시보드','원재료','배합·영양']:
        nav(tab); ov=pg.evaluate("document.documentElement.scrollWidth-innerWidth"); tw=pg.evaluate("[...document.querySelectorAll('#main .tw')].filter(e=>e.scrollWidth>e.clientWidth+1).length"); T(f'모바일 390px {tab}: 가로 넘침 없음(경고·복구 UI 포함)',ov<=0 and tw==0,(ov,tw))
    nav('대시보드'); pg.screenshot(path='/tmp/choco_tests_out/d1.png',full_page=True)
    pg.click('button:text-is("가져오기")'); pg.fill('#f_d',txt); pg.click('#okb'); pg.wait_for_timeout(120); ovm=pg.evaluate("(()=>{const s=document.querySelector('.sheet');return s.scrollWidth-s.clientWidth})()"); T('가져오기 확인 모달 모바일 가로 넘침 없음',ovm<=0,ovm); pg.screenshot(path='/tmp/choco_tests_out/m1.png'); pg.click('#modal >> text=취소')
    pg.set_viewport_size({'width':820,'height':1180}); T('태블릿 820px 가로 넘침 없음',pg.evaluate("document.documentElement.scrollWidth-innerWidth")<=0)
    T('콘솔/페이지 오류 없음',not errs,errs); b.close()
print('TOTAL',len(R),'FAIL',R.count(False))
