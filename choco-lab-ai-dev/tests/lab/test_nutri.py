"""nutri-lab 가상 데이터 시험(모의 AI·가상 제품 DB) — 실제 사진 검증 성과가 아님. 사용: python3 -I test_nutri.py"""
import json,os,sys,math,io
from PIL import Image
from playwright.sync_api import sync_playwright
URL=os.environ.get('NUTRI_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-lab/index.html')
os.makedirs('/tmp/nl_imgs',exist_ok=True)
for i in range(22): Image.new('RGB',(700+i*7,520),(110+i*4,60,40)).save(f'/tmp/nl_imgs/p{i}.png')
IMGS=[f'/tmp/nl_imgs/p{i}.png' for i in range(22)]
HEAD='제품명,제조사,기준,1회제공량_g,열량_kcal,탄수화물_g,당류_g,단백질_g,지방_g,나트륨_mg,출처,바코드,비고\r\n'
PR=[('시험용 알파볼','가상제과','1회제공량',30,137,17.3,9.1,2.4,6.2,31,'표시사항'),('시험용 베타볼','가상제과','1회제공량',25,126,14,6.5,3.7,5.8,'','표시사항'),
('시험용 감마볼','테스트식품','100g','',520,58,41,6.1,29,80,'식약처'),('시험용 델타볼','테스트식품','1회제공량',40,211,22.5,12.2,5.5,11.3,45,'보유CSV'),
('시험용 엡실론바','샘플푸드','1회제공량',35,174,19,8,4.1,8.7,22,'직접입력'),('시험용 제타볼','샘플푸드','1회제공량',30,148,16,7.7,3,7.2,40,'직접입력'),
('시험용 에타쿠키볼','가상제과','1회제공량',28,133,15.5,6.9,2.2,6.6,52,'표시사항'),('시험용 세타볼','가상제과','100g',30,498,55,38,7,27,70,'식약처'),
('시험용 요타바','샘플푸드','1회제공량',45,229,25,14,6,12,63,'보유CSV'),('시험용 카파볼','테스트식품','1회제공량',32,156,17,8.8,3.9,7.9,35,'직접입력')]
def csv10():
    return (HEAD+''.join(','.join(str(x) for x in r[:11])[:0]+','.join([r[0],r[1],r[2],str(r[3]),str(r[4]),str(r[5]),str(r[6]),str(r[7]),str(r[8]),str(r[9]),r[10],'','']) +'\r\n' for r in PR)).encode('utf-8-sig')
res=[]
def T(n,ok,d=''):
    res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:400] if (d and not ok) else ''))
MOCK="""window.__P=[];window.__imgs=[];window.__calls=[];window.__R={open:[],closed:[]};window.__idx={open:0,closed:0};window.__dl=[];
window.claude={use:async n=>{if(n==='downloads')return{save:async r=>{window.__dl.push({f:r.filename,t:await r.data.text(),b:Array.from(new Uint8Array(await r.data.slice(0,3).arrayBuffer()))});return{status:'saved'}}};if(n!=='sample')return null;const s=async()=>({});s.limits=async()=>({images:true});
s.json=async(p,o)=>{const m=p.includes('[열린 방식]')?'open':'closed';window.__P.push(p);window.__calls.push(m);window.__imgs.push(o.images);const L=window.__R[m];const r=L[window.__idx[m]++ % Math.max(1,L.length)];if(r&&r.__throw)throw r.__throw;return JSON.parse(JSON.stringify(r||{decision:{status:'unknown',confidence:.9},candidates:[]}))};return s}};"""
def new(b,vp=(390,900)):
    ctx=b.new_context(viewport={'width':vp[0],'height':vp[1]}); pg=ctx.new_page(); pg.errs=[]; pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e))); pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.add_init_script("window.__ls=[];['getItem','setItem','removeItem','key'].forEach(m=>{const o=Storage.prototype[m];Storage.prototype[m]=function(...a){window.__ls.push(m+':'+a[0]);return o.apply(this,a)}});window.__idb=[];const oo=indexedDB.open.bind(indexedDB);indexedDB.open=(n,v)=>{window.__idb.push(n);return oo(n,v)};")
    pg.add_init_script(MOCK); pg.goto(URL); pg.wait_for_timeout(300); return ctx,pg
def load10(pg,data=None):
    pg.set_input_files('#f_csv',files=[{'name':'p.csv','mimeType':'text/csv','buffer':data or csv10()}]); pg.wait_for_function("__nl.products().length>=1"); pg.wait_for_timeout(200)
def addimgs(pg,n,real=True,start=0):
    pg.set_checked('#realchk',real); n0=pg.evaluate('__nl.cases().length'); pg.set_input_files('#f_img',IMGS[start:start+n]); pg.wait_for_function(f"__nl.cases().length=={n0+n}",timeout=20000)
def pid(pg,name): return pg.evaluate("n=>__nl.products().find(p=>p.name===n).id",name)
def setc(pg,i,tk,name=None,real=None):
    pg.evaluate("([i,tk,n,real])=>{const c=__nl.cases()[i];c.tk=tk;c.tp=n?__nl.products().find(p=>p.name===n).id:null;if(real!=null)c.real=real}",[i,tk,name,real])
def inject(pg,i,mode,raw,err=None):
    pg.evaluate("([i,m,raw,err])=>{const c=__nl.cases()[i];c.res=c.res||{};c.res[m]={raw:err?null:raw,discarded:[],cat:__nl.products().map(p=>({id:p.id,name:p.name,maker:p.maker})),ms:1000,tier:'default',at:'x',err:err}}",[i,mode,raw,err])
def cand_open(name,conf=.8,maker=None,reason='둥근 모양'): return {'name':name,'maker':maker,'confidence':conf,'reason':reason}
def raw_open(*cs,dec='identified',dc=.9): return {'category':{'status':'read','value':'choco_ball','confidence':.9},'appearance':{'status':'read','value':'둥글고 갈색','confidence':.8},'candidates':list(cs),'decision':{'status':dec,'confidence':dc}}
def raw_closed(pg,names,confs=None,dec='identified',dc=.9):
    cs=[{'id':pid(pg,n),'confidence':(confs or [.8,.5,.3])[i],'reason':'둥근 모양'} for i,n in enumerate(names)]; return {'category':{'status':'read','value':'choco_ball','confidence':.9},'appearance':{'status':'read','value':'둥글고 갈색','confidence':.8},'candidates':cs,'decision':{'status':dec,'confidence':dc}}
r1=lambda x: math.floor(x*10+0.5)/10
with sync_playwright() as p:
    b=p.chromium.launch()
    # ===== P. 제품 목록
    ctx,pg=new(b); load10(pg)
    T('P1 CSV로 제품 10개 가져오기',pg.evaluate('__nl.products().length')==10 and '10개 가져옴' in pg.inner_text('#impinfo'))
    bp=pg.evaluate("__nl.products().find(p=>p.name==='시험용 베타볼')")
    T('P2 빈 칸은 0이 아니라 정보 없음(null)',bp['sodium_mg'] is None and '나트륨 정보 없음' in pg.inner_text('#plist'),bp)
    gm=pg.evaluate("__nl.products().find(p=>p.name==='시험용 감마볼')")
    T('P3 100g 기준·출처(식약처)·1회 제공량 비어 있음 보존',gm['basis']=='per100' and gm['source']=='식약처' and gm['serving_g'] is None)
    T('P4 숫자 값 그대로 저장(소수 포함)',pg.evaluate("__nl.products().find(p=>p.name==='시험용 알파볼')").get('carb_g')==17.3)
    bad=(HEAD+'(예시) 삭제 후 사용,예시제조사,1회제공량,30,150,18,10,3,8,20,직접입력,,메모\r\n'+'"쉼표,포함 초코볼",가상제과,1회제공량,30,"1,150",18,10,3,8,20,,,"따옴표 ""테스트"""\r\n'+'오류볼,가상제과,1회제공량,30,abc,18,10,3,8,20,직접입력,,\r\n'+'시험용 알파볼,가상제과,1회제공량,30,1,1,1,1,1,1,직접입력,,\r\n'+'정보없음볼,가상제과,1회제공량,30,정보 없음,0,0,,,,직접입력,,\r\n').encode('utf-8')
    pg.select_option('#imp_src','식약처'); n0=pg.evaluate('__nl.products().length'); load10(pg,bad); pg.wait_for_timeout(300)
    info=pg.inner_text('#impinfo'); added=pg.evaluate("__nl.products().slice(%d).map(p=>[p.name,p.kcal,p.carb_g,p.source,p.note])"%n0)
    T('P5 예시 행·숫자 오류 행·중복 행은 건너뛰고 사유 표시',('예시 행 건너뜀' in info) and ('숫자가 아님' in info) and ('이미 등록된 제품' in info),info)
    T('P6 따옴표·쉼표·천단위 쉼표 처리, 출처 열 없으면 선택한 출처 적용',['쉼표,포함 초코볼',1150,18,'식약처','따옴표 "테스트"'] in added,added)
    T('P7 "정보 없음"은 null, 명시한 0은 0',pg.evaluate("(()=>{const p=__nl.products().find(p=>p.name==='정보없음볼');return p.kcal===null&&p.carb_g===0&&p.sugar_g===0&&p.protein_g===null})()"))
    eu=(HEAD+'한글볼,가상제과,1회제공량,30,100,10,5,2,4,10,직접입력,,\r\n').encode('euc-kr'); load10(pg,eu); pg.wait_for_timeout(300)
    T('P8 EUC-KR 파일도 읽음',pg.evaluate("__nl.products().some(p=>p.name==='한글볼')"))
    pc=pg.evaluate('__nl.productsCsv()'); rows=pg.evaluate("t=>__nl.parseCsv(t)",pc)
    T('P9 제품 CSV 내보내기 형식(BOM·열 이름, 빈 칸 유지)',pc.startswith('\ufeff제품명,제조사,기준,1회제공량_g') and any(r[0]=='시험용 베타볼' and r[9]=='' for r in rows),rows[:3])
    T('P10 템플릿: 열 이름 일치 + 예시 행은 가져오기에서 자동 제외',pg.evaluate("__nl.templateCsv()").startswith('\ufeff제품명,제조사,기준,1회제공량_g,열량_kcal,탄수화물_g,당류_g,단백질_g,지방_g,나트륨_mg,출처,바코드,비고') and pg.evaluate("__nl.importCsv(__nl.templateCsv(),'직접입력').added.length")==0)
    pg.fill('#pf_name','');pg.click('#pf_save'); T('P11 제품명·출처 없으면 저장 거부',('저장 안 됨' in pg.inner_text('#pf_msg')) and ('출처 없음' in pg.inner_text('#pf_msg')))
    pg.fill('#pf_name','시험용 알파볼');pg.fill('#pf_maker','가상제과');pg.select_option('#pf_source','직접입력');pg.click('#pf_save'); T('P12 같은 제품명·제조사 중복 저장 거부','이미 등록' in pg.inner_text('#pf_msg'))
    pg.fill('#pf_name','경고볼');pg.fill('#pf_sugar_g','30');pg.fill('#pf_carb_g','10');pg.fill('#pf_serving_g','30');pg.select_option('#pf_source','직접입력');pg.click('#pf_save'); pg.wait_for_timeout(400); T('P13 저장은 되지만 이상값 경고(당류>탄수화물)','당류가 탄수화물보다 큼' in pg.inner_text('#pf_msg') and pg.evaluate("__nl.products().some(p=>p.name==='경고볼')"))
    txt=open('/mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-lab/my_products_3.csv',encoding='utf-8-sig').read()
    ctx.close(); ctx,pg=new(b); pg.fill('#csvtxt',txt); pg.click('#b_paste'); pg.wait_for_function("__nl.products().length==3"); pg.wait_for_timeout(200)
    T('P14 붙여넣기로 가져오기(파일 선택 없이)',pg.evaluate("__nl.products().map(p=>p.name+'|'+p.kcal+'|'+p.basis)")==['닥터유 단백질볼|259|serving','롯데 크런키 카카오 쿠키볼 (카쿠볼)|305|serving','몰티져스 밀크 초코볼 (몰트초코볼)|503|per100'] and pg.input_value('#csvtxt')=='')
    pg.evaluate("__nl.products().forEach(p=>p.alias=undefined)")
    pg.fill('#csvtxt',open('/mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-lab/my_products_3.csv',encoding='utf-8-sig').read()); pg.click('#b_paste'); pg.wait_for_timeout(300)
    T('P16 같은 제품 다시 가져오면 영양 값은 그대로 두고 별칭만 추가(중복 등록 없음)',pg.evaluate('__nl.products().length')==3 and pg.evaluate("__nl.products()[0].alias")==['Dr.You','Dr.You 단백질볼'] and pg.evaluate("__nl.products()[0].kcal")==259 and '별칭 추가' in pg.inner_text('#impinfo'),pg.inner_text('#impinfo'))
    pg.click('#pf_clear'); pg.click('#ppf_save') if False else None
    cat=pg.evaluate("__nl.products().map(p=>({id:p.id,name:p.name,maker:p.maker,alias:p.alias}))")
    nm=lambda n,m=None: pg.evaluate("([n,m,cat])=>__nl.normRes('open',{raw:{candidates:[{name:n,maker:m,confidence:.9,reason:'x'}],decision:{status:'identified',confidence:.9}},cat})",[n,m,cat])['cands'][0]['pid']
    ids={c['name']:c['id'] for c in cat}
    T('P17 별칭으로 열린 방식 연결: "Dr.You 단백질볼 통아몬드 초코볼"→닥터유 단백질볼',nm('Dr.You 단백질볼 통아몬드 초코볼')==ids['닥터유 단백질볼'])
    T('P18 별칭 연결이 엉뚱한 제품으로 번지지 않음',nm('완전히 다른 우주 과자') is None and nm('Crunky Cacao Cookie Ball','Lotte')==ids['롯데 크런키 카카오 쿠키볼 (카쿠볼)'])
    ctx.close(); ctx,pg=new(b); pg.click('#b_preset'); pg.wait_for_function("__nl.products().length==3"); pg.wait_for_timeout(200)
    pre=pg.evaluate("__nl.products().map(p=>[p.name,p.basis,p.serving_g,p.kcal,p.carb_g,p.sugar_g,p.protein_g,p.fat_g,p.sodium_mg,p.alias.length])"); pg.click('#b_preset'); pg.wait_for_timeout(300)
    T("P19 버튼 한 번으로 제품 3종 등록(몰트초코볼은 100g 기준·495/66/55/6/23/108), 다시 눌러도 중복 없음",pre==[['닥터유 단백질볼','serving',48,259,19,12,12,15,80,2],['롯데 크런키 카카오 쿠키볼 (카쿠볼)','serving',58,305,33,21,5,17,130,3],['몰트초코볼','per100',None,495,66,55,6,23,108,2]] and pg.evaluate('__nl.products().length')==3,pre)
    ctx.close(); ctx,pg=new(b); pg.fill('#csvtxt',open('/mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-lab/my_products_3.csv',encoding='utf-8-sig').read()); pg.click('#b_paste'); pg.wait_for_function("__nl.products().length==3")
    pg.fill('#csvtxt','   '); pg.click('#b_paste'); T('P15 빈 붙여넣기는 안내만',('내용이 없습니다' in pg.inner_text('#impinfo')) and pg.evaluate('__nl.products().length')==3)
    ctx.close()
    # ===== N. 응답 정규화
    ctx,pg=new(b); load10(pg); addimgs(pg,1)
    def N(mode,raw): 
        pg.evaluate("([m,raw])=>{const c=__nl.cases()[0];c.res={};c.res[m]={raw,discarded:[],cat:__nl.products().map(p=>({id:p.id,name:p.name,maker:p.maker})),ms:1,tier:'d',at:'x',err:null}}",[mode,raw]); return pg.evaluate("([m])=>{const n=__nl.normRes(m,__nl.cases()[0].res[m]);return n}",[mode])
    n=N('closed',raw_closed(pg,['시험용 알파볼','시험용 베타볼']))
    T('N1 닫힌: 목록 id → 제품 연결',n['cands'][0]['pid']==pid(pg,'시험용 알파볼') and len(n['cands'])==2)
    r=raw_closed(pg,['시험용 알파볼']); r['candidates'].append({'id':'p-없는-id','confidence':.4,'reason':'x'}); n=N('closed',r)
    T('N2 닫힌: 목록에 없는 id는 미연결 + 이상 기록',n['cands'][1]['pid'] is None and any('목록에 없는 id' in a for a in n['anomalies']),n)
    n=N('open',raw_open(cand_open('시험용 알파볼',.9)))
    T('N3 열린: 이름 일치 → 제품 연결',n['cands'][0]['pid']==pid(pg,'시험용 알파볼'),n)
    n=N('open',raw_open(cand_open('시험용알파볼 초코',.9,'가상제과')))
    T('N4 열린: 조금 다른 이름도 유사도로 연결',n['cands'][0]['pid']==pid(pg,'시험용 알파볼'),n)
    n=N('open',raw_open(cand_open('완전히 다른 우주 과자',.9)))
    T('N5 열린: 목록과 무관한 이름은 연결하지 않음',n['cands'][0]['pid'] is None,n)
    n=N('open',raw_open(cand_open('시험용 알파볼 30g',.9)))
    T('N6 제품명 속 중량(30g)은 영양 수치로 오인하지 않음',n['claims']==0 and n['cands'][0]['pid'] is not None,n)
    n=N('open',raw_open(cand_open('시험용 알파볼',.9,reason='1회 열량 137kcal, 당류 9g 정도')))
    T('N7 근거 문구 속 영양 수치는 폐기하고 건수로 기록',n['claims']==1 and '137' not in json.dumps(n,ensure_ascii=False) and '제거됨' in n['cands'][0]['reason'],n)
    raw=raw_open(cand_open('시험용 알파볼',.9)); raw['appearance']['value']='단백질 높은 제품으로 보임 12%'; n=N('open',raw)
    T('N8 외형 설명 속 영양 문구·퍼센트도 폐기',n['claims']==1 and '제거됨' in n['appearance'],n)
    N('open',raw_open(cand_open('시험용 알파볼',.9)))
    pg.evaluate("()=>{const c=__nl.cases()[0];c.res.open.discarded=['nutrition','extra']}"); n=pg.evaluate("()=>__nl.normRes('open',__nl.cases()[0].res.open)")
    T('N9 영양 관련 키는 폐기 + 건수, 그 밖의 키는 폐기만',n['claims']==1 and any('영양 관련 키 폐기: nutrition' in a for a in n['anomalies']) and any('extra' in a for a in n['anomalies']),n)
    n=N('open',raw_open(cand_open('시험용 알파볼',.9),cand_open('시험용 알파볼',.6),cand_open('시험용 베타볼',.5),cand_open('시험용 델타볼',.4)))
    T('N10 같은 제품 중복 제외, 후보 3개까지',len(n['cands'])==2 and any('중복' in a for a in n['anomalies']) and any('3개만' in a for a in n['anomalies']),n)
    n=N('open',{'candidates':[cand_open('시험용 알파볼',.9)]})
    T('N11 decision 누락은 미확인으로 처리',n['decision']=='unknown' and any('decision' in a for a in n['anomalies']))
    def V(raw,thr=None,mode='open',tk='in',tp='시험용 알파볼'):
        if thr is not None: pg.evaluate("t=>{__nl.ST.thr=t}",thr)
        setc(pg,0,tk,tp if tk=='in' else None,True); inject(pg,0,mode,raw); return pg.evaluate("([m])=>[__nl.verdict(__nl.cases()[0],m,false),__nl.verdict(__nl.cases()[0],m,true)]",[mode])
    T('N12 decision=미확인 + 후보 있음: 원시는 후보 인정, 앱 정책은 미확인 우선',V(raw_open(cand_open('시험용 알파볼',.9),dec='unknown'),.5)==['top1','miss'])
    T('N13 1순위 확신이 기준 미만이면 앱 정책에서 미확인(놓침)',V(raw_open(cand_open('시험용 알파볼',.4)),.5)==['top1','miss'] and V(raw_open(cand_open('시험용 알파볼',.4)),.3)==['top1','top1'])
    T('N14 등록 제품 판정: 2~3순위 정답은 top3, 없으면 오답',V(raw_open(cand_open('시험용 베타볼',.9),cand_open('시험용 알파볼',.6)),.5)[1]=='top3' and V(raw_open(cand_open('시험용 베타볼',.9)),.5)[1]=='wrong')
    T('N15 미등록 제품: 후보 없음/미연결은 정상, 등록 제품 지목은 오류',V(raw_open(dec='unknown'),.5,tk='out')[1]=='unk_ok' and V(raw_open(cand_open('우주 과자',.9)),.5,tk='out')[1]=='unk_ok' and V(raw_open(cand_open('시험용 베타볼',.9)),.5,tk='out')[1]=='falseid')
    setc(pg,0,'',None,True); T('N16 정답 미입력은 채점 불가',pg.evaluate("__nl.verdict(__nl.cases()[0],'open',true)")=='nograde')
    ctx.close()
    # ===== V. 집계·기준 판정
    ctx,pg=new(b); load10(pg); addimgs(pg,20)
    names=['시험용 알파볼','시험용 베타볼','시험용 감마볼','시험용 델타볼','시험용 엡실론바']
    for i in range(10):
        nm=names[i//2]; setc(pg,i,'in',nm,True)
        o=nm
        if i in (1,3): raw=raw_open(cand_open('시험용 제타볼',.9),cand_open(nm,.6))      # top3
        elif i==5: raw=raw_open(cand_open('시험용 제타볼',.9))                          # 오답
        else: raw=raw_open(cand_open(nm,.85))
        inject(pg,i,'open',raw)
    for i in range(10,20):
        setc(pg,i,'out',None,True)
        inject(pg,i,'open',raw_open(cand_open('시험용 제타볼',.9)) if i in (10,11) else raw_open(dec='unknown'))
    st=pg.evaluate("__nl.modeStats('open',true)")
    T('V1 등록 10장: 1순위 70%·상위3 90%',st['inN']==10 and st['top1']==7 and st['top3']==2 and st['wrong']==1 and st['miss']==0 and st['top1Rate']==70 and st['top3Rate']==90 and st['confWrong']==1,st)
    T('V2 미등록 10장: 미확인 처리 80%',st['outN']==10 and st['unk_ok']==8 and st['falseid']==2 and st['unkRate']==80,st)
    J=pg.evaluate("__nl.judge('open')"); rs={r['key']:r['state'] for r in J['rows']}
    T('V3 기준 판정: 1순위·상위3·미확인 충족, 영양 연결은 확정 전이라 측정 불가',rs['top1']=='충족' and rs['top3']=='충족' and rs['unk']=='충족' and rs['link']=='측정 불가',rs)
    T('V4 연결 측정이 없으므로 시범 검증은 미완료로 표시',J['done'] is False)
    rep=pg.evaluate('__nl.report()'); T('V5 연결 측정 전 보고서는 "미완료"이고 "검증 완료"라는 말이 없음','시범 검증 완료' not in rep and '검증 완료' not in rep.replace('시범 검증 미완료',''),rep[:600])
    # 확정·연결 후 완료 처리
    pg.evaluate("()=>{const c=__nl.cases()[0];c.confirmed={pid:c.tp,from:'open'}}"); J=pg.evaluate("__nl.judge('open')")
    T('V6 실제 사진 20장 + 영양 연결 측정이 있으면 판정 유효',J['done'] is True and {r['key']:r['state'] for r in J['rows']}['link']=='충족')
    pg.evaluate("()=>{__nl.cases().forEach((c,i)=>{if(i>=10&&i<12)c.real=false;})}")
    st=pg.evaluate("__nl.modeStats('open',true)"); T('V7 시험용으로 바꾼 사진은 통계에서 제외, 표본 부족이면 미완료',st['outN']==8 and pg.evaluate("__nl.judge('open')")['done'] is False)
    pg.evaluate("()=>{__nl.cases().forEach((c,i)=>{if(i>=10&&i<12)c.real=true;});__nl.cases()[12].tk='';}")
    st=pg.evaluate("__nl.modeStats('open',true)"); T('V8 정답 미입력(채점 불가) 사진은 정확도에서 제외',st['outN']==9)
    pg.evaluate("()=>{__nl.cases()[12].tk='out';__nl.cases()[13].res.open={raw:null,err:'rate_limited: x',cat:[],ms:5}}")
    st=pg.evaluate("__nl.modeStats('open',true)"); T('V9 실행 실패는 오답이 아니라 실행 실패로 따로 집계',st['errors']==1 and st['outN']==9 and st['unk_ok']==7,st)
    ctx.close()
    # ===== G. 영양 연결·가이드·추정치
    ctx,pg=new(b); load10(pg); addimgs(pg,3)
    setc(pg,0,'in','시험용 알파볼',True); setc(pg,1,'in','시험용 감마볼',True); setc(pg,2,'out',None,True)
    for i in (0,1): inject(pg,i,'open',raw_open(cand_open('시험용 알파볼' if i==0 else '시험용 감마볼',.9)))
    pg.evaluate("()=>{__nl.ST.servings='2';__nl.ST.grams='30';__nl.ST.tsugar='50';__nl.ST.tprotein='60';__nl.ST.tkcal='2000'}"); pg.evaluate('__nl.drawAll()')
    pg.evaluate("()=>{__nl.cases()[0].confirmed={pid:__nl.cases()[0].tp,from:'open'};__nl.cases()[1].confirmed={pid:__nl.cases()[1].tp,from:'open'};__nl.drawAll()}")
    A=pg.evaluate("__nl.products().find(p=>p.name==='시험용 알파볼')"); G=pg.evaluate("__nl.products().find(p=>p.name==='시험용 감마볼')")
    ok0=pg.evaluate("__nl.checkLink(__nl.cases()[0])"); ok1=pg.evaluate("__nl.checkLink(__nl.cases()[1])")
    T('G1 확정 제품의 화면 숫자 = 등록 DB 값(기계 대조 일치)',ok0['ok'] and ok1['ok'] and ok0['untraceable']==0,(ok0,ok1))
    dom=pg.evaluate("Array.from(document.querySelectorAll('[data-link]')[0].querySelectorAll('[data-k]')).map(e=>[e.dataset.k,e.dataset.v,e.textContent])")
    T('G2 DOM에 표시된 값이 DB와 문자 그대로 동일',all(dict((k,v) for k,v,_ in dom)[k]==str(A[k]) for k in ['kcal','carb_g','sugar_g','protein_g','fat_g','sodium_mg']),dom)
    gd=pg.evaluate("__nl.guideData(__nl.products().find(p=>p.name==='시험용 알파볼'))")['sc']; exp={k:r1(A[k]*2) for k in ['kcal','carb_g','sugar_g','protein_g','fat_g','sodium_mg']}
    T('G3 1회 제공량 기준 환산(섭취 2회분) = 독립 재계산',gd==exp,(gd,exp))
    gd=pg.evaluate("__nl.guideData(__nl.products().find(p=>p.name==='시험용 감마볼'))")['sc']; exp={k:r1(G[k]*0.3) for k in ['kcal','carb_g','sugar_g','protein_g','fat_g','sodium_mg']}
    T('G4 100g 기준 제품은 섭취량(30g)으로 환산',gd==exp,(gd,exp))
    txt=pg.evaluate("__nl.guideData(__nl.products().find(p=>p.name==='시험용 알파볼'))")['text']
    T('G5 목표 대비 %가 재계산과 일치',f"당류: 하루 목표 50 g 중 {round(r1(A['sugar_g']*2)/50*100)}%" in txt and f"단백질: 하루 목표 60 g 중 {round(r1(A['protein_g']*2)/60*100)}%" in txt,txt)
    pg.evaluate("()=>{__nl.cases()[0].confirmed={pid:__nl.products().find(p=>p.name==='시험용 베타볼').id,from:'manual'};__nl.drawAll()}")
    el=pg.evaluate("()=>{const e=__nl.linkEl(__nl.cases()[0]);return[e.querySelector('[data-k=sodium_mg]').dataset.v,e.querySelector('[data-k=sodium_mg]').textContent,e.querySelector('[data-g]').textContent.includes('정보 없음'),e.querySelector('[data-g]').textContent.includes('나트륨 0')]}")
    T('G6 DB에 없는 영양소는 0이 아니라 "정보 없음"',el[0]=='' and '정보 없음' in el[1] and el[2] and not el[3],el)
    tam=pg.evaluate("()=>{const c=__nl.cases()[1];const p=__nl.products().find(x=>x.id===c.confirmed.pid);const e=__nl.linkEl(c);e.querySelector('[data-k=sugar_g]').dataset.v='99';return __nl.checkEl(e,p)}")
    T('G7 표시값을 바꾸면 대조가 불일치를 잡아냄(가드 작동)',tam['ok'] is False and any('sugar_g' in x for x in tam['bad']),tam)
    tam=pg.evaluate("()=>{const c=__nl.cases()[1];const p=__nl.products().find(x=>x.id===c.confirmed.pid);const e=__nl.linkEl(c);e.querySelector('[data-g]').textContent+='\\n이 제품은 약 777 kcal입니다';return __nl.checkEl(e,p)}")
    T('G8 가이드 문장에 DB 근거 없는 숫자가 끼면 건수로 잡음',tam['untraceable']==1 and tam['ok'] is False,tam)
    pg.evaluate("()=>{__nl.cases()[2].res={};}")
    for i in (2,):
        inject(pg,i,'open',raw_open(cand_open('시험용 알파볼',.3),cand_open('시험용 감마볼',.2),dec='unknown',dc=.8))
    pg.evaluate('__nl.drawAll()'); card=pg.evaluate("()=>{const e=document.querySelector('[data-est]');return{t:e.textContent,cls:e.className,hasK:!!e.querySelector('[data-k]'),okbox:!!e.closest('.card').querySelector('.okbox')}}")
    T('G9 미확정 사진은 "추정(유사 제품 참고치)"로 따로 표시되고 확인된 값 상자가 없음','추정' in card['t'] and '확인된 값이 아닙니다' in card['t'] and 'est' in card['cls'] and not card['hasK'] and not card['okbox'],card)
    ed=pg.evaluate("__nl.estData(__nl.cases()[2])"); 
    T('G10 추정치는 DB 값의 최소~최대 범위(기준이 같은 제품끼리)',ed is not None and len(ed['ps'])>=1 and pg.evaluate("__nl.estCheck(__nl.cases()[2])")['untraceable']==0,ed)
    pg.evaluate("()=>{const c=__nl.cases()[2];c.res.open.raw=Object.assign({},c.res.open.raw,{candidates:[]});__nl.drawAll()}")
    t=pg.evaluate("()=>document.querySelector('[data-est]').textContent")
    T('G11 근거 제품이 하나도 없으면 "영양정보 확인 불가"이고 숫자를 제시하지 않음','확인 불가' in t and not any(ch.isdigit() for ch in t.replace('영양정보',''))) 
    pg.evaluate("()=>{__nl.cases()[2].confirmed={pid:null,from:'none'};__nl.drawAll()}"); 
    T('G12 "확정 안 함"이면 확인된 영양정보 없이 추정/확인 불가만 표시',pg.evaluate("()=>!!document.querySelectorAll('#cases > .card')[2].querySelector('[data-est]')&&!document.querySelectorAll('#cases > .card')[2].querySelector('.okbox')"))
    pg.evaluate("()=>{const c=__nl.cases()[1];c.confirmed={pid:c.tp,from:'open'};const r=c.res.open.raw;r.candidates[0].reason='열량 520kcal 당류 41g';__nl.drawAll()}")
    C=pg.evaluate("__nl.claimsTotal()"); J=pg.evaluate("__nl.judge('open')"); T('G13 AI 응답에 영양 수치가 섞이면 "근거 없는 영양정보" 건수에 반영되어 기준 미충족',C['claims']>=1 and {r['key']:r['state'] for r in J['rows']}['claims']=='미충족',(C,J['rows'][-1]))
    ctx.close()
    # ===== R. AI 호출·프롬프트·저장·내보내기
    ctx,pg=new(b); pg.click('#b_all'); T('R0 제품 목록이 비어 있으면 실행하지 않음(안내만)',pg.evaluate('__calls.length')==0)
    load10(pg); addimgs(pg,2); setc(pg,0,'in','시험용 알파볼',True); setc(pg,1,'out',None,True)
    pg.evaluate("()=>{__R.open=[%s];__R.closed=[%s]}"%(json.dumps(raw_open(cand_open('시험용 알파볼',.8)),ensure_ascii=False),json.dumps(raw_closed(pg,['시험용 알파볼']),ensure_ascii=False)))
    pg.select_option('#mode','both'); pg.click('#b_all'); pg.click('#dok'); pg.wait_for_function("__nl.cases().every(c=>c.res&&c.res.open&&c.res.closed)",timeout=15000)
    T('R1 사진 2장 × 두 방식 = AI 4회',pg.evaluate('__calls.length')==4 and sorted(pg.evaluate('__calls'))==['closed','closed','open','open'])
    ps=pg.evaluate('__P'); cl=[x for x in ps if '[닫힌 방식]' in x][0]; op=[x for x in ps if '[열린 방식]' in x][0]
    nums=set()
    for r in PR:
        for v in r[4:10]:
            if v!='' : nums.add(str(v))
    import re
    leak=[n for n in nums if re.search(r'(?<![\w.])'+re.escape(n)+r'(?![\w.])',cl) or re.search(r'(?<![\w.])'+re.escape(n)+r'(?![\w.])',op)]
    T('R2 프롬프트에는 제품 영양 수치가 전혀 들어가지 않음',not leak,leak)
    T('R3 닫힌 프롬프트는 제품명·id만 목록으로 전달, 열린 프롬프트는 목록 없음',all(r[0] in cl for r in PR) and '시험용 알파볼' not in op and '영양에 관한 숫자나 평가는 어떤 필드에도 절대 쓰지' in cl and '절대 쓰지' in op)
    sent=pg.evaluate("[window.__imgs[0][0].type,window.__imgs[0][0].size>0,window.__imgs[0][0]===__nl.cases()[0].full]"); T('R4 AI에는 메모리 복사본(JPEG)을 전달',sent[0]=='image/jpeg' and sent[1] and sent[2] is False,sent)
    pg.evaluate("()=>{const c=__nl.cases()[0];c.confirmed={pid:c.tp,from:'open'}}"); pg.evaluate('__nl.drawAll()')
    pg.evaluate("()=>{const c=__nl.cases()[1];c.res=null;c.full=new Blob([new Uint8Array(500)],{type:'image/jpeg'});c.full.arrayBuffer=()=>Promise.reject(new Error('x'))}")
    n0=pg.evaluate('__calls.length'); pg.evaluate("__nl.cases()[1].res={}"); pg.click('.card:nth-of-type(2) button.pri' if False else 'button.pri >> nth=3') if False else None
    pg.evaluate("()=>{const c=__nl.cases()[1];window.__t=(async()=>{try{await __nl.readable(c.full);return 'ok'}catch(e){return e.code}})()}"); T('R5 읽을 수 없는 사진은 AI 호출 전에 걸러짐(image_unreadable)',pg.evaluate('window.__t')=='image_unreadable' and pg.evaluate('__calls.length')==n0)
    # 에러 중단
    pg.evaluate("()=>{__nl.cases()[1].full=__nl.cases()[0].full;__nl.cases().forEach(c=>c.res={});__R.open=[{__throw:{code:'rate_limited',message:'limit'}}];__R.closed=[{__throw:{code:'rate_limited',message:'limit'}}];window.__idx={open:0,closed:0};window.__calls.length=0}")
    pg.click('#b_all'); pg.click('#dok'); pg.wait_for_timeout(1200)
    T('R6 한도 오류가 나면 일괄 실행을 즉시 멈춤(2장 중 첫 장의 1회만 호출)',pg.evaluate('__calls.length')==1,pg.evaluate('__calls'))
    pg.evaluate("()=>{const f=window.__R;f.open=[%s];f.closed=[%s];window.__idx={open:0,closed:0};__nl.cases().forEach(c=>c.res={})}"%(json.dumps(raw_open(cand_open('시험용 알파볼',.8)),ensure_ascii=False),json.dumps(raw_closed(pg,['시험용 알파볼']),ensure_ascii=False)))
    pg.click('#b_all'); pg.click('#dok'); pg.wait_for_function("__nl.cases().every(c=>c.res&&c.res.open&&!c.res.open.err&&c.res.closed&&!c.res.closed.err)",timeout=15000)
    pg.fill('#s_tsugar','50'); pg.dispatch_event('#s_tsugar','change'); pg.fill('#thr','0.6'); pg.dispatch_event('#thr','change'); pg.wait_for_timeout(300)
    # 저장·재열기
    pg.evaluate("()=>{const c=__nl.cases()[0];c.confirmed={pid:c.tp,from:'closed'};}"); pg.evaluate("()=>{const c=__nl.cases()[0];return new Promise(r=>{const q=indexedDB.open('choco_nutri');q.onsuccess=()=>{const t=q.result.transaction('cases','readwrite');const cc={...c};t.objectStore('cases').put(cc);t.oncomplete=()=>{q.result.close();r()}}})}")
    pg.reload(); pg.wait_for_function("__nl.cases().length==2"); pg.wait_for_timeout(500)
    keep=pg.evaluate("[__nl.products().length,__nl.cases().length,__nl.ST.thr,__nl.ST.tsugar,!!__nl.cases()[0].confirmed,!!__nl.cases()[0].res.closed,__nl.cases()[0].tk]")
    T('R7 다시 열어도 제품·사진·설정·정답·확정·결과가 남음',keep==[10,2,0.6,'50',True,True,'in'],keep)
    T('R8 저장소는 choco_nutri뿐, localStorage 미사용, 외부 통신 0, 오류 0',set(pg.evaluate('__idb'))=={'choco_nutri'} and pg.evaluate('__ls').__len__()==0 and not pg.reqs and not pg.errs,(pg.evaluate('__idb'),pg.evaluate('__ls'),pg.reqs,pg.errs))
    pg.evaluate("()=>{__R.open=[];__R.closed=[]}")
    pg.click('#b_json'); pg.wait_for_function('__dl.length>=1'); J=json.loads(pg.evaluate('__dl[0].t'))
    T('R9 JSON 내보내기: 판정·제품·사례·모드별 결과, 사진 원본 없음',J['tool']=='choco-nutri-lab' and len(J['products'])==10 and len(J['cases'])==2 and 'judge' in J and set(J['cases'][0]['modes'])=={'closed','open'} and 'full' not in json.dumps(J) and J['cases'][0]['modes']['open']['verdict']['policy'] in ('top1','miss','top3','wrong'),list(J)[:8])
    pg.click('#b_csv'); pg.wait_for_function('__dl.length>=2'); d=pg.evaluate('__dl[1]'); lines=d['t'].strip().splitlines()
    T('R10 CSV 내보내기: UTF-8 BOM, 사례×방식 행',d['b']==[239,187,191] and len(lines)==1+4 and lines[0].startswith('file,real,gradable'),(d['b'],len(lines)))
    pg.click('#b_pexp'); pg.wait_for_function('__dl.length>=3'); T('R11 제품 목록 CSV 내보내기(BOM)',pg.evaluate('__dl[2].b')==[239,187,191])
    # 삭제 차단
    pg.evaluate("()=>{window.__x=1}"); 
    blocked=pg.evaluate("()=>__nl.cases().some(c=>c.tp===__nl.products().find(p=>p.name==='시험용 알파볼').id)")
    pg.click('#plist .prod:has-text("시험용 알파볼") button:has-text("삭제")'); pg.wait_for_timeout(300)
    T('R12 정답·확정에 쓰이는 제품은 삭제 차단',blocked and pg.evaluate("__nl.products().some(p=>p.name==='시험용 알파볼')") and '삭제할 수 없습니다' in pg.inner_text('#allinfo'))
    ctx.close()
    # ===== H. 미리보기 불가 사진이 있어도 멈추지 않음(무한 다시 그리기 방지)
    ctx,pg=new(b); load10(pg); addimgs(pg,2)
    pg.evaluate("async()=>{const c=__nl.cases()[0];c.thumb=new Blob([new Uint8Array(300).fill(7)],{type:'image/jpeg'});await new Promise(r=>{const q=indexedDB.open('choco_nutri');q.onsuccess=()=>{const t=q.result.transaction('cases','readwrite');t.objectStore('cases').put(c);t.oncomplete=()=>{q.result.close();r()}}})}")
    pg.add_init_script("window.__u=0;(()=>{const o=URL.createObjectURL.bind(URL);URL.createObjectURL=function(x){window.__u++;return o(x)}})()")
    pg.reload(); pg.wait_for_function("__nl.cases().length==2"); pg.wait_for_timeout(1500); u=pg.evaluate('window.__u')
    T('H1 미리보기를 못 불러와도 다시 그리기는 몇 번 안에 멈춤(이전: 2초에 462번)',u<=10,u)
    T('H2 못 불러온 사진은 "미리보기 없음"으로 표시하고 나머지 사진은 정상',pg.inner_text('#cases').count('미리보기 없음')==1 and pg.evaluate("document.querySelectorAll('#cases img').length")==1)
    t0=pg.evaluate("()=>{const t=performance.now();const e=document.getElementById('pf_name');for(let i=0;i<50;i++){e.value='가'.repeat(i)}return performance.now()-t}")
    pg.fill('#pf_name','입력 시험'); T('H3 그 상태에서도 입력창이 바로 반응',pg.input_value('#pf_name')=='입력 시험' and t0<500,t0)
    ctx.close()
    # ===== S. 사진 저장 방식(문자열 저장 → 새로고침 후에도 읽힘)
    ctx,pg=new(b); load10(pg); addimgs(pg,2); pg.wait_for_timeout(400)
    raw=pg.evaluate("""async()=>new Promise(r=>{const q=indexedDB.open('choco_nutri');q.onsuccess=()=>{const g=q.result.transaction('cases').objectStore('cases').getAll();g.onsuccess=()=>r(g.result.map(o=>[typeof o.fullS,typeof o.thumbS,o.full===undefined,o.thumb===undefined,o.fullS.startsWith('data:image/jpeg')]))}})""")
    T('S1 저장소에는 사진이 파일이 아니라 문자열로 저장됨',len(raw)==2 and all(r==['string','string',True,True,True] for r in raw),raw)
    pg.reload(); pg.wait_for_function("__nl.cases().length==2"); pg.wait_for_timeout(600)
    ok=pg.evaluate("async()=>{const o=[];for(const c of __nl.cases()){try{const b=await __nl.readable(c.full);o.push(b.size>100)}catch(e){o.push(false)}}return o}")
    T('S2 새로고침 후 사진이 다시 읽히고 미리보기도 정상',ok==[True,True] and pg.inner_text('#cases').count('미리보기 없음')==0 and pg.evaluate("document.querySelectorAll('#cases img').length")==2,ok)
    ctx.close()
    # ===== L. 휴대폰·태블릿
    for vp in [(390,900),(820,1100)]:
        ctx,pg=new(b,vp); load10(pg); addimgs(pg,2); setc(pg,0,'in','시험용 알파볼',True)
        inject(pg,0,'open',raw_open(cand_open('시험용 알파볼 아주 긴 이름의 가상 후보 제품명입니다 테스트',.8,reason='둥근 모양이며 표면이 매끈하고 어두운 갈색이라 비슷해 보임. 아주 긴 외형 근거 문장을 넣어 줄바꿈을 시험합니다.'),cand_open('시험용 베타볼',.5)))
        inject(pg,0,'closed',raw_closed(pg,['시험용 알파볼'])); inject(pg,1,'open',raw_open(dec='unknown'))
        pg.evaluate("()=>{__nl.cases()[0].confirmed={pid:__nl.cases()[0].tp,from:'open'};__nl.ST.tsugar='50';__nl.drawAll();window.__x=0}")
        sw=pg.evaluate('document.documentElement.scrollWidth'); T(f'L-{vp[0]} 가로 넘침 없음(제품·후보·확정·추정·경고 표시 상태)',sw<=vp[0]+1,sw); ctx.close()
    b.close()
print(f"\n합계 {sum(res)} / {len(res)}"); sys.exit(0 if all(res) else 1)
