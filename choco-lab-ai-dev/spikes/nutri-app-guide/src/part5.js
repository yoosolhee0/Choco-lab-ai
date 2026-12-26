/* ================= 5단계: 식약처 공개 CSV 가져오기 (서버 없음, 사용자가 PC에서 받은 파일을 올림) =================
   원칙: 값은 파일에 적힌 것만 쓴다(없으면 null=정보 없음, 0 아님). 출처·수집일·기준량을 제품마다 보존한다.
   기준량이 100g이 아니면(예: 100mL, 알 수 없음) 임의로 바꾸지 않고 제외하거나, g 단위 기준량이면 그 양을 그대로 기준으로 둔다.
   중복: 식품코드 / 품목제조보고번호+이름 / 이름+제조사 / 바코드 중 하나라도 같으면 새로 만들지 않고 기존 값을 덮어쓰지 않는다. */
const MF_DATASET='전국통합식품영양성분정보(가공식품)표준데이터(식약처)';
const MF_COLS={code:['식품코드'],name:['식품명'],maker:['제조사명'],importer:['수입업체명'],imported:['수입여부'],country:['원산지국명'],basis:['영양성분함량기준량'],kcal:['에너지kcal'],carb_g:['탄수화물g'],sugar_g:['당류g'],protein_g:['단백질g'],fat_g:['지방g'],sodium_mg:['나트륨mg'],ref:['1회섭취참고량'],weight:['식품중량'],report:['품목제조보고번호'],dataDate:['데이터생성일자'],srcName:['출처명'],c1:['식품대분류명'],c2:['식품중분류명'],c3:['식품소분류명'],c4:['식품세분류명'],repr:['대표식품명']};
const MF_KW=['초코','초콜','쵸코','코코아','카카오','chocolate','choco','cocoa'];
const CAT_MAX=150;
const today=()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')};
function amtG(raw){const s=String(raw==null?'':raw).trim().replace(/,/g,'');if(!s)return{k:'none'};let m=s.match(/^(\d+(?:\.\d+)?)\s*(?:g|그램)$/i);if(m)return{k:'g',v:Number(m[1])};if(/^(\d+(?:\.\d+)?)\s*(?:ml|mℓ|㎖|밀리리터|l)$/i.test(s))return{k:'ml'};m=s.match(/^(\d+(?:\.\d+)?)$/);if(m)return{k:'bare',v:Number(m[1])};return{k:'other'}}
const nutEq=(a,b)=>NUT.every(([k])=>(a[k]==null?null:a[k])===(b[k]==null?null:b[k]))&&a.basis===b.basis&&(a.serving_g==null?null:a.serving_g)===(b.serving_g==null?null:b.serving_g);
function bcNorm(c){c=String(c||'').replace(/\D/g,'');return c?c.padStart(14,'0'):''}
function mfCheck(p){const w=[];if(p.sugar_g!=null&&p.carb_g!=null&&p.sugar_g>p.carb_g)w.push('당류가 탄수화물보다 큼');
 if(p.kcal!=null&&p.carb_g!=null&&p.protein_g!=null&&p.fat_g!=null){const c=4*p.carb_g+4*p.protein_g+9*p.fat_g;if(Math.abs(p.kcal-c)>Math.max(25,c*.25))w.push(`열량(${p.kcal})이 성분 계산값(${Math.round(c)})과 크게 다름`)}
 if(p.kcal==null)w.push('열량 정보 없음');return w}
function dupIndex(list){const I={code:new Map(),rn:new Map(),key:new Map(),bc:new Map()};list.forEach(p=>dupAdd(I,p));return I}
function dupAdd(I,p){const pv=p.prov||{};if(pv.foodCode)I.code.set(pv.foodCode,p);if(pv.reportNo)I.rn.set(pv.reportNo+'|'+norm(p.name),p);I.key.set(pkey(p),p);const b=bcNorm(p.barcode);if(b)I.bc.set(b,p)}
function dupFind(I,p){const pv=p.prov||{};let x;if(pv.foodCode&&(x=I.code.get(pv.foodCode)))return[x,'식품코드 동일'];if(pv.reportNo&&(x=I.rn.get(pv.reportNo+'|'+norm(p.name))))return[x,'품목제조보고번호·제품명 동일'];if((x=I.key.get(pkey(p))))return[x,'제품명·제조사 동일'];const b=bcNorm(p.barcode);if(b&&(x=I.bc.get(b)))return[x,'바코드 동일'];return null}
/* 분석(저장 없음): 파일 → 미리보기. existing은 현재 DB. */
function mfdsAnalyze(text,opt,existing){opt=Object.assign({kw:MF_KW,ballOnly:false,maxNew:500,collected:'',file:''},opt||{});existing=existing||products;
 const R={ok:false,msg:'',total:0,passed:0,items:[],cats:{},counts:{new:0,dup:0,conflict:0,reject:0,over:0},dataDates:[]};const rows=parseCsv(text);if(rows.length<2){R.msg='데이터 행이 없습니다.';return R}
 const hd=rows[0].map(norm),col={};Object.entries(MF_COLS).forEach(([k,al])=>{const i=hd.findIndex(x=>al.includes(x));if(i>=0)col[k]=i});
 const miss=['name','basis','kcal'].filter(k=>col[k]==null);if(miss.length){R.msg='식약처 영양성분 표준데이터 형식이 아닙니다(없는 열: '+miss.map(k=>MF_COLS[k][0]).join(', ')+'). 내 CSV 템플릿 형식이면 아래 "CSV 가져오기"를 쓰세요. 엑셀(xls)은 CSV로 저장해서 올려 주세요.';return R}
 R.ok=true;const kws=opt.kw.map(k=>k.toLowerCase()).filter(Boolean);const I=dupIndex(existing),seen=new Set();let newN=0;const dd=new Set();
 for(let i=1;i<rows.length;i++){const r=rows[i];const g=k=>col[k]==null?'':String(r[col[k]]==null?'':r[col[k]]).trim();const name=g('name');if(!name)continue;
  const hay=[name,g('c1'),g('c2'),g('c3'),g('c4'),g('repr')].join(' ').toLowerCase();R.total++;
  if(kws.length&&!kws.some(k=>hay.includes(k)))continue;if(opt.ballOnly&&!/볼|ball/i.test(name))continue;R.passed++;const cat=g('c3')||g('c2')||'(분류 없음)';R.cats[cat]=(R.cats[cat]||0)+1;
  const it={row:i+1,name,status:'new',why:'',warns:[],p:null};const bs=amtG(g('basis'));let basis=null,sv=null,kind=null;
  if(bs.k==='ml'){it.status='reject';it.why='기준량이 mL(액체) — 100g 기준으로 바꿀 수 없어 제외'}
  else if(bs.k==='g'&&bs.v===100){basis='per100';const a=amtG(g('ref'));if(a.k==='g'||a.k==='bare'){sv=a.v;kind='ref'}else if(g('ref'))it.warns.push('1회 섭취참고량을 g으로 읽지 못해 1회 환산 없음')}
  else if(bs.k==='g'&&bs.v>0){basis='serving';sv=bs.v;kind='basisAmt';it.warns.push(`기준량이 ${bs.v}g — 100g 값으로 바꾸지 않고 ${bs.v}g 기준 그대로 저장`)}
  else{it.status='reject';it.why=`기준량을 알 수 없음("${g('basis')}") — 값의 기준이 불확실해 제외`}
  if(it.status==='reject'){R.counts.reject++;R.items.push(it);continue}
  const code=g('code'),rep=g('report');const p={id:'mfds-'+(code||(norm(name)+'-'+norm(g('maker'))).slice(0,60)),name,maker:g('maker'),brand:null,country:g('country')||null,imported:g('imported')||null,importer:g('importer')||null,basis,serving_g:sv,servingKind:kind,source:'식약처',alias:[],barcode:'',note:'',
   prov:{dataset:MF_DATASET,file:opt.file||'',collectedAt:opt.collected||'',importedAt:new Date().toISOString(),dataDate:g('dataDate'),foodCode:code,reportNo:rep,srcName:g('srcName'),basisRaw:g('basis'),refRaw:g('ref'),weightRaw:g('weight'),category:[g('c1'),g('c2'),g('c3'),g('c4')].filter(Boolean).join(' > ')}};
  const ne=[];NUT.forEach(([k,l])=>{const v=parseNum(g(k),l,ne);p[k]=v});if(ne.length)it.warns.push('숫자가 아닌 값은 정보 없음으로 저장: '+ne.join(', '));
  mfCheck(p).forEach(w=>it.warns.push(w));if(g('dataDate'))dd.add(g('dataDate'));it.p=p;
  const d=dupFind(I,p)||(seen.has(p.id)?[null,'같은 파일 안 중복']:null);
  if(d){const ex=d[0];if(!ex||nutEq(ex,p)){it.status='dup';it.why=d[1]+(ex?' · 값도 같음(건너뜀)':'');R.counts.dup++}else{it.status='conflict';it.why=d[1]+' · 값이 다름 — 기존 값을 덮어쓰지 않음(직접 확인 필요)';it.exName=ex.name;R.counts.conflict++}R.items.push(it);continue}
  if(newN>=opt.maxNew){it.status='over';it.why=`한 번에 ${opt.maxNew}개까지만 가져옴 — 조건을 좁히거나 다시 가져오기`;R.counts.over++;R.items.push(it);continue}
  newN++;R.counts.new++;seen.add(p.id);dupAdd(I,p);R.items.push(it)}
 R.dataDates=[...dd].sort();return R}
async function mfdsCommit(R){const add=R.items.filter(x=>x.status==='new').map(x=>x.p);for(const p of add){products.push(p);await dbPut('products',p)}products.sort((a,b)=>a.name<b.name?-1:1);return add.length}
/* AI 후보 목록이 너무 길어지지 않게: 제품이 CAT_MAX개를 넘으면 직접 등록한 제품 전부 + 이름에 '볼/ball'이 든 가져온 제품 순으로 자른다. */
function catalogSel(){if(products.length<=CAT_MAX)return products;const own=products.filter(p=>p.source!=='식약처'),imp=products.filter(p=>p.source==='식약처');const ball=imp.filter(p=>/볼|ball/i.test(p.name+' '+(p.alias||[]).join(' ')));return own.concat(ball).slice(0,CAT_MAX)}
/* ---- 제품 목록 표시 보조 ---- */
let dbQ='';
function shownProducts(){const q=norm(dbQ);const L=q?products.filter(p=>norm(p.name+p.maker+(p.barcode||'')+(p.alias||[]).join('')).includes(q)):products;return L.slice(0,100)}
function provLine(p){const v=p.prov;const bits=[];if(p.brand)bits.push('브랜드 '+p.brand);bits.push('제조국 '+(p.country||'정보 없음')+(p.imported==='Y'?'(수입)':''));if(p.barcode)bits.push('바코드 '+p.barcode+(p.barcodeSrc?` (${p.barcodeSrc})`:''));
 if(v)bits.push(`${(v.dataset||'출처 미상').split('(')[0]} · 수집일 ${v.collectedAt||'미입력'} · 데이터 생성일 ${v.dataDate||'정보 없음'}${v.reportNo?' · 보고번호 '+v.reportNo:''}`);
 if(p.servingKind==='ref')bits.push('1회분 = 식약처 1회 섭취참고량');return h('div',{class:'note','data-prov':'1'},bits.join(' · '))}
/* ---- 미리보기·가져오기 화면 ---- */
let mfR=null;
function drawMf(){const box=$('mf_prev');if(!box)return;box.textContent='';if(!mfR)return;const R=mfR;if(!R.ok){box.append(h('div',{class:'note warn'},R.msg));return}
 const c=R.counts;box.append(h('div',{class:'note','data-mf':'sum'},`파일 ${R.total.toLocaleString()}행 중 조건에 맞는 ${R.passed.toLocaleString()}개를 검사했습니다. 새로 등록 ${c.new}개 · 이미 있음 ${c.dup}개 · 값이 달라 확인 필요 ${c.conflict}개 · 기준량 불명으로 제외 ${c.reject}개`+(c.over?` · 한도 초과 ${c.over}개`:'')));
 const cats=Object.entries(R.cats).sort((a,b)=>b[1]-a[1]).slice(0,6).map(([k,v])=>`${k} ${v}`).join(', ');if(cats)box.append(h('div',{class:'note'},'분류: '+cats));
 R.items.filter(x=>x.status!=='new').slice(0,8).forEach(x=>box.append(h('div',{class:'note'},`· ${x.name}: ${x.why}`)));
 const nw=R.items.filter(x=>x.status==='new');nw.slice(0,10).forEach(x=>box.append(h('div',{class:'prod'},h('b',{},x.name),x.p.maker?' · '+x.p.maker:'',h('div',{class:'note'},`${basisText(x.p)} · 열량 ${x.p.kcal==null?'정보 없음':x.p.kcal+'kcal'}`+(x.warns.length?' · 확인: '+x.warns.join(', '):'')))));
 if(nw.length>10)box.append(h('div',{class:'note'},`… 외 ${nw.length-10}개`));
 if(nw.length)box.append(h('button',{class:'pri',id:'mf_go',on:{onclick:async()=>{const n=await mfdsCommit(R);mfR=null;$('mf_info').textContent=`${n}개를 등록했습니다. 출처·수집일·기준량이 제품마다 저장되었습니다.`;drawMf();drawAll()}}},`새 제품 ${nw.length}개 등록하기`));else box.append(h('div',{class:'note'},'새로 등록할 제품이 없습니다.'))}
async function mfPreview(){const f=$('f_mf').files[0];if(!f){$('mf_info').textContent='먼저 파일을 선택해 주세요.';return}
 let text;try{text=await decodeFile(f)}catch(e){$('mf_info').textContent='읽지 못했습니다: '+e.message;return}
 const kw=$('mf_kw').value.split(/[,\s]+/).filter(Boolean);mfR=mfdsAnalyze(text,{kw,ballOnly:$('mf_ball').checked,collected:$('mf_date').value||today(),file:f.name},products);$('mf_info').textContent='';drawMf()}
$('mf_date').value=today();$('mf_kw').value=MF_KW.slice(0,6).join(', ');
$('b_mfprev').onclick=mfPreview;$('plsearch').oninput=e=>{dbQ=e.target.value;drawAll()};
