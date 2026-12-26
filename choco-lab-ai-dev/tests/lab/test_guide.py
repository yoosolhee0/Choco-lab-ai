"""개인 섭취 가이드(MVP) 시험 — 작업본 nutri-app-guide 대상. [가상] 시험용 제품·프로필 값이며 실제 포장 검증이 아님.
확인: 프로필 검증/저장/수정, 검증 제품만 계산, 1회·100g 구분, 산식 표시, 정보 없음≠0, 기존 기능 보존, 외부 통신 없음."""
import os,json
from playwright.sync_api import sync_playwright
URL=os.environ.get('APP_URL','file:///mnt/user-data/outputs/choco-lab-ai-dev/spikes/nutri-app-guide/index.html')
res=[]
def T(n,ok,d=''):
    res.append(bool(ok));print(('PASS ' if ok else 'FAIL ')+n+(' | '+str(d)[:400] if (d and not ok) else ''))
CSV="""제품명,제조사,기준,1회제공량_g,열량_kcal,탄수화물_g,당류_g,단백질_g,지방_g,나트륨_mg,출처,바코드,비고,별칭
식약처가상볼,가상제조,100g,,500,60,30,8,25,100,식약처,,,
표시가상볼,가상제조,1회제공량,30,140,20,10,4,5,70,표시사항,,,
나트륨없는볼,가상제조,100g,,480,50,20,6,20,,식약처,,,
"""
def new(b):
    ctx=b.new_context(viewport={'width':390,'height':900});pg=ctx.new_page();pg.errs=[];pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e)))
    pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
    pg.goto(URL);pg.wait_for_timeout(500);return ctx,pg
def fill(pg,age='30',sex='m',h='175',w='70',act='a3',goal='keep',bud='200'):
    pg.fill('#g_age',age);pg.select_option('#g_sex',sex);pg.fill('#g_h',h);pg.fill('#g_w',w);pg.select_option('#g_act',act);pg.select_option('#g_goal',goal);pg.fill('#g_budget',bud)
with sync_playwright() as p:
    b=p.chromium.launch();ctx,pg=new(b)
    # --- 순수 계산 ---
    r=pg.evaluate("GUIDE.ref({age:30,sex:'m',height:175,weight:70,act:'a3',goal:'keep',budget:200})")
    T('BMR(남30/175/70)=1648.75',abs(r['bmr']-1648.75)<1e-9,r['bmr'])
    T('활동계수 1.55 적용',abs(r['tdee']-1648.75*1.55)<1e-9)
    f=pg.evaluate("GUIDE.ref({age:30,sex:'f',height:160,weight:50,act:'a1',goal:'lose',budget:100})")
    T('여성 BMR=10*50+6.25*160-150-161=1189',abs(f['bmr']-1189)<1e-9,f['bmr'])
    T('감량 목표계수 .85 적용, 참고 열량은 기초대사량 미만이 되지 않음',abs(f['ref']-1189*1.2*.85)<1e-9 and f['ref']>=f['bmr'],f)
    e=lambda x:pg.evaluate("x=>GUIDE.validate(x)",x)
    ok={'age':30,'sex':'m','height':175,'weight':70,'act':'a3','goal':'keep','budget':200}
    T('정상 프로필 오류 없음',e(ok)==[])
    T('미성년 나이 거부',len(e({**ok,'age':17}))==1)
    T('성별 없음 거부',len(e({**ok,'sex':''}))==1)
    T('간식 예산 비어 있으면 거부(임의 기본값 없음)',len(e({**ok,'budget':''}))==1)
    T('키·몸무게 범위 밖 거부',len(e({**ok,'height':50,'weight':900}))==2)
    T('소수 나이 거부',len(e({**ok,'age':30.5}))==1)
    # --- 제품 등록(가상) ---
    pg.evaluate("t=>importText(t,'보유CSV')",CSV);pg.wait_for_timeout(300);pg.evaluate("drawAll()")
    opts=pg.eval_on_selector_all('#g_prod option','o=>o.map(x=>x.textContent)')
    T('식약처 출처 제품만 선택 목록에 있음(B)',any('식약처가상볼' in o and '[B]' in o for o in opts) and not any('표시가상볼' in o for o in opts),opts)
    T('미검증(표시사항) 제품은 제외 목록에 사유와 함께 표시',('미검증' in pg.text_content('#g_excl')) and '표시가상볼' in pg.text_content('#g_excl'))
    # --- 프로필 입력/저장/수정 ---
    pg.click('#g_save');T('빈 프로필 저장 시 오류 표시',pg.is_visible('#g_err'))
    fill(pg);pg.click('#g_save');pg.wait_for_timeout(300)
    T('프로필 저장 메시지',('저장' in pg.inner_text('#g_msg')))
    pg.reload();pg.wait_for_timeout(700)
    T('새로고침 후 프로필 유지',pg.input_value('#g_age')=='30' and pg.input_value('#g_budget')=='200' and pg.input_value('#g_goal')=='keep')
    pg.fill('#g_budget','250');pg.click('#g_save');pg.wait_for_timeout(300);pg.reload();pg.wait_for_timeout(700)
    T('프로필 수정 저장',pg.input_value('#g_budget')=='250')
    # --- 가이드 ---
    v=pg.eval_on_selector_all('#g_prod option','o=>o.map(x=>[x.value,x.textContent])')
    pid=[x[0] for x in v if '식약처가상볼' in x[1]][0]
    pg.select_option('#g_prod',pid);pg.wait_for_timeout(300)
    out=pg.inner_text('#g_out')
    T('100g 기준 제품: 1회 제공량 g 없음 → 10g 단위로 계산(1회로 가정하지 않음)','10g' in out,out[:300])
    T('산식 표시(Mifflin·활동계수·÷)','Mifflin' in out and '1648.8' in out and '÷' in out and '0.5 단위 내림' in out)
    T('참고 섭취량 250÷50=5 → 5 × 10g',('참고 섭취량: 5' in out))
    T('개당 무게 모르면 1개당 미계산 안내','1개당' not in out.split('③')[0] or '계산하지 않습니다' in out)
    pg.fill('#g_unit','12');pg.click('#g_unitok');pg.wait_for_timeout(300);out=pg.inner_text('#g_out')
    T('개당 12g 입력 → 1개당 60kcal 환산(500×12/100)','1개당(12g)' in out and '60' in out,out[:400])
    T('참고 섭취량 250÷60=4.166 → 4(0.5 내림 4.0)','참고 섭취량: 4 개' in out and '4.2' in out,out[:600])
    T('고지 문구(의료적 처방 아님·효과 보장 안 함)','의료적 처방' in pg.inner_text('#gbox_body') and '보장하지 않' in out)
    T('개수별 표: 1~개 행과 예산 초과/이내 표시','섭취 개수별' in out and '예산 초과' in out and '예산 이내' in out,out[-300:])
    T('개수별 표 값: 5개=열량 300(60×5)','300' in out)
    # 나트륨 없음 → 정보 없음, 0 아님
    pid3=[x[0] for x in v if '나트륨없는볼' in x[1]][0];pg.select_option('#g_prod',pid3);pg.wait_for_timeout(300);out=pg.inner_text('#g_out')
    T('나트륨 누락은 "정보 없음"(0 아님)','정보 없음' in out)
    # --- A등급 표시 ---
    pg.click('#g_exc summary');pg.locator('#g_excl button',has_text='실제 포장과 대조함').first.click();pg.wait_for_timeout(200);pg.click('#dok');pg.wait_for_timeout(400)
    opts=pg.eval_on_selector_all('#g_prod option','o=>o.map(x=>x.textContent)')
    T('사용자 대조 표시 후 A등급으로 계산 대상 포함',any('표시가상볼' in o and '[A]' in o for o in opts),opts)
    v=pg.eval_on_selector_all('#g_prod option','o=>o.map(x=>[x.value,x.textContent])');pid2=[x[0] for x in v if '표시가상볼' in x[1]][0]
    pg.select_option('#g_prod',pid2);pg.wait_for_timeout(300);out=pg.inner_text('#g_out')
    T('1회 제공량 기준 제품: 1회 140kcal, 250÷140=1.78→1.5회','1회 제공량' in out and '참고 섭취량: 1.5 회' in out,out[:500])
    T('100g당 환산(140×100/30=466.7) 표시','466.7' in out)
    pg.click('#g_excl >> text=A 표시 취소');pg.wait_for_timeout(300)
    opts=pg.eval_on_selector_all('#g_prod option','o=>o.map(x=>x.textContent)')
    T('A 표시 취소 시 다시 제외',not any('표시가상볼' in o for o in opts))
    # --- 사진 카드 → 가이드 연결(모의 분석 결과, [가상]) ---
    pg.evaluate("pid=>{scans.unshift({id:'sx',name:'가상사진',at:new Date().toISOString(),res:{},bc:{n:'00000000000000'},override:{pid},amt:null});drawAll()}",pid)
    pg.wait_for_timeout(300)
    T('사진 카드에 가이드 버튼 표시',pg.locator('#results button[data-guide]').count()==1)
    pg.click('#results button[data-guide]');pg.wait_for_timeout(300)
    T('버튼 → 해당 제품이 가이드에 선택됨',pg.input_value('#g_prod')==pid)
    # --- 기존 기능 보존 / 안전 ---
    T('기존 입력 버튼 유지(사진·앨범·바코드·성분표)',all(pg.locator(s).count()==1 for s in ['#f_cam','#f_pick','#f_bc','#f_lab']))
    T('기존 제품 DB 값 불변(식약처가상볼 열량 500)',pg.evaluate("p=>prodById(p).kcal",pid)==500)
    T('제품 레코드에 등급 필드를 쓰지 않음',pg.evaluate("p=>!('grade' in prodById(p))&&!('verified' in prodById(p))",pid))
    T('외부 통신 없음',pg.reqs==[],pg.reqs)
    T('페이지 오류 없음',pg.errs==[],pg.errs)
    # 프로필 삭제
    pg.click('#g_del');pg.wait_for_timeout(200);pg.click('#dok');pg.wait_for_timeout(300)
    pg.select_option('#g_prod',pid);pg.wait_for_timeout(300)
    T('프로필 없으면 계산 대신 안내',('프로필을 먼저' in pg.inner_text('#g_out')))
    b.close()
t=len(res);f=res.count(False);print(f'TOTAL {t} FAIL {f}')
