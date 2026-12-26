"""CHOCO SCAN 7단계: 성분표 사진 읽기. [가상: 모의 AI 응답] = 시험이 AI의 응답(JSON)을 직접 만들어 넣음. 실제 AI가 실제 성분표 사진을 얼마나 정확히 읽는지는 '미검증'(실제 성분표 사진·실제 AI 호출로 확인 전).
앱이 하는 일(검산·확인 요구·무생성·미확정/확정 분리)만 검증한다."""
import json,os,copy
from playwright.sync_api import sync_playwright
URL=os.environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-app/index.html')
FX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fixtures','barcodes');C=json.load(open(FX+'/codes.json'))
IMG=FX+'/A_pack.jpg'
res=[]
def T(n,ok,d=''):
    res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:500] if (d and not ok) else ''))
MOCK="""window.__ai=0;window.__prompts=[];window.__next=null;window.claude={use:async n=>{if(n==='downloads')return{save:async()=>{}};return{limits:async()=>({images:true}),json:async(p,o)=>{window.__ai++;window.__prompts.push(p);const r=window.__next;if(r&&r.__err)throw Object.assign(new Error(r.__err),{code:r.code||'error'});return JSON.parse(JSON.stringify(r))}}}};"""
def nut(v,u):return {'value':v,'unit':u,'conf':.9}
def label(basis='per_100g',raw='100g당',amt=None,kcal=500,carb=60,sug=30,pro=8,fat=25,na=100,name='라벨초코볼',maker='라벨제조',country='대한민국',bc=None,**x):
    d={'legible':True,'product_name':{'text':name,'conf':.9},'maker':{'text':maker,'conf':.9},'country':{'text':country,'conf':.8},'barcode_digits':{'text':bc,'conf':.8},
       'basis':{'type':basis,'raw_text':raw,'amount_g':amt,'conf':.9},'nutrients':{'kcal':nut(kcal,'kcal'),'carb_g':nut(carb,'g'),'sugar_g':nut(sug,'g'),'protein_g':nut(pro,'g'),'fat_g':nut(fat,'g'),'sodium_mg':nut(na,'mg')},'notes':None}
    d.update(x);return d
def new(b,vp=(390,900)):
    ctx=b.new_context(viewport={'width':vp[0],'height':vp[1]});pg=ctx.new_page();pg.errs=[];pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e)));pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.add_init_script("window.__ls=[];['getItem','setItem'].forEach(m=>{const o=Storage.prototype[m];Storage.prototype[m]=function(...a){window.__ls.push(m);return o.apply(this,a)}});")
    pg.add_init_script(MOCK);pg.goto(URL);pg.wait_for_timeout(300);return ctx,pg
def go(pg,resp,via='#f_lab'):
    pg.evaluate("r=>{window.__next=r}",resp);pg.set_input_files(via,IMG);pg.wait_for_timeout(1500)
def card(pg):return pg.inner_text('#results .card')
def okbtn(pg):return not pg.locator('#lab_ok').is_disabled()
def confirm(pg):
    pg.click('#lab_ok');pg.wait_for_timeout(150);pg.click('#dok');pg.wait_for_timeout(400)

def typeall(pg,vals):
    for k,v in vals:
        pg.click(f'[data-lab-f={k}]');pg.wait_for_timeout(350);pg.keyboard.type(v)
    pg.wait_for_timeout(400)
V=[('kcal','480'),('carb_g','58'),('sugar_g','20'),('protein_g','9'),('fat_g','21.2'),('sodium_mg','90')]
with sync_playwright() as p:
    b=p.chromium.launch()
    for t in range(3):
        ctx,pg=new(b);go(pg,{'legible':False,'product_name':{'text':None,'conf':0},'nutrients':{}})
        pg.click('[data-lab-f=name]');pg.keyboard.type('손입력볼');pg.select_option('[data-lab-f=basis]','per100');pg.wait_for_timeout(300)
        typeall(pg,V)
        vals=[pg.input_value(f'[data-lab-f={k}]') for k,_ in V]
        T(f"[입력] 성분표 직접 입력: 칸을 차례로 눌러 입력해도 6개 값이 모두 남음(시도{t+1})",vals==[v for _,v in V],vals)
        T(f"[입력] 마지막 칸에 입력한 뒤 포커스 유지(재그리기 후에도 키보드 닫히지 않음)(시도{t+1})",pg.evaluate("document.activeElement.getAttribute('data-lab-f')")=='sodium_mg')
        pg.keyboard.press('Tab');pg.wait_for_timeout(500)
        T(f"[입력] 입력한 값이 초안(저장 모델)에도 반영(포커스를 떠난 뒤)(시도{t+1})",pg.evaluate("(()=>{const d=scans[0].lab.draft;return d.kcal===480&&d.carb_g===58&&d.sugar_g===20&&d.protein_g===9&&d.fat_g===21.2&&d.sodium_mg===90})()"))
        T(f"[입력] 확정 가능 상태(시도{t+1})",okbtn(pg));ctx.close()
    ctx,pg=new(b);go(pg,{'legible':False,'product_name':{'text':None,'conf':0},'nutrients':{}})
    pg.click('[data-lab-f=kcal]');pg.keyboard.type('48');pg.click('[data-lab-f=carb_g]');pg.keyboard.type('5')
    pg.click('[data-lab-f=kcal]');pg.keyboard.type('0');pg.wait_for_timeout(400)
    T("[입력] 칸을 옮겨 다시 돌아와 이어 입력(48→480)해도 값 유지",pg.input_value('[data-lab-f=kcal]')=='480' and pg.input_value('[data-lab-f=carb_g]')=='5',[pg.input_value('[data-lab-f=kcal]'),pg.input_value('[data-lab-f=carb_g]')]);ctx.close()
print("TOTAL",len(res),"FAIL",res.count(False))
