/* ================= 개인 프로필 · 섭취 가이드 (MVP, 작업본에서만 추가) =================
   원칙: ① 영양 숫자는 DB 값(또는 그 사칙연산 환산)만 쓴다. AI가 만든 숫자를 쓰지 않는다. ② 등급 A(사용자가 실제 포장과 대조) 또는 B(식약처 공공데이터)만 계산에 쓴다.
   ③ 빈 값은 0이 아니라 "정보 없음". ④ 계산은 참고용이며 의료적 처방·효과 보장이 아니다. 저장은 기존 IndexedDB의 meta 저장소(키 profile/grades/guide)만 쓰고, 제품 기록은 바꾸지 않는다. */
const G_ACT=[['a1','거의 운동 안 함(주로 앉아서 생활)',1.2],['a2','가벼운 활동(주 1~3일 운동)',1.375],['a3','보통 활동(주 3~5일 운동)',1.55],['a4','활발한 활동(주 6~7일 운동)',1.725],['a5','매우 활발(강한 운동·육체노동)',1.9]];
const G_GOAL=[['lose','체중 감량 관리',.85],['keep','체중 유지',1],['gain','근력·체중 증가',1.1]];
const G_GRADE_TXT={A:'A · 실제 포장과 대조(사용자 확인)',B:'B · 식약처 공공데이터(포장 대조 미완료)'};
let GPROF=null,GGR={},GGUIDE={unit:{},sel:''};
const gf=v=>{const t=String(Number(v));return t};
const gr=v=>Math.round(v*10)/10;

function gValidate(x){const e=[];const n=k=>numOrNull(x[k]);
 const a=n('age');if(a==null||!Number.isInteger(a)||a<18||a>100)e.push('나이는 만 18~100세의 정수로 입력해 주세요. (이 계산식은 성인용입니다)');
 if(x.sex!=='m'&&x.sex!=='f')e.push('성별을 선택해 주세요.');
 const h=n('height');if(h==null||h<120||h>230)e.push('키는 120~230 cm로 입력해 주세요.');
 const w=n('weight');if(w==null||w<30||w>250)e.push('몸무게는 30~250 kg로 입력해 주세요.');
 if(!G_ACT.some(q=>q[0]===x.act))e.push('활동 수준을 선택해 주세요.');
 if(!G_GOAL.some(q=>q[0]===x.goal))e.push('관리 목표를 선택해 주세요.');
 const b=n('budget');if(b==null||b<10||b>1500)e.push('하루 간식 열량 예산은 10~1500 kcal로 직접 입력해 주세요.');
 return e}

/* 하루 참고 열량: Mifflin-St Jeor 기초대사량 × 활동계수 × 목표계수. 식 전개를 문자열로 함께 돌려준다. */
function gRef(x){const a=Number(x.age),h=Number(x.height),w=Number(x.weight),s=x.sex==='m'?5:-161;
 const bmr=10*w+6.25*h-5*a+s;const af=G_ACT.find(q=>q[0]===x.act)[2],gl=G_GOAL.find(q=>q[0]===x.goal);
 const tdee=bmr*af;let ref=tdee*gl[2],floor=false;if(ref<bmr){ref=bmr;floor=true}
 const L=[`① 기초대사량(Mifflin-St Jeor) = 10×${gf(w)} + 6.25×${gf(h)} − 5×${gf(a)} ${s>=0?'+ '+s:'− '+(-s)} = ${gf(gr(bmr))} kcal`,
  `② 하루 활동 열량 = ${gf(gr(bmr))} × 활동계수 ${gf(af)} = ${gf(gr(tdee))} kcal`,
  `③ 하루 참고 열량 = ${gf(gr(tdee))} × 목표계수 ${gf(gl[2])}(${gl[1]}) = ${gf(gr(tdee*gl[2]))} kcal`+(floor?` → 기초대사량보다 낮아 기초대사량 ${gf(gr(bmr))} kcal로 맞춤`:'')];
 return{bmr,af,tdee,gf:gl[2],ref,floor,lines:L}}

/* 등급: A는 사용자가 표시한 것만, B는 출처가 식약처인 제품만. 그 외는 null(미검증 → 계산 제외). */
function gGrade(p){const g=GGR[p.id];if(g&&g.g==='A')return'A';if(p.source==='식약처')return'B';return null}
function gEligible(p){return gGrade(p)!=null&&p.kcal!=null}
function gWhyNot(p){if(gGrade(p)==null&&p.source==='해외후보')return'해외 후보 자료(C등급): 실제 포장 대조 전까지 계산 제외';if(gGrade(p)==null)return'미검증(식약처 자료가 아니고 실제 포장 대조도 표시되지 않음)';if(p.kcal==null)return'열량 정보 없음';return''}

/* 제품 값을 g 단위로 환산(사칙연산만). 기준(100g/1회)과 g 정보가 없으면 null. */
function gScale(p,grams){const base=p.basis==='per100'?100:(hasG(p)?p.serving_g:null);if(base==null||!(grams>0))return null;
 return Object.fromEntries(NUT.map(([k])=>[k,p[k]==null?null:p[k]*grams/base]))}
function gServing(p){if(p.basis==='serving')return Object.fromEntries(NUT.map(([k])=>[k,p[k]==null?null:p[k]]));return hasG(p)?gScale(p,p.serving_g):null}
function gUnitOf(p,unitG){if(unitG>0){const v=gScale(p,unitG);if(v)return{label:`1개(개당 ${gf(unitG)}g, 사용자 입력)`,short:'개',per:v,grams:unitG}}
 const sv=gServing(p);if(sv)return{label:'1회 제공량'+(hasG(p)?`(${gf(p.serving_g)}g)`:''),short:'회',per:sv,grams:hasG(p)?p.serving_g:null};
 const v=gScale(p,10);return v?{label:'10g',short:'(10g)',per:v,grams:10}:null}

/* 참고 섭취량: 간식 예산 ÷ 1단위 열량, 0.5 단위로 내림. */
function gIntake(p,unitG,budget){const u=gUnitOf(p,unitG);if(!u)return null;const kcal=u.per.kcal;if(!(kcal>0))return{u,err:'1단위 열량이 0 이하라 섭취량을 계산할 수 없습니다.'};
 const max=budget/kcal,amt=Math.floor(max*2)/2;const tot=Object.fromEntries(NUT.map(([k])=>[k,u.per[k]==null?null:u.per[k]*amt]));
 return{u,kcal,max,amt,tot,grams:u.grams!=null?u.grams*amt:null}}

async function gSave(k,v){await dbPut('meta',{k,v})}
async function gLoad(){const m=await dbAll('meta');const o=k=>{const x=m.find(y=>y.k===k);return x?x.v:null};GPROF=o('profile');GGR=o('grades')||{};const g=o('guide');if(g){GGUIDE.unit=g.unit||{};GGUIDE.sel=g.sel||'';GGUIDE.cnt=g.cnt||{}}}

function gSelectOpts(sel,opts,cur){sel.textContent='';opts.forEach(([v,l])=>{const o=document.createElement('option');o.value=v;o.textContent=l;if(v===cur)o.selected=true;sel.append(o)})}
function gRead(){return{age:$('g_age').value,sex:$('g_sex').value,height:$('g_h').value,weight:$('g_w').value,act:$('g_act').value,goal:$('g_goal').value,budget:$('g_budget').value}}
function gFill(){const x=GPROF||{};$('g_age').value=x.age||'';$('g_h').value=x.height||'';$('g_w').value=x.weight||'';$('g_budget').value=x.budget||'';
 gSelectOpts($('g_sex'),[['','선택'],['m','남성'],['f','여성']],x.sex||'');gSelectOpts($('g_act'),[['','선택'],...G_ACT.map(q=>[q[0],q[1]])],x.act||'');gSelectOpts($('g_goal'),[['','선택'],...G_GOAL.map(q=>[q[0],q[1]])],x.goal||'')}

function gBuild(){const R=$('gbox_body');R.textContent='';
 R.append(h('div',{class:'ban mid'},h('b',{},'참고용 계산입니다.'),h('div',{class:'note'},'의료적 처방이나 진단이 아니며, 체중 변화 등 효과를 보장하지 않습니다. 임신·수유 중이거나 질환·복용 약이 있으면 의사·영양사와 상의하세요. 입력한 정보는 이 기기에만 저장됩니다.')));
 R.append(h('h3',{},'① 내 프로필'));
 R.append(h('div',{class:'grid'},
  h('div',{},h('label',{},'나이(만)'),h('input',{type:'text',inputmode:'numeric',id:'g_age'})),
  h('div',{},h('label',{},'성별'),h('select',{id:'g_sex'})),
  h('div',{},h('label',{},'키 cm'),h('input',{type:'text',inputmode:'decimal',id:'g_h'})),
  h('div',{},h('label',{},'몸무게 kg'),h('input',{type:'text',inputmode:'decimal',id:'g_w'})),
  h('div',{},h('label',{},'활동 수준'),h('select',{id:'g_act'})),
  h('div',{},h('label',{},'관리 목표'),h('select',{id:'g_goal'})),
  h('div',{},h('label',{},'하루 간식 열량 예산 kcal(직접 설정)'),h('input',{type:'text',inputmode:'decimal',id:'g_budget'}))));
 R.append(h('div',{class:'row'},h('button',{id:'g_save',class:'pri'},'프로필 저장'),h('button',{id:'g_del'},'프로필 삭제'),h('span',{class:'note',id:'g_msg'})));
 R.append(h('h3',{},'② 계산에 쓸 제품'));
 R.append(h('div',{class:'note',id:'g_rule'}));
 R.append(h('select',{id:'g_prod'}));R.append(h('div',{id:'g_unitbox'}));
 R.append(h('div',{id:'g_out'}));
 R.append(h('details',{id:'g_exc'},h('summary',{},'계산에서 제외된 제품 · 포장 대조 표시'),h('div',{id:'g_excl'})));
 gFill();
 $('g_save').onclick=async()=>{const x=gRead(),e=gValidate(x);if(e.length){$('g_msg').textContent='';gMsg(e);return}
  x.age=numOrNull(x.age);x.height=numOrNull(x.height);x.weight=numOrNull(x.weight);x.budget=numOrNull(x.budget);GPROF=x;await gSave('profile',x);$('g_msg').textContent='저장했습니다.';gMsg([]);gDraw();if(window.gProfChanged)gProfChanged()};
 $('g_del').onclick=async()=>{if(!GPROF){$('g_msg').textContent='저장된 프로필이 없습니다.';return}if(!await ask('저장된 프로필을 삭제할까요? 제품 DB는 그대로입니다.'))return;GPROF=null;await dbDel('meta','profile');gFill();$('g_msg').textContent='삭제했습니다.';gDraw();if(window.gProfChanged)gProfChanged()};
 $('g_prod').onchange=async e=>{GGUIDE.sel=e.target.value;await gSave('guide',GGUIDE);gDraw()}}
function gMsg(errs){let b=$('g_err');if(!b){b=h('div',{id:'g_err',class:'ban no'});$('g_save').parentNode.after(b)}b.textContent='';b.hidden=!errs.length;errs.forEach(t=>b.append(h('div',{},t)))}

function gDraw(){if(!$('gbox_body'))return;
 const el=products.filter(gEligible),ex=products.filter(p=>!gEligible(p));
 $('g_rule').textContent=`계산에는 등급 A(실제 포장과 대조) 또는 B(식약처 공공데이터) 제품만 쓰고, 열량이 없는 제품과 미검증 제품은 제외합니다. 사용 가능 ${el.length}종 · 제외 ${ex.length}종.`;
 const P=$('g_prod');P.textContent='';const o0=document.createElement('option');o0.value='';o0.textContent=el.length?'제품 선택':'계산에 쓸 수 있는 제품이 없습니다';P.append(o0);
 el.forEach(p=>{const o=document.createElement('option');o.value=p.id;o.textContent=`${p.name}${p.maker?' · '+p.maker:''} [${gGrade(p)}]`;if(p.id===GGUIDE.sel)o.selected=true;P.append(o)});
 if(!el.some(p=>p.id===GGUIDE.sel)){GGUIDE.sel='';P.value=''}
 gDrawExc(ex,el);gDrawOut()}

function gDrawExc(ex,el){const B=$('g_excl');B.textContent='';
 B.append(h('div',{class:'note'},'실제 제품 포장을 손에 들고 이 앱의 숫자와 직접 맞춰 본 제품만 "포장 대조함"으로 표시하세요. 맞춰 보지 않았다면 표시하지 마세요.'));
 ex.forEach(p=>{B.append(h('div',{class:'prod'},h('b',{},p.name),p.maker?' · '+p.maker:'',h('div',{class:'note'},'제외 사유: '+gWhyNot(p)),
  gGrade(p)==null&&p.kcal!=null?h('button',{on:{onclick:async()=>{if(!await ask(`「${p.name}」의 실제 포장 영양성분표를 이 앱 숫자와 직접 대조해 일치함을 확인했습니까? (A등급으로 표시됩니다)`))return;GGR[p.id]={g:'A',at:new Date().toISOString()};await gSave('grades',GGR);gDraw()}}},'실제 포장과 대조함(A)'):''))});
 const A=el.filter(p=>GGR[p.id]&&GGR[p.id].g==='A');
 if(A.length){B.append(h('h3',{},'A등급 표시를 한 제품'));A.forEach(p=>B.append(h('div',{class:'prod'},h('b',{},p.name),h('button',{on:{onclick:async()=>{delete GGR[p.id];await gSave('grades',GGR);gDraw()}}},'A 표시 취소'))))}}

function gRow(label,per,kind){const tr=document.createElement('tr');tr.append(h('th',{},label));NUT.forEach(([k])=>tr.append(h('td',{},per?(per[k]==null?'정보 없음':gf(gr(per[k]))):'—')));if(kind)tr.append(h('td',{class:'note'},kind));return tr}
function gDrawOut(){const O=$('g_out'),U=$('g_unitbox');O.textContent='';U.textContent='';const p=prodById(GGUIDE.sel);
 if(!p||!gEligible(p)){O.append(h('div',{class:'note'},'제품을 선택하면 1개당·1회 제공량·100g당 영양성분과 참고 섭취량이 표시됩니다.'));return}
 const unitG=numOrNull(GGUIDE.unit[p.id]);
 U.append(h('div',{class:'row'},h('label',{},'1개 무게(g) — 포장에 적힌 경우만 입력'),h('input',{type:'text',inputmode:'decimal',id:'g_unit',value:unitG>0?String(unitG):''}),h('button',{id:'g_unitok'},'적용')));
 $('g_unitok').onclick=async()=>{const v=numOrNull($('g_unit').value);if($('g_unit').value.trim()!==''&&!(v>0&&v<=1000)){toast('1개 무게는 0보다 크고 1000g 이하의 숫자로 입력해 주세요.');return}toast('');if(v>0)GGUIDE.unit[p.id]=v;else delete GGUIDE.unit[p.id];await gSave('guide',GGUIDE);gDrawOut()};
 O.append(h('div',{class:'est'},h('b',{},p.name),p.maker?' · '+p.maker:'',h('div',{class:'note'},`신뢰 등급: ${G_GRADE_TXT[gGrade(p)]} · DB 등록 기준: ${p.basis==='per100'?'100g당':'1회 제공량'+(hasG(p)?' '+gf(p.serving_g)+'g':'(g 정보 없음)')} · 출처: ${p.source||'—'}`)));
 const hd=h('tr',{},h('th',{},'기준'),...NUT.map(([k,l,u])=>h('th',{},l+'('+u+')')),h('th',{},'값 종류'));const T=h('table',{},hd);
 const nv=nview(p);
 if(unitG>0){const v=gScale(p,unitG);T.append(gRow(`1개당(${gf(unitG)}g)`,v,v?'환산값(계산)':'환산 불가'))}
 const sv=gServing(p);T.append(gRow('1회 제공량당'+(hasG(p)?`(${gf(p.serving_g)}g)`:''),sv,sv?nv.svKind:'정보 없음(1회 제공량 g 필요)'));
 const p100=p.basis==='per100'?nv.p100:(hasG(p)?gScale(p,100):null);T.append(gRow('100g당',p100,p100?nv.p100Kind:'환산 불가(1회 제공량 g 없음)'));
 O.append(h('div',{class:'tw'},T));
 if(!unitG)O.append(h('div',{class:'note'},'1개 무게를 모르면 "1개당" 값은 계산하지 않습니다(1회 제공량·100g 값을 1개로 가정하지 않습니다).'));
 O.append(h('h3',{},'③ 개인별 참고 섭취량'));
 const e=GPROF?gValidate(GPROF):['프로필을 먼저 저장해 주세요.'];
 if(e.length){O.append(h('div',{class:'ban mid'},...e.map(t=>h('div',{},t))));return}
 const R=gRef(GPROF),I=gIntake(p,unitG,Number(GPROF.budget));
 if(!I){O.append(h('div',{class:'ban mid'},'이 제품은 1회 제공량 g 또는 100g 기준 정보가 부족해 섭취량을 계산할 수 없습니다.'));return}
 if(I.err){O.append(h('div',{class:'ban mid'},I.err));return}
 const un=I.u.short,unL=un==='(10g)'?'×10g':un,pctB=Number(GPROF.budget)/R.ref*100;
 const cnt0=GGUIDE.cnt&&GGUIDE.cnt[p.id]!=null?GGUIDE.cnt[p.id]:(I.amt>0?I.amt:1);
 O.append(h('div',{class:'ban ok'},h('b',{},I.amt>0?`참고 섭취량: ${gf(I.amt)}${un==='(10g)'?' × 10g':' '+un}${I.grams!=null?' (약 '+gf(gr(I.grams))+'g)':''}`:'참고 섭취량: 0 — 설정한 예산으로는 1/2단위도 담기지 않습니다'),
  h('div',{class:'note'},`간식 예산 ${gf(GPROF.budget)} kcal 안에서 내림한 값이며, 먹어야 하는 양이 아닙니다.`)));
 O.append(h('h3',{},'④ 먹을 개수 선택'));
 O.append(h('div',{class:'row'},h('label',{},`섭취 개수(${unL}, 0.5 단위)`),h('input',{type:'number',id:'g_cnt',min:'0',max:'50',step:'0.5',value:String(cnt0)}),h('button',{id:'g_cntref'},'참고 섭취량으로 맞추기')));
 const setCnt=async v=>{GGUIDE.cnt=GGUIDE.cnt||{};GGUIDE.cnt[p.id]=v;await gSave('guide',GGUIDE);gDrawOut()};
 $('g_cnt').onchange=e=>{const v=numOrNull(e.target.value);if(v==null||v<0||v>50){toast('섭취 개수는 0~50 사이 숫자로 입력해 주세요.');return}toast('');setCnt(Math.round(v*2)/2)};
 $('g_cntref').onclick=()=>setCnt(I.amt>0?I.amt:1);
 const n=cnt0,tot=Object.fromEntries(NUT.map(([k])=>[k,I.u.per[k]==null?null:I.u.per[k]*n])),kc=tot.kcal;
 const over=kc-Number(GPROF.budget),pctD=kc/R.ref*100;
 const hd2=h('tr',{},h('th',{},`선택한 ${gf(n)}${unL}`),...NUT.map(([k,l,u])=>h('th',{},l+'('+u+')')));
 O.append(h('div',{class:'tw'},h('table',{},hd2,h('tr',{},h('th',{},'합계(자동 계산)'),...NUT.map(([k])=>h('td',{'data-tot':k},tot[k]==null?'정보 없음':gf(gr(tot[k]))))))));
 const A=[];A.push(`선택한 양의 열량 ${gf(gr(kc))} kcal = 간식 예산의 ${gf(gr(kc/Number(GPROF.budget)*100))}% → ${over>0?'예산을 '+gf(gr(over))+' kcal 넘습니다':'예산 이내입니다(남는 열량 '+gf(gr(-over))+' kcal)'}.`);
 A.push(`하루 참고 열량(${gf(gr(R.ref))} kcal)의 ${gf(gr(pctD))}%입니다.`);
 if(tot.protein_g!=null)A.push(`단백질 ${gf(gr(tot.protein_g))} g = 체중 1 kg당 ${gf(Math.round(tot.protein_g/Number(GPROF.weight)*100)/100)} g (계산 값이며 권장량 판정이 아닙니다).`);
 if(tot.carb_g!=null&&tot.protein_g!=null&&tot.fat_g!=null&&kc>0){const c=tot.carb_g*4,pr=tot.protein_g*4,f=tot.fat_g*9,sum=c+pr+f;A.push(`열량 구성(탄수화물·단백질 4 kcal/g, 지방 9 kcal/g로 환산): 탄수화물 ${gf(gr(c/sum*100))}% · 단백질 ${gf(gr(pr/sum*100))}% · 지방 ${gf(gr(f/sum*100))}% (표시 열량과 약간 다를 수 있음).`)}
 if(tot.sugar_g!=null&&tot.carb_g>0)A.push(`당류 ${gf(gr(tot.sugar_g))} g은 탄수화물의 ${gf(gr(tot.sugar_g/tot.carb_g*100))}%입니다.`);
 if(tot.sodium_mg!=null)A.push(`나트륨 ${gf(gr(tot.sodium_mg))} mg을 섭취하게 됩니다.`);
 O.append(h('div',{class:'est','data-an':'1'},h('b',{},'⑤ 내 프로필 기준 분석(계산값)'),...A.map(t=>h('div',{class:'note'},t))));
 const gl=G_GOAL.find(q=>q[0]===GPROF.goal),ac=G_ACT.find(q=>q[0]===GPROF.act);
 const why=[`관리 목표 "${gl[1]}"와 활동 수준 "${ac[1]}"를 반영해 하루 참고 열량을 ${gf(gr(R.ref))} kcal로 계산했습니다(일반적으로 쓰이는 참고 계수 ${gf(ac[2])} × ${gf(gl[2])}).`,
  `간식 예산 ${gf(GPROF.budget)} kcal은 사용자가 직접 정한 값이며 하루 참고 열량의 ${gf(gr(pctB))}%입니다.`,
  `이 제품 ${I.u.label}의 열량이 ${gf(gr(I.kcal))} kcal이라 예산 안에서 최대 ${gf(gr(I.max))}단위, 0.5 단위로 내려 ${gf(I.amt)}${unL}가 참고 섭취량입니다.`];
 O.append(h('div',{class:'est','data-why':'1'},h('b',{},'⑥ 참고 섭취량의 이유'),...why.map(t=>h('div',{class:'note'},t))));
 const top=Math.min(12,Math.max(3,Math.ceil(I.max)+2)),CT=h('table',{},h('tr',{},h('th',{},'섭취 개수('+unL+')'),...NUT.map(([k,l,u])=>h('th',{},l+'('+u+')')),h('th',{},'예산 대비')));
 for(let q=1;q<=top;q++){const r=h('tr',{},h('th',{},gf(q)));NUT.forEach(([k])=>r.append(h('td',{},I.u.per[k]==null?'정보 없음':gf(gr(I.u.per[k]*q)))));r.append(h('td',{class:'note'},I.kcal*q>Number(GPROF.budget)?'예산 초과':'예산 이내'));CT.append(r)}
 O.append(h('h3',{},'섭취 개수별 열량·영양성분'),h('div',{class:'tw'},CT));
 const L=[...R.lines,`④ 간식 예산 = ${gf(GPROF.budget)} kcal (사용자 설정, 하루 참고 열량의 ${gf(gr(pctB))}%)`,
  `⑤ 1단위(${I.u.label}) 열량 = ${gf(gr(I.kcal))} kcal`,`⑥ 최대 섭취 가능 단위 = ${gf(GPROF.budget)} ÷ ${gf(gr(I.kcal))} = ${gf(gr(I.max))} → 0.5 단위 내림 = ${gf(I.amt)}`,
  `⑦ 선택 개수의 영양성분 = 1단위 값 × ${gf(n)} (사칙연산만 사용, 표시는 소수 첫째 자리 반올림)`];
 O.append(h('div',{class:'est'},h('b',{},'계산 근거와 산식'),...L.map(t=>h('div',{class:'note'},t))));
 /* 최종 맞춤 가이드 + AI 설명(선택) */
 const data={pid:p.id,product:p.name,grade:gGrade(p),unit:I.u.label,count:n,perUnit:Object.fromEntries(NUT.map(([k])=>[k,I.u.per[k]==null?null:gr(I.u.per[k])])),total:Object.fromEntries(NUT.map(([k])=>[k,tot[k]==null?null:gr(tot[k])])),
  budgetKcal:Number(GPROF.budget),dailyRefKcal:gr(R.ref),goal:gl[1],activity:ac[1],referenceAmount:I.amt};
 O.append(gFinal({p,I,R,n,tot,unL,unitG,kc,over,pctD,data,gl,ac}))}
async function gOpenFor(pid,scanId){window.GFROM=scanId||null;const p=prodById(pid);if(!p)return;if(!gEligible(p)){toast('이 제품은 미검증이라 가이드 계산에서 제외됩니다. 식약처 자료이거나 실제 포장과 대조해 표시한 제품만 계산합니다.');$('gbox').open=true;$('g_exc').open=true;$('gbox').scrollIntoView();return}toast('');GGUIDE.sel=pid;await gSave('guide',GGUIDE);$('gbox').open=true;gDraw();$('gbox').scrollIntoView()}
window.gOpenFor=gOpenFor;window.drawExt=gDraw;
window.GUIDE={sanitize:gSanitize,validate:gValidate,ref:gRef,intake:gIntake,scale:gScale,eligible:gEligible,grade:gGrade};
gBuild();gLoad().then(()=>{gFill();gDraw()});
