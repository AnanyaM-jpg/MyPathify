
import {data} from '../lib/data.mjs';
import {createHmac,timingSafeEqual} from 'node:crypto';
const own=(o,k)=>Object.hasOwn(o,k);
const obj=o=>o!==null&&typeof o==='object'&&!Array.isArray(o);
const check=(v)=>{if(!v)throw new Error('Invalid input')};
const clone=o=>JSON.parse(JSON.stringify(o));
const group=(p,k)=>{let v=own(p,k)?p[k]:{};check(obj(v));return v};
const keys=(o,allowed)=>check(Object.keys(o).every(k=>allowed.includes(k)));
const equal=(a,b)=>{const x=Buffer.from(a),y=Buffer.from(b);return x.length===y.length&&timingSafeEqual(x,y)};
const blank=v=>v===null||typeof v==='string'&&!v.trim();
export function evaluate(p){
 check(obj(p));keys(p,['competency_answers','interest_answers','academic_answers','aspiration','alternatives']);
 const a=group(p,'competency_answers'),i=group(p,'interest_answers'),ac=group(p,'academic_answers');
 const asp=own(p,'aspiration')?p.aspiration:null,alt=own(p,'alternatives')?p.alternatives:[];
 const ids=data.schema.pathways.map(x=>x.id);check(asp===null||ids.includes(asp));check(Array.isArray(alt)&&alt.length<=3&&alt.every(k=>ids.includes(k)&&k!==asp)&&new Set(alt).size===alt.length);
 const r=clone(data.empty),c=r.assessment.competencies,inter=r.assessment.interests,acad=r.assessment.academics;
 keys(a,data.comp.map(x=>x.id));keys(i,data.interest.map(x=>x.id));keys(ac,Object.keys(acad));
 for(const x of data.comp){const v=own(a,x.id)?a[x.id]:null;if(typeof v==='string')check([...v].length<=2000);if(blank(v))continue;check(typeof v==='string');const d=c[x.domain];d.answered++;d.skipped_or_missing--;if(x.type==='human_rubric'){d.pending_human_review++;continue}check(x.options.includes(v));const n=Number(v===x.key);d.correct+=n;d.incorrect+=1-n;d.scored_items++;d.raw_points_possible_scored++;d.raw_points_earned=(d.raw_points_earned??0)+n;}
 for(const d of Object.values(c))d.evidence_status=d.scored_items===0?'not_scored':d.scored_items===d.items_total?'all_items_scored':'partial_items_scored';
 for(const x of data.interest){const v=own(i,x.id)?i[x.id]:null;check(v===null||Number.isInteger(v)&&v>=1&&v<=5)}
 for(const [k,d] of Object.entries(inter)){const values=data.interest.filter(x=>x.domain===k).map(x=>own(i,x.id)?i[x.id]:null).filter(x=>x!==null);const n=values.length,s=values.reduce((a,b)=>a+b,0);d.answered=n;d.missing=5-n;d.status=n===5?'complete':n>=4?'partial':'insufficient_responses';d.observed_mean_1_to_5=n>=4?s/n:null;d.raw_total_5_to_25=n===5?s:null;}
 const as=data.schema.academic_schema;
 for(const [k,d] of Object.entries(acad)){const v=own(ac,k)?ac[k]:null;if(v===null)continue;check(obj(v));keys(v,['status','band']);check(as.response_statuses.includes(v.status));const band=own(v,'band')?v.band:null;check(v.status==='reported'?typeof band==='string'&&own(as.percentage_bands,band):band===null);d.status=v.status;d.band=band;d.reported_range=band===null?null:as.percentage_bands[band];}
 for(const p of r.pathway_evidence){for(const x of p.competency_contexts){const d=c[x.domain];Object.assign(x,{observed_points:d.raw_points_earned,possible_points_scored:d.raw_points_possible_scored,items_scored:d.scored_items,items_total:d.items_total,missing_items:d.skipped_or_missing,pending_human_review:d.pending_human_review,status:d.evidence_status,interpretation:d.evidence_status==='all_items_scored'?'Complete draft task evidence; discuss learning experiences, not aptitude.':'Evidence incomplete; offer an opportunity to finish or review, not a negative conclusion.'});}for(const x of p.interest_contexts){const d=inter[x.domain];Object.assign(x,{answered:d.answered,status:d.status,observed_mean_1_to_5:d.observed_mean_1_to_5})}for(const x of p.academic_contexts){const d=acad[x.subject_id];Object.assign(x,{status:d.status,reported_range:d.reported_range})}}
 const path=k=>r.pathway_evidence.find(x=>x.pathway_id===k);
 r.aspiration_exploration.aspiration=asp===null?null:path(asp);r.aspiration_exploration.alternatives=alt.map(path);
 r.subject_exploration.pathways=[...(asp===null?[]:[asp]),...alt].map(k=>data.plans[k]);return r;
}
export const config={path:['/','/api/schema','/api/evaluate']};
const headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",'X-Robots-Tag':'noindex, nofollow','Strict-Transport-Security':'max-age=31536000'};
const send=(status,body,kind='application/json; charset=utf-8',extra={})=>new Response(kind.startsWith('application/json')?JSON.stringify(body):body,{status,headers:{...headers,'Content-Type':kind,...extra}});
export default async function handler(req){
 const password=process.env.DEMO_PASSWORD||'', origin=(process.env.APP_ORIGIN||process.env.URL||'').replace(/\/$/,'');
 let u;try{u=new URL(origin)}catch{return send(503,{error:'Demo not configured'})}
 if(!/^[\x21-\x7e]{20,}$/.test(password)||password.includes(':')||u.protocol!=='https:'||u.origin!==origin)return send(503,{error:'Demo not configured'});
 const url=new URL(req.url);if(url.origin!==origin)return send(403,{error:'Host rejected'});
 const auth='Basic '+Buffer.from('viewer:'+password).toString('base64');
 if(!equal(req.headers.get('Authorization')||'',auth))return send(401,{error:'Private demonstration'},undefined,{'WWW-Authenticate':'Basic realm="mypathify private showcase", charset="UTF-8"'});
 const token=createHmac('sha256',password).update('mypathify-v10:'+origin).digest('hex');
 if(req.method==='GET'&&url.pathname==='/')return send(200,data.page.replaceAll('__TOKEN__',token),'text/html; charset=utf-8');
 if(req.method==='GET'&&url.pathname==='/api/schema')return send(200,data.schema);
 if(req.method!=='POST'||url.pathname!=='/api/evaluate')return send(404,{error:'Not found'});
 if(req.headers.get('Origin')!==origin||!equal(req.headers.get('X-Demo-Token')||'',token)||req.headers.has('X-Demo-Run'))return send(403,{error:'Request rejected'});
 if((req.headers.get('Content-Type')||'').split(';')[0].trim().toLowerCase()!=='application/json')return send(415,{error:'JSON required'});
 if(Number(req.headers.get('Content-Length'))>65536)return send(413,{error:'Request too large'});
 try{const raw=await req.arrayBuffer();if(raw.byteLength===0||raw.byteLength>65536)return send(413,{error:'Request size rejected'});return send(200,evaluate(JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw))));}catch{return send(400,{error:'Invalid assessment input'})}
}
