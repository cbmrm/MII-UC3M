// Lectura sin conexión. Con internet todo se pide a la red, como siempre; la copia guardada solo se usa si la red falla.
const WEB='web-1',PDF='pdf-1';
const FIJOS=['./','apuntes.json','problemas.json','manifest.webmanifest','logo.png','lib/pdf.min.js','lib/pdf.worker.min.js','lib/cmaps.json',
  ...['400','500','600','700'].map(p=>'lib/fuentes/barlow-'+p+'-latin.woff2'),...['600','700'].map(p=>'lib/fuentes/barlow-semi-condensed-'+p+'-latin.woff2')];
const guardaUno=async(c,u)=>{try{const r=await fetch(u,{cache:'no-cache'});if(r.ok)await c.put(u,r)}catch{}};
self.addEventListener('install',e=>e.waitUntil((async()=>{
  const c=await caches.open(WEB);await Promise.all(FIJOS.map(u=>guardaUno(c,u)));
  try{const j=await(await c.match('apuntes.json')).json();await Promise.all(j.asignaturas.map(a=>guardaUno(c,'asignaturas/'+a.id+'.json')))}catch{}
  self.skipWaiting()})()));
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
const version=r=>(r.headers.get('etag')||r.headers.get('last-modified')||'').replace(/^W\//,'').replace(/"/g,'');
// El visor pide el PDF por trozos: de la copia guardada se cortan cuando no hay conexión y, si es la misma versión, siempre.
async function deCopia(req){
  const u=new URL(req.url);u.search='';
  const r=await(await caches.open(PDF)).match(u.href);if(!r)return Response.error();
  const m=/^bytes=(\d+)-(\d*)$/.exec(req.headers.get('range')||'');if(!m)return r;
  const b=await r.blob(),a=+m[1],z=Math.min(m[2]?+m[2]:b.size-1,b.size-1),h=new Headers(r.headers);
  if(a>z)return new Response(null,{status:416,headers:{'Content-Range':'bytes */'+b.size}});
  h.set('Content-Range','bytes '+a+'-'+z+'/'+b.size);h.set('Content-Length',z-a+1);
  return new Response(b.slice(a,z+1),{status:206,headers:h});
}
self.addEventListener('fetch',e=>{
  const req=e.request,u=new URL(req.url);
  if(req.method!=='GET'||u.origin!==location.origin)return;
  if(u.pathname.endsWith('.pdf')){e.respondWith((async()=>{
    const v=u.searchParams.get('v');
    if(v&&req.headers.get('range')){const s=new URL(u);s.search='';const g=await(await caches.open(PDF)).match(s.href);if(g&&version(g)===v)return deCopia(req)}
    return fetch(req).catch(()=>deCopia(req))})());return}
  if(u.pathname.endsWith('.zip'))return;
  u.search='';const clave=req.mode==='navigate'?new URL('./',self.registration.scope).href:u.href;
  e.respondWith((async()=>{
    const c=await caches.open(WEB);
    try{const r=await fetch(req);if(r.status===200)e.waitUntil(c.put(clave,r.clone()).catch(()=>{}));return r}
    catch(err){const g=await c.match(clave);if(g)return g;throw err}
  })());
});
