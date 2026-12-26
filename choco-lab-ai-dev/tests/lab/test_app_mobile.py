"""CHOCO SCAN 사용 시나리오 점검(에뮬레이션). 주의: 실제 아이폰/아이패드(Safari)가 아니라 Chromium의 아이폰·아이패드 화면·터치 에뮬레이션과 모의 AI입니다.
실제 기기·실제 AI 호출은 이 시험으로 확인되지 않습니다. 사용: python3 -I test_app_mobile.py"""
import json,os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); sys.argv=['x','0']
src=open(os.path.join(HERE,'test_app.py'),encoding='utf-8').read().split("with sync_playwright() as p:")[0].replace("os.path.dirname(os.path.abspath(__file__))",repr(HERE))
exec(src)
from PIL import Image
os.makedirs('/tmp/app_imgs',exist_ok=True)
for i in range(4): Image.new('RGB',(900,700),(120+i*8,70,45)).save(f'/tmp/app_imgs/p{i}.jpg','JPEG',quality=88)
open('/tmp/app_imgs/bad.jpg','wb').write(b'not an image at all'*20)
def up(pg,i,case,inp='#f_pick'):
    plan(pg,{'raw':case['modes']['closed']['ai_raw']},{'raw':case['modes']['open']['ai_raw']}); n=pg.evaluate('scans.length'); pg.set_input_files(inp,f'/tmp/app_imgs/p{i}.jpg')
    pg.wait_for_function(f"scans.length=={n+1}&&!scans[0].busy&&(scans[0].res.closed||scans[0].res.open||scans[0].error)",timeout=20000); pg.wait_for_timeout(150)
def setup(pg):
    pg.click('#b_preset0'); pg.wait_for_function("products.length==3"); pg.wait_for_timeout(200)
    pg.evaluate("async(R)=>{for(const p of products){const q=R.find(x=>x.name===p.name);await dbDel('products',p.id);p.id=q.id;await dbPut('products',p)}}",RP)
DEV={'iPhone 15':{'viewport':{'width':393,'height':852},'device_scale_factor':3,'is_mobile':True,'has_touch':True},
     'iPad(세로)':{'viewport':{'width':820,'height':1180},'device_scale_factor':2,'is_mobile':True,'has_touch':True},
     'iPad(가로)':{'viewport':{'width':1180,'height':820},'device_scale_factor':2,'is_mobile':True,'has_touch':True}}
with sync_playwright() as p:
    b=p.chromium.launch()
    for dn,kw in DEV.items():
        ctx=b.new_context(**kw); pg=ctx.new_page(); pg.errs=[]; pg.reqs=[]; pg.on('pageerror',lambda e:pg.errs.append(str(e)))
        pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None); pg.add_init_script(MOCK); pg.goto(URL); pg.wait_for_timeout(400)
        setup(pg)
        for i,c in enumerate(RC): up(pg,i%4,c)
        # 7. 화면·버튼·글자·업로드
        m=pg.evaluate("""()=>{
          const bad=[];
          document.querySelectorAll('button,label.btn,summary,select,input[type=text],input[type=number],textarea').forEach(e=>{
            const r=e.getBoundingClientRect();
            if(r.width>0&&r.height>0&&e.offsetParent!==null&&r.height<40)bad.push(e.tagName+':'+(e.textContent||e.id).slice(0,14)+':'+Math.round(r.height));
          });
          const small=[];
          document.querySelectorAll('input[type=text],input[type=number],select,textarea').forEach(e=>{
            if(e.offsetParent!==null&&parseFloat(getComputedStyle(e).fontSize)<16)small.push(e.id||e.tagName);
          });
          const vis=[...document.querySelectorAll('label.btn')].map(l=>{const r=l.getBoundingClientRect();return[l.textContent.trim().slice(0,8),Math.round(r.width),Math.round(r.height)]});
          return{bad,small,sw:document.documentElement.scrollWidth,cam:!!document.querySelector('#f_cam[capture]'),pick:document.querySelector('#f_pick').accept,vis};
        }""")
        T(f"[{dn}] 7-가로 넘침 없음, 카메라(capture)·앨범 입력 존재, 업로드 버튼 크기 44px 이상",m['sw']<=kw['viewport']['width']+1 and m['cam'] and m['pick']=='image/*' and all(v[2]>=44 for v in m['vis']),m)
        T(f"[{dn}] 7-눌러야 하는 버튼·선택 상자가 40px 이상(작은 버튼 없음)",not m['bad'],m['bad'])
        T(f"[{dn}] 7-입력 칸 글자 16px 이상(아이폰 Safari 자동 확대 방지)",not m['small'],m['small'])
        # 터치로 업로드 영역 탭 가능(요소가 가려지지 않음)
        pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(200)
        hit=pg.evaluate("""()=>{const l=document.querySelector('label.btn.big');const r=l.getBoundingClientRect();const e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return l.contains(e)}""")
        T(f"[{dn}] 7-'사진 찍기' 버튼 중앙을 눌렀을 때 다른 요소가 가리지 않음",hit)
        # 4. 섭취량 변경 → 모든 영양성분·분석 연동 (닥터유 카드)
        pg.evaluate("ST.tkcal='2000';ST.tsugar='50';ST.tprotein='60';drawAll()")
        idx=pg.evaluate("scans.findIndex(s=>decide(s).name==='닥터유 단백질볼')")
        pg.locator(f'#results [data-scan]').nth(idx).locator('input[data-amt]').fill('3'); pg.locator('#results [data-scan]').nth(idx).locator('input[data-amt]').dispatch_event('change'); pg.wait_for_timeout(400)
        r=pg.evaluate("""(i)=>{const s=scans[i];const c=document.querySelector(`[data-scan="${s.id}"]`);const g=k=>c.querySelector(`td[data-c="amt"][data-k="${k}"]`).getAttribute('data-v');
          return{v:['kcal','carb_g','sugar_g','protein_g','fat_g','sodium_mg'].map(g),t:c.innerText,ok:domCheck(c,s).ok,sv:c.querySelector('td[data-c="sv"][data-k="kcal"]').getAttribute('data-v')}}""",idx)
        T(f"[{dn}] 4-섭취량 1→3회분: 6개 영양성분이 모두 3배(777/57/36/36/45/240), 1회 제공량 열은 그대로(259), 분석 문장 '3회분'·목표 대비 39%·72%·60% 동시 변경, 표시값=DB 재계산",
          r['v']==['777','57','36','36','45','240'] and r['sv']=='259' and '3회분(1회 제공량 48g) 기준' in r['t'] and '2000kcal 중 39%' in r['t'] and '50g 중 72%' in r['t'] and '60g 중 60%' in r['t'] and r['ok'],r)
        # 8. 업로드 실패: 깨진 파일
        n=pg.evaluate('scans.length'); pg.set_input_files('#f_pick','/tmp/app_imgs/bad.jpg'); pg.wait_for_timeout(1200)
        T(f"[{dn}] 8-깨진 사진 파일 업로드: 앱이 멈추지 않고 안내 문구 표시, 카드 추가 없음",pg.evaluate('scans.length')==n and pg.is_visible('#toast') and len(pg.inner_text('#toast'))>3 and not pg.errs,(pg.inner_text('#toast'),pg.errs))
        T(f"[{dn}] 외부 네트워크 0건·오류 0",not pg.reqs and not pg.errs,(pg.reqs,pg.errs))
        if dn=='iPhone 15': pg.evaluate("window.scrollTo(0,0)"); pg.screenshot(path='/tmp/m_iphone_top.png'); pg.locator('#results [data-scan]').nth(5).screenshot(path='/tmp/m_card_unknown.png')
        if dn=='iPad(세로)': pg.screenshot(path='/tmp/m_ipad.png')
        ctx.close()
    # 5. 미등록 제품을 등록 제품으로 잘못 연결하지 않는가 (이름 유사도 오매칭 점검)
    ctx=b.new_context(**DEV['iPhone 15']); pg=ctx.new_page(); pg.errs=[]; pg.add_init_script(MOCK); pg.goto(URL); pg.wait_for_timeout(300); setup(pg)
    names=[('닥터유 프로틴바',''),('닥터유 에너지바',''),('닥터유 제로 초코볼',''),('닥터유 단백질 쿠키',''),('롯데 크런키 초콜릿',''),('롯데 가나 초콜릿',''),('크런키',''),('롯데 몰티져스',''),('몰티져스 밀크 초코볼','마즈'),('Maltesers',''),('몰트 초코볼 과자',''),('초코볼',''),('단백질볼',''),('프로틴볼',''),('Ver.B 초코볼',''),('오리온 마켓오 초코볼',''),('허쉬 초코볼',''),('트윅스',''),('몰트초코',''),('카카오 쿠키볼',''),('쿠키볼','')]
    rs=pg.evaluate("ns=>ns.map(([n,m])=>{let best=null,bs=0;products.forEach(c=>{const s=simName(n,m,c);if(s>bs){bs=s;best=c.name}});return[n,best,Math.round(bs*100)/100]})",names)
    fm=[r for r in rs if r[2]>=0.6]
    print('  [이름 유사도 점검] 0.6 이상(연결로 처리됨):',fm)
    ctx.close()
    b.close()
print(f"\n합계 {sum(res)} / {len(res)}")
