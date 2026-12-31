/**
 * Buzón y foro de la web de apuntes.
 * Buzón: guarda en una carpeta PRIVADA de tu Google Drive lo que envían los
 * compañeros. No enseña ni borra nada de eso.
 * Foro: guarda los mensajes en la hoja «Foro web MII» de esa misma carpeta y los
 * enseña en la web al momento. Para quitar un mensaje, borra su fila en la hoja o
 * escribe algo en la columna «oculto». Tarda como mucho un minuto en verse.
 * «Me ha servido»: guarda en la hoja «Valoraciones web MII» qué documentos marcan,
 * sin nombres. Para quitar una valoración, borra su fila.
 * Con el permiso drive.file (ver appsscript.json) solo alcanza los archivos que
 * ha creado este mismo script, no el resto de tu Drive.
 */
const CARPETA = 'Aportaciones web MII';
const MAX_MB = 15;
const MAX_AL_DIA = 40;
const ASIGNATURAS = [
  'ingenieria-estructural',
  'calor-y-frio',
  'maquinas-hidraulicas',
  'sistemas-electronicos',
  'procesos-quimicos',
  'gestion-empresas',
  'produccion-automatizada',
  'control-procesos',
  'sistemas-electricos',
  'construcciones',
  'motores-termicos',
  'transporte',
  'sistemas-informacion',
  'instalaciones-1',
  'instalaciones-2',
  'fuentes-energia',
  'ensayo-maquinas',
  'sistemas-logisticos',
  'fabricacion-integrada',
  'tfm',
];

/** Pulsa Ejecutar una vez con esta función para dar permiso y crear la carpeta. */
function preparar() {
  Logger.log('Listo. Carpeta: ' + carpeta_() + '. Hoja del foro: ' + hoja_());
  Logger.log('Mensajes en el foro: ' + filas_().length);
  Logger.log('Valoraciones: ' + filasVotos_().length + '. Hoja: ' + hojaVotos_());
}

function doGet(e) {
  const a = e && e.parameter && e.parameter.foro;
  if (!a) return responde_({ ok: true, mensaje: 'Buzón en marcha', foro: 1, votos: 1 });
  if (ASIGNATURAS.indexOf(a) < 0) return falla_('Asignatura desconocida.');
  try {
    return responde_({ ok: true, mensajes: lista_(a), votos: votos_(a) });
  } catch (x) {
    console.error(x);
    return falla_('No se ha podido leer el foro.');
  }
}

function doPost(e) {
  const turno = LockService.getScriptLock();
  try {
    const d = JSON.parse(e.postData.contents);
    if (d.web) return responde_({ ok: true }); // campo trampa: lo rellenan los robots
    if (ASIGNATURAS.indexOf(d.asignatura) < 0) return falla_('Asignatura desconocida.');
    if (d.tipo === 'foro') return foro_(d, turno);
    if (d.tipo === 'voto') return voto_(d, turno);
    const titulo = limpia_(d.titulo, 100), nota = String(d.nota || '').slice(0, 1500);
    let blob, tipo;
    if (d.tipo === 'documento') {
      const b64 = String(d.pdf || '');
      if (b64.length > MAX_MB * 1048576 * 1.4) return falla_('El archivo es demasiado grande.');
      if (b64.slice(0, 6) !== 'JVBERi') return falla_('El archivo no es un PDF.');
      if (!titulo) return falla_('Falta el título.');
      blob = Utilities.newBlob(Utilities.base64Decode(b64), 'application/pdf');
      tipo = 'DOCUMENTO';
    } else if (d.tipo === 'error') {
      if (!nota.trim()) return falla_('Falta la explicación.');
      blob = Utilities.newBlob('Dónde: ' + (d.titulo || 'página en general') + '\n\n' + nota, 'text/plain');
      tipo = 'ERROR';
    } else return falla_('Tipo desconocido.');

    turno.waitLock(20000);
    const hoy = Utilities.formatDate(new Date(), 'Europe/Madrid', 'yyyy-MM-dd');
    const p = PropertiesService.getScriptProperties();
    const n = p.getProperty('dia') === hoy ? Number(p.getProperty('cuenta')) : 0;
    if (n >= MAX_AL_DIA) return falla_('Hoy se han recibido demasiados envíos. Prueba mañana.');
    p.setProperties({ dia: hoy, cuenta: String(n + 1) });
    turno.releaseLock();

    const hora = Utilities.formatDate(new Date(), 'Europe/Madrid', 'HHmmss');
    blob.setName([hoy + ' ' + hora, tipo, d.asignatura, titulo || 'aviso'].join(' - ') + (tipo === 'ERROR' ? '.txt' : '.pdf'));
    Drive.Files.create({ name: blob.getName(), parents: [carpeta_()], description: tipo === 'DOCUMENTO' ? nota : '' }, blob);
    return responde_({ ok: true });
  } catch (x) {
    console.error(x);
    return falla_('Error al guardar. Prueba otra vez.');
  } finally {
    if (turno.hasLock()) turno.releaseLock();
  }
}

function carpeta_() {
  const p = PropertiesService.getScriptProperties(), id = p.getProperty('carpeta');
  if (id) return id;
  const c = Drive.Files.create({ name: CARPETA, mimeType: 'application/vnd.google-apps.folder' });
  p.setProperty('carpeta', c.id);
  return c.id;
}
function limpia_(t, n) { return String(t || '').replace(/[\\/:*?"<>|\x00-\x1f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n); }
function falla_(m) { return responde_({ ok: false, error: m }); }
function responde_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

// ---------- Foro ----------
const HOJA = 'Foro web MII';
const COLUMNAS = ['id', 'fecha', 'asignatura', 'responde a', 'nombre', 'mensaje', 'avisos', 'oculto', 'clave'];
const MAX_TEXTO = 1500;
const MAX_FORO_DIA = 300; // entre todos
const MAX_FORO_MINUTO = 12; // entre todos
const MAX_POR_PERSONA_DIA = 40; // por navegador
const AVISOS_PARA_OCULTAR = 3;
const INSULTOS = ('hijo de puta,hija de puta,hijos de puta,hijo puta,hijoputa,hijueputa,hdp,puta,putas,zorra,zorras,guarra,guarro,gilipollas,' +
  'gilipolla,cabron,cabrona,cabrones,subnormal,subnormales,mongolo,mongola,mongolos,retrasado mental,retrasada mental,maricon,maricones,marica,' +
  'bollera,imbecil,imbeciles,idiota,idiotas,comemierda,soplapollas,tontopolla,malnacido,malnacida,muerete,matate,sudaca,moro de mierda,negro de mierda').split(',');

function foro_(d, turno) {
  const cache = CacheService.getScriptCache(), quien = String(d.quien || '').replace(/[^\w-]/g, '').slice(0, 40);
  if (quien.length < 8) return falla_('Recarga la página y prueba otra vez.');

  if (d.accion === 'avisar' || d.accion === 'borrar') {
    turno.waitLock(20000);
    const f = filas_(), k = f.findIndex(function (x) { return x[0] === d.id; });
    if (k < 0) return falla_('Ese mensaje ya no está.');
    const fila = f[k];
    if (d.accion === 'borrar') {
      if (!fila[8] || fila[8] !== resumen_(quien + fila[0])) return falla_('Solo puede borrarlo quien lo escribió, desde el mismo navegador.');
      fila[4] = ''; fila[5] = ''; fila[7] = 'borrado por su autor';
    } else {
      const ya = 'av' + resumen_(quien + d.id);
      if (cache.get(ya)) return responde_({ ok: true });
      cache.put(ya, '1', 21600);
      fila[6] = Number(fila[6] || 0) + 1;
      if (fila[6] >= AVISOS_PARA_OCULTAR && !fila[7]) fila[7] = 'por avisos';
    }
    Sheets.Spreadsheets.Values.update({ values: [fila] }, hoja_(), 'A' + (k + 2) + ':I' + (k + 2), { valueInputOption: 'RAW' });
    cache.remove('foro-' + fila[2]);
    return responde_({ ok: true });
  }

  const texto = String(d.texto || '').replace(/\r/g, '').replace(/[\x00-\x08\x0b-\x1f\u200b-\u200f\u202a-\u202e\u2060-\u2069]/g, '').replace(/\n{3,}/g, '\n\n').trim();
  const nombre = String(d.nombre || '').replace(/[\x00-\x1f\u200b-\u200f\u202a-\u202e\u2060-\u2069]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 40);
  if (texto.length < 2) return falla_('Escribe un mensaje.');
  if (texto.length > MAX_TEXTO) return falla_('El mensaje es demasiado largo. Caben ' + MAX_TEXTO + ' letras.');
  const pega = pega_(nombre + '\n' + texto);
  if (pega) return falla_(pega);

  turno.waitLock(20000);
  const ahora = new Date(), dia = Utilities.formatDate(ahora, 'Europe/Madrid', 'yyyy-MM-dd'), p = PropertiesService.getScriptProperties();
  const n = p.getProperty('foroDia') === dia ? Number(p.getProperty('foroCuenta')) : 0;
  if (n >= MAX_FORO_DIA) return falla_('Hoy se han escrito demasiados mensajes. Prueba mañana.');
  const kMin = 'min' + Math.floor(ahora.getTime() / 60000), kYo = 'yo' + dia + quien, kUlt = 'ult' + quien;
  const enMinuto = Number(cache.get(kMin) || 0), mios = Number(cache.get(kYo) || 0);
  if (enMinuto >= MAX_FORO_MINUTO || cache.get(kUlt)) return falla_('Vas muy rápido. Espera un momento y prueba otra vez.');
  if (mios >= MAX_POR_PERSONA_DIA) return falla_('Has llegado al máximo de mensajes de hoy.');

  const f = filas_(), hilo = String(d.hilo || '');
  if (hilo && !f.some(function (x) { return x[0] === hilo && x[2] === d.asignatura && !x[3] && (!x[7] || x[7] === 'borrado por su autor'); })) return falla_('Ese mensaje ya no está.');
  if (f.slice(-30).some(function (x) { return x[2] === d.asignatura && x[3] === hilo && x[5] === texto && !x[7]; })) return falla_('Ese mensaje ya está publicado.');

  const id = Utilities.getUuid().slice(0, 13);
  // RAW: la hoja lo guarda como texto, nunca como fórmula.
  Sheets.Spreadsheets.Values.append({ values: [[id, ahora.toISOString(), d.asignatura, hilo, nombre, texto, 0, '', resumen_(quien + id)]] }, hoja_(), 'A:I', { valueInputOption: 'RAW', insertDataOption: 'INSERT_ROWS' });
  p.setProperties({ foroDia: dia, foroCuenta: String(n + 1) });
  cache.put(kMin, String(enMinuto + 1), 90);
  cache.put(kYo, String(mios + 1), 21600);
  cache.put(kUlt, '1', 8);
  cache.remove('foro-' + d.asignatura);
  return responde_({ ok: true, id: id });
}

/** Mensajes visibles de una asignatura, sin la clave. Se guardan un minuto para no leer la hoja en cada visita. */
function lista_(a) {
  const cache = CacheService.getScriptCache(), g = cache.get('foro-' + a);
  if (g) return JSON.parse(g);
  const f = filas_().filter(function (x) { return x[2] === a; });
  const conRespuesta = {};
  f.forEach(function (x) { if (x[3] && !x[7]) conRespuesta[x[3]] = true; });
  const l = f.filter(function (x) { return !x[7] || (!x[3] && conRespuesta[x[0]]); }).slice(-400).map(function (x) {
    return x[7] ? { id: x[0], fecha: x[1], hilo: '', quitado: true } : { id: x[0], fecha: x[1], hilo: x[3] || '', nombre: x[4] || '', texto: x[5] || '' };
  });
  const j = JSON.stringify(l);
  if (Utilities.newBlob(j).getBytes().length < 95000) cache.put('foro-' + a, j, 60);
  return l;
}

/** Devuelve por qué no se puede publicar un texto, o ''. Es un filtro sencillo: no lo pilla todo. */
function pega_(t) {
  if (/[^\s@]+@[^\s@]+\.[a-z]{2,}/i.test(t)) return 'No pongas correos: el foro es público.';
  if (/(^|\D)100[2-6]\d{5}(?!\d)/.test(t)) return 'Hay un número que parece un NIA. Quítalo, el foro es público.';
  if (/(^|[^\d.,])(\+34[ .-]?)?[67]\d{2}[ .-]?\d{3}[ .-]?(?!000)\d{3}(?![\d.,]?\d)/.test(t)) return 'Hay un número que parece un teléfono. Quítalo, el foro es público.';
  if (/(^|\D)\d{8}[ -]?[A-HJ-NP-TV-Z](?![a-z0-9])/.test(t)) return 'Hay un número que parece un DNI. Quítalo, el foro es público.';
  const l = ' ' + t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim() + ' ';
  if (INSULTOS.some(function (i) { return l.indexOf(' ' + i + ' ') >= 0; })) return 'Quita los insultos y vuelve a enviarlo.';
  return '';
}

function hoja_() {
  const p = PropertiesService.getScriptProperties(), id = p.getProperty('hoja');
  if (id) return id;
  const c = Drive.Files.create({ name: HOJA, mimeType: 'application/vnd.google-apps.spreadsheet', parents: [carpeta_()] });
  Sheets.Spreadsheets.Values.update({ values: [COLUMNAS] }, c.id, 'A1:I1', { valueInputOption: 'RAW' });
  p.setProperty('hoja', c.id);
  return c.id;
}
function filas_() {
  const v = Sheets.Spreadsheets.Values.get(hoja_(), 'A2:I', { valueRenderOption: 'UNFORMATTED_VALUE' }).values || [];
  return v.map(function (x) { const y = x.map(function (c) { return c === null || c === undefined ? '' : c; }); while (y.length < 9) y.push(''); return y; });
}
function resumen_(t) {
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, t).slice(0, 12).map(function (b) { return ('0' + (b & 255).toString(16)).slice(-2); }).join('');
}

// ---------- «Me ha servido» ----------
const HOJA_VOTOS = 'Valoraciones web MII';
const MAX_VOTOS_DIA = 600; // entre todos
const MAX_VOTOS_PERSONA_DIA = 80; // por navegador

function voto_(d, turno) {
  const quien = String(d.quien || '').replace(/[^\w-]/g, '').slice(0, 40), archivo = String(d.archivo || '');
  if (quien.length < 8) return falla_('Recarga la página y prueba otra vez.');
  if (archivo.length > 160 || !/^pdf\/[\w.\/-]+\.pdf$/.test(archivo) || archivo.indexOf('pdf/' + d.asignatura + '/') !== 0) return falla_('Documento desconocido.');
  turno.waitLock(20000);
  const cache = CacheService.getScriptCache(), ahora = new Date(), dia = Utilities.formatDate(ahora, 'Europe/Madrid', 'yyyy-MM-dd');
  const p = PropertiesService.getScriptProperties(), n = p.getProperty('votosDia') === dia ? Number(p.getProperty('votosCuenta')) : 0;
  const kYo = 'vo' + dia + quien, mios = Number(cache.get(kYo) || 0);
  if (n >= MAX_VOTOS_DIA || mios >= MAX_VOTOS_PERSONA_DIA) return falla_('Hoy ya hay demasiadas valoraciones. Prueba mañana.');
  const clave = resumen_(quien + archivo), f = filasVotos_(), k = f.findIndex(function (x) { return x[2] === archivo && x[3] === clave; });
  const fila = [ahora.toISOString(), d.asignatura, archivo, clave, d.si ? 'sí' : 'no'];
  if (k >= 0) {
    Sheets.Spreadsheets.Values.update({ values: [fila] }, hojaVotos_(), 'A' + (k + 2) + ':E' + (k + 2), { valueInputOption: 'RAW' });
    f[k] = fila;
  } else if (d.si) {
    Sheets.Spreadsheets.Values.append({ values: [fila] }, hojaVotos_(), 'A:E', { valueInputOption: 'RAW', insertDataOption: 'INSERT_ROWS' });
    f.push(fila);
  }
  p.setProperties({ votosDia: dia, votosCuenta: String(n + 1) });
  cache.put(kYo, String(mios + 1), 21600);
  cache.remove('votos-' + d.asignatura);
  return responde_({ ok: true, total: cuentaVotos_(f, d.asignatura)[archivo] || 0 });
}
function cuentaVotos_(f, a) {
  const n = {};
  f.forEach(function (x) { if (x[1] === a && x[4] === 'sí') n[x[2]] = (n[x[2]] || 0) + 1; });
  return n;
}
/** Cuántas personas han marcado cada documento. Si falla, el foro tiene que seguir funcionando. */
function votos_(a) {
  try {
    // Sin hoja todavía no hay valoraciones: la crea la primera, con el turno cogido.
    if (!PropertiesService.getScriptProperties().getProperty('hojaVotos')) return {};
    const cache = CacheService.getScriptCache(), g = cache.get('votos-' + a);
    if (g) return JSON.parse(g);
    const n = cuentaVotos_(filasVotos_(), a);
    cache.put('votos-' + a, JSON.stringify(n), 300);
    return n;
  } catch (x) { console.error(x); return {}; }
}
function hojaVotos_() {
  const p = PropertiesService.getScriptProperties(), id = p.getProperty('hojaVotos');
  if (id) return id;
  const c = Drive.Files.create({ name: HOJA_VOTOS, mimeType: 'application/vnd.google-apps.spreadsheet', parents: [carpeta_()] });
  Sheets.Spreadsheets.Values.update({ values: [['fecha', 'asignatura', 'documento', 'clave', 'le ha servido']] }, c.id, 'A1:E1', { valueInputOption: 'RAW' });
  p.setProperty('hojaVotos', c.id);
  return c.id;
}
function filasVotos_() {
  const v = Sheets.Spreadsheets.Values.get(hojaVotos_(), 'A2:E', { valueRenderOption: 'UNFORMATTED_VALUE' }).values || [];
  return v.map(function (x) { const y = x.slice(); while (y.length < 5) y.push(''); return y; });
}
