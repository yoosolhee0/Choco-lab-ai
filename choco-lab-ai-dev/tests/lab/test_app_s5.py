"""CHOCO SCAN 5단계: 식약처 CSV 가져오기(출처·수집일·기준량 보존, 중복 방지). 모든 데이터는 [가상] — 시험용으로 만든 가짜 제품·가짜 숫자이며 실제 식약처 값이 아님.
형식(열 이름)만 data.go.kr 표준데이터 목록과 같게 맞춤."""
import json,os,sys,time,csv,io,tempfile
from playwright.sync_api import sync_playwright
URL=os.environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-app/index.html')
res=[]
def T(n,ok,d=''):
    res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:600] if (d and not ok) else ''))
HEAD=['식품코드','식품명','데이터구분코드','데이터구분명','식품기원코드','식품기원명','식품대분류코드','식품대분류명','대표식품코드','대표식품명','식품중분류코드','식품중분류명','식품소분류코드','식품소분류명','식품세분류코드','식품세분류명','영양성분함량 기준량','에너지(kcal)','수분(g)','단백질(g)','지방(g)','회분(g)','탄수화물(g)','당류(g)','식이섬유(g)','칼슘(mg)','철(mg)','인(mg)','칼륨(mg)','나트륨(mg)','비타민 A(μg RAE)','레티놀(μg)','베타카로틴(μg)','티아민(mg)','리보플라빈(mg)','니아신(mg)','비타민 C(mg)','비타민 D(μg)','콜레스테롤(mg)','포화지방산(g)','트랜스지방산(g)','출처코드','출처명','1회 섭취참고량','식품중량','품목제조보고번호','제조사명','수입업체명','유통업체명','수입여부','원산지국코드','원산지국명','데이터생성방법코드','데이터생성방법명','데이터생성일자']
def row(code,name,basis,kcal,pro,fat,carb,sug,sod,ref='',wt='',rep='',maker='',imp='',impyn='N',ctry='대한민국',date='2024-12-31',c3='초콜릿류',c1='과자류'):
    d={h:'' for h in HEAD}
    d.update({'식품코드':code,'식품명':name,'식품대분류명':c1,'식품소분류명':c3,'영양성분함량 기준량':basis,'에너지(kcal)':kcal,'단백질(g)':pro,'지방(g)':fat,'탄수화물(g)':carb,'당류(g)':sug,'나트륨(mg)':sod,'출처명':'식약처','1회 섭취참고량':ref,'식품중량':wt,'품목제조보고번호':rep,'제조사명':maker,'수입업체명':imp,'수입여부':impyn,'원산지국명':ctry,'데이터생성일자':date})
    return [d[h] for h in HEAD]
ROWS=[row('D001','테스트초코볼A','100g','500','8','25','60','30','100','30g','90g','R001','가상제조1'),
 row('D002','테스트초코볼B','100g','480','7','22','62','','90','30','80','R002','가상제조1'),   # 당류 빈칸(→정보 없음), 참고량 숫자만
 row('D003','테스트초코음료','100mL','60','2','2','8','7','40','200mL','200','R003','가상제조2',c1='음료류',c3='초콜릿음료'),
 row('D004','테스트초코바','30g','150','2','8','18','12','30','','30','R004','가상제조2'),
 row('D005','테스트초코볼C','','500','8','25','60','30','100','','','R005','가상제조2'),
 row('D006','테스트과자','100g','450','6','20','65','20','200','30g','','R006','가상제조3',c3='과자',c1='과자류'),
 row('D001','테스트초코볼A','100g','500','8','25','60','30','100','30g','90g','R001','가상제조1'),   # 파일 안 중복
 row('D008','테스트코코아볼','100g','470','9','21','58','25','120','25g','75g','R008','가상제조3',c3='코코아가공품류'),
 row('D009','수입초코볼','100g','520','6','30','55','35','60','30g','100g','R009','','가상수입사','Y','벨기에'),
 row('D010','테스트초코볼이상','100g','900','1','1','10','9','0','30g','','R010','가상제조4'),
 row('D011','테스트초코볼D','100g','490','8','24','61','정보없음','-','30g','','R011','가상제조4')]
def mk(rows,enc='utf-8'):
    b=io.StringIO();w=csv.writer(b,lineterminator='\r\n');w.writerow(HEAD);[w.writerow(r) for r in rows]
    p=tempfile.mktemp(suffix='.csv');open(p,'wb').write(b.getvalue().encode(enc));return p
MOCK="""window.claude={use:async n=>{if(n==='downloads')return{save:async()=>{}};throw new Error('no cap')}};"""
def new(b,vp=(390,900)):
    ctx=b.new_context(viewport={'width':vp[0],'height':vp[1]});pg=ctx.new_page();pg.errs=[];pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e)));pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.add_init_script("window.__ls=[];['getItem','setItem'].forEach(m=>{const o=Storage.prototype[m];Storage.prototype[m]=function(...a){window.__ls.push(m);return o.apply(this,a)}});")
    pg.add_init_script(MOCK);pg.goto(URL);pg.wait_for_timeout(300);return ctx,pg
def an(pg,text,opt=None):
    return pg.evaluate("([t,o])=>{const R=mfdsAnalyze(t,o||{},products);return JSON.parse(JSON.stringify(R))}",[text,opt])
with sync_playwright() as p:
    b=p.chromium.launch()
    ctx,pg=new(b)
    txt=open(mk(ROWS),encoding='utf-8').read()
    R=an(pg,txt,{'collected':'2026-12-25','file':'t.csv'})
    st={i['name']+'|'+i['row'].__str__():i['status'] for i in R['items']}
    byname={}
    for i in R['items']: byname.setdefault(i['name'],[]).append(i['status'])
    T("[가상] 5-형식 인식: 식약처 표준데이터 열 이름(영양성분함량 기준량, 에너지(kcal) 등)을 읽음",R['ok'],R['msg'])
    T("[가상] 5-분류·이름 필터: 초콜릿 관련 10행만 검사(과자 1행 제외), 총 행 11",R['total']==11 and R['passed']==10,(R['total'],R['passed']))
    T("[가상] 5-기준량 mL → 제외(100g으로 바꾸지 않음), 기준량 빈칸 → 제외",byname['테스트초코음료']==['reject'] and byname['테스트초코볼C']==['reject'],byname)
    T("[가상] 5-파일 안 같은 식품코드 중복은 1건만 등록",byname['테스트초코볼A']==['new','dup'],byname['테스트초코볼A'])
    T("[가상] 5-신규 등록 대상 수 = 7 (A,B,바,코코아볼,수입,이상,D)",R['counts']['new']==7,R['counts'])
    P={i['name']:i['p'] for i in R['items'] if i['p'] and i['status']=='new'}
    a=P['테스트초코볼A']
    T("[가상] 5-100g 기준 제품: 기준=100g당, 1회 섭취참고량 30g은 환산용으로만 보관(servingKind=ref)",a['basis']=='per100' and a['serving_g']==30 and a['servingKind']=='ref',a)
    T("[가상] 5-출처·수집일·데이터 생성일·식품코드·보고번호·분류·원본 기준량 문구 보존",a['prov']['collectedAt']=='2026-12-25' and a['prov']['dataDate']=='2024-12-31' and a['prov']['foodCode']=='D001' and a['prov']['reportNo']=='R001' and a['prov']['basisRaw']=='100g' and a['prov']['category']=='과자류 > 초콜릿류' and a['source']=='식약처' and a['prov']['file']=='t.csv',a['prov'])
    T("[가상] 5-제품명·브랜드·제조사·제조국 구분 (브랜드는 파일에 없어 null, 제조국=원산지국명)",a['name']=='테스트초코볼A' and a['brand'] is None and a['maker']=='가상제조1' and a['country']=='대한민국',(a['brand'],a['maker'],a['country']))
    T("[가상] 5-수입 제품: 수입여부 Y, 수입업체, 원산지국 벨기에, 제조사 빈칸은 빈 값(수입업체로 바꾸지 않음)",P['수입초코볼']['imported']=='Y' and P['수입초코볼']['importer']=='가상수입사' and P['수입초코볼']['country']=='벨기에' and P['수입초코볼']['maker']=='',P['수입초코볼'])
    T("[가상] 5-빈칸·'정보없음'·'-'은 null(정보 없음), 0으로 바뀌지 않음",P['테스트초코볼B']['sugar_g'] is None and P['테스트초코볼D']['sugar_g'] is None and P['테스트초코볼D']['sodium_mg'] is None and P['테스트초코볼A']['sugar_g']==30)
    T("[가상] 5-g 단위 기준량(30g)은 100g으로 바꾸지 않고 30g 기준 그대로(basis=serving, serving_g=30, servingKind=basisAmt)",P['테스트초코바']['basis']=='serving' and P['테스트초코바']['serving_g']==30 and P['테스트초코바']['servingKind']=='basisAmt' and P['테스트초코바']['kcal']==150)
    w={i['name']:i['warns'] for i in R['items'] if i['p']}
    T("[가상] 5-열량 검산 경고: 성분으로 계산한 값과 크게 다르면 '확인 필요' 표시(이상 행), 정상 행은 경고 없음",any('크게 다름' in x for x in w['테스트초코볼이상']) and not any('크게' in x for x in w['테스트초코볼A']),w)
    T("[가상] 5-미리보기만으로는 DB가 바뀌지 않음",pg.evaluate("products.length")==0)
    # ---- UI: cp949 파일 업로드 → 미리보기 → 등록
    ctx.close();ctx,pg=new(b)
    f=mk(ROWS,'cp949')
    pg.evaluate("document.getElementById('dbbox').open=true")
    pg.set_input_files('#f_mf',f);pg.fill('#mf_date','2026-12-24');pg.click('#b_mfprev');pg.wait_for_timeout(500)
    s=pg.inner_text('#mf_prev')
    T("[가상] 5-UI: EUC-KR(cp949) 파일도 읽혀 미리보기에 '새로 등록 7개'가 보임",'새로 등록 7개' in s and '이미 있음 1개' in s and '제외 2개' in s,s[:300])
    T("[가상] 5-UI: 미리보기 단계에서는 DB에 저장되지 않음",pg.evaluate("products.length")==0)
    pg.click('#mf_go');pg.wait_for_timeout(500)
    T("[가상] 5-UI: 등록하기 → 7개 저장",pg.evaluate("products.length")==7,pg.evaluate("products.length"))
    pg.reload();pg.wait_for_timeout(600)
    r=pg.evaluate("products.find(p=>p.name==='테스트초코볼A')")
    T("[가상] 5-새로고침 후에도 출처·수집일(입력한 2026-12-24)·기준량·보고번호 유지",r and r['prov']['collectedAt']=='2026-12-24' and r['basis']=='per100' and r['prov']['reportNo']=='R001',r)
    pg.evaluate("document.getElementById('dbbox').open=true")
    lst=pg.inner_text('#plist')
    T("[가상] 5-제품 목록에 출처·수집일·제조국·기준(100g당)이 구분되어 표시, 값 없음은 '정보 없음'",'수집일 2026-12-24' in lst and '제조국 대한민국' in lst and '제조국 벨기에(수입)' in lst and '100g당' in lst and '당류 정보 없음' in lst,lst[:400])
    # ---- 재가져오기: 중복 방지
    pg.set_input_files('#f_mf',f);pg.click('#b_mfprev');pg.wait_for_timeout(500)
    s=pg.inner_text('#mf_prev')
    T("[가상] 5-같은 파일을 다시 가져와도 새 제품 0개(모두 '이미 있음'), 등록 버튼 없음",'새로 등록 0개' in s and pg.locator('#mf_go').count()==0 and pg.evaluate("products.length")==7,s[:300])
    # 값이 달라진 파일 → 덮어쓰지 않음
    rows2=[r[:] for r in ROWS];rows2[0][HEAD.index('에너지(kcal)')]='999'
    pg.set_input_files('#f_mf',mk(rows2));pg.click('#b_mfprev');pg.wait_for_timeout(500)
    s=pg.inner_text('#mf_prev')
    T("[가상] 5-같은 식품코드인데 값이 다르면 '값이 달라 확인 필요'로 표시하고 기존 값은 그대로",'값이 달라 확인 필요 1개' in s and pg.evaluate("products.find(p=>p.name==='테스트초코볼A').kcal")==500,s[:300])
    # 직접 등록한 제품과 이름·제조사가 같으면 중복
    pg.evaluate("""()=>{products.push({id:'manual1',name:'수동제품',maker:'가상제조9',basis:'per100',serving_g:null,source:'직접입력',alias:[],barcode:'',note:'',kcal:1,carb_g:null,sugar_g:null,protein_g:null,fat_g:null,sodium_mg:null})}""")
    r9=row('D090','수동제품','100g','500','8','25','60','30','100','30g','','R090','가상제조9')
    R2=an(pg,open(mk([r9]),encoding='utf-8').read())
    T("[가상] 5-직접 등록 제품과 이름·제조사가 같은 식약처 행은 새로 만들지 않고 덮어쓰지도 않음(값이 달라 '확인 필요')",R2['counts']['new']==0 and R2['counts']['conflict']==1 and pg.evaluate("products.find(p=>p.id==='manual1').kcal")==1,R2['counts'])
    # ---- 영양 표시: 환산·표기
    pg.evaluate("""()=>{window.__plan={closed:null}}""")
    html=pg.evaluate("""()=>{const A=nview(products.find(p=>p.name==='테스트초코볼B'));return A}""")
    T("[가상] 5-100g 기준 제품: 100g당=등록값, 1회 섭취참고량 30g=환산값(계산), 값이 없는 당류는 환산해도 null",html['p100Kind']=='등록값' and html['svKind']=='환산값(계산)' and html['sv']['kcal']==144 and html['sv']['sugar_g'] is None and html['p100']['sugar_g'] is None,html)
    # 카드 표시(모의 AI가 이 제품을 고른 것으로 재생)
    pg.evaluate("""async()=>{const p=products.find(x=>x.name==='테스트초코볼A');window.claude={use:async n=>{if(n!=='sample')throw 0;return{limits:async()=>({images:true}),json:async()=>({category:{status:'read',value:'choco_ball',confidence:.9},appearance:{status:'read',value:'둥근 초코볼',confidence:.8},candidates:[{id:p.id,confidence:.9,reason:'포장지 글자'}],decision:{status:'identified',confidence:.9}})}}};
     const c=document.createElement('canvas');c.width=300;c.height=200;c.getContext('2d').fillRect(0,0,300,200);const bl=await new Promise(r=>c.toBlob(r,'image/jpeg',.9));const s=await addPhoto(new File([bl],'x.jpg',{type:'image/jpeg'}),false);await analyzeScan(s,false);drawAll()}""")
    pg.wait_for_timeout(400)
    ct=pg.inner_text('#results')
    T("[가상] 5-카드: 열 제목이 '1회 섭취참고량 30g'(1회 제공량이 아님)+'환산값(계산)', 100g당 '등록값'이고 출처가 '등록 DB(식약처)'로 표시",'1회 섭취참고량 30g' in ct and '환산값(계산)' in ct and '등록값' in ct and '식약처' in ct,ct[:500])
    ok=pg.evaluate("domCheck(document.querySelector('#results .card'),scans[0]).ok")
    T("[가상] 5-카드의 화면 숫자가 DB 값·재계산 값과 모두 일치(domCheck)",ok)
    # ---- AI 후보 목록 상한
    n=pg.evaluate("""()=>{const own=products.filter(p=>p.source!=='식약처').length;for(let i=0;i<400;i++)products.push({id:'x'+i,name:'가짜볼'+i,maker:'m',basis:'per100',source:'식약처',alias:[],kcal:1});const c=catalog();return{own,len:c.length,hasOwn:products.filter(p=>p.source!=='식약처').every(p=>c.some(x=>x.id===p.id))}}""")
    T("[가상] 5-제품이 많아도 AI 후보 목록은 150개 이하이고 직접 등록 제품은 항상 포함",n['len']<=150 and n['hasOwn'],n)
    ctx.close();ctx,pg=new(b)
    pg.evaluate("""()=>{products.push(...['a','b','c'].map(x=>({id:x,name:x,maker:'',basis:'per100',source:'직접입력',alias:[]})))}""")
    T("[가상] 5-제품 3개일 때 AI 후보 목록은 기존과 동일(3개 전부)",pg.evaluate("catalog().length")==3)
    # ---- 검색·표시 제한, 성능
    big=[row('B%05d'%i,'대량초코볼%d'%i,'100g','500','8','25','60','30','100','30g','','RB%d'%i,'가상제조%d'%(i%50)) for i in range(20000)]
    t=open(mk(big),encoding='utf-8').read()
    o=pg.evaluate("t=>{const a=performance.now();const R=mfdsAnalyze(t,{maxNew:500},products);return{ms:performance.now()-a,c:R.counts}}",t);dt=o['ms']/1000;R3={'counts':o['c']}
    T(f"[가상] 5-2만 행 파일 분석 {dt:.2f}초(페이지 안에서 측정, 5초 이내), 한 번에 500개 한도 적용",dt<5 and R3['counts']['new']==500 and R3['counts']['over']==19500,(dt,R3['counts']))
    pg.evaluate("document.getElementById('dbbox').open=true")
    pg.evaluate("async()=>{for(let i=0;i<300;i++)products.push({id:'q'+i,name:'검색용'+i,maker:'',basis:'per100',source:'식약처',alias:[]});drawAll()}")
    T("[가상] 5-제품 300개여도 목록은 100개만 그림",pg.locator('#plist .prod').count()==100 and '100개 표시' in pg.inner_text('#pcount'))
    pg.fill('#plsearch','검색용299');pg.wait_for_timeout(200)
    T("[가상] 5-제품 검색이 동작(1개 표시)",pg.locator('#plist .prod').count()==1)
    T("[가상] 5-엑셀/잘못된 형식 파일은 이유를 알려 줌(앱 오류 없음)",an(pg,'제품명,열량\nA,1\n')['msg'].find('식약처')>=0)
    T("[가상] 5-외부 네트워크 요청 0건·localStorage 미사용·페이지 오류 0건",not pg.reqs and not pg.evaluate("window.__ls.length") and not pg.errs,(pg.reqs,pg.errs))
    b.close()
print('TOTAL',len(res),'FAIL',res.count(False))
