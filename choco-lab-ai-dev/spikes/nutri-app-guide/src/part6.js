/* ================= 6단계: 바코드 (서버 없음 · 라이브러리 내장) =================
   읽기 방식: ① 브라우저 내장 BarcodeDetector(있을 때) ② 내장 ZXing(JS) ③ 번호 직접 입력.
   번호는 체크숫자(GTIN)를 통과해야 쓴다. 영양정보는 "이 바코드가 등록된 제품"의 DB 값만 쓴다(없으면 확인 불가).
   바코드 앞자리는 '바코드를 발급한 국가'일 뿐 제조국이 아니다 — 화면에도 그렇게 표시한다. */
const BC_C3={'880':'대한민국','885':'태국','888':'싱가포르','890':'인도','893':'베트남','899':'인도네시아','955':'말레이시아','471':'대만','489':'홍콩','539':'아일랜드','560':'포르투갈','590':'폴란드'};
const BC_C2=[[0,13,'미국·캐나다'],[30,37,'프랑스'],[40,44,'독일'],[45,45,'일본'],[49,49,'일본'],[50,50,'영국'],[54,54,'벨기에·룩셈부르크'],[57,57,'덴마크'],[64,64,'핀란드'],[69,69,'중국'],[70,70,'노르웨이'],[73,73,'스웨덴'],[76,76,'스위스'],[80,83,'이탈리아'],[84,84,'스페인'],[87,87,'네덜란드'],[90,91,'오스트리아'],[93,93,'호주'],[94,94,'뉴질랜드']];
function bcIssuer(d){let c=String(d||'');if(c.length===12)c='0'+c;if(c.length!==13)return null;if(/^2\d/.test(c))return'매장 자체 사용 번호(국가 아님)';if(/^97[89]/.test(c))return'도서(ISBN)';if(BC_C3[c.slice(0,3)])return BC_C3[c.slice(0,3)];const n=Number(c.slice(0,2));const r=BC_C2.find(x=>n>=x[0]&&n<=x[1]);return r?r[2]:null}
function bcParse(raw){const d=String(raw==null?'':raw).replace(/[\s-]/g,'');if(!d)return{ok:false,why:'번호가 비어 있습니다.'};if(!/^\d+$/.test(d))return{ok:false,why:'숫자만 입력해 주세요.'};
 if(![8,12,13,14].includes(d.length))return{ok:false,why:`자릿수가 ${d.length}자리입니다. 바코드는 8·12·13·14자리입니다.`};
 if(!gtin(d))return{ok:false,why:'체크숫자(마지막 자리) 검증에 실패했습니다 — 한 자리라도 잘못 읽었을 수 있습니다.'};
 return{ok:true,code:d,n:bcNorm(d),fmt:d.length===13?'EAN-13':d.length===12?'UPC-A':d.length===8?'EAN-8':'GTIN-14',issuer:bcIssuer(d)}}
const bcFind=n=>products.filter(p=>p.barcode&&bcNorm(p.barcode)===n);
/* ---- 사진에서 읽기 ---- */
function bcLoadImg(file){return new Promise((res,rej)=>{const u=URL.createObjectURL(file),im=new Image();im.onload=()=>{URL.revokeObjectURL(u);res(im)};im.onerror=()=>{URL.revokeObjectURL(u);rej(new Error('사진을 열 수 없습니다'))};im.src=u})}
function bcCanvas(im,maxDim,rot){const sc=Math.min(1,maxDim/Math.max(im.naturalWidth||im.width,im.naturalHeight||im.height));const w=Math.max(1,Math.round((im.naturalWidth||im.width)*sc)),hh=Math.max(1,Math.round((im.naturalHeight||im.height)*sc));
 const c=document.createElement('canvas');const sw=rot%180===0;c.width=sw?w:hh;c.height=sw?hh:w;const x=c.getContext('2d',{willReadFrequently:true});x.fillStyle='#fff';x.fillRect(0,0,c.width,c.height);x.translate(c.width/2,c.height/2);x.rotate(rot*Math.PI/180);x.drawImage(im,-w/2,-hh/2,w,hh);return c}
function bcZx(cv){const Z=window.ZXing;if(!Z)throw new Error('바코드 라이브러리가 없습니다');
 const hints=new Map();hints.set(Z.DecodeHintType.POSSIBLE_FORMATS,[Z.BarcodeFormat.EAN_13,Z.BarcodeFormat.EAN_8,Z.BarcodeFormat.UPC_A]);hints.set(Z.DecodeHintType.TRY_HARDER,true);
 const src=new Z.HTMLCanvasElementLuminanceSource(cv);
 for(const B of [Z.HybridBinarizer,Z.GlobalHistogramBinarizer]){try{const r=new Z.MultiFormatReader();r.setHints(hints);return r.decode(new Z.BinaryBitmap(new B(src))).getText()}catch(e){}}
 return null}
/* 반환: {ok:true,code,method,...} | {ok:false,why,tried} — 읽은 번호가 체크숫자를 통과하지 못하면 성공으로 치지 않는다 */
async function bcReadFile(file){let im;try{im=await bcLoadImg(file)}catch(e){return{ok:false,why:e.message,tried:[]}}
 const tried=[];let bad=null;
 if(window.BarcodeDetector){try{const det=new BarcodeDetector({formats:['ean_13','ean_8','upc_a']});const r=await det.detect(bcCanvas(im,1600,0));tried.push('내장 인식기');for(const b of r){const p=bcParse(b.rawValue);if(p.ok)return Object.assign(p,{ok:true,method:'브라우저 내장 인식기'});bad=bad||b.rawValue}}catch(e){tried.push('내장 인식기(실패)')}}
 for(const [dim,rot] of [[1600,0],[1000,0],[640,0],[1600,90],[1000,90],[1600,270],[640,90]]){let t=null;try{t=bcZx(bcCanvas(im,dim,rot))}catch(e){return{ok:false,why:e.message,tried}}
  if(t){const p=bcParse(t);tried.push('ZXing '+dim+'/'+rot);if(p.ok)return Object.assign(p,{ok:true,method:'내장 ZXing 라이브러리'});bad=bad||t}}
 return{ok:false,why:bad?`읽힌 번호 ${bad}가 체크숫자 검증을 통과하지 못했습니다(잘못 읽었을 가능성).`:'바코드를 찾지 못했습니다.',tried}}
/* ---- 스캔 기록(바코드) ---- */
async function bcAddScan(p,file){const s={id:Date.now()+'-'+Math.random().toString(36).slice(2,7),name:'바코드 '+p.code,at:new Date().toISOString(),real:false,tk:'',tp:null,tn:'',res:{},override:null,amt:null,full:null,thumb:null,bc:{code:p.code,n:p.n,fmt:p.fmt,method:p.method,issuer:p.issuer||null}};
 if(file){try{s.full=await shrink(file,1600,.85);s.thumb=await shrink(file,220,.7)}catch(e){}}
 scans.unshift(s);await saveScan(s);return s}
/* 판정(decide에서 s.bc가 있을 때): 바코드가 같은 등록 제품이 정확히 1개일 때만 '일치' */
function decideBc(s){const v={status:'bcunknown',pid:null,conf:null,level:null,via:'barcode',name:null,maker:'',cat:null,catKo:null,appearance:null,cands:[],anomalies:[],claims:0,reason:'',hasResult:true};
 const m=bcFind(s.bc.n);
 if(m.length===1){v.status='barcode';v.pid=m[0].id;v.name=m[0].name;return v}
 if(m.length>1){v.status='bcmulti';v.cands=m.map(p=>({pid:p.id,name:p.name,conf:null,reason:'같은 바코드'}));return v}
 if(s.override&&prodById(s.override.pid)){v.status='user';v.pid=s.override.pid;v.via='user';v.name=prodById(v.pid).name}
 return v}
/* 바코드를 제품에 연결(사용자 확인 후). 이미 다른 바코드가 있으면 덮어쓰지 않는다. */
async function bcLink(code,n,pid,src){const p=prodById(pid);if(!p)return{ok:false,msg:'제품을 찾을 수 없습니다.'};
 if(p.barcode&&bcNorm(p.barcode)!==n)return{ok:false,msg:`이 제품에는 이미 다른 바코드(${p.barcode})가 등록되어 있어 덮어쓰지 않았습니다.`};
 const other=bcFind(n).find(x=>x.id!==p.id);if(other)return{ok:false,msg:`이 바코드는 이미 「${other.name}」에 연결되어 있습니다.`};
 p.barcode=code;p.barcodeSrc=src||'사용자 연결';p.barcodeAt=today();await dbPut('products',p);return{ok:true}}
/* ---- 화면 ---- */
function bcInfoEl(s){const b=s.bc;return h('div',{class:'note','data-bc':'info'},`바코드 ${b.code} (${b.fmt}) · 읽은 방법: ${b.method} · 체크숫자 통과`+(b.issuer?` · 바코드 발급 국가 추정: ${b.issuer}(제조국 아님)`:''))}
function bcLinkBox(s){const box=h('div',{class:'est','data-bc':'link'});box.append(h('b',{},'등록된 제품 중 이 바코드의 제품이 있나요?'),h('div',{class:'note'},'제품 이름으로 찾아 직접 연결할 수 있습니다. 연결하면 다음부터 이 바코드는 자동으로 인식됩니다. (영양정보는 그 제품의 등록 값만 사용)'));
 const inp=h('input',{type:'search',placeholder:'제품 이름 일부',style:'font-size:16px'}),out=h('div',{});
 const draw=()=>{out.textContent='';const q=norm(inp.value);if(!q)return;const L=products.filter(p=>norm(p.name+p.maker).includes(q)).slice(0,8);if(!L.length){out.append(h('div',{class:'note'},'일치하는 등록 제품이 없습니다.'));return}
  L.forEach(p=>out.append(h('button',{on:{onclick:async()=>{if(!await ask(`바코드 ${s.bc.code}를 「${p.name}${p.maker?' · '+p.maker:''}」에 연결할까요?\n제품이 다르면 영양정보도 틀리게 나옵니다.`))return;const r=await bcLink(s.bc.code,s.bc.n,p.id);if(!r.ok)toast(r.msg);else toast('');drawAll()}}},`${p.name}${p.maker?' · '+p.maker:''}`)))};
 inp.oninput=draw;box.append(inp,out);
 box.append(h('div',{class:'note'},'DB에 없는 제품이면 성분표(영양성분표)를 직접 읽어 분석할 수 있습니다.'),h('label',{class:'btn','data-bc':'lab'},'📋 성분표 사진으로 분석',h('input',{type:'file',accept:'image/*',capture:'environment',on:{onchange:e=>{const f=e.target.files[0];e.target.value='';if(f)labStart(f,s.bc.code)}}})));return box}
function bcBanner(s,L){const v=L.v,b=s.bc;
 if(v.status==='barcode'){const p=prodById(v.pid);return h('div',{class:'ban ok','data-st':'barcode'},h('b',{},`✅ ${v.name}`),h('span',{class:'conf'},'바코드 일치'),h('div',{class:'note'},`읽은 번호가 등록 제품의 바코드와 같습니다(AI 추정 아님). 바코드 출처: ${p.barcodeSrc||'등록 시 입력'}${p.barcodeAt?' · '+p.barcodeAt:''}.`))}
 if(v.status==='bcmulti'){const w=h('div',{class:'ban mid','data-st':'bcmulti'},h('b',{},'❔ 같은 바코드가 여러 제품에 등록되어 있습니다'),h('div',{class:'note'},'어느 제품인지 확정할 수 없어 영양정보를 보여 주지 않았습니다. 등록 DB를 정리해 주세요: '+v.cands.map(c=>c.name).join(', ')));return w}
 if(v.status==='user')return idBanner(s,L);
 return h('div',{class:'ban mid','data-st':'bcunknown'},h('b',{},'❔ 이 바코드는 등록된 제품 DB에 없습니다'),h('div',{class:'note'},'영양정보 확인 불가 — 비슷한 제품의 값으로 대신하지 않았습니다. 아래에서 등록 제품에 연결하거나, 성분표를 직접 읽어 분석할 수 있습니다.'))}
/* 번호 입력·사진 읽기 버튼 */
async function bcHandle(raw,file){toast('');const p=bcParse(raw);if(!p.ok){toast('바코드 번호를 쓸 수 없습니다: '+p.why);return null}p.method=file?'사진 읽기':'직접 입력';
 const s=await bcAddScan(p,null);drawAll();window.scrollTo({top:$('results').offsetTop-8,behavior:'smooth'});return s}
async function bcPhoto(files){const f=files&&files[0];if(!f)return;toast('바코드를 찾는 중…');const r=await bcReadFile(f);
 if(!r.ok){toast(`바코드를 읽지 못했습니다: ${r.why} 바코드가 크게 보이게 평평하게 다시 찍거나, 아래 칸에 번호를 직접 입력해 주세요.`);return}
 toast('');const s=await bcAddScan(r,f);drawAll();window.scrollTo({top:$('results').offsetTop-8,behavior:'smooth'})}
/* ---- 바코드 연결 CSV: 바코드번호 ↔ 품목제조보고번호(또는 제품명+제조사). 없는 제품은 만들지 않는다. ---- */
const BCL_COLS={code:['바코드번호','바코드','유통바코드','barcode','gtin'],report:['품목보고번호','품목제조보고번호'],name:['제품명','상품명','식품명'],maker:['회사명','제조사명','제조사','업체명']};
function bcLinkAnalyze(text,opt,existing){opt=Object.assign({collected:today(),file:''},opt||{});existing=existing||products;const R={ok:false,msg:'',total:0,items:[],counts:{new:0,dup:0,conflict:0,nomatch:0,bad:0}};
 const rows=parseCsv(text);if(rows.length<2){R.msg='데이터 행이 없습니다.';return R}const hd=rows[0].map(norm),col={};Object.entries(BCL_COLS).forEach(([k,al])=>{const i=hd.findIndex(x=>al.map(norm).includes(x));if(i>=0)col[k]=i});
 if(col.code==null||(col.report==null&&col.name==null)){R.msg='바코드 연결 파일 형식이 아닙니다. 필요한 열: 바코드번호(또는 바코드) + 품목보고번호(또는 제품명).';return R}R.ok=true;
 const claimed=new Map();existing.forEach(p=>{if(p.barcode)claimed.set(bcNorm(p.barcode),p)});const used=new Map();
 for(let i=1;i<rows.length;i++){const r=rows[i],g=k=>col[k]==null?'':String(r[col[k]]==null?'':r[col[k]]).trim();const raw=g('code');if(!raw&&!g('name')&&!g('report'))continue;R.total++;
  const it={row:i+1,raw,status:'new',why:'',p:null,code:'',n:''};const bp=bcParse(raw);
  if(!bp.ok){it.status='bad';it.why='바코드 번호 사용 불가: '+bp.why;R.counts.bad++;R.items.push(it);continue}it.code=bp.code;it.n=bp.n;
  let cand=[];if(g('report'))cand=existing.filter(p=>p.prov&&p.prov.reportNo&&p.prov.reportNo===g('report'));
  if(!cand.length&&!g('report')&&g('name'))cand=existing.filter(p=>norm(p.name)===norm(g('name'))&&(!g('maker')||norm(p.maker||'')===norm(g('maker'))));
  if(!cand.length){it.status='nomatch';it.why='등록 제품 중 일치하는 제품 없음(새 제품은 만들지 않음)';R.counts.nomatch++;R.items.push(it);continue}
  if(cand.length>1){it.status='conflict';it.why='일치하는 등록 제품이 여러 개라 연결하지 않음';R.counts.conflict++;R.items.push(it);continue}
  const p=cand[0];it.p=p;const own=claimed.get(bp.n);
  if(p.barcode&&bcNorm(p.barcode)===bp.n){it.status='dup';it.why='이미 연결됨';R.counts.dup++}
  else if(p.barcode){it.status='conflict';it.why=`이 제품에는 다른 바코드(${p.barcode})가 이미 있어 덮어쓰지 않음`;R.counts.conflict++}
  else if(own&&own.id!==p.id){it.status='conflict';it.why=`이 바코드는 이미 「${own.name}」에 연결됨`;R.counts.conflict++}
  else if(used.has(bp.n)&&used.get(bp.n)!==p.id){it.status='conflict';it.why='파일 안에서 같은 바코드가 서로 다른 제품에 지정됨';R.counts.conflict++}
  else if([...used.entries()].some(([k,v])=>v===p.id&&k!==bp.n)){it.status='conflict';it.why='파일 안에서 한 제품에 바코드가 여러 개 지정됨(첫 번째만 사용)';R.counts.conflict++}
  else{used.set(bp.n,p.id);R.counts.new++}
  R.items.push(it)}
 R.file=opt.file;R.collected=opt.collected;return R}
async function bcLinkCommit(R){let n=0;for(const it of R.items){if(it.status!=='new')continue;const p=prodById(it.p.id);if(!p||p.barcode)continue;p.barcode=it.code;p.barcodeSrc=`바코드 연결 CSV(${R.file||'파일'})`;p.barcodeAt=R.collected;await dbPut('products',p);n++}return n}
let bcR=null;
function drawBcl(){const box=$('bcl_prev');if(!box)return;box.textContent='';if(!bcR)return;const R=bcR;if(!R.ok){box.append(h('div',{class:'note warn'},R.msg));return}const c=R.counts;
 box.append(h('div',{class:'note','data-bcl':'sum'},`${R.total}행 검사: 새로 연결 ${c.new}개 · 이미 연결 ${c.dup}개 · 충돌(연결 안 함) ${c.conflict}개 · 일치 제품 없음 ${c.nomatch}개 · 번호 불량 ${c.bad}개`));
 R.items.filter(x=>x.status!=='new'&&x.status!=='dup').slice(0,8).forEach(x=>box.append(h('div',{class:'note'},`· ${x.raw||'(번호 없음)'}: ${x.why}`)));
 if(c.new)box.append(h('button',{class:'pri',id:'bcl_go',on:{onclick:async()=>{const n=await bcLinkCommit(R);bcR=null;$('bcl_info').textContent=`${n}개 제품에 바코드를 연결했습니다(출처·수집일 저장).`;drawBcl();drawAll()}}},`바코드 ${c.new}개 연결하기`));else box.append(h('div',{class:'note'},'새로 연결할 바코드가 없습니다.'))}
async function bclPreview(){const f=$('f_bcl').files[0];if(!f){$('bcl_info').textContent='먼저 파일을 선택해 주세요.';return}let t;try{t=await decodeFile(f)}catch(e){$('bcl_info').textContent='읽지 못했습니다: '+e.message;return}bcR=bcLinkAnalyze(t,{collected:today(),file:f.name},products);$('bcl_info').textContent='';drawBcl()}
$('f_bc').onchange=e=>{bcPhoto(e.target.files);e.target.value=''};$('b_bcgo').onclick=()=>bcHandle($('bc_num').value,null).then(s=>{if(s)$('bc_num').value=''});
$('b_bclprev').onclick=bclPreview;
