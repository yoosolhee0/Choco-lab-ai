    # ===================== 2단계: DB 자동 연결 =====================
    ctx,pg=new(b); seed(pg)
    dr=RP[0]['id']; ka=RP[1]['id']; mt=RP[2]['id']
    # 닥터유: 1회 제공량 기준(48g) → 100g 환산, 몰트: 100g 기준 → 1회 제공량 정보 없음
    nv=pg.evaluate("ps=>ps.map(id=>nview(prodById(id)))",[dr,ka,mt])
    T("2-닥터유(1회 48g 기준): 1회 제공량=등록값 그대로, 100g당=환산값(계산) 539.6kcal·25g·당류25g",nv[0]['svKind']=='등록값' and nv[0]['sv']['kcal']==259 and nv[0]['p100Kind']=='환산값(계산)' and nv[0]['p100']['kcal']==539.6 and nv[0]['p100']['sugar_g']==25 and nv[0]['p100']['protein_g']==25,nv[0])
    T("2-카쿠볼(1회 58g 기준): 100g당 환산 kcal 525.9(소수 1자리), 단백질 8.6",nv[1]['p100']['kcal']==525.9 and nv[1]['p100']['protein_g']==8.6,nv[1]['p100'])
    T("2-몰트초코볼(100g 기준): 100g당=등록값, 1회 제공량은 '정보 없음'(제공량 g 미등록이라 환산 안 함, 0으로 두지 않음)",nv[2]['p100Kind']=='등록값' and nv[2]['p100']['kcal']==495 and nv[2]['sv'] is None and nv[2]['svKind'] is None,nv[2])
    # 결측은 0이 아님
    r=pg.evaluate("""()=>{const p={id:'x',name:'결측볼',maker:'',basis:'serving',serving_g:30,source:'직접입력',alias:[],kcal:150,carb_g:null,sugar_g:null,protein_g:3,fat_g:null,sodium_mg:null};const n=nview(p);return[n.sv.sugar_g,n.p100.sugar_g,n.p100.kcal]}""")
    T("2-영양값이 비어 있으면 0이 아니라 null(정보 없음)로 유지되고 환산해도 null",r[0] is None and r[1] is None and r[2]==500,r)
    # 6개 실제 응답 → 연결 결과 (실제 AI 응답 재처리)
    outs=[]
    for c in RC:
        r=run_case(pg,c); outs.append(r)
    lk=pg.evaluate("""()=>scans.slice(0,6).reverse().map(s=>{const L=linkScan(s);return{st:L.status,pid:L.confirmed&&L.confirmed.p.id,ident:L.confirmed&&L.confirmed.identification,est:!!L.estimate,estps:L.estimate&&L.estimate.ps.map(p=>p.name)}})""")
    want=[dr,ka,mt,mt,mt,None]
    T("[실제 AI 응답 재처리] 2-사진 6장 → DB 자동 연결 결과가 올바른 제품(정답은 사용자가 알려 준 제품)과 일치(5장), 1장은 미연결",[x['pid'] for x in lk]==want,lk)
    T("[실제 AI 응답 재처리] 2-연결된 5장은 '확인된 DB 값 + 식별은 AI 추정'으로 표시 구분, 미확인 1장은 확인값 없이 유사 제품 추정(몰트초코볼 후보)만",all(x['ident']=='AI 식별(추정)' for x in lk[:5]) and lk[5]['est'] and lk[5]['estps']==['몰트초코볼'] and lk[5]['pid'] is None,lk[5])
    # 추정은 같은 기준 제품 범위만, 서로 다른 기준 섞지 않음
    r=pg.evaluate("""()=>{const v={cands:[{pid:products[0].id},{pid:products[2].id},{pid:products[1].id}]};const e=estimateFor(v);return{b:e.basis,n:e.ps.map(p=>p.name),k:e.rows.find(r=>r.k==='kcal')}}""")
    T("2-유사 제품 추정: 기준이 다른 제품(100g 기준)은 섞지 않고 같은 기준(1회 제공량)끼리만 범위 계산",r['b']=='serving' and len(r['n'])==2 and r['k']['min']==259 and r['k']['max']==305,r)
    # 이름 매칭 엄격화: 미등록 제품을 등록 제품으로 잘못 연결하지 않는가
    NOT_REG=['초코볼','쿠키볼','단백질볼','프로틴볼','닥터유 프로틴바','닥터유 에너지바','닥터유 제로 초코볼','닥터유 단백질 쿠키','롯데 크런키 초콜릿','롯데 가나 초콜릿','크런키','카카오 쿠키볼','Ver.B 초코볼','몰티져스 밀크 초코볼','Maltesers','허쉬 초코볼','오리온 마켓오 초코볼']
    REG=[('Dr.You 단백질볼 (통아몬드 초코볼)','닥터유 단백질볼'),('Dr.You 단백질볼','닥터유 단백질볼'),('닥터유 단백질볼','닥터유 단백질볼'),('크런키 카카오 쿠키볼 (CRUNKY CACAO COOKIE BALL)','롯데 크런키 카카오 쿠키볼 (카쿠볼)'),('카쿠볼','롯데 크런키 카카오 쿠키볼 (카쿠볼)'),('롯데 크런키 카카오 쿠키볼','롯데 크런키 카카오 쿠키볼 (카쿠볼)'),('Malt chocoball (몰트초코볼) - Zero Sugar, High Protein & Fiber','몰트초코볼'),('Ver.B 몰트초코볼 (Malt chocoball)','몰트초코볼'),('몰트초코볼','몰트초코볼')]
    r=pg.evaluate("""([a,b])=>{const m=n=>{let best=null,bs=0;products.forEach(c=>{const s=simName(n,'',c);if(s>bs){bs=s;best=c.name}});return bs>=MATCH_MIN?best:null};return{fm:a.map(n=>[n,m(n)]).filter(x=>x[1]),rm:b.map(([n,w])=>[n,m(n),w]).filter(x=>x[1]!==x[2])}}""",[NOT_REG,REG])
    T("2-이름 매칭: 미등록 제품 이름 17개(일반 이름·비슷한 다른 제품)를 등록 제품으로 연결하지 않음(오연결 0)",not r['fm'],r['fm'])
    T("2-이름 매칭: 실제 AI가 낸 표기·별칭·괄호 병기 9개는 올바른 등록 제품으로 연결",not r['rm'],r['rm'])
    # DB 관리
    r=pg.evaluate("""async()=>{products.length=0;const a=await importText(PRESET,'직접입력');const n1=products.length;const b=await importText(PRESET,'직접입력');return{n1,n2:products.length,added:a.added.length,skip:b.skipped.length,m:products.find(p=>p.name==='몰트초코볼')}}""")
    T("2-내 제품 3종 한 번에 등록(닥터유·카쿠볼·몰트초코볼 100g 495/66/55/6/23/108), 다시 해도 중복 없음",r['n1']==3 and r['n2']==3 and r['added']==3 and r['m']['basis']=='per100' and r['m']['kcal']==495 and r['m']['sodium_mg']==108,r)
    r=pg.evaluate("""async()=>{const x=await addProductRec({name:'가상볼',maker:'',basis:'serving',serving_g:'30',kcal:'150',carb_g:'18',sugar_g:'9',protein_g:'3',fat_g:'7',sodium_mg:'',source:'직접입력'});const y=await addProductRec({name:'가상볼',maker:'',basis:'serving',serving_g:'30',kcal:'150',source:'직접입력'});const z=await addProductRec({name:'이상볼',basis:'serving',serving_g:'30',kcal:'abc',source:'직접입력'});const w=await addProductRec({name:'출처없음',kcal:'1'});return{x:x.ok,xs:x.p.sodium_mg,y:y.ok,ye:y.errs,z:z.ok,w:w.ok}}""")
    T("2-직접 등록: 빈 칸=null, 중복·숫자 아님·출처 없음은 저장 거부",r['x'] and r['xs'] is None and not r['y'] and not r['z'] and not r['w'],r)
    r=pg.evaluate("""async()=>{const id=products.find(p=>p.name==='가상볼').id;await deleteProduct(id);return products.some(p=>p.id===id)}""")
    T("2-제품 삭제",r is False,r)
    T("2-isolation: 외부 네트워크 0·localStorage 미사용·오류 0",not pg.reqs and not pg.evaluate('window.__ls.length') and not pg.errs,(pg.reqs,pg.errs))
    ctx.close()
