
/* ================= 3단계: 자동 영양 분석 =================
   입력은 오직 DB 값. 계산은 사칙연산뿐. 모든 숫자는 추적 가능해야 한다(fmt로 기록 → 시험에서 표시 숫자와 대조). */
const numOrNull=x=>{if(x==null)return null;const t=String(x).replace(/,/g,'').trim();if(t==='')return null;const v=Number(t);return Number.isFinite(v)?v:null};
function amtOf(s,p){const a=(s&&s.amt)||{};if(p.basis==='per100'){const g=numOrNull(a.grams);return{grams:g!=null&&g>0?g:30,def:!(g!=null&&g>0)}}const n=numOrNull(a.servings);return{servings:n!=null&&n>0?n:1,def:!(n!=null&&n>0)}}
function scaledOf(p,a){const f=p.basis==='per100'?a.grams/100:a.servings;return Object.fromEntries(NUT.map(([k])=>[k,p[k]==null?null:r1(p[k]*f)]))}
const KEY5=[['kcal','열량','kcal'],['carb_g','탄수화물','g'],['sugar_g','당류','g'],['protein_g','단백질','g'],['fat_g','지방','g']];
/* 등록된 모든 제품의 100g 기준 값(등록값 또는 환산값). 계산할 수 없으면 null(정보 없음) */
function compareAll(selfId){const rows=products.map(p=>{const nv=nview(p);return{id:p.id,name:p.name,self:p.id===selfId,kind:nv.p100Kind,v:nv.p100?Object.fromEntries(NUT.map(([k])=>[k,nv.p100[k]])):null}});
 const max={};NUT.forEach(([k])=>{const x=rows.map(r=>r.v&&r.v[k]).filter(q=>q!=null);max[k]=x.length?Math.max(...x):null});return{rows,max}}
function rankOf(rows,k,id,desc){const x=rows.filter(r=>r.v&&r.v[k]!=null);const me=x.find(r=>r.id===id);if(!me||x.length<2)return null;const order=[...x].sort((a,b)=>desc?b.v[k]-a.v[k]:a.v[k]-b.v[k]);return{n:x.length,rank:order.findIndex(r=>r.id===id)+1,v:me.v[k]}}
function analysisFor(s,p){const a=amtOf(s,p),sc=scaledOf(p,a),nv=nview(p),cmp=compareAll(p.id);const used=new Set();const fmt=v=>{const t=String(Number(v));used.add(t);return t};
 const lines=[];const add=t=>lines.push(t);
 add(p.basis==='per100'?`섭취량 ${fmt(a.grams)}g 기준으로 환산했습니다.`:`${fmt(a.servings)}회분(1회 제공량${hasG(p)?' '+fmt(p.serving_g)+'g':''}) 기준으로 환산했습니다.`);
 if(p.carb_g!=null&&p.sugar_g!=null&&p.carb_g>0)add(`탄수화물 중 당류 비중: ${fmt(r1(p.sugar_g/p.carb_g*100))}% (등록값 ${fmt(p.sugar_g)}g ÷ ${fmt(p.carb_g)}g).`);else add('탄수화물 중 당류 비중: 정보 없음(둘 중 하나가 비어 있어 계산하지 않음).');
 if(p.protein_g!=null&&p.kcal!=null&&p.kcal>0)add(`열량 ${fmt(100)}kcal당 단백질: ${fmt(r1(p.protein_g/p.kcal*100))}g.`);else add('열량 100kcal당 단백질: 정보 없음.');
 [['sugar_g','당류',false,'낮은'],['protein_g','단백질',true,'높은'],['kcal','열량',false,'낮은']].forEach(([k,l,desc,w])=>{const r=rankOf(cmp.rows,k,p.id,desc);
  if(r)add(`100g당 ${l} ${fmt(r.v)}${k==='kcal'?'kcal':'g'}: 비교 가능한 등록 제품 ${fmt(r.n)}종 중 ${w} 순 ${fmt(r.rank)}위.`);else add(`100g당 ${l} 비교: 정보 없음(비교 가능한 등록 제품이 2종 미만이거나 100g당 값을 계산할 수 없음).`)});
 [['tkcal','kcal','열량','kcal'],['tsugar','sugar_g','당류','g'],['tprotein','protein_g','단백질','g']].forEach(([t,k,l,u])=>{const T=numOrNull(ST[t]);if(T==null||T<=0)return;if(sc[k]==null)add(`${l}: 정보 없음이라 하루 목표 대비를 계산하지 않았습니다.`);else add(`${l}: 하루 목표 ${fmt(T)}${u} 중 ${fmt(Math.round(sc[k]/T*100))}%.`)});
 const miss=NUT.filter(([k])=>p[k]==null).map(n=>n[1]);if(miss.length)add(`정보 없음 항목(계산 제외): ${miss.join(', ')}.`);
 return{p,amt:a,sc,nv,cmp,lines,used,disclaimer:'※ 등록된 DB 값으로만 계산한 정보 제공이며, 의학적 진단·처방이 아닙니다.'}}
/* 표시된 문장의 숫자가 모두 계산 근거에 있는지 대조 */
function strayNumbers(lines,used){const out=[];lines.forEach(t=>{(t.match(/\d+(?:\.\d+)?/g)||[]).forEach(x=>{if(!used.has(String(Number(x))))out.push(x)})});return out}
function analyzeScanResult(s){const L=linkScan(s);if(!L.confirmed)return{L,A:null};return{L,A:analysisFor(s,L.confirmed.p)}}
