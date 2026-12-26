'use strict';
const $=id=>document.getElementById(id);
const h=(t,a={},...c)=>{const e=document.createElement(t);for(const k in a){if(k==='on')Object.assign(e,a[k]);else if(k in e&&k!=='list')e[k]=a[k];else e.setAttribute(k,a[k])}c.flat().forEach(x=>e.append(x&&x.nodeType?x:document.createTextNode(x==null?'':x)));return e};
const NUT=[['kcal','열량','kcal'],['carb_g','탄수화물','g'],['sugar_g','당류','g'],['protein_g','단백질','g'],['fat_g','지방','g'],['sodium_mg','나트륨','mg']];
const SRC=['직접입력','표시사항','식약처','보유CSV'];
const CSV_HEAD=['제품명','제조사','기준','1회제공량_g','열량_kcal','탄수화물_g','당류_g','단백질_g','지방_g','나트륨_mg','출처','바코드','비고','별칭'];
const ST={thr:.5,hi:.8,tier:'default',verify:false,tkcal:'',tsugar:'',tprotein:''};
let products=[],scans=[];
const IMG_MSG='사진을 읽을 수 없습니다. 같은 사진을 다시 올려 주세요.';
