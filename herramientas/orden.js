// Crea pdf/<asignatura>/orden-de-estudio.pdf (una hoja A4) con la guía de asignaturas/<id>.json. Uso: node herramientas/orden.js
const fs=require('fs'),path=require('path'),{chromium}=require('playwright'),R=path.join(__dirname,'..'),WEB='https://cbmrm.github.io/MII-UC3M/';
const COLOR={'ingenieria-estructural':'#000e78','calor-y-frio':'#a8321f','maquinas-hidraulicas':'#00616b','sistemas-electronicos':'#6b2a86','procesos-quimicos':'#9a4a00','gestion-empresas':'#1b57b0'};
const j=JSON.parse(fs.readFileSync(R+'/apuntes.json')),e=s=>String(s).replace(/(\d) %/g,'$1\u00a0%').replace(/pág\. /g,'pág.\u00a0').replace(/&/g,'&amp;').replace(/</g,'&lt;'),b64=f=>fs.readFileSync(R+'/lib/fuentes/'+f).toString('base64');
const norm=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase(),id=f=>'doc-'+norm(f).replace(/^pdf\//,'').replace(/\.pdf$/,'').replace(/[^a-z0-9]+/g,'-');
const titulo=f=>{const d=j.documentos.find(d=>d.archivo===f);if(d)return d.titulo;return j.documentos.find(d=>d.solucion===f).titulo+', resuelto'};
const fuentes=[['Barlow',400,'barlow-400'],['Barlow',600,'barlow-600'],['BSC',700,'barlow-semi-condensed-700']].map(([n,w,f])=>`@font-face{font-family:${n};font-weight:${w};src:url(data:font/woff2;base64,${b64(f+'-latin.woff2')})}`).join('');
// Título corto (hasta los dos puntos), salvo que otro documento de la misma guía quede igual.
let todos=[];const corta=t=>t.split(':')[0],nombre=f=>{const t=titulo(f);return todos.filter(x=>x!==f&&corta(titulo(x))===corta(t)).length?t:corta(t)};
const docs=p=>{const g=new Map();for(const d of p.docs)g.set(d.archivo,[...(g.get(d.archivo)||[]),d]);
  return [...g].map(([f,l])=>{const t=nombre(f),uno=l.length===1&&l[0].pagina===1;
    return `<li><a href="${WEB}#${id(f)}~${l[0].pagina}">${e(t)}</a>${uno?'':': '+l.map(d=>`<a class="n" href="${WEB}#${id(f)}~${d.pagina}">${e(d.texto[0].toLowerCase()===d.texto[0]||/^[A-Z]{2}/.test(d.texto)?d.texto:d.texto[0].toLowerCase()+d.texto.slice(1))} (pág.&nbsp;${d.pagina})</a>`).join(', ')}</li>`}).join('')};
const pagina=(a,g,z)=>(todos=[...new Set(g.pasos.flatMap(p=>p.docs.map(d=>d.archivo)))],`<!doctype html><html lang="es"><meta charset="utf-8"><title>${e(a.nombre)}: orden de estudio</title><style>${fuentes}
@page{size:A4;margin:0}*{box-sizing:border-box;margin:0;padding:0}body{font:400 ${z}pt/1.38 Barlow;color:#1d2433;width:210mm;height:297mm;padding:13mm 16mm 10mm;display:flex;flex-direction:column;--k:${COLOR[a.id]}}
h1{font:700 23pt/1.05 BSC;color:var(--k)}h2{font:700 1.22em/1.2 BSC}.s{color:#525c70;margin-top:1.5mm}
.q{background:color-mix(in srgb,var(--k) 8%,#fff);border-left:1.2mm solid var(--k);border-radius:2mm;padding:3mm 4.5mm;margin:4mm 0 2mm}.q p{margin-top:1mm}.q h2{color:var(--k)}
ol{list-style:none;flex:1;display:flex;flex-direction:column;justify-content:space-evenly}ol>li{display:grid;grid-template-columns:8mm 1fr;gap:4mm;break-inside:avoid}
i{font:700 12pt/8mm BSC;width:8mm;height:8mm;border-radius:50%;background:var(--k);color:#fff;text-align:center}ul{list-style:none;margin-top:.8mm}ul li{color:#525c70;font-size:.94em}ul li::before{content:"Abre ";}
a{color:var(--k);font-weight:600;text-decoration:none}a.n{font-weight:400;white-space:nowrap}footer a{white-space:nowrap}.et{font:600 .8em Barlow;border:.3mm solid var(--k);color:var(--k);border-radius:3mm;padding:.2mm 2mm;margin-left:2mm;white-space:nowrap}
.j{border:.4mm solid var(--k);border-radius:2mm;padding:2.5mm 4.5mm;margin-top:2mm}.j b{font-weight:600}footer{color:#525c70;font-size:8pt;margin-top:3mm;display:flex;justify-content:space-between;gap:6mm}</style>
<h1>${e(a.nombre)}</h1><p class="s">Orden para estudiarla rápido. Es una orientación nuestra según los exámenes que tenemos.</p>
<div class="q"><h2>${e(g.quita.titulo)}</h2>${g.quita.texto.map(t=>`<p>${e(t)}</p>`).join('')}</div>
<ol>${g.pasos.map((p,n)=>`<li><i>${n+1}</i><div><h2>${e(p.titulo)}${p.libera?'<span class="et">te lo quitas con el parcial</span>':''}</h2><p>${e(p.texto)}</p><ul>${docs(p)}</ul></div></li>`).join('')}</ol>
<p class="j"><b>Si vas justo de tiempo:</b> ${e(g.justo)}</p><footer><span>Fuente de lo que quita el parcial: ${e(g.quita.fuente)}</span><a href="${WEB}#${a.id}">cbmrm.github.io/MII-UC3M</a></footer></html>`);
(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:794,height:1123}});
  for(const a of j.asignaturas){const f=R+'/asignaturas/'+a.id+'.json';if(!fs.existsSync(f))continue;const g=JSON.parse(fs.readFileSync(f)).guia;if(!g)continue;
    let z=11.5;for(;;z-=.25){if(z<9)throw Error(a.id+': no cabe en una hoja');await p.setContent(pagina(a,g,z));await p.evaluate(()=>document.fonts.ready);
      // Que quede aire entre los pasos: la lista debe ocupar menos que su hueco.
      if(await p.evaluate(()=>{const l=[...document.querySelectorAll('ol>li')],o=document.querySelector('ol');return document.body.scrollHeight<=1123&&o.clientHeight-l.reduce((s,x)=>s+x.offsetHeight,0)>=l.length*16}))break}
    await p.pdf({path:R+'/pdf/'+a.id+'/orden-de-estudio.pdf',preferCSSPageSize:true,printBackground:true});console.log(a.id,z+' pt')}
  await b.close()})().catch(x=>{console.error(x);process.exit(1)});
