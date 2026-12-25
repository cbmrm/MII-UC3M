/**
 * Buzón de la web de apuntes. Guarda en una carpeta PRIVADA de tu Google Drive
 * lo que envían los compañeros. Solo escribe: no enseña ni borra nada.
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
  Logger.log('Listo. Carpeta creada: ' + carpeta_());
}

function doGet() {
  return responde_({ ok: true, mensaje: 'Buzón en marcha' });
}

function doPost(e) {
  const turno = LockService.getScriptLock();
  try {
    const d = JSON.parse(e.postData.contents);
    if (d.web) return responde_({ ok: true }); // campo trampa: lo rellenan los robots
    if (ASIGNATURAS.indexOf(d.asignatura) < 0) return falla_('Asignatura desconocida.');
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
