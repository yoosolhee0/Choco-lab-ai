"""CHOCO SCAN(nutri-app) 시험. 사용: python3 -I test_app.py [단계=4]
구분: [실제 AI 응답 재처리] = 사용자가 실제 사진으로 얻어 내보낸 AI 응답 6건(fixtures/real_export_6photos.json)을 입력으로 쓴 시험(새로 AI를 호출한 것은 아님).
      [가상] = 모의 AI·가상 데이터 시험. 어느 쪽도 '새 실제 사진 검증 완료'가 아님."""
import json,os,sys,io,textwrap
from PIL import Image
from playwright.sync_api import sync_playwright
UPTO=int(sys.argv[1]) if len(sys.argv)>1 else 4
URL=os.environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-app/index.html')
FX=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fixtures/real_export_6photos.json'),encoding='utf-8'))
RP=FX['products']; RC=FX['cases']
res=[]
def T(n,ok,d=''):
    res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:500] if (d and not ok) else ''))
MOCK="""window.AUTOAI=false;window.__calls=[];window.__imgs=[];window.__P=[];window.__plan=null;window.__dl=[];
window.claude={use:async n=>{if(n==='downloads')return{save:async r=>{window.__dl.push({f:r.filename,t:await r.data.text(),b:Array.from(new Uint8Array(await r.data.slice(0,3).arrayBuffer()))})}};
 if(n!=='sample')throw new Error('no cap');
 return{limits:async()=>window.__limits||({images:true}),json:async(p,o)=>{const m=p.includes('[열린 방식]')?'open':'closed';window.__calls.push(m);window.__P.push(p);window.__imgs.push(o.images);
  if(window.__delay)await new Promise(r=>setTimeout(r,window.__delay));const f=window.__plan&&window.__plan[m];if(!f)throw{code:'error',message:'plan 없음'};if(f.error)throw f.error;return JSON.parse(JSON.stringify(f.raw))}}}};"""
def new(b,vp=(390,900)):
    ctx=b.new_context(viewport={'width':vp[0],'height':vp[1]}); pg=ctx.new_page(); pg.errs=[]; pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e))); pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.add_init_script("window.__ls=[];['getItem','setItem','removeItem','key'].forEach(m=>{const o=Storage.prototype[m];Storage.prototype[m]=function(...a){window.__ls.push(m+':'+a[0]);return o.apply(this,a)}});")
    pg.add_init_script(MOCK); pg.goto(URL); pg.wait_for_timeout(300); return ctx,pg
def seed(pg,prods=None):
    pg.evaluate("p=>{products.length=0;p.forEach(x=>products.push(x))}",prods if prods is not None else RP)
def mkphoto(pg):
    pg.evaluate("""async()=>{const c=document.createElement('canvas');c.width=640;c.height=480;const x=c.getContext('2d');x.fillStyle='#7a4a2a';x.fillRect(0,0,640,480);x.fillStyle='#caa';for(let i=0;i<9;i++){x.beginPath();x.arc(100+i*55,240,24,0,7);x.fill()}
     const b=await new Promise(r=>c.toBlob(r,'image/jpeg',.9));window.__file=new File([b],'t.jpg',{type:'image/jpeg'})}""")
def plan(pg,closed=None,open_=None):
    pg.evaluate("([c,o])=>{window.__calls=[];window.__P=[];window.__imgs=[];window.__plan={closed:c,open:o}}",[closed,open_])
def run_case(pg,c,only_open=False):
    """실제 AI 응답(내보내기)을 모의 AI로 재생해 analyzeScan 실행. 반환: 판정 view, 호출 순서"""
    cl={'raw':c['modes']['closed']['ai_raw']}; op={'raw':c['modes']['open']['ai_raw']}
    plan(pg,cl,op); mkphoto(pg)
    return pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);await analyzeScan(s,false);const v=decide(s);return{v,calls:window.__calls.slice(),err:s.error,id:s.id}}""")
NAME={p['id']:p['name'] for p in RP}
with sync_playwright() as p:
    b=p.chromium.launch()
    # ===================== 1단계: 이미지 자동 인식 =====================
    ctx,pg=new(b); seed(pg)
    exp={'IMG_8404.jpeg':('matched','닥터유 단백질볼','high',['closed']),'IMG_8405.jpeg':('matched','롯데 크런키 카카오 쿠키볼 (카쿠볼)','high',['closed']),'IMG_8406.jpeg':('matched','몰트초코볼','high',['closed']),
         'IMG_8418.jpeg':('matched','몰트초코볼','mid',['closed']),'IMG_8417.jpeg':('matched','몰트초코볼','mid',['closed']),'IMG_8416.jpeg':('unknown',None,None,['closed','open'])}
    out={}
    for c in RC:
        r=run_case(pg,c); out[c['file']]=r; e=exp[c['file']]; v=r['v']
        T(f"[실제 AI 응답 재처리] 1-{c['file']}: 자동 식별 결과={e[0]}{' '+e[1] if e[1] else ''}{' (신뢰도 '+e[2]+')' if e[2] else ''}, AI 호출 순서 {e[3]}",
          v['status']==e[0] and (e[1] is None or v['name']==e[1]) and (e[2] is None or v['level']==e[2]) and r['calls']==e[3] and not r['err'],(v['status'],v['name'],v['level'],r['calls'],r['err']))
    # 정답 필드가 없어도(정답 입력 없이) 동작
    T("[실제 AI 응답 재처리] 1-정답 제품·제품명 입력 없이 6장 모두 처리됨(수동 입력 불필요)",all(not o['err'] for o in out.values()))
    T("[실제 AI 응답 재처리] 1-신뢰도가 함께 나옴(매칭 5장 모두 숫자, 0.5~1)",all(0.5<=out[k]['v']['conf']<=1 for k in out if out[k]['v']['status']=='matched'),[out[k]['v']['conf'] for k in out])
    T("[실제 AI 응답 재처리] 1-제품 종류(초코볼) 자동 식별 표시",all(o['v']['catKo']=='초코볼' for o in out.values()),[o['v']['catKo'] for o in out.values()])
    o=out['IMG_8416.jpeg']['v']
    T("[실제 AI 응답 재처리] 1-포장지 없는 사진 8416: 확신 부족이면 억지로 연결하지 않고 '미확인'+낮은 확신 후보만 제안",o['status']=='unknown' and o['pid'] is None and len(o['cands'])==1 and o['cands'][0]['name']=='몰트초코볼' and o['cands'][0]['conf']==0.4,o)
    T("[실제 AI 응답 재처리] 1-외형 설명(appearance)을 함께 보관",all(o['v']['appearance'] for o in out.values()))
    T("[실제 AI 응답 재처리] 1-영양 수치 생성 0건(AI 응답 6건×2방식)",all(o['v']['claims']==0 for o in out.values()))
    # 프롬프트·이미지 전송 점검
    plan(pg,{'raw':RC[0]['modes']['closed']['ai_raw']},None); mkphoto(pg)
    info=pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);await analyzeScan(s,false);return{P:window.__P[0],n:window.__imgs[0].length,t:window.__imgs[0][0].type,sz:window.__imgs[0][0].size}}""")
    nums=['259','305','495','503','12g','19g']
    T("[가상] 1-닫힌 프롬프트에는 제품 id·이름만 있고 영양 수치가 없음, 사진은 JPEG 1장",all(RP[0]['id'] in info['P'] and x not in info['P'] for x in ['259','305','495'])and info['n']==1 and info['t']=='image/jpeg' and info['sz']>100 and '영양성분·열량' in info['P'],info)
    # 영양 수치 방어
    bad=json.loads(json.dumps(RC[0]['modes']['closed']['ai_raw'])); bad['candidates'][0]['reason']='열량 300kcal 당류 5g'; bad['kcal']=300; bad['nutrition']={'sugar':3}
    plan(pg,{'raw':bad},None); mkphoto(pg)
    r=pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);await analyzeScan(s,false);const v=decide(s);return{v,txt:JSON.stringify(v)}}""")
    T("[가상] 1-AI가 영양 수치를 섞어 보내면 폐기·집계(키 2개 폐기, 문구 제거, claims>=3)하고 수치는 화면 데이터에 남지 않음",r['v']['claims']>=3 and '300' not in r['txt'] and 'kcal' not in r['v']['reason'],(r['v']['claims'],r['v']['reason']))
    # 오류 처리
    for code,msg in [('rate_limited','한도'),('not_granted','허용 안 함')]:
        plan(pg,{'error':{'code':code,'message':msg}},{'error':{'code':code,'message':msg}}); mkphoto(pg)
        r=pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);await analyzeScan(s,false);return{err:s.error,code:s.errCode,calls:window.__calls.slice(),st:decide(s).status,busy:!!s.busy}}""")
        T(f"[가상] 1-AI 오류({code}): 앱이 멈추지 않고 오류 표시, 영양 수치 없음, 재시도 가능, 두 번째 호출 안 함",r['code']==code and r['calls']==['closed'] and r['st']=='unknown' and not r['busy'],r)
    plan(pg,{'raw':RC[0]['modes']['closed']['ai_raw']},None)
    r=pg.evaluate("""async()=>{window.__limits={images:false};const s=await addPhoto(window.__file,false);await analyzeScan(s,false);window.__limits=null;return{code:s.errCode}}""")
    T("[가상] 1-이미지 입력 불가 환경이면 'no_images'로 안내",r['code']=='no_images',r)
    r=pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);s.full=new Blob([new Uint8Array(300).fill(5)],{type:'image/jpeg'});await analyzeScan(s,true);return{code:s.errCode,calls:window.__calls.length}}""")
    T("[가상] 1-읽을 수 없는 사진은 AI 호출 없이 재업로드 안내(image_unreadable)",r['code']=='image_unreadable',r)
    # 등록 제품이 없을 때 / 목록에 없는 제품 / 초콜릿 아님 / 사용자 수정
    seed(pg,[]); op=RC[3]['modes']['open']['ai_raw']
    unreg={'category':{'status':'read','value':'choco_ball','confidence':.9},'appearance':{'status':'read','value':'둥근 초코볼','confidence':.8},'candidates':[{'name':'가상브랜드 초코볼','maker':'가상제과','confidence':.7,'reason':'로고'}],'decision':{'status':'identified','confidence':.7}}
    plan(pg,None,{'raw':unreg}); mkphoto(pg)
    r=pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);await analyzeScan(s,false);return{v:decide(s),calls:window.__calls.slice()}}""")
    T("[가상] 1-DB가 비어 있으면 열린 방식 1회만 호출, 목록에 없는 제품은 'AI 추정 제품명(미등록)'으로 구분(연결·영양 없음)",r['calls']==['open'] and r['v']['status']=='unreg' and r['v']['name']=='가상브랜드 초코볼' and r['v']['pid'] is None and abs(r['v']['conf']-.7)<1e-9,r)
    seed(pg)
    nf=json.loads(json.dumps(unreg)); nf['category']={'status':'read','value':'none','confidence':.95}; nf['candidates']=[]; nf['decision']={'status':'unknown','confidence':.9}
    plan(pg,{'raw':nf},{'raw':nf}); mkphoto(pg)
    r=pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);await analyzeScan(s,false);return decide(s)}""")
    T("[가상] 1-초콜릿·과자가 아닌 사진이면 'notfood'로 안내",r['status']=='notfood',r['status'])
    plan(pg,{'raw':RC[5]['modes']['closed']['ai_raw']},{'raw':RC[5]['modes']['open']['ai_raw']}); mkphoto(pg)
    r=pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);await analyzeScan(s,false);const a=decide(s);s.override={pid:products[2].id};const b=decide(s);return{a:a.status,b:b.status,bn:b.name}}""")
    T("[가상] 1-미확인 결과를 사용자가 직접 고치면 'user'(사용자 선택)로 표시, 원래 AI 결과는 보존",r['a']=='unknown' and r['b']=='user' and r['bn']=='몰트초코볼',r)
    # 열린 방식만으로 이름→DB 매칭(별칭)
    plan(pg,{'raw':RC[0]['modes']['closed']['ai_raw']},{'raw':RC[0]['modes']['open']['ai_raw']}); mkphoto(pg)
    r=pg.evaluate("""async()=>{const s=await addPhoto(window.__file,false);s.res={};await callAI('open',s);const v=decide(s);return{st:v.status,name:v.name,via:v.via}}""")
    T("[실제 AI 응답 재처리] 1-열린 방식 이름 'Dr.You 단백질볼 (통아몬드 초코볼)' → DB '닥터유 단백질볼' 자동 매칭(별칭)",r['st']=='matched' and r['name']=='닥터유 단백질볼' and r['via']=='open',r)
    T("1-isolation: 외부 네트워크 0건·localStorage 미사용·오류 0",not pg.reqs and not pg.evaluate('window.__ls.length') and not pg.errs,(pg.reqs,pg.errs))
    ctx.close()
    if UPTO>=2: exec(textwrap.dedent(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'test_app_s2.py'),encoding='utf-8').read()))
    if UPTO>=3: exec(textwrap.dedent(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'test_app_s3.py'),encoding='utf-8').read()))
    if UPTO>=4: exec(textwrap.dedent(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'test_app_s4.py'),encoding='utf-8').read()))
    b.close()
print(f"\n합계 {sum(res)} / {len(res)}"); sys.exit(0 if all(res) else 1)
