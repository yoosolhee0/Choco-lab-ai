    # ===================== 3단계: 자동 영양 분석 =====================
    ctx,pg=new(b); seed(pg)
    dr,ka,mt=RP[0]['id'],RP[1]['id'],RP[2]['id']
    A=pg.evaluate("""([a,b,c])=>[a,b,c].map(id=>{const A=analysisFor({amt:null},prodById(id));return{sc:A.sc,amt:A.amt,lines:A.lines,stray:strayNumbers(A.lines,A.used),rows:A.cmp.rows.map(r=>[r.name,r.v&&r.v.kcal,r.v&&r.v.sugar_g,r.v&&r.v.protein_g])}})""",[dr,ka,mt])
    T("3-닥터유 1회분: 열량 259·탄수 19·당류 12·단백질 12·지방 15(DB 값 그대로, 1회 기준)",A[0]['sc']['kcal']==259 and A[0]['sc']['carb_g']==19 and A[0]['sc']['sugar_g']==12 and A[0]['sc']['protein_g']==12 and A[0]['sc']['fat_g']==15,A[0]['sc'])
    T("3-몰트초코볼(100g 기준)은 기본 30g으로 환산: 열량 148.5, 당류 16.5, 단백질 1.8(기본값 표시)",A[2]['sc']['kcal']==148.5 and A[2]['sc']['sugar_g']==16.5 and A[2]['sc']['protein_g']==1.8 and A[2]['amt']['def'],A[2]['sc'])
    t0=' '.join(A[0]['lines'])
    T("3-분석 문장: 닥터유 당류 비중 63.2%(12÷19), 100kcal당 단백질 4.6g, 100g당 당류 25g·비교 3종 중 낮은 순 1위, 단백질 높은 순 1위",'63.2%' in t0 and '4.6g' in t0 and '25g' in t0 and '3종 중 낮은 순 1위' in t0 and '3종 중 높은 순 1위' in t0,t0)
    T("3-제품 비교: 100g당 값은 등록값/환산값으로만 구성(닥터유 539.6·당류25·단백질25, 카쿠볼 525.9·36.2·8.6, 몰트 495·55·6)",A[0]['rows']==[['닥터유 단백질볼',539.6,25,25],['롯데 크런키 카카오 쿠키볼 (카쿠볼)',525.9,36.2,8.6],['몰트초코볼',495,55,6]],A[0]['rows'])
    T("3-표시된 숫자는 모두 DB 값·사칙연산에서 나온 것(근거 없는 숫자 0개, 3제품)",all(not a['stray'] for a in A),[a['stray'] for a in A])
    # 목표 대비·섭취량 변경
    r=pg.evaluate("""([a])=>{ST.tkcal='2000';ST.tsugar='50';ST.tprotein='60';const A=analysisFor({amt:{servings:'2'}},prodById(a));const out={lines:A.lines.filter(x=>x.includes('하루')),sc:A.sc,stray:strayNumbers(A.lines,A.used)};ST.tkcal=ST.tsugar=ST.tprotein='';return out}""",[dr])
    T("3-섭취량 2회분·하루 목표 입력: 열량 518(2000 중 26%), 당류 24(50 중 48%), 단백질 24(60 중 40%)",r['sc']['kcal']==518 and any('26%' in x for x in r['lines']) and any('48%' in x for x in r['lines']) and any('40%' in x for x in r['lines']) and not r['stray'],r)
    # 결측: 0이 아님, 계산 생략
    r=pg.evaluate("""()=>{const p={id:'m1',name:'결측볼',maker:'',basis:'serving',serving_g:null,source:'직접입력',alias:[],kcal:150,carb_g:null,sugar_g:null,protein_g:3,fat_g:null,sodium_mg:null};products.push(p);const A=analysisFor({amt:null},p);const t=A.lines.join(' ');products.pop();return{sc:A.sc,t,stray:strayNumbers(A.lines,A.used)}}""")
    T("3-결측(당류·탄수화물·지방 없음, 1회 제공량 g 없음): 해당 값은 null, '정보 없음'으로 표시, 당류 비중·100g 비교는 계산하지 않음, 근거 없는 숫자 0",r['sc']['sugar_g'] is None and '정보 없음' in r['t'] and '당류 비중: 정보 없음' in r['t'] and '비교: 정보 없음' in r['t'] and not r['stray'],r)
    # 잘못된 섭취량 → 기본값
    r=pg.evaluate("""([a])=>{const A=analysisFor({amt:{servings:'abc'}},prodById(a));const B=analysisFor({amt:{servings:'-3'}},prodById(a));return[A.sc.kcal,B.sc.kcal,A.amt.def]}""",[dr])
    T("3-섭취량이 숫자가 아니거나 음수면 기본(1회분)으로 되돌리고 기본값 표시",r==[259,259,True],r)
    # 확정되지 않은 사진은 분석 없음(추정은 분석에 쓰지 않음)
    for c in RC: run_case(pg,c)
    rr=pg.evaluate("""()=>scans.slice(0,6).reverse().map(s=>{const r=analyzeScanResult(s);return{A:!!r.A,est:!!r.L.estimate}})""")
    T("[실제 AI 응답 재처리] 3-6장 중 5장은 분석 결과 생성, 미확인 1장은 분석 없음(추정 범위만, 분석·비교에 사용 안 함)",[x['A'] for x in rr]==[True]*5+[False] and rr[5]['est'],rr)
    T("3-isolation: 외부 네트워크 0·localStorage 미사용·오류 0",not pg.reqs and not pg.evaluate('window.__ls.length') and not pg.errs,(pg.reqs,pg.errs))
    ctx.close()
