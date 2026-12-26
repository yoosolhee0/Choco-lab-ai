// 성분표 입력칸: 저장 후 카드를 다시 그리면 다음 칸의 포커스·입력값이 사라지는 문제(작업본 수정). 다시 그린 뒤 입력 중이던 칸의 포커스·값·커서를 복원한다.
function labRedraw(){const a=document.activeElement,k=a&&a.tagName==='INPUT'&&a.getAttribute('data-lab-f'),v=k?a.value:null,ss=k?a.selectionStart:0,se=k?a.selectionEnd:0;drawAll();if(k){const n=document.querySelector('[data-lab-f="'+k+'"]');if(n&&!n.disabled&&n!==a){n.focus();if(n.value!==v)n.value=v;try{n.setSelectionRange(ss,se)}catch(e){}}}}
/* ================= 7단계: 성분표(영양성분표) 사진 읽기 =================
   AI는 사진에 '인쇄된 글자'를 옮겨 적기만 한다(계산·추정·상식 보충 금지). 옮겨 적은 값은 '미확정'이며,
   검산(기준량 확인·열량 4/4/9 비교·당류≤탄수화물)을 보여 준 뒤 사용자가 숫자를 눈으로 확인해 '확정'해야 분석에 쓰인다.
   읽지 못한 항목은 0이 아니라 '정보 없음'. DB 등록은 사용자가 누를 때만. */
const LAB_FIELDS=[['kcal','열량','kcal'],['carb_g','탄수화물','g'],['sugar_g','당류','g'],['protein_g','단백질','g'],['fat_g','지방','g'],['sodium_mg','나트륨','mg']];
const LAB_PROMPT=`당신은 식품 포장지의 '영양성분표'를 글자 그대로 옮겨 적는 전사기입니다. 사진에 실제로 인쇄된 글자와 숫자만 적으세요.
규칙:
- 계산·추정·반올림·단위 변환·상식 보충을 하지 마세요. 사진에서 읽을 수 없는 값은 반드시 null 로 두세요. 0 으로 채우지 마세요.
- 제품에 대해 알고 있는 지식으로 값을 채우지 마세요. 흐리거나 가려졌으면 null 입니다.
- 숫자는 표시된 그대로(예: 8.5 는 8.5). 단위는 표에 적힌 단위를 unit 에 그대로 적으세요.
- 영양성분표가 없거나 읽을 수 없으면 legible 을 false 로 하세요.
- "기준치(%)" 칸의 퍼센트 숫자를 g·mg·kcal 값으로 쓰지 마세요.
- 기준량은 표에 적힌 문구를 basis.raw_text 에 그대로 적고, basis.type 은 per_100g(100g당·100g(ml)당) / per_serving(1회 제공량·1회 섭취참고량당) / per_unit(단위내용량당) / per_total(총 내용량당) / unknown 중 하나, 기준량이 g 으로 적혀 있으면 amount_g 에 숫자만 적으세요(없으면 null).
JSON 하나만 출력하세요:
{"legible":true|false,"product_name":{"text":string|null,"conf":0~1},"maker":{"text":string|null,"conf":0~1},"country":{"text":string|null,"conf":0~1},"barcode_digits":{"text":string|null,"conf":0~1},
 "basis":{"type":"per_100g|per_serving|per_unit|per_total|unknown","raw_text":string|null,"amount_g":number|null,"conf":0~1},
 "nutrients":{"kcal":{"value":number|null,"unit":string|null,"conf":0~1},"carb_g":{...},"sugar_g":{...},"protein_g":{...},"fat_g":{...},"sodium_mg":{...}},
 "notes":string|null}`;
const LAB_BASIS={per_100g:['per100',null,'100g당'],per_serving:['serving','serving','1회 제공량'],per_unit:['serving','labelUnit','단위 내용량'],per_total:['serving','labelTotal','총 내용량']};
const LAB_UNIT={kcal:/^(kcal|㎉|킬로칼로리)$/i,carb_g:/^(g|그램)$/i,sugar_g:/^(g|그램)$/i,protein_g:/^(g|그램)$/i,fat_g:/^(g|그램)$/i,sodium_mg:/^(mg|밀리그램)$/i};
/* AI 응답 → 미확정 초안. 허용된 항목만 받고, 단위가 맞지 않으면 null + 사유. */
function labNorm(raw){const d={name:'',maker:'',country:'',barcode:'',basis:'',basisKind:null,basisRaw:'',serving_g:null,kcal:null,carb_g:null,sugar_g:null,protein_g:null,fat_g:null,sodium_mg:null};const notes=[],low=[];let found=0;
 if(!raw||typeof raw!=='object')return{d,notes:['AI 응답을 해석하지 못했습니다.'],low,found,legible:false};
 const T=o=>o&&typeof o==='object'&&typeof o.text==='string'?o.text.trim():'';const cf=o=>o&&typeof o.conf==='number'?o.conf:null;
 d.name=T(raw.product_name);d.maker=T(raw.maker);d.country=T(raw.country);const bd=T(raw.barcode_digits).replace(/[\s-]/g,'');if(bd){if(bcParse(bd).ok)d.barcode=bd;else notes.push(`AI가 읽은 바코드 숫자(${bd})가 체크숫자 검증에 실패해 버렸습니다.`)}
 if(d.name&&cf(raw.product_name)!=null&&cf(raw.product_name)<.6)low.push('name');
 const b=raw.basis||{};d.basisRaw=typeof b.raw_text==='string'?b.raw_text.trim():'';const m=LAB_BASIS[b.type];
 if(m){const ag=numOrNull(b.amount_g);if(m[0]==='per100'){d.basis='per100'}else if(ag!=null&&ag>0){d.basis='serving';d.serving_g=ag;d.basisKind=m[1]}else notes.push(`기준량이 "${m[2]}"로 읽혔지만 그 양(g)을 읽지 못했습니다 — 직접 입력해 주세요.`)}else notes.push('기준량(100g당/1회 제공량 등)을 읽지 못했습니다 — 직접 선택해 주세요.');
 if(d.basis&&cf(b)!=null&&cf(b)<.6)low.push('basis');
 const N=raw.nutrients||{};LAB_FIELDS.forEach(([k,l])=>{const o=N[k];if(!o||o.value==null)return;const v=numOrNull(o.value);if(v==null){notes.push(`${l}: 숫자로 읽을 수 없는 값은 버렸습니다.`);return}
  const u=String(o.unit==null?'':o.unit).trim();if(u&&!LAB_UNIT[k].test(u)){notes.push(`${l}: 단위가 "${u}"로 읽혀 기대 단위와 달라 버렸습니다(변환하지 않음).`);return}
  d[k]=v;found++;if(typeof o.conf==='number'&&o.conf<.6)low.push(k)});
 return{d,notes,low,found,legible:raw.legible!==false}}
/* 검산: errors는 확정을 막고, warns는 사용자가 한 번 더 확인해야 확정 */
function labCheck(d){const errors=[],warns=[];const has=LAB_FIELDS.some(([k])=>d[k]!=null);
 if(d.barcode&&!bcParse(d.barcode).ok)errors.push('바코드 숫자가 체크숫자 검증을 통과하지 못했습니다. 다시 확인하거나 비워 주세요.');
 if(!d.basis)errors.push('기준량(100g당 / 1회 제공량)을 선택해 주세요.');else if(d.basis==='serving'&&!(d.serving_g>0))errors.push('1회 제공량(g)을 입력해 주세요.');
 if(!has)errors.push('영양 값이 하나도 없습니다.');
 LAB_FIELDS.forEach(([k,l])=>{if(d[k]!=null&&!(d[k]>=0))errors.push(`${l}: 음수이거나 숫자가 아닙니다.`)});
 const cap=d.basis==='per100'?100:(d.serving_g>0?d.serving_g:null);
 if(cap!=null){['carb_g','sugar_g','protein_g','fat_g'].forEach(k=>{if(d[k]!=null&&d[k]>cap)errors.push(`${LAB_FIELDS.find(f=>f[0]===k)[1]} ${d[k]}g이 기준량 ${cap}g보다 큽니다.`)});
  const sm=['carb_g','protein_g','fat_g'].reduce((a,k)=>a+(d[k]||0),0);if(sm>cap*1.02)errors.push(`탄수화물+단백질+지방 합(${Math.round(sm*10)/10}g)이 기준량 ${cap}g보다 큽니다.`)}
 if(d.sodium_mg!=null&&d.sodium_mg>50000)errors.push('나트륨 값이 비정상적으로 큽니다(단위 확인).');
 mfCheck(d).forEach(w=>{if(w!=='열량 정보 없음')warns.push(w);else warns.push('열량 정보 없음 — 분석에서 열량은 정보 없음으로 처리됩니다')});
 return{errors,warns}}
function labProduct(s){const L=s.lab,d=L.draft;const kind=d.basis==='serving'?d.basisKind:null;
 return{id:'lab-'+s.id,name:d.name||'(제품명 미확인)',maker:d.maker||'',brand:null,country:d.country||null,imported:null,basis:d.basis,serving_g:d.basis==='serving'?d.serving_g:null,servingKind:kind,source:'표시사항',alias:[],barcode:d.barcode||'',note:'',
  prov:{dataset:'성분표 사진(사용자가 숫자 확인)',collectedAt:(L.confirmedAt||'').slice(0,10),basisRaw:d.basisRaw||'',labelScan:s.id},
  kcal:d.kcal,carb_g:d.carb_g,sugar_g:d.sugar_g,protein_g:d.protein_g,fat_g:d.fat_g,sodium_mg:d.sodium_mg}}
async function labCall(s){const sm=(typeof claude==='undefined')?null:await claude.use('sample').catch(()=>null);
 if(!sm)throw{code:'unavailable',message:'AI 기능을 쓸 수 없습니다. Claude 앱 안에서 이 페이지를 열어 주세요.'};
 const l=await sm.limits().catch(()=>({}));if(!l.images)throw{code:'no_images',message:'이 환경은 사진 분석을 허용하지 않습니다.'};
 let mem;try{mem=await readable(s.full)}catch(e){throw{code:'image_unreadable',message:IMG_MSG}}
 const t0=performance.now(),v=await sm.json(LAB_PROMPT,{images:[mem],modelTier:ST.tier,cache:false});
 const keep={};['legible','product_name','maker','country','barcode_digits','basis','nutrients','notes'].forEach(k=>{if(v&&k in v)keep[k]=v[k]});return{raw:keep,ms:Math.round(performance.now()-t0),at:new Date().toISOString()}}
async function labRead(s){s.error=null;s.busy=true;drawAll();
 try{const r=await labCall(s);const n=labNorm(r.raw);s.lab=Object.assign(s.lab||{},{raw:r.raw,at:r.at,ms:r.ms,draft:n.d,notes:n.notes,low:n.low,found:n.found,legible:n.legible,confirmed:false,confirmedAt:null,warnOk:false,registered:null});
  if(s.lab.barcodeIn&&!s.lab.draft.barcode)s.lab.draft.barcode=s.lab.barcodeIn}
 catch(e){s.error=`${e&&e.code||'error'}: ${e&&e.message||e}`;s.errCode=e&&e.code||'error'}
 s.busy=false;await saveScan(s);drawAll()}
async function labStart(file,barcode,manual){let s;
 try{const full=await shrink(file,1600,.85),thumb=await shrink(file,220,.7);
  s={id:Date.now()+'-'+Math.random().toString(36).slice(2,7),name:'성분표 '+(file.name||'photo'),at:new Date().toISOString(),real:false,tk:'',tp:null,tn:'',res:{},override:null,amt:null,full,thumb,lab:{barcodeIn:barcode||'',draft:null,confirmed:false}}}
 catch(e){toast(`${file.name||'사진'}: ${e.message||'사진을 열 수 없습니다'}`);return}
 scans.unshift(s);await saveScan(s);drawAll();window.scrollTo({top:$('results').offsetTop-8,behavior:'smooth'});await labRead(s)}
/* ---- 화면 ---- */
function labHead(s){return h('div',{class:'head'},s._ts?h('img',{src:s._ts,alt:s.name}):h('div',{class:'ph'},'미리보기 없음'),h('div',{},h('b',{},s.name),h('div',{class:'note'},new Date(s.at).toLocaleString('ko-KR')),
  h('button',{on:{onclick:async()=>{if(!await ask('이 사진과 결과를 삭제합니다.'))return;scans=scans.filter(x=>x!==s);await dbDel('scans',s.id);drawAll()}}},'삭제'),
  h('button',{on:{onclick:()=>labRead(s)}},'다시 읽기')))}
function labEditor(s){const L=s.lab,d=L.draft,box=h('div',{'data-lab':'editor'});const lock=L.confirmed;
 box.append(h('div',{class:'ban '+(lock?'ok':'mid'),'data-st':lock?'lab-confirmed':'lab-draft'},h('b',{},lock?'✅ 성분표 값 확정(사용자가 사진과 대조해 확인)':'🟡 미확정 — AI가 사진에서 옮겨 적은 값입니다'),
  h('div',{class:'note'},lock?'확정한 값만 아래 분석에 쓰였습니다. 숫자를 고치려면 "수정하기"를 누르세요.':'사진의 숫자와 하나씩 비교해서 틀린 곳은 고쳐 주세요. 확정 전에는 분석·비교에 쓰지 않습니다. 읽지 못한 칸은 비워 두면 "정보 없음"입니다(0이 아님).')));
 if(L.notes&&L.notes.length)L.notes.forEach(t=>box.append(h('div',{class:'note warn'},'· '+t)));
 const inp=(k,label,ph,num)=>{const low=(L.low||[]).includes(k);const i=h('input',{type:'text',inputmode:num?'decimal':'text',value:d[k]==null?'':String(d[k]),placeholder:ph||'정보 없음','data-lab-f':k,style:'font-size:16px'+(low?';border-color:#c60':''),disabled:lock});
  i._c=i.value;const commit=async()=>{if(i.value===i._c)return;i._c=i.value;const v=num?numOrNull(i.value):i.value.trim();d[k]=num?(i.value.trim()===''?null:v):i.value.trim();if(num&&i.value.trim()!==''&&v==null)toast(`${label}: 숫자만 입력해 주세요.`);else toast('');L.confirmed=false;L.warnOk=false;await saveScan(s);labRedraw()};i.onchange=commit;i.onblur=commit;
  return h('div',{class:'row'},h('label',{},label+(low?' (읽기 불확실)':'')),i)};
 box.append(inp('name','제품명',''),inp('maker','제조사',''),inp('country','제조국(표시된 경우)',''),inp('barcode','바코드(표시된 경우)','',false));
 const bs=h('select',{'data-lab-f':'basis',disabled:lock,style:'font-size:16px'});[['','선택하세요'],['per100','100g당'],['serving','1회 제공량/총 내용량/단위 내용량']].forEach(([v,t])=>{const o=h('option',{value:v},t);if(d.basis===v)o.selected=true;bs.append(o)});
 bs.onchange=async()=>{d.basis=bs.value;if(d.basis!=='serving'){d.serving_g=null;d.basisKind=null}else if(!d.basisKind)d.basisKind='serving';L.confirmed=false;await saveScan(s);labRedraw()};
 box.append(h('div',{class:'row'},h('label',{},'영양정보 기준'),bs));if(d.basisRaw)box.append(h('div',{class:'note'},`성분표에 적힌 기준 문구: ${d.basisRaw}`));
 if(d.basis==='serving'){const kb=h('select',{'data-lab-f':'basisKind',disabled:lock,style:'font-size:16px'});[['serving','1회 제공량'],['labelUnit','단위 내용량'],['labelTotal','총 내용량']].forEach(([v,t])=>{const o=h('option',{value:v},t);if((d.basisKind||'serving')===v)o.selected=true;kb.append(o)});kb.onchange=async()=>{d.basisKind=kb.value;L.confirmed=false;await saveScan(s);labRedraw()};box.append(h('div',{class:'row'},h('label',{},'기준 종류'),kb));box.append(inp('serving_g','그 양(g)','g 숫자',true))}
 LAB_FIELDS.forEach(([k,l,u])=>box.append(inp(k,`${l} (${u})`,'',true)));
 const C=labCheck(d);C.errors.forEach(t=>box.append(h('div',{class:'note warn','data-lab':'err'},'⛔ '+t)));C.warns.forEach(t=>box.append(h('div',{class:'note warn','data-lab':'warn'},'⚠ '+t)));
 if(!lock){let wk=null;if(C.warns.length&&!C.errors.length){wk=h('input',{type:'checkbox',id:'lab_warnok',checked:!!L.warnOk});wk.onchange=()=>{L.warnOk=wk.checked;drawAll()};box.append(h('label',{class:'row'},wk,' 경고를 확인했고, 성분표 사진의 숫자가 이 값과 같습니다.'))}
  const ok=!C.errors.length&&(!C.warns.length||L.warnOk);
  box.append(h('button',{class:'pri',id:'lab_ok',disabled:!ok,on:{onclick:async()=>{if(!await ask('입력한 숫자가 성분표 사진과 모두 같은지 확인하셨나요? 확정하면 이 값으로 분석합니다.'))return;L.confirmed=true;L.confirmedAt=new Date().toISOString();await saveScan(s);drawAll()}}},'사진과 같습니다 — 이 값으로 확정'))}
 else box.append(h('button',{on:{onclick:async()=>{L.confirmed=false;L.warnOk=false;await saveScan(s);drawAll()}}},'수정하기'));
 return box}
function labCardEl(s){const L=s.lab,card=h('div',{class:'card','data-scan':s.id,'data-lab-card':'1'});card.append(labHead(s));
 if(s.busy){card.append(h('div',{class:'ban neu','data-st':'busy'},h('span',{class:'spin'}),'AI가 성분표를 옮겨 적고 있습니다… (보통 3~10초)'));return card}
 if(s.error)card.append(h('div',{class:'ban no','data-st':'error'},h('b',{},'성분표를 읽지 못했습니다'),h('div',{},ERRMSG[s.errCode]||s.error),h('div',{class:'note'},s.error)));
 if(!L.draft){if(!s.error)card.append(h('div',{class:'ban neu'},'아직 읽지 않았습니다. "다시 읽기"를 눌러 주세요.'));
  card.append(h('button',{on:{onclick:async()=>{L.draft=labNorm(null).d;L.notes=[];L.low=[];await saveScan(s);drawAll()}}},'직접 입력하기'));return card}
 if(L.legible===false||!L.found)card.append(h('div',{class:'ban mid','data-st':'lab-unreadable'},h('b',{},'❔ 성분표를 읽을 수 없습니다 — 영양정보 확인 불가'),h('div',{class:'note'},'AI가 숫자를 읽지 못했습니다. 성분표가 평평하고 선명하게 나오도록 다시 찍거나, 아래에 성분표를 보고 직접 입력해 주세요. 값을 지어내지 않았습니다.')));
 card.append(labEditor(s));
 if(!L.confirmed){card.append(h('div',{class:'est','data-lab':'na'},h('b',{},'영양 분석: 확정 전'),h('div',{class:'note'},'숫자를 확정하면 분석과 비교가 표시됩니다.')));return card}
 const tp=labProduct(s);let A,Lk;products.push(tp);try{A=analysisFor(s,tp);Lk={v:{status:'label',pid:tp.id,name:tp.name},confirmed:{p:tp,nv:nview(tp),identification:'성분표(사용자 확인)'}};
  card.append(h('div',{class:'note'},`${tp.name}${tp.maker?' · '+tp.maker:''}${tp.country?' · 제조국 '+tp.country:''} · 영양 값 출처: 성분표 사진(사용자 확인) · 기준: ${basisText(tp)}${tp.servingKind==='labelTotal'?' (총 내용량)':tp.servingKind==='labelUnit'?' (단위 내용량)':''}`),nutriTable(s,Lk,A));
  const inp=h('input',{type:'number',min:'0',step:'any',value:tp.basis==='per100'?A.amt.grams:A.amt.servings,'data-amt':'1',on:{onchange:async e=>{const x=numOrNull(e.target.value);s.amt=tp.basis==='per100'?{grams:x}:{servings:x};await saveScan(s);drawAll()}}});
  card.append(h('div',{class:'row'},h('b',{},'내가 먹는 양'),inp,tp.basis==='per100'?'g':'회분(봉)'));
  card.append(h('h3',{},'분석'),h('ul',{class:'ins'},...A.lines.map(t=>h('li',{},t))),h('div',{class:'note'},A.disclaimer));
  card.append(barsEl(A,'sugar_g','당류','g'),barsEl(A,'protein_g','단백질','g'),barsEl(A,'kcal','열량','kcal'),h('div',{class:'note'},'비교는 이 제품을 포함한 등록 제품 전체의 100g당 값입니다(DB에 등록하기 전에는 이 카드에서만 계산).'))}finally{products.pop()}
 if(L.registered&&prodById(L.registered))card.append(h('div',{class:'ban ok','data-st':'lab-registered'},'제품 DB에 등록되었습니다(출처: 표시사항). 다음부터 바코드·사진으로 이 제품을 찾을 수 있습니다.'));
 else card.append(h('button',{class:'pri',id:'lab_reg',on:{onclick:()=>labRegister(s)}},'이 제품을 DB에 등록하기'));
 return card}
async function labRegister(s){const L=s.lab;if(!L.confirmed)return;const tp=labProduct(s);if(!tp.name||tp.name==='(제품명 미확인)'){toast('제품명을 입력한 뒤 등록해 주세요.');return}
 const I=dupIndex(products),dup=dupFind(I,tp);if(dup){toast(`이미 등록된 제품입니다(${dup[1]}): ${dup[0].name}. 덮어쓰지 않았습니다.`);return}
 if(!await ask(`「${tp.name}」을(를) 제품 DB에 등록할까요? (출처: 표시사항, 성분표 사진)`))return;
 tp.id='lab'+Date.now().toString(36)+Math.random().toString(36).slice(2,5);if(tp.barcode){tp.barcodeSrc='성분표 사진(사용자 확인)';tp.barcodeAt=today()}
 if(tp.barcode&&bcFind(bcNorm(tp.barcode)).length){toast('이 바코드는 이미 다른 제품에 연결되어 있어 등록하지 않았습니다. 바코드 칸을 비우고 다시 시도해 주세요.');return}
 products.push(tp);products.sort((a,b)=>a.name<b.name?-1:1);await dbPut('products',tp);L.registered=tp.id;await saveScan(s);toast('');drawAll()}
$('f_lab').onchange=e=>{const f=e.target.files[0];e.target.value='';if(f)labStart(f,'')};
