
/* ================= 4단계: 사용자 화면 ================= */
function ask(msg){return new Promise(r=>{$('dmsg').textContent=msg;$('dlg').classList.add('on');$('dok').onclick=()=>{$('dlg').classList.remove('on');r(true)};$('dno').onclick=()=>{$('dlg').classList.remove('on');r(false)}})}
const pc=x=>Math.round(x*100)+'%';
const unitOf=(k)=>NUT.find(n=>n[0]===k)[2];
const cell=(c,k,v)=>v===undefined?h('td',{class:'na','data-c':c,'data-k':k,'data-v':''},'—'):h('td',{'data-c':c,'data-k':k,'data-v':v==null?'':String(v),class:v==null?'na':''},v==null?'정보 없음':v+' '+unitOf(k));
function nutriTable(s,L,A){const nv=A.nv,p=A.p,t=h('table',{class:'nt'});
 const hd=(a,b)=>h('th',{},a,h('span',{class:'kind'},b));
 t.append(h('tr',{},h('th',{},'항목'),hd(nv.serving_g!=null?`${p.servingKind==='ref'?'1회 섭취참고량':p.servingKind==='labelTotal'?'총 내용량':p.servingKind==='labelUnit'?'단위 내용량':p.servingKind==='basisAmt'?'기준량':'1회 제공량'} ${nv.serving_g}g`:'1회 제공량',nv.sv?nv.svKind:'정보 없음'),hd('100g당',nv.p100?nv.p100Kind:'계산 불가(1회 제공량 g 없음)'),hd(p.basis==='per100'?`내가 먹는 양 ${A.amt.grams}g`:`내가 먹는 양 ${A.amt.servings}회분`,A.amt.def?'기본값(아래에서 변경)':'입력값 환산')));
 KEY5.concat([['sodium_mg','나트륨','mg']]).forEach(([k,l])=>t.append(h('tr',{},h('td',{},l),cell('sv',k,nv.sv?nv.sv[k]:undefined),cell('p100',k,nv.p100?nv.p100[k]:undefined),cell('amt',k,A.sc[k]))));
 return t}
function barsEl(A,k,label,u){const cmp=A.cmp,mx=cmp.max[k];const box=h('div',{class:'bars'},h('h3',{},`${label} — 100g당 비교`));
 cmp.rows.forEach(r=>{const v=r.v?r.v[k]:null;box.append(h('div',{class:'bar'+(r.self?' self':'')},h('span',{class:'nm'},r.name),h('span',{class:'tr'},v!=null&&mx>0?h('div',{class:'fi',style:`width:${Math.max(2,Math.round(v/mx*100))}%`}):''),h('span',{class:'vl'},v==null?'정보 없음':v+u)))});return box}
function estBox(L){const e=L.estimate,box=h('div',{class:'est','data-est':'1'});
 if(!e){box.append(h('b',{},'영양정보 확인 불가(등록 DB 기준)'),h('div',{class:'note'},'제품을 특정하지 못했고, 근거가 될 만한 유사 제품도 등록 DB에 없어 DB 기준 영양 수치를 제시하지 않습니다. 아래 단계 표시에서 AI 인식·웹 조회 결과를 확인하세요.'));return box}
 box.append(h('b',{class:'wac'},'추정 — 유사 제품 참고치 (확인된 값이 아닙니다)'),h('div',{class:'note'},`제품이 확정되지 않아, 비슷하게 보인 등록 제품 ${e.ps.length}종의 값 범위만 참고로 보여 드립니다. 분석·비교에는 사용하지 않았습니다. 기준: ${e.basis==='per100'?'100g당':'1회 제공량'} · 근거 제품: ${e.ps.map(p=>p.name).join(', ')}`));
 e.rows.forEach(r=>box.append(h('div',{'data-ek':r.k},`${r.l}: `+(r.min==null?'정보 없음':(r.min===r.max?`${r.min} ${r.u}`:`${r.min} ~ ${r.max} ${r.u}`)))));return box}
const ERRMSG={rate_limited:'Claude 사용 한도에 도달했습니다. 잠시 뒤 "다시 분석"을 눌러 주세요.',not_granted:'사진 분석 허용이 필요합니다. "다시 분석"을 누르고 허용해 주세요.',unavailable:'AI 기능을 쓸 수 없습니다. Claude 앱 안에서 이 페이지를 열어 주세요.',no_images:'이 환경은 사진 분석을 허용하지 않습니다.',image_unreadable:IMG_MSG};
function idBanner(s,L){const v=L.v,st=v.status,nm=v.name;
 if(st==='matched'){const hi=v.level==='high';return h('div',{class:'ban '+(hi?'ok':'mid'),'data-st':'matched'},h('b',{},hi?`✅ ${nm}`:`🟡 ${nm}일 가능성이 있습니다`),h('span',{class:'conf'},`신뢰도 ${hi?'높음':'보통'} ${pc(v.conf)}`),
  h('div',{class:'note'},hi?'AI가 사진을 보고 등록된 제품으로 식별했습니다.':'신뢰도가 높지 않습니다. 아래 영양정보는 이 제품이 맞을 때의 값이니, 아니라면 다른 제품을 눌러 주세요.'))}
 if(st==='user')return h('div',{class:'ban neu','data-st':'user'},h('b',{},`👤 ${nm}`),h('div',{class:'note'},'사용자가 직접 고른 제품입니다(AI 식별 아님).'));
 if(st==='unreg')return h('div',{class:'ban mid','data-st':'unreg'},h('b',{},`❔ AI는 "${nm}${v.maker?' · '+v.maker:''}"(으)로 보았습니다`),h('span',{class:'conf'},`신뢰도 ${pc(v.conf)}`),h('div',{class:'note'},'등록된 DB에는 없어 DB 기준 영양정보를 확인할 수 없습니다. 아래에서 AI가 웹에서 영양정보를 자동으로 찾아 분석합니다(출처가 확인된 값만 사용, 없으면 확인 불가).'));
 if(st==='notfood')return h('div',{class:'ban no','data-st':'notfood'},h('b',{},'초콜릿·과자 사진이 아닌 것 같습니다'),h('div',{class:'note'},'초코볼이 잘 보이는 사진으로 다시 시도해 주세요.'));
 return h('div',{class:'ban mid','data-st':'unknown'},h('b',{},'❔ 제품을 특정하지 못했습니다'),h('div',{class:'note'},v.hasResult?'사진만으로는 어떤 제품인지 충분히 확신할 수 없었습니다. 억지로 연결하지 않았습니다.':'분석 결과가 아직 없습니다.'))}
function cardEl(s){if(s.lab)return labCardEl(s);const L=linkScan(s),v=L.v,A=L.confirmed?analysisFor(s,L.confirmed.p):null;
 const card=h('div',{class:'card','data-scan':s.id});
 card.append(h('div',{class:'head'},s._ts?h('img',{src:s._ts,alt:s.name}):h('div',{class:'ph'},'미리보기 없음'),h('div',{},h('b',{},s.name),h('div',{class:'note'},new Date(s.at).toLocaleString('ko-KR')),
  h('button',{on:{onclick:async()=>{if(!await ask('이 사진과 결과를 삭제합니다.'))return;scans=scans.filter(x=>x!==s);await dbDel('scans',s.id);drawAll()}}},'삭제'),
  h('button',{on:{onclick:()=>analyzeScan(s,true)}},'다시 분석'))));
 if(s.busy){card.append(h('div',{class:'ban neu','data-st':'busy'},h('span',{class:'spin'}),'AI가 사진을 보고 있습니다… (보통 3~8초)'));return card}
 if(s.error){card.append(h('div',{class:'ban no','data-st':'error'},h('b',{},'분석하지 못했습니다'),h('div',{},ERRMSG[s.errCode]||s.error),h('div',{class:'note'},s.error)))}
 if(!v.hasResult&&!s.error){card.append(h('div',{class:'ban neu','data-st':'pending'},'아직 분석하지 않았습니다. "다시 분석"을 눌러 주세요.'));return card}
 if(!v.hasResult)return card;
 if(v.catKo||v.appearance)card.append(h('div',{class:'note','data-ai':'1'},h('b',{},'AI가 본 것: '),(v.catKo?v.catKo:'')+(v.appearance?' — '+v.appearance:'')));
 card.append(s.bc?bcBanner(s,L):idBanner(s,L));if(s.bc)card.append(bcInfoEl(s));
 // 후보 수정(선택 사항)
 const cands=v.cands.filter(c=>c.pid!==v.pid);
 if(v.status==='matched'&&v.level==='mid'||v.status==='unknown'||v.status==='unreg'){const q=h('div',{},h('div',{class:'note'},v.status==='unknown'?'혹시 이 제품인가요? (AI의 낮은 확신 후보 — 확정이 아닙니다)':'다른 제품이면 선택해 주세요(선택 사항)'));const qb=h('div',{class:'qb'});
  cands.forEach(c=>qb.append(h('button',{on:{onclick:async()=>{s.override={pid:c.pid};await saveScan(s);drawAll()}}},`${c.name} (${pc(c.conf)})`)));
  products.filter(p=>p.id!==v.pid&&!cands.some(c=>c.pid===p.id)).forEach(p=>qb.append(h('button',{on:{onclick:async()=>{s.override={pid:p.id};await saveScan(s);drawAll()}}},p.name)));if(qb.childNodes.length){q.append(qb);card.append(q)}}
 if(s.override)card.append(h('button',{on:{onclick:async()=>{s.override=null;await saveScan(s);drawAll()}}},'AI 결과로 되돌리기'));
 if(A){card.append(h('div',{class:'note'},`${L.confirmed.p.name}${L.confirmed.p.maker?' · '+L.confirmed.p.maker:''} · 영양 값 출처: 등록 DB(${L.confirmed.p.source}) · 등록 기준: ${basisText(L.confirmed.p)}`),nutriTable(s,L,A));
  const inp=h('input',{type:'number',min:'0',step:'any',value:L.confirmed.p.basis==='per100'?A.amt.grams:A.amt.servings,'data-amt':'1',on:{onchange:async e=>{const x=numOrNull(e.target.value);s.amt=L.confirmed.p.basis==='per100'?{grams:x}:{servings:x};await saveScan(s);drawAll()}}});
  card.append(h('div',{class:'row'},h('b',{},'내가 먹는 양'),inp,L.confirmed.p.basis==='per100'?'g':'회분(봉)'));
  if(window.gEligible&&!gEligible(L.confirmed.p))card.append(h('div',{class:'ban mid','data-unv':'1'},h('b',{},'포장 대조 전 영양정보'),h('div',{class:'note'},'위 영양 값은 등록 DB 값이지만 식약처 자료이거나 실제 포장 대조 표시가 없어 확정값은 아닙니다. 아래 분석과 가이드에는 "참고 계산"으로 함께 사용합니다.')));
  card.append(h('button',{'data-guide':'1',on:{onclick:()=>window.gOpenFor&&gOpenFor(L.confirmed.p.id,s.id)}},'이 제품으로 개인 섭취 가이드 보기'));
  card.append(h('h3',{},'분석'),h('ul',{class:'ins'},...A.lines.map(t=>h('li',{},t))),h('div',{class:'note'},A.disclaimer));
  card.append(barsEl(A,'sugar_g','당류','g'),barsEl(A,'protein_g','단백질','g'),barsEl(A,'kcal','열량','kcal'),h('div',{class:'note'},'비교는 등록된 제품 전체의 100g당 값입니다(1회 제공량 기준 제품은 계산한 환산값). 값이 없으면 "정보 없음"입니다.'))}
 else if(s.bc){if(v.status==='bcunknown'||v.status==='bcmulti'){card.append(bcLinkBox(s));if(v.status==='bcunknown')card.append(h('div',{class:'est','data-bc':'na'},h('b',{},'영양정보 확인 불가'),h('div',{class:'note'},'등록되지 않은 제품이라 영양 수치를 만들지 않았습니다.')))}}
 else if(v.status!=='notfood')card.append(estBox(L));
 if(window.cardAIBox&&v.status!=='notfood')card.append(cardAIBox(s,L));
 if(window.candBoxFor&&(v.status==='unreg'||v.status==='bcunknown'||v.status==='unknown'))card.append(candBoxFor(s,v));
 if(ST.verify&&!s.bc)card.append(verifyEl(s));
 return card}
/* ---- 검증 모드: 정답 표시와 채점(일반 화면에는 나타나지 않음) ---- */
const gradable=s=>(s.tk==='in'&&!!prodById(s.tp))||s.tk==='out';
function vverdict(s){const hasAI=okRes(s,'closed')||okRes(s,'open');if(!hasAI)return'na';if(!gradable(s))return'nograde';const v=decide(Object.assign({},s,{override:null}));const ok=v.status==='matched';
 if(s.tk==='in'){if(!ok)return'miss';if(v.pid===s.tp)return'top1';if(v.cands.some(c=>c.pid===s.tp))return'top3';return'wrong'}return ok?'falseid':'unk_ok'}
function verifyEl(s){const box=h('div',{class:'est','data-verify':'1'},h('b',{},'검증 모드'));
 box.append(h('label',{class:'row',style:'min-height:40px'},h('input',{type:'checkbox',checked:!!s.real,on:{onchange:async e=>{s.real=e.target.checked;await saveScan(s);drawAll()}}}),'실제 제품 사진(체크해야 통계에 포함)'));
 const qb=h('div',{class:'qb'});products.forEach(p=>qb.append(h('button',{class:(s.tk==='in'&&s.tp===p.id)?'sel':'',on:{onclick:async()=>{s.tk='in';s.tp=p.id;await saveScan(s);drawAll()}}},p.name)));
 qb.append(h('button',{class:s.tk==='out'?'sel':'',on:{onclick:async()=>{s.tk='out';s.tp=null;await saveScan(s);drawAll()}}},'목록에 없는 제품'));
 box.append(h('div',{class:'note'},'이 사진의 정답 제품:'),qb,h('div',{class:'note'},'채점: '+({top1:'1순위 일치',top3:'상위 3개 안 일치',wrong:'오답',miss:'놓침(미확인)',falseid:'미등록인데 등록 제품 지목',unk_ok:'미확인 처리(정상)',nograde:'채점 불가(정답 미입력)',na:'미실행'}[vverdict(s)])));return box}
function vstatsData(){const real=scans.filter(s=>s.real&&gradable(s)&&vverdict(s)!=='na');const S={inN:0,top1:0,top3:0,miss:0,wrong:0,outN:0,unk_ok:0,falseid:0};
 real.forEach(s=>{const v=vverdict(s);if(s.tk==='in'){S.inN++;S[v]++}else{S.outN++;S[v]++}});
 const link=real.filter(s=>decide(Object.assign({},s,{override:null})).status==='matched');let lok=0;link.forEach(s=>{if(domCheck(cardEl(s),s).ok)lok++});
 const claims=scans.filter(s=>s.real).reduce((n,s)=>n+decide(s).claims,0);
 const pct=(a,b)=>b?Math.round(a/b*1000)/10:null;S.top1Rate=pct(S.top1,S.inN);S.top3Rate=pct(S.top1+S.top3,S.inN);S.unkRate=pct(S.unk_ok,S.outN);S.linkN=link.length;S.linkOk=lok;S.linkRate=pct(lok,link.length);S.claims=claims;S.done=S.inN>=10&&S.outN>=10;
 const st=(v,need,ge,n)=>v==null?'측정 불가':(ge?v>=need:v<=need)?'충족':'미충족';
 S.rows=[['1순위 제품 일치율',S.top1Rate,S.inN,'70% 이상',st(S.top1Rate,70,true)],['상위 3개 후보 일치율',S.top3Rate,S.inN,'90% 이상',st(S.top3Rate,90,true)],['미등록 제품 미확인 처리율',S.unkRate,S.outN,'80% 이상',st(S.unkRate,80,true)],['등록 제품 영양 연결 값 일치',S.linkRate,S.linkN,'100%',st(S.linkRate,100,true)],['근거 없는 영양정보 생성',S.claims,real.length,'0건',S.claims===0?'충족':'미충족']];return S}
function drawVerify(){const box=$('vstats');box.textContent='';if(!ST.verify){box.append(h('div',{class:'note'},'검증 모드가 꺼져 있습니다.'));return}
 const S=vstatsData();const t=h('table');t.append(h('tr',{},h('th',{},'기준'),h('th',{},'결과'),h('th',{},'표본'),h('th',{},'합격선'),h('th',{},'판정')));S.rows.forEach(r=>t.append(h('tr',{},h('td',{},r[0]),h('td',{},r[1]==null?'—':r[1]+(r[0].includes('생성')?'건':'%')),h('td',{},r[2]),h('td',{},r[3]),h('td',{},r[4]))));
 box.append(t,h('div',{class:S.done?'note okc':'note wac'},S.done?'표본 기준(등록 10장 이상, 미등록 10장 이상)을 채웠습니다.':'시범 검증 미완료 — 등록 제품 사진 10장 이상, 미등록 제품 사진 10장 이상이 채점되어야 판정할 수 있습니다. 지금 숫자는 참고용입니다.'),h('div',{class:'note'},'"실제 제품 사진"으로 체크하고 정답을 고른 사진만 집계합니다. 사진 원본은 내보내기에 들어가지 않습니다.'))}
function exportObj(){const S=vstatsData();return{tool:'choco-scan',version:'1.0',exportedAt:new Date().toISOString(),note:'real=true이고 정답이 입력된 사진만 검증 성과로 집계. 영양 수치는 등록 DB 값만 사용(AI 미생성). 사진 원본은 포함하지 않음.',
 settings:{thr:ST.thr,hi:ST.hi},counts:{products:products.length,scans:scans.length,real:scans.filter(s=>s.real).length,gradable_real:scans.filter(s=>s.real&&gradable(s)).length},stats:S,
 products:products.map(p=>({...p})),cases:scans.map(s=>{const v=decide(Object.assign({},s,{override:null}));return{file:s.name,real:!!s.real,truth:{kind:s.tk||null,product_id:s.tp||null,product_name:s.tp&&prodById(s.tp)?prodById(s.tp).name:null},verdict:vverdict(s),
  auto:{status:v.status,pid:v.pid,name:v.name,conf:v.conf,level:v.level,via:v.via,candidates:v.cands,claims:v.claims},user_override:s.override?s.override.pid:null,
  modes:Object.fromEntries(['closed','open'].map(m=>[m,s.res&&s.res[m]?{ms:s.res[m].ms,err:s.res[m].err,ai_raw:s.res[m].raw}:null]))}})}}
/* ---- 화면에 표시된 숫자가 DB 값·재계산 값과 같은지 DOM 수준으로 대조 ---- */
function domCheck(card,s){const bad=[];const L=linkScan(s);if(!L.confirmed){const nums=card.querySelectorAll('[data-c]');if(nums.length)bad.push('연결되지 않았는데 영양 표가 있음');return{ok:!bad.length,bad}}
 const A=analysisFor(s,L.confirmed.p),nv=A.nv;card.querySelectorAll('td[data-c]').forEach(td=>{const c=td.getAttribute('data-c'),k=td.getAttribute('data-k');const src=c==='sv'?nv.sv:c==='p100'?nv.p100:A.sc;const want=src==null?'':(src[k]==null?'':String(src[k]));if(td.getAttribute('data-v')!==want)bad.push(`${c}/${k}: 표시 ${td.getAttribute('data-v')} ≠ 기대 ${want}`)});
 const txt=[...card.querySelectorAll('ul.ins li')].map(x=>x.textContent);const st=strayNumbers(txt,A.used);if(st.length)bad.push('근거 없는 숫자: '+st.join(','));
 const est=card.querySelector('[data-est]');if(est)bad.push('확정 제품이 있는데 추정 상자가 있음');return{ok:!bad.length,bad}}
/* ---- 제품 DB 화면 ---- */
const PF=['name','maker','alias','basis','serving_g',...NUT.map(n=>n[0]),'source'];
function buildForm(){const g=$('pform');g.textContent='';const mk=(k,l,el)=>{el.id='pf_'+k;g.append(h('div',{},h('label',{},l),el))};
 mk('name','제품명*',h('input',{type:'text'}));mk('maker','제조사',h('input',{type:'text'}));mk('alias','다른 표기(; 로 구분)',h('input',{type:'text'}));
 const b=h('select');[['serving','1회 제공량 기준'],['per100','100g 기준']].forEach(([k,l])=>b.append(h('option',{value:k},l)));mk('basis','영양정보 기준',b);mk('serving_g','1회 제공량 g',h('input',{type:'text',inputMode:'decimal'}));
 NUT.forEach(([k,l,u])=>mk(k,`${l} ${u}`,h('input',{type:'text',inputMode:'decimal'})));const s=h('select');s.append(h('option',{value:''},'(선택)'));SRC.forEach(x=>s.append(h('option',{value:x},x)));mk('source','출처*',s)}
function drawDb(){const L=$('plist');L.textContent='';const SP=window.shownProducts?shownProducts():products;$('pcount').textContent=`(${products.length}개${SP.length<products.length?' · '+SP.length+'개 표시':''})`;
 if(!products.length)L.append(h('div',{class:'note'},'등록된 제품이 없습니다.'));
 SP.forEach(p=>{const vals=NUT.map(([k,l,u])=>`${l} ${p[k]==null?'정보 없음':p[k]+u}`).join(' · ');L.append(h('div',{class:'prod'},h('b',{},p.name),p.maker?' · '+p.maker:'',h('span',{class:'conf'},p.source),(p.alias&&p.alias.length)?h('div',{class:'note'},'별칭: '+p.alias.join(', ')):'',h('div',{},`${basisText(p)} — ${vals}`),window.provLine?provLine(p):'',p.note?h('div',{class:'note'},p.note):'',
  h('button',{on:{onclick:async()=>{if(!await ask(`"${p.name}"을(를) 삭제합니다.`))return;await deleteProduct(p.id);drawAll()}}},'삭제')))})}
function drawAll(){const R=$('results');if(!R)return;R.textContent='';scans.forEach(s=>R.append(cardEl(s)));$('emptydb').hidden=products.length>0;drawDb();drawVerify();if(window.drawExt)drawExt()}
async function handleFiles(files){const list=[...files];if(!list.length)return;toast('');let first=true;
 for(const f of list){let s;try{s=await addPhoto(f,false)}catch(e){toast(`${f.name}: ${e.message||'사진을 열 수 없습니다'}`);continue}drawAll();if(first){first=false;window.scrollTo({top:$('results').offsetTop-8,behavior:'smooth'})}
  await analyzeScan(s,false);if(s.errCode&&FATAL.includes(s.errCode))break}}
async function doImport(text,label){const r=await importText(text,'보유CSV');const lines=[`${label||'가져오기'}: ${r.added.length}개 등록`+(r.updated.length?`, ${r.updated.length}개 별칭 추가`:'')];if(r.skipped.length)lines.push('건너뜀: '+r.skipped.join(' / '));if(r.warn.length)lines.push('확인 필요: '+r.warn.join(' / '));$('impinfo').textContent=lines.join('\n');drawAll();return r}
function bind(){
 $('f_cam').onchange=e=>{handleFiles(e.target.files);e.target.value=''};$('f_pick').onchange=e=>{handleFiles(e.target.files);e.target.value=''};
 $('b_preset').onclick=$('b_preset0').onclick=()=>doImport(PRESET,'내 제품 3종');
 $('b_paste').onclick=()=>{const t=$('csvtxt').value.trim();if(!t){$('impinfo').textContent='붙여넣은 내용이 없습니다.';return}doImport(t,'붙여넣기').then(()=>$('csvtxt').value='')};
 $('f_csv').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{await doImport(await decodeFile(f),f.name)}catch(err){$('impinfo').textContent='읽지 못했습니다: '+err.message}e.target.value=''};
 const dl=async(name,text)=>{try{const d=await claude.use('downloads');if(d&&d.save){await d.save({filename:name,data:new Blob([text],{type:'text/plain'})});return}}catch(e){}$('csvtxt').value=text;$('impinfo').textContent='다운로드를 쓸 수 없어 위 칸에 내용을 표시했습니다. 복사해 주세요.'};
 $('b_tpl').onclick=()=>dl('choco_scan_products_template.csv',templateCsv());$('b_pexp').onclick=()=>dl('choco_scan_products.csv',productsCsv());
 $('b_json').onclick=()=>dl('choco-scan-results.json',JSON.stringify(exportObj(),null,1));
 $('pf_save').onclick=async()=>{const rec={};PF.forEach(k=>rec[k]=$('pf_'+k).value);const r=await addProductRec(rec);const m=$('pf_msg');if(!r.ok){m.className='note warn';m.textContent='저장 안 됨: '+r.errs.join(' / ');return}m.className='note okc';m.textContent='저장했습니다.'+(r.warns.length?' 확인 필요: '+r.warns.join(', '):'');PF.forEach(k=>$('pf_'+k).value=k==='basis'?'serving':'');drawAll()};
 [['s_tkcal','tkcal'],['s_tsugar','tsugar'],['s_tprotein','tprotein']].forEach(([id,k])=>$(id).onchange=e=>{ST[k]=e.target.value.trim();saveSettings();drawAll()});
 $('s_thr').onchange=e=>{const v=numOrNull(e.target.value);if(v>0&&v<=1)ST.thr=v;e.target.value=ST.thr;if(ST.hi<ST.thr){ST.hi=ST.thr;$('s_hi').value=ST.hi}saveSettings();drawAll()};
 $('s_hi').onchange=e=>{const v=numOrNull(e.target.value);if(v>0&&v<=1)ST.hi=Math.max(v,ST.thr);e.target.value=ST.hi;saveSettings();drawAll()};
 $('s_verify').onchange=e=>{ST.verify=e.target.checked;saveSettings();drawAll()};
 $('b_clear').onclick=async()=>{if(!await ask('저장된 사진·분석 기록과 제품 DB를 이 기기에서 모두 삭제합니다. 기존 CHOCO-LAB-AI 앱 데이터는 영향받지 않습니다.'))return;await dbClear();products=[];scans=[];drawAll()}}
function applySettings(){$('s_tkcal').value=ST.tkcal;$('s_tsugar').value=ST.tsugar;$('s_tprotein').value=ST.tprotein;$('s_thr').value=ST.thr;$('s_hi').value=ST.hi;$('s_verify').checked=!!ST.verify}
buildForm();bind();applySettings();
Promise.all([dbAll('products'),dbAll('scans'),dbAll('meta')]).then(([p,c,m])=>{products=p.sort((a,b)=>a.name<b.name?-1:1);scans=c.map(reviveScan).sort((a,b)=>a.at<b.at?1:-1);scans.forEach(s=>{s.busy=false});const st=m.find(x=>x.k==='settings');if(st)Object.assign(ST,st.v);applySettings();drawAll()});
