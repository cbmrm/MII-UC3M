// Prueba buzon/codigo.gs con imitaciones de los servicios de Google. Uso: node herramientas/prueba-foro.js
const fs=require('fs'),vm=require('vm'),crypto=require('crypto'),path=require('path');
function crea(){
  const props={},cache={},hojas={};let t=Date.parse('2027-01-02T10:00:00Z'),ids=0,n=0;
  class F extends Date{constructor(...a){a.length?super(...a):super(t)}static now(){return t}}
  const g={console:{error:()=>{}},Date:F,Logger:{log:()=>{}},
    LockService:{getScriptLock:()=>{let h=false;return{waitLock(){h=true},hasLock:()=>h,releaseLock(){h=false}}}},
    PropertiesService:{getScriptProperties:()=>({getProperty:k=>props[k]??null,setProperty:(k,v)=>{props[k]=v},setProperties:o=>{Object.assign(props,o)}})},
    CacheService:{getScriptCache:()=>({get:k=>cache[k]&&cache[k].f>t?cache[k].v:null,put:(k,v,s)=>{cache[k]={v,f:t+s*1000}},remove:k=>{delete cache[k]}})},
    ContentService:{MimeType:{JSON:1},createTextOutput:s=>({setMimeType:()=>s})},
    Drive:{Files:{create:(o,b)=>{const id='f'+ ++ids;if(/spreadsheet/.test(o.mimeType))hojas[id]=[];return{id}}}},
    Sheets:{Spreadsheets:{Values:{
      get:(id,r)=>({values:hojas[id].slice(1).map(x=>{x=[...x];while(x.length&&x[x.length-1]==='')x.pop();return x})}),
      update:(o,id,r)=>{hojas[id][parseInt(/\d+/.exec(r)[0])-1]=[...o.values[0]]},append:(o,id)=>{hojas[id].push([...o.values[0]])}}}},
    Utilities:{DigestAlgorithm:{SHA_256:1},computeDigest:(_,s)=>[...crypto.createHash('sha256').update(s).digest()].map(b=>b>127?b-256:b),getUuid:()=>crypto.randomUUID(),
      formatDate:(d,z,f)=>f==='yyyy-MM-dd'?new Date(+d).toISOString().slice(0,10):'100000',newBlob:s=>({getBytes:()=>Buffer.from(s),setName(){},getName:()=>'x'}),base64Decode:s=>s}};
  vm.createContext(g);vm.runInContext(fs.readFileSync(path.join(__dirname,'../buzon/codigo.gs'),'utf8'),g);
  return{post:o=>JSON.parse(g.doPost({postData:{contents:JSON.stringify(o)}})),get:a=>JSON.parse(g.doGet({parameter:a?{foro:a}:{}})),pasa:s=>{t+=s*1000},hoja:()=>Object.values(hojas)[0],g}}
module.exports=crea;
if(require.main===module){
  const A=require('assert'),s=crea(),q='navegador-1',G='gestion-empresas',m=(texto,o={})=>{s.pasa(10);return s.post({tipo:'foro',asignatura:G,texto,quien:q,...o})};
  A(s.get().foro===1);A.deepEqual(s.get(G).mensajes,[]);
  const a=m('¿Entra el tema 11?');A(a.ok&&a.id);A.equal(s.get(G).mensajes[0].texto,'¿Entra el tema 11?');A(!('clave' in s.get(G).mensajes[0]));A.equal(s.get('calor-y-frio').mensajes.length,0);
  const r=m('Sí, entra',{hilo:a.id,nombre:' Ana  '});A(r.ok);A.equal(s.get(G).mensajes[1].hilo,a.id);A.equal(s.get(G).mensajes[1].nombre,'Ana');
  A(!m('no',{hilo:r.id}).ok,'no se responde a una respuesta');A(!m('hola hola',{hilo:'xx'}).ok);
  for(const x of['escribe a ana@gmail.com','mi NIA es 100412345','llama al 612 345 678','+34 712345678','DNI 12345678Z','eres un gilipollas','Hijo de PUTA','imbécil'])A(!m(x).ok,x);
  for(const x of['La tensión es 600 000 000 Pa','E = 210000000000 Pa y 100000000 ciclos','ρ = 1000 kg/m3, Q = 0,0834 m3/s','señal con desfase retrasado','computadora, reputación, disputa','examen del 12/01/2027 a las 16:00','vaya mierda de examen','P = 654321,123 W','<img src=x onerror=alert(1)>','=HYPERLINK("http://x")'])A(m(x).ok,x);
  A(!s.post({tipo:'foro',asignatura:G,texto:'muy seguido',quien:q}).ok,'espera entre mensajes');A(!m('vaya mierda de examen').ok,'repetido');A(!m('x'.repeat(1501)).ok);A(!m('hola',{asignatura:'nada'}).ok);A(m('robot',{web:'x'}).ok&&!s.get(G).mensajes.some(x=>x.texto==='robot'));
  A(!m('',{accion:'borrar',id:a.id,quien:'otro-navegador'}).ok);A(m('',{accion:'borrar',id:a.id}).ok);A(s.get(G).mensajes[0].quitado,'queda el hueco porque tiene respuesta');A(!JSON.stringify(s.hoja()).includes('tema 11'));A(m('',{accion:'borrar',id:r.id}).ok);A(!s.get(G).mensajes.some(x=>x.id===a.id));
  const b=m('mensaje feo');for(const i of[1,1,2])m('',{accion:'avisar',id:b.id,quien:'persona-000'+i});A(s.get(G).mensajes.some(x=>x.id===b.id),'dos avisos no bastan');m('',{accion:'avisar',id:b.id,quien:'persona-0003'});A(!s.get(G).mensajes.some(x=>x.id===b.id));
  const c=m('lo quita Carlos');s.hoja().find(x=>x[0]===c.id)[7]='x';s.pasa(61);A(!s.get(G).mensajes.some(x=>x.id===c.id));
  let u;for(let i=0;i<60;i++)u=m('mensaje '+i);A(/máximo/.test(u.error));let k=0;for(let i=0;i<400;i++){if(m('otro '+i,{quien:'persona-'+String(i).padStart(4,'0')}).ok)k++}A(k<300&&/demasiados/.test(m('más',{quien:'persona-9999'}).error));
  A(s.post({tipo:'error',asignatura:G,nota:'aviso normal'}).ok,'el buzón sigue igual');
  const z=crea(),D='pdf/gestion-empresas/tema-1.pdf',v=(si,quien=q,o={})=>z.post({tipo:'voto',asignatura:G,archivo:D,si,quien,...o});
  A.deepEqual(z.get(G).votos,{});A.equal(v(true).total,1);A.equal(v(true).total,1,'no cuenta dos veces');A.equal(v(true,'navegador-2').total,2);A.equal(z.get(G).votos[D],2);A.equal(v(false).total,1);A.equal(v(true).total,2);
  A(!v(true,q,{archivo:'pdf/calor-y-frio/x.pdf'}).ok);A(!v(true,q,{archivo:'=1+1'}).ok);A(!v(true,'x').ok);A.deepEqual(z.get('calor-y-frio').votos,{});let w;for(let i=0;i<90;i++)w=v(i%2===0);A(!w.ok,'tope por persona');
  console.log('Todo bien')}
