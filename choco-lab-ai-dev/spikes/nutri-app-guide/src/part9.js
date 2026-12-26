/* ================= 해외 후보 데이터(미검증) 가져오기·조회 — 작업본에서만 추가 =================
   서버·유료 API 없음. 사용자가 PC에서 내려받아(가능하면 초코볼만 걸러서) 올린 Open Food Facts / USDA 파일을 "후보"로만 저장한다.
   후보는 제품 DB가 아니며 계산에 쓰이지 않는다. 사용자가 후보를 내 DB에 등록해도 출처가 '해외후보'(C등급)이므로 실제 포장 대조(A) 표시 전까지 계산에서 제외된다.
   수치는 파일에 있는 값만 쓰고, 없는 값은 "정보 없음"(0 아님). 추정·생성하지 않는다. */
if(!SRC.includes('해외후보'))SRC.push('해외후보');
const CD_COLS={code:['code','barcode','gtin','gtin_upc','upc','바코드'],name:['product_name','name','description','제품명'],brand:['brands','brand','brand_owner','제조사'],country:['countries_en','countries','country'],qty:['quantity','package_weight'],
 kcal:['energy-kcal_100g','energy_kcal_100g','kcal_100g','energy (kcal)','energy','열량_kcal'],carb_g:['carbohydrates_100g','carbohydrate, by difference','탄수화물_g'],sugar_g:['sugars_100g','sugars, total including nlea','sugars, total','당류_g'],
 protein_g:['proteins_100g','protein','단백질_g'],fat_g:['fat_100g','total lipid (fat)','지방_g'],sodium_g:['sodium_100g'],sodium_mg:['sodium_mg','sodium, na','나트륨_mg']};
let CAND=[];
async function candLoad(){const m=await dbAll('meta');const x=m.find(y=>y.k==='cands');CAND=x&&x.v&&x.v.list?x.v.list:[]}
function candParse(text,srcName,date,fileName){const rows=parseCsv(text),out={n:0,added:0,dup:0,skip:0,flag:0,errs:[]};if(rows.length<2){out.errs.push('데이터 행이 없습니다.');return{out,list:[]}}
 const hd=rows[0].map(x=>String(x).trim().toLowerCase()),ix={};for(const k in CD_COLS){const i=hd.findIndex(c=>CD_COLS[k].includes(c));ix[k]=i}
 if(ix.name<0)out.errs.push('제품명 열(product_name 등)을 찾지 못했습니다.');if(ix.code<0&&ix.name<0)return{out,list:[]};
 if(ix.kcal<0)out.errs.push('열량 열을 찾지 못해 열량은 모두 "정보 없음"으로 저장됩니다.');
 const g=(r,k)=>ix[k]>=0?String(r[ix[k]]==null?'':r[ix[k]]).trim():'';const nv=(r,k)=>numOrNull(g(r,k));const list=[],seen=new Set(CAND.map(c=>c.key));
 for(let i=1;i<rows.length&&list.length<20000;i++){const r=rows[i];if(!r||r.every(x=>String(x).trim()===''))continue;out.n++;const name=g(r,'name');if(!name){out.skip++;continue}
  const code=g(r,'code').replace(/\D/g,''),bc=code?bcNorm(code):'';const key=bc||('n|'+norm(name)+'|'+norm(g(r,'brand')));if(seen.has(key)){out.dup++;continue}seen.add(key);
  let na=nv(r,'sodium_mg');if(na==null&&ix.sodium_g>=0){const s=nv(r,'sodium_g');na=s==null?null:Math.round(s*1000*100)/100}
  const c={id:'c'+Date.now().toString(36)+i,key,name,brand:g(r,'brand'),country:g(r,'country'),qty:g(r,'qty'),barcode:code,kcal:nv(r,'kcal'),carb_g:nv(r,'carb_g'),sugar_g:nv(r,'sugar_g'),protein_g:nv(r,'protein_g'),fat_g:nv(r,'fat_g'),sodium_mg:na,src:srcName,file:fileName||'',collectedAt:date||'',importedAt:new Date().toISOString(),flags:[]};
  if(c.kcal!=null&&(c.kcal<0||c.kcal>950))c.flags.push('열량 범위 이상');['carb_g','sugar_g','protein_g','fat_g'].forEach(k=>{if(c[k]!=null&&(c[k]<0||c[k]>100))c.flags.push(k+' 범위 이상')});
  if(c.sugar_g!=null&&c.carb_g!=null&&c.sugar_g>c.carb_g)c.flags.push('당류가 탄수화물보다 큼');if(c.flags.length)out.flag++;list.push(c);out.added++}
 return{out,list}}
async function candImport(text,srcName,date,fileName){const r=candParse(text,srcName,date,fileName);if(r.list.length){CAND=CAND.concat(r.list);await dbPut('meta',{k:'cands',v:{list:CAND}})}return r.out}
/* 조회: 바코드는 정규화 후 완전 일치만 "바코드 일치". 이름은 유사도 순(확정 아님 → 사용자가 확인). */
function candSearch(q,max){q=String(q||'').trim();if(!q)return[];const digits=q.replace(/\D/g,'');
 if(digits.length>=8&&digits.length===q.replace(/\s/g,'').length){const b=bcNorm(digits);return CAND.filter(c=>c.barcode&&bcNorm(c.barcode)===b).slice(0,max||5).map(c=>({c,how:'바코드 일치',score:1}))}
 const n=norm(q);if(n.length<2)return[];const res=[];CAND.forEach(c=>{const m=norm(c.name+' '+c.brand);let s=0;if(norm(c.name)===n)s=1;else if(m.includes(n))s=.9;else{const d=dice(n,norm(c.name));if(d>=.5)s=d}if(s>0)res.push({c,how:s>=.9?'이름 일치/포함':'이름 유사(확인 필요)',score:s})});
 return res.sort((a,b)=>b.score-a.score).slice(0,max||5)}
async function candRegister(c){if(c.barcode&&bcFind(bcNorm(c.barcode)).length)return{ok:false,errs:['같은 바코드의 제품이 이미 등록되어 있습니다.']};
 const rec={name:c.name,maker:c.brand,basis:'per100',serving_g:null,source:'해외후보',barcode:c.barcode||'',note:`후보 출처: ${c.src}${c.file?' / '+c.file:''}${c.collectedAt?' / 수집 '+c.collectedAt:''} (미검증 C등급, 실제 포장 대조 전)`,alias:[]};
 NUT.forEach(([k])=>rec[k]=c[k]==null?'':c[k]);const r=await addProductRec(rec);if(r.ok){r.p.prov={dataset:c.src,candId:c.id,file:c.file,collectedAt:c.collectedAt,grade:'C'};await dbPut('products',r.p);drawAll()}return r}
const cvals=c=>NUT.map(([k,l,u])=>`${l} ${c[k]==null?'정보 없음':c[k]+u}`).join(' · ');
function candRow(c,how,score){const row=h('div',{class:'prod','data-cand':c.id},h('b',{},c.name),c.brand?' · '+c.brand:'',h('span',{class:'conf'},` ${how}${score<1?' '+Math.round(score*100)+'%':''}`),
 h('div',{class:'note'},`${c.country?c.country+' · ':''}${c.qty?c.qty+' · ':''}바코드 ${c.barcode||'정보 없음'} · 출처 ${c.src}${c.collectedAt?' ('+c.collectedAt+')':''} · 100g당 기준`),h('div',{class:'note'},cvals(c)),
 c.flags.length?h('div',{class:'note'},'⚠ 값 확인 필요: '+c.flags.join(', ')):'',h('div',{class:'note'},'등급 C(미검증 후보) — 등록해도 실제 포장과 대조해 A 표시하기 전에는 계산에 쓰이지 않습니다.'),
 h('button',{on:{onclick:async()=>{if(!await ask(`「${c.name}」을(를) 미검증 후보로 내 제품 DB에 등록할까요? 같은 제품인지 포장으로 확인하세요.`))return;const r=await candRegister(c);toast(r.ok?'후보로 등록했습니다(미검증, 계산 제외).':'등록하지 않았습니다: '+r.errs.join(' '))}}},'미검증 후보로 등록'));return row}
function candBoxFor(s,v){const q=s.bc?s.bc.n:(v&&v.name)||'';const box=h('div',{class:'est','data-cand-box':'1'},h('b',{},'해외 후보 데이터 조회'));
 if(!CAND.length){box.append(h('div',{class:'note'},'가져온 후보 데이터가 없습니다. 아래 "해외 후보 데이터" 메뉴에서 Open Food Facts·USDA 파일을 올리면 조회됩니다. 지금은 영양정보 확인 불가입니다.'));return box}
 const R=candSearch(q,3);if(!R.length)box.append(h('div',{class:'note'},'후보 데이터에서 찾지 못했습니다 → 확인 불가. 성분표 사진을 찍거나 값을 직접 입력해 주세요.'));R.forEach(x=>box.append(candRow(x.c,x.how,x.score)));return box}
function candDraw(){const I=$('c_info');if(!I)return;I.textContent=`보관 중인 후보 ${CAND.length}건 (제품 DB와 별도, 계산에 사용되지 않음)`}
function candBuild(){const R=$('cbox_body');R.textContent='';
 R.append(h('div',{class:'note'},'① PC에서 Open Food Facts 또는 USDA FoodData Central 파일을 내려받아, 가능하면 초코볼 제품만 걸러 CSV로 만든 뒤 올립니다(전체 덤프는 용량이 커서 이 화면에서 열 수 없습니다). ② 올린 제품은 "후보(미검증)"로만 저장됩니다. ③ 라이선스: OFF는 ODbL/DbCL, USDA는 CC0 — 출처를 함께 기록합니다. 인터넷 직접 조회·서버·유료 API는 쓰지 않습니다.'));
 R.append(h('div',{class:'grid'},h('div',{},h('label',{},'자료 출처'),h('select',{id:'c_src'},...['Open Food Facts','USDA FoodData Central','기타 공개자료'].map(t=>h('option',{value:t},t)))),h('div',{},h('label',{},'파일을 내려받은 날'),h('input',{type:'date',id:'c_date'}))));
 R.append(h('div',{class:'row'},h('label',{class:'btn'},'후보 CSV 선택',h('input',{type:'file',id:'f_cand',accept:'.csv,.tsv,.txt,text/csv'})),h('span',{class:'note',id:'c_res'})));
 R.append(h('div',{class:'note',id:'c_info'}));
 R.append(h('h3',{},'후보 조회'),h('div',{class:'row'},h('input',{type:'text',id:'c_q',placeholder:'제품명 또는 바코드 숫자'}),h('button',{id:'c_go',class:'pri'},'조회')),h('div',{id:'c_list'}));
 $('f_cand').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return;if(!$('c_date').value){$('c_res').textContent='먼저 "파일을 내려받은 날"을 입력해 주세요.';return}
  if(f.size>60e6){$('c_res').textContent='파일이 너무 큽니다(60MB 초과). 초코볼 제품만 걸러서 다시 올려 주세요.';return}
  const o=await candImport(await f.text(),$('c_src').value,$('c_date').value,f.name);$('c_res').textContent=`읽은 행 ${o.n} · 새 후보 ${o.added} · 중복 ${o.dup} · 제외 ${o.skip} · 값 확인 필요 ${o.flag}${o.errs.length?' · '+o.errs.join(' '):''}`;candDraw()};
 $('c_go').onclick=()=>{const L=$('c_list');L.textContent='';const q=$('c_q').value;if(!CAND.length){L.append(h('div',{class:'note'},'가져온 후보 데이터가 없습니다 → 확인 불가.'));return}
  const R=candSearch(q,5);if(!R.length)L.append(h('div',{class:'note'},'찾지 못했습니다 → 확인 불가. 후보 데이터에 없는 제품은 성분표 사진이나 직접 입력이 필요합니다.'));R.forEach(x=>L.append(candRow(x.c,x.how,x.score)))};
 candDraw()}
window.candBoxFor=candBoxFor;window.CANDS={parse:candParse,search:candSearch,get list(){return CAND}};
candBuild();candLoad().then(candDraw);
