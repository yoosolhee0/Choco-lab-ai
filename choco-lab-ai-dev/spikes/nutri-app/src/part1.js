
/* ================= 1단계: 이미지 자동 인식 =================
   원칙: AI는 "무엇으로 보이는지"만 말한다. 영양 수치는 AI에게 묻지도, 받지도 않는다(받으면 폐기·계수). */
function idb(){return new Promise((res,rej)=>{const q=indexedDB.open('choco_scan',1);q.onupgradeneeded=()=>{const d=q.result;['products','scans'].forEach(s=>d.createObjectStore(s,{keyPath:'id'}));d.createObjectStore('meta',{keyPath:'k'})};q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error)})}
async function dbPut(store,o){try{const db=await idb();await new Promise((res,rej)=>{const t=db.transaction(store,'readwrite');t.objectStore(store).put(o);t.oncomplete=res;t.onerror=()=>rej(t.error)});db.close()}catch(e){toast('저장 실패: '+e.message)}}
async function dbDel(store,key){try{const db=await idb();await new Promise((res,rej)=>{const t=db.transaction(store,'readwrite');t.objectStore(store).delete(key);t.oncomplete=res;t.onerror=()=>rej(t.error)});db.close()}catch(e){toast('삭제 실패: '+e.message)}}
async function dbAll(store){try{const db=await idb();const a=await new Promise(r=>{const q=db.transaction(store).objectStore(store).getAll();q.onsuccess=()=>r(q.result)});db.close();return a}catch(e){return[]}}
async function dbClear(){try{const db=await idb();await new Promise((res,rej)=>{const t=db.transaction(['products','scans','meta'],'readwrite');['products','scans','meta'].forEach(s=>t.objectStore(s).clear());t.oncomplete=res;t.onerror=()=>rej(t.error)});db.close()}catch(e){toast('삭제 실패')}}
function toast(m){const e=$('toast');if(e){e.textContent=m;e.hidden=!m}}
async function saveScan(s){const o={};for(const k of Object.keys(s)){if(k!=='full'&&k!=='thumb'&&k!=='busy'&&k[0]!=='_')o[k]=s[k]}
 try{if(!s._fs&&s.full)s._fs=await b2s(s.full);if(!s._ts&&s.thumb)s._ts=await b2s(s.thumb)}catch(e){}
 if(s._fs)o.fullS=s._fs;else o.full=s.full;if(s._ts)o.thumbS=s._ts;else o.thumb=s.thumb;return dbPut('scans',o)}
function reviveScan(o){if(o.fullS){o._fs=o.fullS;o.full=s2b(o.fullS);delete o.fullS}if(o.thumbS){o._ts=o.thumbS;o.thumb=s2b(o.thumbS);delete o.thumbS}return o}
const saveSettings=()=>dbPut('meta',{k:'settings',v:{thr:ST.thr,hi:ST.hi,tkcal:ST.tkcal,tsugar:ST.tsugar,tprotein:ST.tprotein,verify:ST.verify}});


/* 이름 → 등록 제품 매칭(엄격판). nutri-lab의 느슨한 포함 규칙은 "초코볼"·"쿠키볼" 같은 일반 이름을 등록 제품으로 잘못 연결하므로,
   이 앱에서는 같은 이름 함수를 아래로 덮어쓴다(nutri-lab 파일은 그대로). 허용: 표기 동일 / 길이 70% 이상 겹치는 포함 / 유사도 0.85 이상. */
function nameVariants(t){t=String(t==null?'':t);const o=new Set();const add=x=>{const n=norm(x);if(n.length>=2)o.add(n)};add(t);add(t.replace(/[\(（][^)）]*[\)）]/g,' '));(t.match(/[\(（][^)）]*[\)）]/g)||[]).forEach(m=>add(m.slice(1,-1)));add(t.split(/\s[-–—]\s/)[0]);return[...o]}
function simName(name,maker,p){const A=nameVariants(name),B=[...nameVariants(p.name),...(p.alias||[]).flatMap(nameVariants)];let best=0;
 for(const a of A)for(const b of B){let s=0;if(a===b)s=1;else{const sh=a.length<b.length?a:b,lg=a.length<b.length?b:a;if(sh.length>=3&&lg.includes(sh)&&sh.length/lg.length>=.7)s=.9;else{const d=dice(a,b);if(d>=.85)s=d}}if(s>best)best=s}return best}

const FATAL=['rate_limited','not_granted','no_images','unavailable'];
const catalog=()=>(window.catalogSel?catalogSel():products).map(p=>({id:p.id,name:p.name,maker:p.maker,alias:p.alias||[]}));
async function callAI(mode,s){
 const sm=(typeof claude==='undefined')?null:await claude.use('sample').catch(()=>null);
 if(!sm)throw{code:'unavailable',message:'AI 기능을 쓸 수 없습니다. Claude 앱 안에서 이 페이지를 열어 주세요.'};
 const l=await sm.limits().catch(()=>({}));if(!l.images)throw{code:'no_images',message:'이 환경은 사진 분석을 허용하지 않습니다.'};
 let mem;try{mem=await readable(s.full)}catch(e){throw{code:'image_unreadable',message:IMG_MSG}}
 const cat=catalog(),t0=performance.now(),prompt=mode==='closed'?promptClosed(cat):PROMPT_OPEN;
 s.res=s.res||{};
 try{const v=await sm.json(prompt,{images:[mem],modelTier:ST.tier,cache:false});const raw={};ALLOW.forEach(k=>{if(v&&k in v)raw[k]=v[k]});
  s.res[mode]={raw,discarded:Object.keys(v||{}).filter(k=>!ALLOW.includes(k)),cat,ms:Math.round(performance.now()-t0),at:new Date().toISOString(),err:Object.keys(raw).length?null:'응답에 허용된 항목이 없습니다'}}
 catch(e){s.res[mode]={raw:null,cat,ms:Math.round(performance.now()-t0),at:new Date().toISOString(),err:`${e&&e.code||'error'}: ${e&&e.message||e}`};throw e}}

const CATKO={choco_ball:'초코볼',choco_bar:'초콜릿 바',choco_other:'기타 초콜릿',snack_other:'기타 과자',none:'초콜릿·과자류 아님'};
const okRes=(s,m)=>!!(s.res&&s.res[m]&&!s.res[m].err&&s.res[m].raw);
function normOf(s,m){return okRes(s,m)?normRes(m,{raw:s.res[m].raw,cat:s.res[m].cat||[],discarded:s.res[m].discarded}):null}
function topOf(n){return(n&&n.decision==='identified'&&n.cands[0]&&n.cands[0].conf>=ST.thr)?n.cands[0]:null}
const levelOf=c=>c>=ST.hi?'high':'mid';
/* 판정: raw AI 응답 → 사용자에게 보여 줄 식별 결과. 순수 함수(저장된 응답으로 언제든 재계산 가능). */
function decide(s){
 if(s.bc)return decideBc(s);
 if(s.lab)return{status:'label',pid:null,conf:null,level:null,via:'label',name:null,maker:'',cat:null,catKo:null,appearance:null,cands:[],anomalies:[],claims:0,reason:'',hasResult:true};
 const nc=normOf(s,'closed'),no=normOf(s,'open');const v={status:'unknown',pid:null,conf:null,level:null,via:null,name:null,maker:'',cat:null,catKo:null,appearance:null,cands:[],anomalies:[],claims:0,reason:''};
 [nc,no].forEach(n=>{if(n){v.claims+=n.claims;v.anomalies.push(...n.anomalies)}});
 const base=nc||no;if(base){v.cat=base.cat;v.appearance=base.appearance||(no&&no.appearance)||null;if(base.cat&&CATKO[base.cat.value])v.catKo=CATKO[base.cat.value]}
 if(s.override&&prodById(s.override.pid)){v.status='user';v.pid=s.override.pid;v.via='user';v.name=prodById(v.pid).name;v.conf=null;return finish(s,v,nc,no)}
 if(v.cat&&v.cat.value==='none'&&(v.cat.conf==null||v.cat.conf>=.7)){v.status='notfood';return finish(s,v,nc,no)}
 const tc=topOf(nc);
 if(tc&&tc.pid&&prodById(tc.pid)){v.status='matched';v.pid=tc.pid;v.conf=tc.conf;v.level=levelOf(tc.conf);v.via='closed';v.name=prodById(tc.pid).name;v.reason=tc.reason;return finish(s,v,nc,no)}
 const to=topOf(no);
 if(to&&to.pid&&prodById(to.pid)){v.status='matched';v.pid=to.pid;v.conf=to.conf;v.level=levelOf(to.conf);v.via='open';v.name=prodById(to.pid).name;v.reason=to.reason;return finish(s,v,nc,no)}
 if(to&&!to.pid){v.status='unreg';v.name=to.name;v.maker=to.maker||'';v.conf=to.conf;v.reason=to.reason;return finish(s,v,nc,no)}
 return finish(s,v,nc,no)}
function finish(s,v,nc,no){const seen=new Set(),L=[];[nc,no].forEach(n=>{if(n)n.cands.forEach(x=>{if(x.pid&&prodById(x.pid)&&!seen.has(x.pid)&&x.pid!==v.pid){seen.add(x.pid);L.push({pid:x.pid,name:prodById(x.pid).name,conf:x.conf,reason:x.reason})}})});v.cands=L.sort((a,b)=>b.conf-a.conf).slice(0,3);
 v.hasResult=!!(nc||no);return v}
/* 자동 분석: 목록 기반(닫힌) 1회 → 연결 실패 시 자유 식별(열린) 1회. 정답 입력·제품 선택 없음. */
async function analyzeScan(s,force){
 if(s.bc||s.lab){s.busy=false;await saveScan(s);if(window.drawAll)drawAll();return}
 s.error=null;s.busy=true;if(window.drawAll)drawAll();
 try{
  if(products.length&&(force||!okRes(s,'closed')))await callAI('closed',s);
  const hit=(()=>{const t=topOf(normOf(s,'closed'));return t&&t.pid&&prodById(t.pid)})();
  if(!hit&&(force||!okRes(s,'open')))await callAI('open',s);
 }catch(e){s.error=`${e&&e.code||'error'}: ${e&&e.message||e}`;s.errCode=e&&e.code||'error'}
 s.busy=false;await saveScan(s);if(window.drawAll)drawAll()}
async function addPhoto(f,real){const full=await shrink(f,1600,.85),thumb=await shrink(f,220,.7);
 const s={id:Date.now()+'-'+Math.random().toString(36).slice(2,7),name:f.name||'photo',at:new Date().toISOString(),real:!!real,tk:'',tp:null,tn:'',res:{},override:null,amt:null,full,thumb};scans.unshift(s);await saveScan(s);return s}
