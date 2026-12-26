/* ================= 최종 결과 화면 · 쉬운 설명 · 대안 추천 · 제품명 검색 (작업본에서만 추가) =================
   원칙: 숫자는 DB 값의 사칙연산만. 비교·추천은 등급 A·B 제품끼리만(100g 기준). 근거가 없으면 만들지 않고 "비교할 검증 제품이 없습니다"로 표시. AI는 문장만 쓰고 숫자는 주어진 값만 인용(어기면 문장 제외). */
const GEN_REF={kcal:2000,carb_g:324,sugar_g:100,protein_g:55,fat_g:54,sodium_mg:2000},GEN_SNACK=200;
const GAI={},ALT={},DONE={};const gaiKey=d=>d.pid+'|'+d.count+(d.budgetKcal==null?'|lite':'');
const G_BAD=/처방|진단|치료|완치|보장|살이 빠|확실히|반드시 먹|질병을 예방|약을 |의사 대신/;
const G_AIKEYS=[['summary','영양학적 특징(한 줄 요약)'],['sugarfat','당류와 지방의 장단점'],['protein','단백질의 장단점'],['pros','제품의 장점'],['cons','제품의 아쉬운 점'],['guide','내 목표를 고려한 섭취 가이드'],['watch','섭취 시 주의할 점'],['balance','다른 식사·간식과 균형 맞추기'],['pairing','함께 먹으면 좋은 음식 조합(대체 간식 아이디어)']];
function gSanitize(raw,data){const allow=new Set((JSON.stringify(data).match(/\d+(?:\.\d+)?/g)||[]).map(x=>String(Number(x))));let drop=0;const o={};
 G_AIKEYS.forEach(([k])=>{const a=Array.isArray(raw&&raw[k])?raw[k]:(typeof(raw&&raw[k])==='string'?[raw[k]]:[]);o[k]=[];a.slice(0,3).forEach(t=>{t=String(t==null?'':t).trim();if(!t)return;
  const nums=(t.match(/\d+(?:\.\d+)?/g)||[]).map(x=>String(Number(x)));if(t.length>140||G_BAD.test(t)||nums.some(x=>!allow.has(x))){drop++;return}o[k].push(t)})});o.drop=drop;return o}
function gShowAI(r,pre){pre=pre||'';const B=$(pre+'g_aiout');if(!B)return;B.textContent='';
 B.append(h('div',{class:'note'},'AI 설명 — 일반 정보이며 앱의 계산값이 아닙니다. 새 수치는 만들지 않도록 제한하고, 규칙에 맞지 않는 문장은 제외했습니다.'+(r.drop?` (제외 ${r.drop}문장)`:'')));let any=false;
 G_AIKEYS.forEach(([k,t])=>{if(r[k]&&r[k].length){any=true;B.append(h('b',{},t),h('ul',{class:'ins'},...r[k].map(x=>h('li',{},x))))}});
 if(!any)B.append(h('div',{class:'note'},'사용할 수 있는 설명이 없습니다. 위 계산 결과는 그대로 유효합니다.'))}
async function gExplain(data,pre){pre=pre||'';const B=$(pre+'g_aiout');B.textContent='';B.append(h('div',{class:'ban neu'},h('span',{class:'spin'}),'AI가 설명을 만들고 있습니다…'));
 const prompt=`[설명 방식] 당신은 영양 정보를 일반인이 이해하기 쉬운 문장으로 풀어 설명하는 도우미입니다. 아래 계산 결과(JSON)를 보고 한국어로 설명하세요.
규칙: ① 새로운 숫자·수치를 만들지 말고, 숫자를 쓰려면 JSON에 있는 값만 그대로 인용하세요. ② 질병 진단·치료·처방·효과 보장 표현 금지. ③ 새로운 섭취량을 권장하지 말고 이미 계산된 참고 섭취량만 언급하세요. ④ 문장은 140자 이내, 항목마다 최대 3문장. ⑤ JSON에서 null인 영양소는 "정보 없음"이므로 추측하거나 언급하지 말고, 필요하면 "정보 없음"이라고만 쓰세요. ⑥ JSON의 confirmed가 false이면 영양값이 확인 전 값이라는 점을 summary나 watch에 한 문장 포함하세요. ⑦ guide는 이미 계산된 참고 섭취량·간식 예산·선택 개수를 풀어 설명하되 새 섭취량을 만들지 마세요. ⑧ pairing은 특정 제품명·수치 없이 일반적인 음식 종류(예: 채소, 달걀, 무가당 요거트)만 제시하세요. ⑨ JSON에 budgetKcal·goal이 없으면 사용자가 내 정보를 입력하지 않은 것입니다. 이때 guide에는 JSON의 generalDailyKcal·generalSnackKcal·referenceAmount·pctOfDailyReference에 이미 계산된 '일반 성인 기준' 값만 인용해 쉬운 문장으로 풀어 쓰고(개인 맞춤처럼 말하지 말고), 마지막에 '내 정보를 입력하면 내 기준으로 다시 계산됩니다'를 덧붙이세요.
JSON으로만 답하세요: {"summary":["영양학적 특징을 쉬운 문장으로"],"sugarfat":["당류·지방의 장단점"],"protein":["단백질의 장단점"],"pros":["장점"],"cons":["아쉬운 점"],"guide":["내 목표를 고려한 섭취 가이드"],"watch":["섭취 시 주의할 점"],"balance":["다른 식사·간식과 균형을 맞추는 일반적인 방법"],"pairing":["함께 먹으면 좋은 음식 종류"]}
계산 결과: ${JSON.stringify(data)}`;
 try{const sm=(typeof claude==='undefined')?null:await claude.use('sample').catch(()=>null);if(!sm)throw new Error('unavailable');
  const v=await sm.json(prompt,{modelTier:ST.tier,cache:false});const r=gSanitize(v,data);GAI[gaiKey(data)]=r;gShowAI(r,pre)}
 catch(e){B.textContent='';B.append(h('div',{class:'ban no','data-aierr':'1'},h('b',{},'AI 분석을 가져오지 못했습니다'),h('div',{class:'note'},'연결 실패이거나 이 환경에서 AI를 쓸 수 없는 경우입니다. 앱이 계산한 영양 분석과 가이드는 그대로 유효합니다. 잠시 후 다시 시도해 주세요.'),h('button',{class:'pri','data-retry':'1',on:{onclick:()=>gExplain(data,pre)}},'다시 시도')))}}

/* 검증 제품들의 100g 기준 값 */
function gP100(p){return p.basis==='per100'?Object.fromEntries(NUT.map(([k])=>[k,p[k]==null?null:p[k]])):(hasG(p)?gScale(p,100):null)}
function gPool(){return products.filter(gEligible).map(p=>({p,v:gP100(p)})).filter(x=>x.v&&x.v.kcal>0)}
/* 쉬운 설명(앱이 계산한 사실 문장) */
function gPlain(p,n,tot){const v=gP100(p),L=[],f=x=>gf(gr(x));
 if(v){L.push(`100g 기준으로 열량 ${v.kcal==null?'정보 없음':f(v.kcal)+' kcal'}, 당류 ${v.sugar_g==null?'정보 없음':f(v.sugar_g)+' g'}, 단백질 ${v.protein_g==null?'정보 없음':f(v.protein_g)+' g'}, 지방 ${v.fat_g==null?'정보 없음':f(v.fat_g)+' g'}입니다.`);
  if(v.sugar_g!=null&&v.carb_g>0)L.push(`탄수화물 ${f(v.carb_g)} g 중 당류가 ${f(v.sugar_g)} g으로 ${f(v.sugar_g/v.carb_g*100)}%를 차지합니다.`);
  if(v.fat_g!=null&&v.kcal>0)L.push(`지방 ${f(v.fat_g)} g은 열량으로 환산하면(9 kcal/g) 전체 열량의 약 ${f(v.fat_g*9/v.kcal*100)}%입니다.`);
  if(v.protein_g!=null&&v.kcal>0)L.push(`열량 100 kcal당 단백질은 ${f(v.protein_g/v.kcal*100)} g, 당류는 ${v.sugar_g==null?'정보 없음':f(v.sugar_g/v.kcal*100)+' g'}입니다.`)}
 else L.push('1회 제공량 g 정보가 없어 100g 기준 해석은 할 수 없습니다.');
 if(tot&&tot.kcal!=null)L.push(`선택한 ${gf(n)}개(단위) 합계는 열량 ${f(tot.kcal)} kcal${tot.sugar_g!=null?', 당류 '+f(tot.sugar_g)+' g':''}${tot.protein_g!=null?', 단백질 '+f(tot.protein_g)+' g':''}입니다.`);
 return L}
/* 장점·아쉬운 점: 검증된 등록 제품 3종 이상일 때만 상대 순위로 판단(절대 기준을 임의로 만들지 않음) */
function gMe(p,pool){const m=pool.find(x=>x.p.id===p.id);if(m)return m;const v=gP100(p);return v&&v.kcal>0?{p,v}:null}
function gProsCons(p){let pool=gPool();const me=gMe(p,pool);if(me&&!pool.some(x=>x.p.id===p.id))pool=pool.concat(me);const pros=[],cons=[];if(!me)return{pros,cons,note:'100g 기준 값을 계산할 수 없어 장단점 비교를 하지 않았습니다.'};
 if(pool.length<3)return{pros,cons,note:`비교할 검증 제품이 ${pool.length}종뿐이라(3종 이상 필요) 앱 기준 장단점은 표시하지 않습니다.`};
 [['sugar_g','당류',false],['protein_g','단백질',true],['kcal','열량',false],['fat_g','지방',false]].forEach(([k,l,desc])=>{const a=pool.filter(x=>x.v[k]!=null);if(a.length<3||me.v[k]==null)return;
  const ord=[...a].sort((x,y)=>desc?y.v[k]-x.v[k]:x.v[k]-y.v[k]),rk=ord.findIndex(x=>x.p.id===p.id)+1,t=`100g당 ${l} ${gf(gr(me.v[k]))}${k==='kcal'?' kcal':' g'} — 검증 제품 ${a.length}종 중 ${desc?'많은':'낮은'} 순 ${rk}위`;
  if(rk<=Math.ceil(a.length/3))pros.push(t);else if(rk>a.length-Math.ceil(a.length/3))cons.push(t)});
 return{pros,cons,note:`비교 대상: 등급 A·B 등록 제품 ${pool.length}종(100g 기준). 순위는 앱 안의 상대 비교이며 영양학적 좋고 나쁨의 판정이 아닙니다.`}}
/* 대안: 검증된 등록 제품만. 100g 기준 비교(실제 한 번에 먹는 양은 제품마다 다름). */
function gAlternatives(p,goal,extra){const pool=gPool(),me=gMe(p,pool);if(!me)return{err:'100g 기준 값을 계산할 수 없어 대안을 찾지 못했습니다.'};
 const o=pool.filter(x=>x.p.id!==p.id).concat((extra||[]).filter(x=>x.v&&x.v.kcal>0&&x.p.name!==p.name));const fmt=x=>({p:x.p,v:x.v});const sg=(x)=>x.v.sugar_g,pr=(x)=>x.v.protein_g,k=(x)=>x.v.kcal;
 const lowSugar=me.v.sugar_g==null?[]:o.filter(x=>sg(x)!=null&&sg(x)<me.v.sugar_g).sort((a,b)=>sg(a)-sg(b)).slice(0,3).map(fmt);
 const hiProt=me.v.protein_g==null?[]:o.filter(x=>pr(x)!=null&&pr(x)>me.v.protein_g).sort((a,b)=>pr(b)-pr(a)).slice(0,3).map(fmt);
 const s100=x=>x.v.sugar_g==null?null:x.v.sugar_g/k(x)*100,p100=x=>x.v.protein_g==null?null:x.v.protein_g/k(x)*100;let fit=[],fitTxt='';
 if(goal==='gain'){fitTxt='목표(근력·체중 증가): 100g당 단백질이 더 많고 열량이 같거나 높은 제품';if(me.v.protein_g!=null)fit=o.filter(x=>pr(x)!=null&&pr(x)>me.v.protein_g&&k(x)>=k(me)).sort((a,b)=>pr(b)-pr(a)).slice(0,3).map(fmt)}
 else{fitTxt=`목표(${goal==='lose'?'체중 감량 관리':'체중 유지'}): 열량 100 kcal당 당류가 같거나 낮고 단백질은 같거나 높은 제품`;if(s100(me)!=null&&p100(me)!=null)fit=o.filter(x=>s100(x)!=null&&p100(x)!=null&&s100(x)<=s100(me)&&p100(x)>=p100(me)&&(s100(x)<s100(me)||p100(x)>p100(me))).sort((a,b)=>p100(b)-p100(a)).slice(0,3).map(fmt)}
 const cn=me.v.sugar_g==null?0:CAND.filter(c=>c.sugar_g!=null&&c.sugar_g<me.v.sugar_g).length;
 return{n:pool.length,nweb:(extra||[]).length,lowSugar,hiProt,fit,fitTxt,candLower:cn}}
function gAltList(title,arr,empty,cols){const d=h('div',{},h('b',{},title));if(!arr.length)d.append(h('div',{class:'note'},empty));else arr.forEach(x=>d.append(h('div',{class:'prod'},h('b',{},x.p.name),x.p.maker?' · '+x.p.maker:'',h('span',{class:'conf'},gGrade(x.p)?` [${gGrade(x.p)}]`:' [웹 확인·미확정]'),h('div',{class:'note'},cols(x)),...(x.p.prov&&x.p.prov.sources?x.p.prov.sources.slice(0,2).map(u=>h('div',{class:'note'},h('a',{href:u,target:'_blank',rel:'noopener noreferrer'},u))):[]))));return d}
function gAltSection(p,pre){
 const altW=ALT[p.id],alt=gAlternatives(p,(GPROF&&GPROF.goal)||'keep',altW&&altW.items?altW.items:[]);const unc=!gEligible(p);const aD=h('div',{id:pre+'alt',class:'est','data-sec':'6. 대체 제품·간식 추천'},h('b',{},'6. 대체 제품·간식 추천'));
 if(alt.err)aD.append(h('div',{class:'note'},alt.err));else{
  aD.append(h('div',{class:'note'},`비교 대상: 실제 DB에 등록된 등급 A·B 제품 ${alt.n}종${alt.nweb?' + 웹 검색으로 영양정보 출처가 확인된 제품 '+alt.nweb+'종(미확정)':''}(100g 기준). 근거 없는 제품·수치는 만들지 않습니다. 실제 한 번에 먹는 양은 제품마다 다르니 포장 표시를 확인하세요.`));
  const E='조건에 맞는 검증된 등록 제품이 없습니다.';
  aD.append(gAltList('당류가 더 낮은 제품',alt.lowSugar,E,x=>`100g당 당류 ${gf(gr(x.v.sugar_g))} g (현재 ${gf(gr(gP100(p).sugar_g))} g) · 열량 ${gf(gr(x.v.kcal))} kcal`),
   gAltList('단백질이 더 높은 제품',alt.hiProt,E,x=>`100g당 단백질 ${gf(gr(x.v.protein_g))} g (현재 ${gf(gr(gP100(p).protein_g))} g) · 열량 ${gf(gr(x.v.kcal))} kcal`),
   h('div',{class:'note'},alt.fitTxt),gAltList(GPROF&&GPROF.goal?'내 목표에 더 맞는 제품':'당류·단백질 균형이 더 좋은 제품(내 정보 없음 — 체중 유지 기준)',alt.fit,E,x=>`100g당 열량 ${gf(gr(x.v.kcal))} kcal · 100kcal당 당류 ${x.v.sugar_g==null?'정보 없음':gf(gr(x.v.sugar_g/x.v.kcal*100))+' g'} · 단백질 ${x.v.protein_g==null?'정보 없음':gf(gr(x.v.protein_g/x.v.kcal*100))+' g'}`));
  if(alt.candLower)aD.append(h('div',{class:'note'},`해외 후보 데이터에 당류가 더 낮아 보이는 제품이 ${alt.candLower}건 있으나 미검증(C등급)이라 추천에서 제외했습니다.`))}
 if(pre&&altW===undefined)aD.append(h('div',{class:'ban neu','data-altwait':'1'},h('span',{class:'spin'}),'웹에서 대안 제품을 검색하는 중입니다… (10~30초)'));if(altW&&altW.err)aD.append(h('div',{class:'ban mid','data-alterr':'1'},'웹 대안 검색: '+(WEBERR[altW.err]||'실패')+' (등록 DB 기준 추천만 표시합니다)'));
 aD.append(h('div',{class:'note'},'함께 먹으면 좋은 음식 조합은 아래 AI 설명에서 일반적인 음식 종류로 안내합니다(제품·수치 없음).')); return aD}
function gFinal(c,pre){pre=pre||'';const{p,I,R,n,tot,unL,unitG,kc,over,pctD,data,gl,ac}=c;const lite=!!c.lite;
 const sc=window.GFROM?scans.find(s=>s.id===window.GFROM):null;let rec='목록에서 직접 선택(사진 인식 아님)';
 if(sc){const v=decide(sc);rec=v.status==='barcode'?'바코드 일치로 식별':v.status==='user'?'사용자가 직접 선택':`AI 사진 식별${v.conf!=null?'(신뢰도 '+Math.round(v.conf*100)+'%)':''} — 사용자 확인 필요`}
 const F=h('div',{class:'card',id:pre+'g_final','data-final':'1'},h('h3',{},lite?'⑧ 최종 결과 — 초코볼 영양 분석':'⑧ 최종 결과 — 내 맞춤 초코볼 섭취 가이드'));
 if(!gEligible(p))F.append(h('div',{class:'ban mid','data-unconf':'1'},h('b',{},'미확정 참고 계산'),h('div',{class:'note'},'웹 출처에서 확인한 값으로 계산했습니다. 실제 포장 영양성분표와 대조하기 전이라 확정값은 아니며, 아래 분석과 가이드는 참고용입니다. 포장과 같은지 한 번 확인해 주세요.')));
 const sec=(t,...x)=>F.append(h('div',{class:'est','data-sec':t},h('b',{},t),...x));
 sec('1. 제품 및 인식 결과',h('div',{},h('b',{},p.name),p.maker?' · '+p.maker:''),h('div',{class:'note'},`인식 방법: ${rec} · 신뢰 등급 ${gGrade(p)||'미확정'} (${gGrade(p)?G_GRADE_TXT[gGrade(p)]:'확인 전 값 — 확정값 아님'}) · 출처 ${p.source}`),p.barcode?h('div',{class:'note'},'바코드 '+p.barcode):'',...(p.prov&&p.prov.sources?[h('div',{class:'note'},'웹 검색 출처: '),...p.prov.sources.map(u=>h('div',{class:'note'},h('a',{href:u,target:'_blank',rel:'noopener noreferrer'},u)))]:[]));
 const T=h('table',{},h('tr',{},h('th',{},'기준'),...NUT.map(([k,l,u])=>h('th',{},l+'('+u+')'))));const v100=gP100(p),sv=gServing(p);
 const row=(l,v)=>T.append(h('tr',{},h('th',{},l),...NUT.map(([k])=>h('td',{},v?(v[k]==null?'정보 없음':gf(gr(v[k]))):'—'))));
 row('100g당',v100);row('1회 제공량당'+(hasG(p)?`(${gf(p.serving_g)}g)`:''),sv);if(unitG>0)row(`1개당(${gf(unitG)}g)`,gScale(p,unitG));row(lite?`권장 ${gf(n)}${unL} 합계`:`선택 ${gf(n)}${unL} 합계`,tot);
 sec('2. 영양성분 표',h('div',{class:'tw'},T),h('div',{class:'note'},'값은 제품 DB에 등록된 값 또는 그 사칙연산 환산값이며, 없는 값은 "정보 없음"입니다.'));
 sec('3. 쉬운 영양 분석(앱 계산 문장)',...gPlain(p,n,tot).map(t=>h('div',{class:'note'},t)));
 const pc=gProsCons(p);sec('4. 제품의 장점과 주의사항',...(pc.pros.length?[h('b',{},'장점'),...pc.pros.map(t=>h('div',{class:'note'},'• '+t))]:[]),...(pc.cons.length?[h('b',{},'아쉬운 점·주의'),...pc.cons.map(t=>h('div',{class:'note'},'• '+t))]:[]),h('div',{class:'note'},pc.note),
  h('div',{class:'note'},'아래 "AI 쉬운 설명"에서 장점·아쉬운 점·주의할 영양소를 문장으로 더 풀어 설명받을 수 있습니다.'));
 const rem=lite?null:R.ref-kc;
 if(lite){const pc2=c.pct,f1=x=>x==null?'정보 없음':gf(gr(x));
  const rows=[['열량','kcal',tot.kcal],['탄수화물','carb_g',tot.carb_g],['당류','sugar_g',tot.sugar_g],['단백질','protein_g',tot.protein_g],['지방','fat_g',tot.fat_g],['나트륨','sodium_mg',tot.sodium_mg]];
  const GT=h('table',{},h('tr',{},h('th',{},'영양소'),h('th',{},`권장 ${gf(n)}${unL} 섭취량`),h('th',{},'하루 기준치 대비')),...rows.map(([l,k,x])=>h('tr',{},h('th',{},l),h('td',{},x==null?'정보 없음':gf(gr(x))+(k==='kcal'?' kcal':k==='sodium_mg'?' mg':' g')),h('td',{},x==null?'정보 없음':gf(gr(x/GEN_REF[k==='kcal'?'kcal':k]*100))+'%'))));
  sec('5. 섭취 가이드 — 일반 성인 기준(입력 없이 자동)',h('div',{'data-lite':'1'},`한 번에 드시는 간식 참고량: ${gf(I.amt>0?I.amt:1)}${unL} (약 ${gf(gr(kc))} kcal)`+(I.amt>0?'':' — 1단위만으로도 간식 참고 열량을 넘습니다. 나눠 드시거나 더 적게 드세요')),
   h('div',{class:'note'},`기준: 하루 ${gf(GEN_REF.kcal)} kcal을 먹는 일반 성인, 간식은 하루 열량의 약 10%(${gf(GEN_SNACK)} kcal). 성인 간식의 공식 기준은 따로 없어 앱의 일반 참고값이며, 식약처가 어르신 간식으로 안내한 100~250 kcal 범위 안입니다. 1단위 = ${I.u.label}.`),
   h('div',{class:'tw'},GT),
   h('div',{class:'note'},pc2.sugar_g==null?'당류 정보가 없어 하루 기준치 대비는 계산하지 않았습니다.':`당류는 하루 기준치(${gf(GEN_REF.sugar_g)} g)의 ${gf(gr(pc2.sugar_g))}%입니다. 기준치 비율은 식약처 영양표시와 같이 2,000 kcal 기준이라 개인에 따라 다를 수 있습니다.`),
   ...(c.why&&c.why.length?[h('div',{class:'note wac','data-profwhy':'1'},'저장된 내 정보에 오류가 있어 맞춤 계산은 제외했습니다: '+c.why[0])]:[]),
   h('div',{class:'note'},'나이·성별·키·몸무게·활동 수준·목표를 입력하면(선택) 이 가이드가 내 기준으로 자동으로 다시 계산됩니다. 의학적 진단·처방이 아니며 효과를 보장하지 않습니다.'),
   h('button',{'data-profgo':'1',on:{onclick:()=>{$('gbox').open=true;$('gbox').scrollIntoView()}}},'내 정보 입력하고 맞춤으로 보기(선택)'))}
 else sec('5. 개인 맞춤 섭취 가이드',h('div',{},`참고 섭취량 ${gf(I.amt)}${unL} · 선택 ${gf(n)}${unL} = ${gf(gr(kc))} kcal`+(over>0?' (간식 예산 초과)':' (간식 예산 이내)')),
  h('div',{class:'note'},`관리 목표 "${gl[1]}", 활동 수준 "${ac[1]}" 기준 하루 참고 열량 ${gf(gr(R.ref))} kcal 중 이 간식이 ${gf(gr(pctD))}%입니다.`),
  h('div',{class:'note'},`이 간식을 먹은 뒤 하루 참고 열량에서 남는 열량은 ${gf(gr(rem))} kcal로, 나머지 식사와 간식을 이 안에서 구성하는 데 참고할 수 있습니다.`),
  h('div',{class:'note'},'이 가이드는 입력 정보와 제품 표시 영양정보로 계산한 참고 자료이며, 의학적 진단·처방이 아닙니다. 체중 변화 등 효과를 보장하지 않습니다.'));
 const pr=gPairing(p);if(pr.length)sec('함께 먹으면 좋은 음식(앱의 일반 안내)',...pr.map(t=>h('div',{class:'note'},'• '+t)),h('div',{class:'note'},'제품명·수치 없이 영양 특징으로 고른 일반 안내입니다. 아래 AI 설명에서 더 풀어 드립니다.'));
 F.append(gAltSection(p,pre));
 sec('7. AI 영양 분석·섭취 가이드(특징·장단점·주의·균형·음식 조합)',h('div',{class:'row'},h('button',{id:pre+'g_ai',class:'pri aibtn'},'AI 영양 분석 및 섭취 가이드 받기')),h('div',{id:pre+'g_aiout'}));
 setTimeout(()=>{const b=$(pre+'g_ai');if(b)b.onclick=()=>gExplain(data,pre);const pv=GAI[gaiKey(data)];if(pv)gShowAI(pv,pre)},0);return F}

/* ---- 제품명으로 찾기(사진 인식 실패 시): 등록 제품 → 해외 후보 순. 못 찾으면 확인 불가 ---- */
function nmSearch(q){q=String(q||'').trim();const n=norm(q);if(n.length<2)return[];return products.map(p=>{const m=norm(p.name+' '+(p.maker||'')+' '+(p.alias||[]).join(' '));let s=0;if(norm(p.name)===n)s=1;else if(m.includes(n))s=.9;else{const d=dice(n,norm(p.name));if(d>=.5)s=d}return{p,s}}).filter(x=>x.s>0).sort((a,b)=>b.s-a.s).slice(0,5)}
function nmBind(){const go=$('nm_go');if(!go)return;go.onclick=()=>{const L=$('nm_list');L.textContent='';const q=$('nm_q').value.trim();if(norm(q).length<2){L.append(h('div',{class:'note'},'제품명을 2글자 이상 입력해 주세요.'));return}
 const R=nmSearch(q);R.forEach(x=>{const p=x.p,g=gGrade(p);L.append(h('div',{class:'prod'},h('b',{},p.name),p.maker?' · '+p.maker:'',h('span',{class:'conf'},x.s>=.9?' 이름 일치':` 이름 유사 ${Math.round(x.s*100)}% (확인 필요)`),
   h('div',{class:'note'},`출처 ${p.source} · ${g?'등급 '+g:'미검증(계산 제외)'}`),h('button',{on:{onclick:()=>gOpenFor(p.id,null)}},'이 제품으로 가이드 보기')))});
 const C=window.candSearch?candSearch(q,3):[];if(C.length){L.append(h('div',{class:'note'},'해외 후보 데이터(미검증):'));C.forEach(x=>L.append(candRow(x.c,x.how,x.score)))}
 if(!R.length&&!C.length)L.append(h('div',{class:'ban mid'},h('b',{},'확인 불가'),h('div',{class:'note'},'등록 제품과 가져온 후보 데이터에서 찾지 못했습니다. 실시간 외부 DB 조회는 이 앱에서 지원하지 않습니다. 바코드 또는 성분표 사진으로 확인해 주세요.')))}}
nmBind();

/* ---- 웹 검색으로 영양정보 찾기(등록되지 않은 제품) ----
   AI가 웹 검색(webSearch)으로 페이지에서 확인한 값만 JSON으로 돌려주도록 요청한다. 출처 https 링크가 없으면 폐기, 값이 없으면 null(정보 없음).
   결과는 항상 "미확정"(등급 없음)이며 제품 DB에도 자동 저장하지 않는다. 확정(A)은 사용자가 실제 포장과 대조해야 한다. */
if(!SRC.includes('웹검색(AI)'))SRC.push('웹검색(AI)');
const WEB={};
function webValidate(v){if(!v||typeof v!=='object')return{err:'응답을 읽지 못했습니다.'};if(v.found!==true)return{err:'notfound',why:String(v.reason||'').slice(0,200)};
 const src=(Array.isArray(v.sources)?v.sources:[]).map(x=>String(x&&x.url||x||'')).filter(u=>/^https:\/\/[^\s<>"]+$/.test(u)).slice(0,3);if(!src.length)return{err:'nosource'};
 const srcObjs=(Array.isArray(v.sources)?v.sources:[]).filter(x=>x&&typeof x==='object'&&/^https:\/\//.test(String(x.url||''))).slice(0,4);
 const nut=v.nutrition||{},basis=v.basis==='serving'?'serving':(v.basis==='per100'?'per100':null);if(!basis)return{err:'nobasis'};
 const sg=numOrNull(v.serving_g);const flags=[],val={};
 [['kcal',950],['carb_g',basis==='per100'?100:500],['sugar_g',basis==='per100'?100:500],['protein_g',basis==='per100'?100:500],['fat_g',basis==='per100'?100:500],['sodium_mg',20000]].forEach(([k,mx])=>{let x=numOrNull(nut[k]);if(x!=null&&(x<0||x>mx)){flags.push(k+' 값이 범위를 벗어나 제외');x=null}val[k]=x});
 if(val.sugar_g!=null&&val.carb_g!=null&&val.sugar_g>val.carb_g)flags.push('당류가 탄수화물보다 큼(값 확인 필요)');
 if(val.kcal>0&&val.carb_g!=null&&val.protein_g!=null&&val.fat_g!=null){const e=4*val.carb_g+4*val.protein_g+9*val.fat_g;if(Math.abs(e-val.kcal)/val.kcal>0.3)flags.push('열량과 3대 영양소 환산 값이 크게 다름(값 확인 필요)')}
 if(basis==='serving'&&!(sg>0))flags.push('1회 제공량 g 없음 → 100g 환산 불가');
 let mism=[];const KS=['kcal','sugar_g','protein_g','fat_g','carb_g'];let nvals=0;
 srcObjs.forEach(o=>{const o2=o.nutrition||o;let has=false;KS.forEach(k=>{const x=numOrNull(o2[k]);if(x!=null&&val[k]!=null){has=true;if(Math.abs(x-val[k])>Math.max(0.1*Math.abs(val[k]),0.6)&&!mism.includes(k))mism.push(k)}});if(has)nvals++});
 const nsrc=Math.max(src.length,0),reliab=mism.length?'출처 간 값이 달라 확인 필요('+mism.join(', ')+')':(nvals>=2?`여러 출처 일치(${nvals}곳)`:'단일 출처 — 포장 대조 권장');if(mism.length)flags.push('출처 간 값 불일치: '+mism.join(', '));
 const rec={name:String(v.name||'').trim(),maker:String(v.maker||v.brand||'').trim(),basis,serving_g:basis==='serving'&&sg>0?sg:'',source:'웹검색(AI)',barcode:String(v.barcode||'').replace(/\D/g,''),note:'AI 웹 검색 결과(미확정, 포장 대조 전)',alias:[]};
 NUT.forEach(([k])=>rec[k]=val[k]==null?'':val[k]);if(!rec.name)return{err:'noname'};
 const b=buildProduct(rec);if(!b.p)return{err:'build'};b.p.id='w'+Date.now().toString(36);
 let pg=numOrNull(v.piece_g);const pps=numOrNull(v.pieces_per_serving);if(!(pg>0)&&pps>=1&&pps<=200&&sg>0)pg=sg/pps;if(pg>0&&pg>=0.3&&pg<=100)b.p.piece_g=Math.round(pg*100)/100;b.p.prov={dataset:'AI 웹 검색',sources:src,confidence:typeof v.match_confidence==='number'?v.match_confidence:null,reliab,checkedAt:new Date().toISOString(),grade:'미확정'};
 return{p:b.p,flags:flags.concat(b.warns||[]),sources:src,conf:b.p.prov.confidence,reliab}}
async function webLookup(q,pass){const sm=(typeof claude==='undefined')?null:await claude.use('sample').catch(()=>null);if(!sm)return{err:'unavailable'};
 const lim=await sm.limits().catch(()=>({}));if(!lim.webSearch)return{err:'nosearch'};
 const prompt=`[웹검색 방식] 아래 단서의 초코볼·초콜릿 과자 제품을 웹에서 검색해 영양성분을 찾으세요.
제품 단서: ${JSON.stringify(q)}
${pass===2?'[재검색] 첫 검색에서 찾지 못했습니다. 이번에는 제품명을 한글·영문·표기 변형(브랜드+맛+용량)으로 바꿔 여러 번 검색하고, 제조사·식약처·Open Food Facts·USDA뿐 아니라 대형 유통사 상품 페이지·영양성분 사이트도 확인하세요. 단, 같은 제품(같은 브랜드·맛·용량)이 아니면 found를 false로 하고 비슷한 제품의 값을 쓰지 마세요.\n':''}규칙: ⓪ 가능하면 서로 다른 출처 2곳 이상(제조사 공식 사이트, 식약처 식품영양성분DB, Open Food Facts, USDA 등)을 확인해 대조하고, sources의 각 항목에 그 출처에서 확인한 nutrition 값(없으면 null)을 넣으세요. ① 제조사 공식 사이트·식약처·Open Food Facts·USDA 등 신뢰할 수 있는 페이지에서 실제로 확인한 값만 쓰세요. ② 페이지에서 찾지 못한 값은 null로 두세요. 기억·추측·비슷한 다른 제품의 값은 절대 쓰지 마세요. ③ 제품명·용량·국가·바코드가 단서와 같은 제품인지 확인하고 확신이 낮으면 found를 false로 하세요. ④ 영양값은 페이지에 표시된 기준 그대로 쓰고 basis는 "per100"(100g당) 또는 "serving"(1회 제공량당), 1회 기준이면 serving_g에 그 g을 쓰세요. ⑤ 나트륨은 mg, 소금(salt)만 표시된 경우 sodium_mg는 null. ⑥ 값이 확인된 페이지의 https 주소를 sources에 넣으세요(없으면 found=false). ⑦ 포장·페이지에 '1알(1개)당 약 ○g' 또는 '1회 제공량 ○g(○알)'처럼 명시된 경우에만 piece_g(1알당 g) 또는 pieces_per_serving(1회 제공량의 알 수)에 쓰고, 표시가 없으면 null로 두세요(추측 금지).
JSON으로만 답하세요: {"found":true,"name":"","maker":"","barcode":"","basis":"per100","serving_g":null,"piece_g":null,"pieces_per_serving":null,"nutrition":{"kcal":null,"carb_g":null,"sugar_g":null,"protein_g":null,"fat_g":null,"sodium_mg":null},"match_confidence":0.0,"sources":[{"url":"https://...","title":"","kind":"manufacturer|mfds|off|usda|retailer|other","nutrition":{"kcal":null,"carb_g":null,"sugar_g":null,"protein_g":null,"fat_g":null,"sodium_mg":null}}],"reason":"found가 false인 이유"}`;
 try{const v=await sm.json(prompt,{webSearch:true,modelTier:ST.tier,cache:false});const r=webValidate(v);return r}
 catch(e){return{err:'error',msg:String(e&&e.message||e)}}}
const WEBERR={unavailable:'이 환경에서는 AI 기능을 쓸 수 없습니다. Claude 앱 안에서 열어 주세요.',nosearch:'이 환경은 AI 웹 검색을 허용하지 않아 외부에서 영양정보를 찾아올 수 없습니다.',notfound:'웹에서 같은 제품의 영양정보를 확인하지 못했습니다.',nosource:'값은 있었지만 출처 링크가 없어 사용하지 않았습니다.',nobasis:'100g/1회 제공량 기준을 확인하지 못해 사용하지 않았습니다.',noname:'제품명을 확인하지 못했습니다.',build:'값을 정리하지 못했습니다.',error:'웹 검색 호출에 실패했습니다.'};
function webFoundCard(r,onReg){const p=r.p,c=h('div',{class:'est','data-webfound':'1'},h('b',{},'AI가 웹에서 찾은 제품 정보 (미확정)'),h('div',{},h('b',{},p.name),p.maker?' · '+p.maker:''),
 h('div',{class:'note'},`기준: ${p.basis==='per100'?'100g당':'1회 제공량'+(p.serving_g?' '+gf(p.serving_g)+'g':'(g 정보 없음)')}${r.conf!=null?' · AI 일치 판단 '+Math.round(r.conf*100)+'%':''} · 맞는 제품인지 확인해 주세요`),
 h('div',{class:'note'},NUT.map(([k,l,u])=>`${l} ${p[k]==null?'정보 없음':p[k]+u}`).join(' · ')),h('div',{class:'note','data-reliab':'1'},'출처 대조: '+(r.reliab||'—')),...r.flags.map(f=>h('div',{class:'note'},'⚠ '+f)),h('div',{class:'note'},'출처:'),...r.sources.map(u=>h('div',{class:'note'},h('a',{href:u,target:'_blank',rel:'noopener noreferrer'},u))),
 h('div',{class:'note'},'다른 제품이면 맨 위 "제품명으로 찾기"에 정확한 제품명을 입력해 주세요.'));
 c.append(h('button',{on:{onclick:async()=>{if(!await ask(`「${p.name}」을(를) 미확정 후보로 내 제품 DB에 저장할까요? (계산에는 확정 전까지 참고로만 쓰입니다)`))return;const x=await addProductRec(Object.assign({},p,{alias:[]}));toast(x.ok?'저장했습니다(미확정).':'저장하지 않았습니다: '+x.errs.join(' '));if(x.ok){x.p.prov=p.prov;await dbPut('products',x.p);drawAll()}}}},'내 DB에 미확정 후보로 저장'));return c}

async function webAlternatives(p,goal){const sm=(typeof claude==='undefined')?null:await claude.use('sample').catch(()=>null);if(!sm)return{err:'unavailable'};const lim=await sm.limits().catch(()=>({}));if(!lim.webSearch)return{err:'nosearch'};
 const me=gP100(p)||{};const base={name:p.name,maker:p.maker,per100:{kcal:me.kcal==null?null:gr(me.kcal),sugar_g:me.sugar_g==null?null:gr(me.sugar_g),protein_g:me.protein_g==null?null:gr(me.protein_g)},goal:(G_GOAL.find(q=>q[0]===goal)||[])[1]||''};
 const prompt=`[대안검색 방식] 기준 제품보다 당류가 더 낮거나 단백질이 더 높은, 실제로 판매·공개된 초코볼·초코 코팅 간식 제품을 웹에서 찾으세요(최대 4개).
기준 제품: ${JSON.stringify(base)}
규칙: ① 각 제품의 영양성분은 제조사 공식 사이트·식약처·Open Food Facts·USDA 등 페이지에서 실제로 확인한 값만 쓰고, 못 찾은 값은 null. 기억·추측 금지. ② 영양성분을 확인하지 못한 제품은 목록에 넣지 마세요. ③ 각 제품에 값이 확인된 https 주소를 sources에 넣으세요. ④ basis는 "per100" 또는 "serving"(1회 제공량, serving_g 필수). ⑤ 기준 제품과 같은 제품은 제외.
JSON으로만 답하세요: {"items":[{"name":"","maker":"","barcode":"","basis":"per100","serving_g":null,"nutrition":{"kcal":null,"carb_g":null,"sugar_g":null,"protein_g":null,"fat_g":null,"sodium_mg":null},"match_confidence":0.0,"sources":[{"url":"https://...","title":"","kind":"other","nutrition":{}}]}]}`;
 try{const v=await sm.json(prompt,{webSearch:true,modelTier:ST.tier,cache:false});const items=[];(Array.isArray(v&&v.items)?v.items:[]).slice(0,4).forEach(it=>{const r=webValidate(Object.assign({found:true},it));if(r.err||!r.p)return;const pv=gP100(r.p);if(!pv||!(pv.kcal>0))return;items.push({p:r.p,v:pv,flags:r.flags})});return{items}}
 catch(e){return{err:'error',msg:String(e&&e.message||e)}}}
/* ---- 사진 결과 카드의 'AI 영양 분석 및 섭취 가이드 받기' 버튼 ---- */
function gCtx(p){if(!GPROF)return{err:'prof'};const e=gValidate(GPROF);if(e.length)return{err:'prof',msgs:e};if(p.kcal==null)return{err:'nokcal'};
 const unitG=gUnitG(p),R=gRef(GPROF),I=gIntake(p,unitG,Number(GPROF.budget));if(!I)return{err:'nog'};if(I.err)return{err:'zero',msgs:[I.err]};
 const n=GGUIDE.cnt&&GGUIDE.cnt[p.id]!=null?GGUIDE.cnt[p.id]:(I.amt>0?I.amt:1),tot=Object.fromEntries(NUT.map(([k])=>[k,I.u.per[k]==null?null:I.u.per[k]*n])),kc=tot.kcal,over=kc-Number(GPROF.budget),pctD=kc/R.ref*100;
 const gl=G_GOAL.find(q=>q[0]===GPROF.goal),ac=G_ACT.find(q=>q[0]===GPROF.act),unL=I.u.short==='(10g)'?'×10g':I.u.short;
 const data={pid:p.id,product:p.name,grade:gGrade(p)||'미확정',confirmed:gEligible(p),unit:I.u.label,count:n,perUnit:Object.fromEntries(NUT.map(([k])=>[k,I.u.per[k]==null?null:gr(I.u.per[k])])),total:Object.fromEntries(NUT.map(([k])=>[k,tot[k]==null?null:gr(tot[k])])),
  budgetKcal:Number(GPROF.budget),dailyRefKcal:gr(R.ref),goal:gl[1],activity:ac[1],referenceAmount:I.amt};
 return{p,I,R,n,tot,unL,unitG,kc,over,pctD,data,gl,ac}}
function gUnitG(p){return numOrNull(GGUIDE.unit&&GGUIDE.unit[p.id])||(p.piece_g>0?p.piece_g:null)}
function gCtxLite(p,why){if(p.kcal==null)return{err:'nokcal'};const unitG=gUnitG(p),I=gIntake(p,unitG,GEN_SNACK);if(!I)return{err:'nog'};if(I.err)return{err:'zero',msgs:[I.err]};
 if(p.piece_g>0&&unitG===p.piece_g&&I.u.label)I.u.label=I.u.label.replace('사용자 입력','포장·웹 표시');
 const n=I.amt>0?I.amt:1,per=I.u.per,tot=Object.fromEntries(NUT.map(([k])=>[k,per[k]==null?null:per[k]*n])),unL=I.u.short==='(10g)'?'×10g':I.u.short;
 const pct=Object.fromEntries(Object.keys(GEN_REF).map(k=>[k,tot[k]==null?null:tot[k]/GEN_REF[k]*100]));
 const data={pid:p.id,product:p.name,grade:gGrade(p)||'미확정',confirmed:gEligible(p),unit:I.u.label,count:n,perUnit:Object.fromEntries(NUT.map(([k])=>[k,per[k]==null?null:gr(per[k])])),total:Object.fromEntries(NUT.map(([k])=>[k,tot[k]==null?null:gr(tot[k])])),
  generalDailyKcal:GEN_REF.kcal,generalSnackKcal:GEN_SNACK,referenceAmount:I.amt,pctOfDailyReference:Object.fromEntries(Object.keys(pct).map(k=>[k,pct[k]==null?null:Math.round(pct[k])]))};
 return{lite:true,why:why||null,p,I,R:null,n,tot,unL,unitG,kc:tot.kcal,over:tot.kcal-GEN_SNACK,pctD:null,pct,data,gl:null,ac:null}}
/* 함께 먹으면 좋은 음식: 영양값의 상대적 특징에서 규칙으로 고른 일반 안내(숫자·제품명 없음, AI가 실패해도 항상 표시) */
function gPairing(p){const v=gP100(p),L=[];if(!v||!(v.kcal>0))return L;
 if(v.protein_g!=null&&v.protein_g/v.kcal*100<3)L.push('단백질 보완: 무가당 그릭요거트·삶은 달걀·무가당 우유나 두유와 함께 드시면 단백질이 보충됩니다.');
 if(v.sugar_g!=null&&(v.sugar_g>=30||(v.carb_g>0&&v.sugar_g/v.carb_g>=0.5)))L.push('단맛이 강한 편이라 물이나 무가당 차와 함께, 공복보다는 식사 사이에 천천히 드시는 것을 권합니다.');
 if(v.fat_g!=null&&v.fat_g*9/v.kcal>=0.4)L.push('지방 비중이 높은 편이라 과일·생채소처럼 식이섬유가 있는 음식과 함께 드시면 균형을 맞추기 좋습니다.');
 if(v.sodium_mg!=null&&v.sodium_mg>=500)L.push('나트륨이 비교적 많은 편이니 물을 충분히 드세요.');
 if(!L.length)L.push('무가당 요거트나 우유, 과일 한 조각과 함께 드시면 영양 균형을 맞추기 좋습니다.');
 L.push('운동 후에는 단백질 음식(달걀·요거트·두유)과 함께, 체중 관리 중이라면 정해진 양만 덜어서 드세요.');return L}
const BOX={},PROFREDO={},STEPN=['제품 인식','영양정보 조회','영양 분석','맞춤 가이드'];
window.gProfChanged=()=>Object.values(PROFREDO).forEach(f=>{try{f()}catch(e){}});
function cardAIBox(s,L){if(BOX[s.id])return BOX[s.id];const box=h('div',{class:'est','data-aibox':'1'});BOX[s.id]=box;const pre='c'+s.id.replace(/\W/g,''),out=h('div',{id:pre+'out'});let busy=false,foundEl=null,lastP=null;
 const btn=h('button',{class:'pri aibtn','data-aibtn':'1'},'AI 영양 분석 및 섭취 가이드 받기');
 const stepBox=h('div',{class:'steps','data-steps':'1'}),stp=STEPN.map((t,i)=>{const d=h('div',{class:'note','data-step':String(i)});stepBox.append(d);return d});
 const setStep=(i,st,t)=>{const m={wait:'○',run:'⏳',ok:'✔',no:'✖',skip:'—'};stp[i].textContent=`${m[st]} ${i+1}. ${STEPN[i]}${t?' — '+t:''}`;stp[i].setAttribute('data-state',st)};
 const v0=L.v||{};if(['matched','user','barcode'].includes(v0.status))setStep(0,'ok',v0.name||'');else if(['unreg','bcunknown'].includes(v0.status))setStep(0,'ok',(v0.name||'AI가 본 이름')+' (등록 DB에 없음)');else setStep(0,'no','사진만으로 제품을 특정하지 못함');
 setStep(1,'wait','');setStep(2,'wait','');setStep(3,'wait','');
 const msg=(t,extra,cls,keep)=>{if(!keep)out.textContent='';out.append(h('div',{class:'ban '+(cls||'mid'),'data-aimsg':'1'},...t.map(x=>h('div',{},x))),...(extra||[]))};
 const retry=(fn)=>h('button',{class:'pri','data-retry':'1',on:{onclick:fn}},'다시 시도');
 function draw(c){out.textContent='';if(foundEl)out.append(foundEl);out.append(gFinal(c,pre))}
 async function finish(p,cached){let c=gCtx(p);if(c.err==='prof')c=gCtxLite(p,c.msgs);
  if(c.err==='nokcal'){setStep(2,'no','열량 정보 없음');msg(['이 제품은 열량 정보가 확인되지 않아 분석할 수 없습니다(추측하지 않습니다). 성분표 사진으로 열량을 확인해 주세요.'],[],'mid',true);return}
  if(c.err){setStep(2,'no','계산 불가');msg([c.msgs?c.msgs[0]:'이 제품은 1회 제공량 g 또는 100g 기준 정보가 부족해 섭취량을 계산할 수 없습니다.'],[],'mid',true);return}
  if(prodById(p.id)&&!c.lite){GGUIDE.sel=gEligible(p)?p.id:GGUIDE.sel;await gSave('guide',GGUIDE)}window.GFROM=s.id;lastP=p;
  setStep(2,'ok');if(c.lite)setStep(3,'skip','내 정보를 입력하면 제공(선택)');else setStep(3,'ok','');
  draw(c);gDraw();if(cached||GAI[gaiKey(c.data)])return;
  setTimeout(async()=>{await gExplain(c.data,pre);if(ALT[p.id]===undefined){const r=await webAlternatives(p,GPROF&&GPROF.goal);ALT[p.id]=r.items?{items:r.items}:{err:r.err||'error'};const old=$(pre+'alt');if(old)old.replaceWith(gAltSection(p,pre))}},0)}
 PROFREDO[s.id]=()=>{if(lastP&&!busy&&$(pre+'out'))finish(lastP)};
 const noId=()=>{const nm=h('div',{'data-namebox':'1'});
  const showName=()=>{nm.textContent='';const inp=h('input',{type:'text',placeholder:'제품명 입력(예: 브랜드 + 제품명)',style:'font-size:16px'});nm.append(h('div',{class:'row'},inp,h('button',{class:'pri','data-nameok':'1',on:{onclick:()=>{const t=inp.value.trim();if(norm(t).length<2){toast('제품명을 2글자 이상 입력해 주세요.');return}toast('');run({name:t})}}},'이 제품으로 찾기')));inp.focus()};
  nm.append(h('button',{'data-namego':'1',on:{onclick:showName}},'제품명을 직접 입력(마지막 수단)'));
  msg(['사진만으로 제품을 식별하지 못했습니다. 제품이 더 잘 보이는 사진·바코드·성분표를 올리면 AI가 다시 분석합니다. 그래도 어려우면 제품명을 입력해 웹에서 영양정보를 찾을 수 있습니다.'],[h('div',{class:'row'},h('button',{class:'pri','data-retake':'photo',on:{onclick:()=>$('f_cam').click()}},'📷 제품 다시 찍기'),h('button',{'data-retake':'bc',on:{onclick:()=>$('f_bc').click()}},'▮▮ 바코드 찍기'),h('button',{'data-retake':'lab',on:{onclick:()=>$('f_lab').click()}},'📋 성분표 찍기')),nm])};
 async function run(extraQ){if(busy)return;busy=true;btn.disabled=true;out.textContent='';foundEl=null;
  try{let p=L.confirmed&&L.confirmed.p;
   if(!p){const v=L.v||{},q={name:(extraQ&&extraQ.name)||v.name||'',maker:v.maker||'',barcode:s.bc?(s.bc.code||s.bc.raw||s.bc.n||''):'',appearance:(v.appearance||'')};
    if(!q.name&&!q.barcode){busy=false;btn.disabled=false;setStep(1,'no','제품을 알 수 없어 조회하지 못함');noId();return}
    setStep(0,'ok',q.name||'바코드 '+q.barcode);setStep(1,'run','AI가 웹에서 영양정보를 찾는 중(10~30초)');
    out.append(h('div',{class:'ban neu'},h('span',{class:'spin'}),'등록 DB에 없는 제품입니다. AI가 웹에서 영양정보를 찾고 있습니다… (10~30초)'));
    const key=s.id+'|'+JSON.stringify(q);let r=WEB[key]||await webLookup(q);
    if(r&&r.err==='notfound'&&window.WEB2!==false){setStep(1,'run','못 찾아 다른 검색어로 한 번 더 찾는 중(10~30초)');r=await webLookup(q,2)}
    out.textContent='';
    if(r.err){WEB[key]=null;setStep(1,'no',r.err==='notfound'?'확인 불가(출처가 확인된 정보 없음)':'조회 실패');setStep(2,'skip','영양정보가 없어 분석하지 않음');setStep(3,'skip','');
     msg([r.err==='notfound'?'확인 불가':'영양정보를 찾아오지 못했습니다',WEBERR[r.err]||'알 수 없는 오류',...(r.why?['사유: '+r.why]:[]),'값을 추측해 채우지 않았습니다. 이 제품은 웹에 공개된 영양정보가 없는 것 같습니다. 포장 뒷면 영양성분표를 찍으면 AI가 글자를 읽어 자동으로 분석합니다(직접 입력 불필요).'],[h('div',{class:'row'},h('button',{class:'pri','data-retake':'lab',on:{onclick:()=>$('f_lab').click()}},'📋 성분표 찍기'),h('button',{'data-retake':'bc',on:{onclick:()=>$('f_bc').click()}},'▮▮ 바코드 찍기')),...((r.err==='error'||r.err==='nosource'||r.err==='notfound')?[retry(()=>{busy=false;run(extraQ)})]:[])],'no');busy=false;btn.disabled=false;return}
    WEB[key]=r;p=r.p;foundEl=webFoundCard(r);out.append(foundEl);DONE[s.id]={p,r};setStep(1,'ok','웹 출처 '+((r.p.prov&&r.p.prov.sources&&r.p.prov.sources.length)||0)+'곳 · 미확정')}
   else{DONE[s.id]={p,r:null};setStep(1,'ok','등록 DB 값')}
   await finish(p)}catch(e){setStep(1,'no','오류');msg(['분석 중 오류가 발생했습니다. 다시 시도해 주세요.',String(e&&e.message||e)],[retry(()=>{busy=false;run(extraQ)})],'no')}
  busy=false;btn.disabled=false}
 btn.onclick=()=>run();box.append(stepBox,btn,out);
 if(DONE[s.id]){const d=DONE[s.id];if(d.r){foundEl=webFoundCard(d.r);setStep(1,'ok','웹 출처 · 미확정')}else setStep(1,'ok','등록 DB 값');setTimeout(()=>finish(d.p,true),0)}
 else if(window.AUTOAI!==false&&!s._auto&&L.v.hasResult&&['matched','user','barcode','unreg','bcunknown','unknown'].includes(L.v.status)&&(Date.now()-new Date(s.at).getTime())<180000){s._auto=true;setTimeout(()=>btn.click(),50)}
 return box}
window.cardAIBox=cardAIBox;

/* ---- AI·웹 검색 연결 진단(사용자가 직접 눌러 실제 연결을 확인) ---- */
(function(){const V=$('vbox');if(!V)return;const R=h('div',{});const DG=h('details',{class:'card',id:'dgbox'},h('summary',{},'AI·웹 검색 연결 진단 (관리자·개발용, 일반 사용 시 불필요)'),R);V.after(DG);const out=h('div',{id:'dg_out'});
 R.append(h('h3',{},'AI·웹 검색 연결 진단'),h('div',{class:'note'},'실제 휴대폰에서 AI 호출과 웹 검색이 되는지 확인합니다(각 1회씩 호출). 결과는 이 앱의 자동 검색이 동작할지에 대한 실제 확인입니다.'),h('button',{id:'dg_go'},'연결 진단 실행'),out);
 $('dg_go').onclick=async()=>{out.textContent='';const row=(t,ok)=>out.append(h('div',{class:'note','data-dg':ok?'ok':'no'},(ok?'✔ ':'✖ ')+t));$('dg_go').disabled=true;
  try{const sm=(typeof claude==='undefined')?null:await claude.use('sample').catch(()=>null);if(!sm){row('AI 기능 사용 불가(Claude 앱 안에서 열어야 합니다)',false);return}row('AI 기능 연결됨',true);
   const lim=await sm.limits().catch(()=>({}));row('사진 분석 '+(lim.images?'허용':'불가'),!!lim.images);row('웹 검색 '+(lim.webSearch?'허용':'불가(이 환경에서는 자동 영양정보 검색 사용 불가)'),!!lim.webSearch);
   try{const v=await sm.json('JSON으로만 답하세요: {"ok":true}',{modelTier:'quick',cache:false});row('AI 응답 수신 '+(v&&v.ok===true?'성공':'(형식 다름)'),!!(v&&v.ok===true))}catch(e){row('AI 호출 실패: '+(e&&e.message||e),false)}
   if(lim.webSearch){try{const v=await sm.json('웹 검색으로 "식품의약품안전처" 공식 사이트 주소를 확인해 JSON으로만 답하세요: {"url":"https://...","found":true}',{webSearch:true,modelTier:ST.tier,cache:false});const u=String(v&&v.url||'');row('웹 검색 응답 '+(/^https:\/\//.test(u)?'성공 — '+u:'(주소 없음)'),/^https:\/\//.test(u))}catch(e){row('웹 검색 호출 실패: '+(e&&e.message||e),false)}}
  }finally{$('dg_go').disabled=false}}})();
