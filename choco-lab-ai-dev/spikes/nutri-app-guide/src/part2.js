
/* ================= 2단계: 영양 DB 자동 연결 =================
   식별 결과(decide)의 pid → 등록 제품 → 영양값. 영양 숫자는 이 DB 값(또는 그 산술 환산)만 쓴다.
   값의 종류를 구분한다: 등록값(표시된 그대로) / 환산값(계산) / 정보 없음(null, 0이 아님). */
const hasG=p=>p.serving_g!=null&&p.serving_g>0;
function nview(p){const reg={};NUT.forEach(([k])=>reg[k]=p[k]==null?null:p[k]);
 const conv=f=>Object.fromEntries(NUT.map(([k])=>[k,reg[k]==null?null:r1(reg[k]*f)]));
 const o={basis:p.basis,serving_g:hasG(p)?p.serving_g:null,sv:null,p100:null,svKind:null,p100Kind:null};
 if(p.basis==='per100'){o.p100=reg;o.p100Kind='등록값';if(hasG(p)){o.sv=conv(p.serving_g/100);o.svKind='환산값(계산)'}}
 else{o.sv=reg;o.svKind='등록값';if(hasG(p)){o.p100=conv(100/p.serving_g);o.p100Kind='환산값(계산)'}}
 return o}
/* 사진(scan) 하나에 대한 연결 결과: 식별 상태에 따라 "확인된 DB 값"과 "추정"을 분리한다. */
function linkScan(s){const v=decide(s);const L={v,confirmed:null,estimate:null,status:v.status};
 if(v.pid&&prodById(v.pid)){const p=prodById(v.pid);L.confirmed={p,nv:nview(p),identification:v.status==='user'?'사용자 선택':v.status==='barcode'?'바코드 일치':'AI 식별(추정)'}}
 else if(!s.bc&&(v.status==='unknown'||v.status==='unreg'))L.estimate=estimateFor(v);
 return L}
/* 확정되지 않은 사진: 유사 후보(DB 제품) 최대 3개의 같은 기준 값 범위. 확인된 값으로 쓰지 않는다. */
function estimateFor(v){let ps=v.cands.map(c=>prodById(c.pid)).filter(Boolean).slice(0,3);if(!ps.length)return null;const b=ps[0].basis;ps=ps.filter(p=>p.basis===b);
 const rows=NUT.map(([k,l,u])=>{const x=ps.map(p=>p[k]).filter(q=>q!=null);return{k,l,u,min:x.length?Math.min(...x):null,max:x.length?Math.max(...x):null}});return{ps,basis:b,rows}}

/* ---- 제품 DB 관리(등록·가져오기·삭제) ---- */
async function importText(text,defSrc){const r=importCsv(text,defSrc||'보유CSV');for(const p of r.added){products.push(p);await dbPut('products',p)}for(const p of r.updated)await dbPut('products',p);return r}
async function deleteProduct(id){products=products.filter(p=>p.id!==id);await dbDel('products',id);scans.forEach(s=>{if(s.override&&s.override.pid===id)s.override=null;if(s.tp===id){s.tp=null}})}
async function addProductRec(rec){const {p,errs,warns}=buildProduct(rec);const dup=products.find(x=>pkey(x)===pkey(p));if(dup)errs.push('같은 제품명·제조사가 이미 등록됨');if(errs.length)return{ok:false,errs,warns};products.push(p);await dbPut('products',p);return{ok:true,p,warns}}
