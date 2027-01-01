"""Crea problemas.json: el índice del buscador por tipo de problema.

Cada línea de una tabla es:  título | tipos (separados por ;) | palabras para buscar | dónde está
En «dónde está», E es el enunciado, R el resuelto y M el método. Detrás va el archivo (sin pdf/ ni .pdf) y
la página, o «=» y el comienzo del título que hay que localizar. Se separan con ;
Si un título no aparece en el PDF, el programa se para y lo dice. Uso: python3 herramientas/problemas.py
Los tipos son una clasificación propia, no del profesorado.
"""
import json, re, sys, unicodedata
from functools import lru_cache
from pathlib import Path
import pymupdf

RAIZ = Path(__file__).resolve().parent.parent
# Tipo de problema y otras formas de llamarlo.
TIPOS = {
 'ingenieria-estructural': '''
Celosía isostática: articulada cercha equilibrio de nudos GH=0
Celosía con apoyo de más: articulada cercha hiperestática externa GHE redundante compatibilidad
Celosía con barra de más: articulada cercha hiperestática interna GHI cortar barra redundante compatibilidad
Celosía con temperatura: articulada cercha térmica dilatación calentamiento incremento
Celosía con carga repartida en barra: articulada cercha distribuida uniforme flector
Celosía simétrica: articulada cercha simetría media estructura
Asiento de apoyo o error de montaje: descenso defecto de fabricación longitud
Cable o tensor: tirante tracción
Pórtico o estructura traslacional: reticulada desplazamiento de nudos mecanismo
Reticulada intraslacional: pórtico giros de nudo descomposición en barras
Simetría y antimetría: simétrico antimétrico media estructura
Reticulada por compatibilidad: método de las fuerzas Mohr Navier Bresse
Reticulada por descomposición en barras: giros formulario equilibrio del nudo
Arco: curvo semicircular
Rótula interna: articulación intermedia
Reticulada con temperatura: térmica dilatación gradiente térmico
Viga continua: varios vanos
Viento: carga horizontal
Matricial, celosía: cálculo matricial matriz de rigidez cercha articulada
Matricial, pórtico o viga: cálculo matricial matriz de rigidez reticulada
Matricial con temperatura: cálculo matricial carga térmica vector de cargas
Matricial con muelle o cable: cálculo matricial resorte rigidez''',
 'calor-y-frio': '''
Rendimiento de caldera: combustión humos pérdidas PCI eficiencia
Combustión y consumo de combustible: exceso de aire estequiometría metano propano gasoil biomasa hidrógeno
Condensación ácida o rocío de humos: temperatura de rocío condensación
Bomba de calor frente a caldera: COP aerotermia hibridación híbrida comparación ahorro
Costes y emisiones de CO2: ahorro económico precio electricidad gas
Ciclo de refrigeración simple: compresión mecánica compresor diagrama p-h COP frío amoniaco
Doble compresión con cámara flash: etapas R-134a
Ciclo en cascada: dos refrigerantes CO2 NH3
Máquina de absorción: COP vapor
Área de intercambiador: LMTD F factor de corrección UA dimensionar superficie
Temperaturas de salida (P-NTU): eficiencia épsilon NTU iterar
Selección de intercambiador por coste: tipo carcasa tubos placas doble tubo tabla libras
Ensuciamiento: resistencia de suciedad limpio sucio caldera envejecida
Condensador o evaporador por zonas: placas desrecalentamiento sobrecalentamiento
Torre húmeda: torre de refrigeración psicrométrico agua evaporada tiro inducido
Agua de reposición y purga: torre carbonatos concentración
Aerocondensador: aire seco condensador ventilador
Torre híbrida: penacho seca húmeda
Cargas térmicas: climatización transmisión ventilación radiación ocupación sensible latente muro techo oficina
Ventilador y bomba: potencia pérdida de presión consumo
Recuperador de calor: aguas grises
Central termosolar: ciclo de potencia aceite vapor''',
 'maquinas-hidraulicas': '''
Bomba centrífuga: rodete radial
Bomba axial: hélice
Bomba mixta: semiaxial entrada axial salida radial
Turbina Francis: rodete radial distribuidor
Turbina axial, Kaplan o bulbo: hélice
Turbina reversible o bomba-turbina: bombeo central La Muela Bajina
Turbina centrípeta: radial entrada
Triángulos de velocidades y Euler: altura ideal teórica Hz ángulo álabe rodete
Grado de reacción: sigma
Pérdidas y rendimientos: hidráulico volumétrico mecánico potencia fricción choque
Curva característica H(Q): altura caudal variable parábola
Punto de funcionamiento en instalación: tubería curva de la instalación depósitos
Curvas de turbinas y velocidad específica: colina apertura
Semejanza y diseño a escala: modelo adimensional diámetro Cordier Ds velocidad específica
Cambio de velocidad de giro: rpm variador regulación semejanza rendimiento máximo
Cavitación: NPSH aspiración Thoma altura disponible necesaria presión de vapor
Bombas en serie o en paralelo: acoplamiento asociación dos bombas
Llenado o vaciado de depósito: tiempo energía nivel tanque
Instalación con ramales: bifurcación by-pass bypass nudo''',
 'procesos-quimicos': '''
Cambio de unidades: conversión sistema imperial gas ideal
Análisis dimensional: Rayleigh números adimensionales unidades homogeneidad
Diagrama de proceso: bloques corrientes reciclo purga línea principal
Balance de materia sin reacción: mezcla separación caudal composición
Evaporador o secador (balance): concentrar secar humedad zumo azúcar
Balance con recirculación o purga: reciclo bypass derivación
Balance con reacción química: conversión rendimiento selectividad estequiometría
Combustión y exceso de aire: gases Orsat metano biogás
Equilibrio líquido-vapor: Raoult ideal ebullición rocío presión de vapor
Destilación McCabe-Thiele: rectificación platos etapas reflujo columna benceno tolueno
Destilación por arrastre de vapor: xileno
Aire húmedo y secado: psicrometría humedad rocío horno
Absorción de gases: lavado torre contracorriente amoniaco ácido sulfúrico
Extracción líquido-líquido: disolvente reparto etapas
Intercambio iónico y adsorción: resina ablandamiento lecho carbón activo
Cristalización: solubilidad saturación enfriamiento cristales sal
Evaporación a vacío: melaza calor
Diagrama de fases sólido-líquido: eutéctico
Orden de reacción y constante k: cinética tabla de datos concentración tiempo velocidad inicial método integral
Arrhenius y energía de activación: temperatura Ea factor de frecuencia
Mecanismo de reacción: etapa lenta intermedios
Catálisis: catalizador heterogénea sólido
Reactor discontinuo (RDMP): batch tanque agitado tiempo de reacción ciclo
Reactor continuo de mezcla (RCMP): CSTR tanque agitado volumen
Reactores en serie o cascada: varios tanques
Reactor de flujo pistón (RFP): PFR tubular longitud
Elegir el reactor (selectividad): reacciones en serie paralelo competitivas esquema temperatura''',
 'sistemas-electronicos': '''
GPIO por registros: DDR PORT PIN Arduino ATmega puertos entrada salida
Interrupciones: INT0 PCINT EICRA prioridad flanco
Temporizadores: timer1 timer prescaler CTC PWM
Conversor A/D: ADC resolución analogRead bits cuantificación
Diagrama de flujo: programa lazo principal
Filtros con operacionales: paso bajo paso alto frecuencia de corte amplificador
Espectro en frecuencia: armónicos ruido
Sensor: sensibilidad y offset: linealidad recta de calibración PT1000
Saturación y ganancia: rango de salida amplificador
Filtros digitales: FIR IIR ecuación en diferencias bilineal
Puente de Wheatstone y galgas: deformación
Amplificador de instrumentación: diferencial''',
}
A2, E2 = 'ingenieria-estructural/tema2-apuntes', 'ingenieria-estructural/tema2-enunciados'
A3, E3 = 'ingenieria-estructural/tema3-apuntes', 'ingenieria-estructural/tema3-enunciados'
A4, E4 = 'ingenieria-estructural/tema4-problemas', 'ingenieria-estructural/tema4-enunciados'
FIL = 'ingenieria-estructural/tema1-apuntes'

def par(e, r, inicio): return f'E {e} ={inicio} ; R {r} ={inicio}'

EXT, INT, ISO = 'Celosía con apoyo de más', 'Celosía con barra de más', 'Celosía isostática'
CT, CQ, CS, AS, CAB = 'Celosía con temperatura', 'Celosía con carga repartida en barra', 'Celosía simétrica', 'Asiento de apoyo o error de montaje', 'Cable o tensor'
TR, IN, SI, CO, DE, AR, RO, RT, VC, VI = 'Pórtico o estructura traslacional', 'Reticulada intraslacional', 'Simetría y antimetría', 'Reticulada por compatibilidad', 'Reticulada por descomposición en barras', 'Arco', 'Rótula interna', 'Reticulada con temperatura', 'Viga continua', 'Viento'
MC, MP, MT, MM = 'Matricial, celosía', 'Matricial, pórtico o viga', 'Matricial con temperatura', 'Matricial con muelle o cable'
P = {k: [] for k in TIPOS}

def pon(asig, titulo, tipos, palabras, donde): P[asig].append((titulo, tipos, palabras, donde))

# ---------- Ingeniería Estructural ----------
est = 'ingenieria-estructural'
pon(est, 'Contar el grado de hiperestatismo', [], 'GH GHE GHI isostática', f'M {FIL} 2')
pon(est, 'Simetría, antimetría, cables y superposición', [SI, CAB], '', f'M {FIL} 3')
pon(est, 'Mohr: giros y desplazamientos', [CO], 'áreas momentos flectores Navier Bresse', f'M {FIL} 4')
pon(est, 'Desplazamientos por temperatura', [RT], 'gradiente alargamiento giro', f'M {FIL} 5')
pon(est, 'Boletín del tema 1: problemas resueltos a mano', [CO], 'Mohr reacciones flectores movimientos', f'R {FIL} 6')
pon(est, 'Articuladas: método paso a paso', [EXT, INT], 'compatibilidad trabajo virtual tabla', f'M {A2} 2')
pon(est, 'Reticuladas: hoja de decisión y fórmulas', [CO, DE, SI], 'formulario áreas centros de gravedad', f'M {A3} 1')
pon(est, 'Estructuras traslacionales con el desplazamiento a', [TR, DE], 'método ejemplo pórtico simple', f'M {A3} 5')
pon(est, 'Guía de cálculo matricial', [MC, MP, MT], 'ensamblar matriz condiciones de contorno', 'M ingenieria-estructural/tema4-resumen 1')
for n, t, tp, w in [
  (1, 'dos triángulos con carga central', [EXT, CS], 'tipo'), (2, 'celosía de barras de 5 m', [ISO], ''),
  (3, 'cuadro con diagonales y voladizos', [EXT, CT], 'hiperestatismo axil'), (4, 'dos torres, cargas y temperatura', [EXT, CT], ''),
  (5, 'dos cuadros con diagonales', [EXT, INT, CS], ''), (6, 'triángulos equiláteros con carga repartida y temperatura', [EXT, CQ, CT], ''),
  (7, 'hexágono con doble simetría', [EXT, INT, CS, CQ, CT], ''), (8, 'barra fabricada más larga', [INT, AS], 'error de fabricación'),
  (9, 'apoyo central que desciende', [EXT, AS, CS], ''), (10, 'cuatro barras a un nudo', [EXT, CS], 'aspa rigidez distinta'),
  (11, 'carga y momento en barras', [ISO, CT], 'momento en el punto medio flector'), (12, 'carga repartida horizontal y temperatura', [EXT, CQ, CT], ''),
  (13, 'cargas laterales y temperatura', [EXT, INT, CQ, CT], ''), (14, 'cable vertical con tensor', [EXT, CAB, CQ], 'acortar cable'),
  (15, 'tensor que anula una reacción', [EXT, CAB, CQ], ''), (16, 'cargas máximas admisibles', [EXT, CQ], 'dimensionar valores máximos'),
  (17, 'cable flojo o tenso y temperatura', [ISO, CAB, CQ, CT], 'tipo examen'), (18, 'soporte publicitario con viento', [EXT, CQ, CT, VI], ''),
  (19, 'biblioteca de Carabanchel', [EXT, CQ, CT], 'incendio desplazamiento admisible'), (20, 'cuadro con diagonal', [ISO, CQ, CT], '')]:
    pon(est, f'Problema 2.{n}: {t}', tp, w.replace('tipo', '') if n == 1 else w, par(E2, A2, f'Problema 2.{n}'))
pon(est, 'Examen de junio de 2025, ejercicio 1: articulada', [EXT, INT, CQ, CT], 'extraordinaria', par(E2, A2, 'Examen de junio de 2025'))
for n, t, tp, w in [
  (1, 'pórtico con dos buhardillas', [TR, SI, CO], ''), (2, 'pórtico con carga lateral', [TR, SI, CO, VI], 'pórtico simple biempotrado'),
  (4, 'dos anillos con momentos', [TR, SI, DE], 'hexágono cerrado'), (5, 'dos columnas unidas por una viga con rótula', [IN, RO, DE], ''),
  (6, 'semipórtico con arco y temperatura', [AR, RT, CO], ''), (7, 'pórtico simétrico con rótula en la clave', [IN, SI, RO, DE], 'dos aguas'),
  (9, 'pórtico y arco con temperatura', [IN, AR, RT, CO], ''), (10, 'rótula que une tres barras', [IN, RO, CO], ''),
  (11, 'viga continua con rótula', [VC, RO, CO], ''), (12, 'rótula en C, sin simetría', [TR, RO, CO], 'pórtico'),
  (13, 'cargas inclinadas y temperatura', [SI, RT, CO, DE], 'pórtico'), (14, 'rótula intermedia y gradiente térmico', [TR, RO, RT, SI, DE], ''),
  (15, 'dos rótulas y carga en una de ellas', [TR, RO, SI, CO], ''), (16, 'tres barras a un nudo y gradiente térmico', [IN, RT, DE], ''),
  (17, 'viga continua y barra articulada', [IN, VC, DE], ''), (18, 'pórtico con cable inextensible y viento', [IN, CAB, VI, DE], ''),
  (19, 'pórtico con cable elástico y apoyo deslizante', [TR, CAB, VI, CO], ''), (20, 'pórtico a dos aguas con viento', [IN, SI, VI, DE], 'antimetría'),
  (21, 'simetría con rótula en el eje', [IN, SI, RO, DE], '')]:
    pon(est, f'Problema 3.{n}: {t}', tp, w, par(E3, A3, f'Problema 3.{n}'))
pon(est, 'Problema 3.3: pórtico en Y con simetría', [IN, SI, DE], 'ejemplo 1', par(E3, A3, 'Ejemplo 1'))
pon(est, 'Problema 3.8: dos arcos con temperatura', [AR, RT, CO], 'ejemplo 2', par(E3, A3, 'Ejemplo 2'))
for l, t, tp in [('A', 'ordinario de enero de 2022, ejercicio 2: arco y pórtico', [AR, IN, DE, CO]), ('B', 'extraordinario de junio de 2022, ejercicio 2: temperatura', [IN, RT, DE]),
                 ('C', 'ordinario de enero de 2023, ejercicio 2: viga y columnas', [IN, SI, DE, VC]), ('D', 'extraordinario de junio de 2025, ejercicio 2: reticulada', [IN, SI, DE])]:
    pon(est, 'Examen ' + t, tp, '', par(E3, A3, f'Examen {l}'))
for n, t, tp, w in [
  (1, 'cercha con carga repartida, puntual y térmica', [MC, MT], ''), (2, 'cercha con temperatura en dos barras', [MC, MT], ''), (3, 'cercha con carga repartida', [MC], ''),
  (4, 'pórtico con carga antimétrica', [MP], 'antimetría'), (5, 'cercha simétrica de 11 barras', [MC], 'simetría'), (6, 'pórtico en V con muelle', [MP, MM], ''),
  (7, 'pórtico con vigas continuas y columnas', [MP], 'viga continua'), (8, 'viga biempotrada con triarticulada y cable', [MP, MM], ''), (9, 'pórtico quebrado', [MP], ''),
  (10, 'nudo rígido con cinco barras', [MP], ''), (11, 'cercha en rombo con momento en una barra', [MC], ''), (12, 'cercha en W con carga repartida y térmica', [MC, MT], ''),
  (13, 'marco con rótula intermedia', [MP], 'rótula'), (14, 'pórtico de dos barras', [MP], ''), (15, 'cercha hexagonal de 16 barras', [MC], ''), (16, 'cercha con cargas a media barra', [MC], ''),
  (17, 'cercha en abanico con temperatura', [MC, MT], ''), (18, 'cercha con deslizaderas y temperatura', [MC, MT], ''), (19, 'viga empotrada y guiada', [MP], '')]:
    pon(est, f'Problema 4.{n}: {t}', tp, w, par(E4, A4, f'Problema 4.{n}'))
for i, t, tp in [('Examen Extraordinario 2025', 'Examen extraordinario de 2025, ejercicio 3: cercha matricial', [MC]), ('Examen Ordinario 2021/22', 'Examen ordinario 2021/22, ejercicio 3: cercha matricial con temperatura', [MC, MT]),
                 ('Examen Extraordinario 2021/22', 'Examen extraordinario 2021/22, ejercicio 3: pórtico matricial', [MP]), ('Examen 23/06/2017', 'Examen de junio de 2017, problema 3: tres barras a un nudo', [MP])]:
    pon(est, t, tp, '', par(E4, A4, i))

# Finales completos: los ejercicios que no están ya arriba.
X = 'ingenieria-estructural/examen-'
for k, c, n, pe, t, tp, w in [
  ('2024-06', 'final de junio de 2024', 1, 1, 'suspensión de Fórmula 1', [INT], 'articulada coche'),
  ('2024-06', 'final de junio de 2024', 2, 2, 'trampolín', [IN, RT, DE], 'reticulada voladizo'),
  ('2024-06', 'final de junio de 2024', 3, 3, 'tres barras a un nudo, matricial', [MC, MT], ''),
  ('2023-01', 'final de enero de 2023', 1, 1, 'celosía con dos apoyos fijos', [EXT, CS, CQ, CT], 'articulada'),
  ('2023-01', 'final de enero de 2023', 3, 3, 'tres barras a un nudo, matricial', [MP], ''),
  ('2022-06', 'final de junio de 2022', 1, 1, 'celosía con carga repartida', [EXT, INT, CQ, CT], 'articulada'),
  ('2022-01', 'final de enero de 2022', 1, 1, 'puente articulado', [ISO, CS, CQ], 'método de las secciones'),
  ('2021-01', 'final de enero de 2021', 1, 1, 'celosía con cable', [EXT, CAB, CQ, CS], 'articulada tensor'),
  ('2021-01', 'final de enero de 2021', 2, 2, 'pórtico con columna', [IN, DE], 'reticulada'),
  ('2021-01', 'final de enero de 2021', 3, 3, 'triángulo por cálculo matricial', [MC, MT], 'momento carga horizontal'),
  ('sin-fecha', 'sin fecha', 1, 1, 'celosía con temperatura', [EXT, INT, CT], 'articulada'),
  ('sin-fecha', 'sin fecha', 2, 2, 'nudo de tres barras con temperatura', [IN, RT, DE], 'reticulada gradiente')]:
    pon(est, f'Examen {c}, ejercicio {n}: {t}', tp, w, f'E {X}{k}-enunciado {pe} ; R {X}{k}-resuelto =Ejercicio {n}.')

# ---------- Calor y Frío ----------
cal, C = 'calor-y-frio', 'calor-y-frio/'
RC, CC, RA, BC, CE, FS, FD, FC, AB, AI, NT, SE, EN, ZO, TH, AP, AE, HI, CA, VB, RE, TS = [l.split(':')[0] for l in TIPOS[cal].strip().split('\n')]
def ex(fecha, pe=1, pr=1): return f'E {C}examen-{fecha}-enunciado {pe} ; R {C}examen-{fecha}-resuelto {pr}'
def expl(doc, i): return f' ; R {C}{doc}-problemas ={i}'
pon(cal, 'Formulario de calderas, intercambiadores, frío y torres', [RC, AI, NT, FS, TH], 'fórmulas', f'M {C}calderas-problemas 1')
pon(cal, 'Cómo dibujar el diagrama p-h', [FS, FD, FC], 'presión entalpía', f'M {C}frio-problemas 7')
pon(cal, 'Cómo usar el diagrama psicrométrico', [TH, AE, HI], '', f'M {C}torres-problemas 8')
for t, tp, w, d in [
  ('Examen de junio de 2026: gasoil, bomba de calor y paneles PVT', [RC, CC, BC, CE], 'vivienda ACS calefacción', ex('2026-06') + expl('calderas', '2 Junio 2026')),
  ('Examen de junio de 2025: caldera de gas, bomba de calor e híbrida', [RC, CC, BC, CE], 'agua caliente sanitaria', ex('2025-06') + expl('calderas', '3 Junio 2025')),
  ('Examen de enero de 2024: aceite térmico, caldera y cascada', [RC, CC, FC, CE, SE], 'metano', ex('2024-01') + expl('calderas', '4 Enero 2024')),
  ('Examen de junio de 2023: amoniaco y torre húmeda', [FS, TH, VB, ZO, CE], 'R-717 coste del compresor', ex('2023-06') + expl('frio', '1 Junio 2023')),
  ('Junio de 2023: torre húmeda de tiro inducido', [TH, VB], 'ventilador bomba', f'E {C}torres-enunciados-sin-resolver =1 Junio 2023' + expl('torres', '1 Junio 2023')),
  ('Junio de 2023: condensador y evaporador de placas por zonas', [ZO, AI], 'amoniaco', f'E {C}intercambiadores-enunciados-sin-resolver =1 Junio 2023' + expl('intercambiadores', '1 Junio 2023')),
  ('Examen de enero de 2023: amoniaco, aerocondensador o torre', [FS, AE, TH, CE], 'temperatura de condensación', ex('2023-01') + expl('frio', '2 Enero 2023')),
  ('Enero de 2023: aerocondensador frente a torre', [AE, TH, CE, VB], 'costes de operación', f'E {C}torres-enunciados-sin-resolver =2 Enero 2023' + expl('torres', '2 Enero 2023')),
  ('Examen de enero de 2022: mezcla de hidrógeno y metano o bomba de calor', [RC, CC, BC, CE], 'R290 H2 CH4', ex('2022-01') + expl('calderas', '5 Enero 2022')),
  ('Examen de junio de 2021: bomba de calor R410A y caldera de gasoil', [RC, CC, BC, CE], 'vivienda aislada fotovoltaica', ex('2021-06') + expl('calderas', '6 Junio 2021')),
  ('Examen de enero de 2021: gimnasio con aguas grises', [RE, BC, RC, NT, CC], 'gas natural contracorriente', ex('2021-01') + expl('calderas', '7 Enero 2021')),
  ('Examen extraordinario 2019/20: biomasa y cascada', [RC, CC, EN, FC, BC, AI, CE], 'R134A R410A', ex('2020-06') + expl('calderas', '8 Extraordinaria')),
  ('Examen de enero de 2020: hotel rural, gasoil y propano', [RC, CC, BC, CE], 'hibridación', ex('2020-01') + expl('calderas', '9 Enero 2020')),
  ('Examen de junio de 2019, 1.1: cargas térmicas de una oficina', [CA], 'Cáceres techo muro', ex('2019-06')),
  ('Junio de 2019, 1.2: doble compresión y cámara flash', [FD], 'R-134a', f'E {C}frio-enunciados-sin-resolver =3 Junio 2019' + expl('frio', '3 Junio 2019')),
  ('Junio de 2019, 1.3: evaporador de flujo cruzado', [NT, AI, RA], 'número de tubos', f'E {C}intercambiadores-enunciados-sin-resolver =2 Junio 2019' + expl('intercambiadores', '2 Junio 2019')),
  ('Examen de junio de 2019, problema 2: caldera de gas o termo eléctrico', [RC, CC, CE], 'mix eléctrico', f'E {C}examen-2019-06-enunciado 4 ; R {C}examen-2019-06-resuelto 7' + expl('calderas', '10 Junio 2019')),
  ('Examen de enero de 2019: intercambiador humos-agua', [AI, RA, CC], 'caldera propano', ex('2019-01') + expl('calderas', '11 Enero 2019')),
  ('Examen de junio de 2018, parte 1: cargas térmicas de una vivienda', [CA], 'Jerez número de personas', ex('2018-06')),
  ('Examen de junio de 2018, parte 2: central termosolar', [TS, SE, CC, AI], 'evaporador caldera de apoyo', f'E {C}examen-2018-06-enunciado 3' + expl('calderas', '12 Junio 2018')),
  ('Examen de junio de 2017: generador de vapor y sobrecalentador', [AI, CC], 'gases de combustión etano', f'R {C}examen-2017-06-resuelto 1' + expl('calderas', '13 Junio 2017')),
  ('Examen del 30 de junio de 2014: calefacción de una oficina', [CA, SE, CC, RC], 'fueloil Jerez', ex('2014-06-30') + expl('calderas', '14 Junio 2014')),
  ('Examen del 24 de junio de 2014: cascada de CO2 y amoniaco', [FC, ZO, CE], 'supermercado cámara frigorífica', ex('2014-06-24') + expl('frio', '4 Junio 2014')),
  ('Junio de 2014: condensador de amoniaco por zonas', [ZO, AI], 'cascada', f'E {C}intercambiadores-enunciados-sin-resolver =3 Junio 2014' + expl('intercambiadores', '3 Junio 2014')),
  ('Examen de enero de 2014: absorción con caldera de propano', [AB, CC, RC, AP, SE, CA], 'nave industrial torre', ex('2014-01') + expl('calderas', '15 Enero 2014'))]:
    pon(cal, t, tp, w, d)
for n, t, tp in [(4, 'Boletín 1: carcasa y tubos, área limpia y sucia', [AI, EN]), (5, 'Boletín 2: límite de condensación ácida', [RA, CC]), (6, 'Boletín 3: temperaturas de salida con área dada', [NT]),
                 (7, 'Boletín 4: elegir el intercambiador por coste', [SE, AI]), (8, 'Boletín 5: número de carcasas y coste', [SE, AI])]:
    i = f'{n} Bolet'
    pon(cal, t, tp, 'agua aceite', f'E {C}intercambiadores-enunciados-sin-resolver ={i} ; R {C}intercambiadores-problemas ={i}')
pon(cal, 'Boletín 6: torre híbrida', [HI, TH, AP], 'reposición', f'E {C}torres-enunciados-sin-resolver =3 Bolet ; R {C}torres-problemas =3 Bolet')

# ---------- Máquinas Hidráulicas ----------
maq, MR, MCO = 'maquinas-hidraulicas', 'maquinas-hidraulicas/problemas-resueltos', 'maquinas-hidraulicas/coleccion-problemas-rodete'
BCE, BAX, BMI, TFR, TAX, TRE, TCE, EU, GR, PE, HQ, PF, CV, SE, NG, CA, SP, LL, RA = [l.split(':')[0] if not l.startswith('Curva car') else 'Curva característica H(Q)' for l in TIPOS[maq].strip().split('\n')]
pon(maq, 'Guía de fórmulas y enunciados', [EU, GR, PE, HQ], '', 'M maquinas-hidraulicas/guia-formulas-enunciados 1')
for n, t, tp, w, c in [
  (1, 'Ejemplo 3.9.1: bomba centrífuga', [BCE, EU], '', 0), (2, 'Ejemplo 3.9.2: turbina axial', [TAX, EU], '', 0), (3, 'Ejemplo 3.9.3: turbina Francis', [TFR, EU], '', 0),
  (4, 'Propuesto 1 del tema 3: bomba con geometría dada', [BCE, EU], '', 0), (5, 'Propuesto 2 del tema 3: bomba axial con estátor', [BAX, EU], 'difusor', 0),
  (6, 'Teoría: grado de reacción según el ángulo de salida', [GR, EU], 'beta', 0), (7, 'Propuesto 1 del tema 4: bomba centrífuga (UPC)', [BCE, EU, GR], '', 0),
  (8, 'Propuesto 3 del tema 4: bomba centrífuga (UNED)', [BCE, EU, PE], '', 0), (9, 'Propuesto 4 del tema 4: instalación y bomba (UNED)', [PF, BCE], '', 0),
  (10, 'Ejemplo 5.6.1: curvas de turbinas', [CV], '', 0), (11, 'Propuesto 1 del tema 5: turbinas del Talave', [CV], '', 0), (12, 'Propuesto 2 del tema 5: bomba-turbina de Bajina Basta', [TRE], '', 0),
  (13, 'Parcial de 2011: bomba centrífuga en una instalación', [BCE, PF, HQ], '', 0), (14, 'Parcial de 2017: bomba axial (Army Corps)', [BAX], '', 0), (15, 'Examen de junio de 2021: turbina Francis', [TFR, EU], '', 0),
  (16, 'Examen de noviembre de 2022 (v1): bomba centrífuga', [BCE, EU], 'giro', 1), (17, 'Examen de noviembre de 2022 (v2): bomba axial', [BAX, EU], '', 2), (18, 'Examen de enero de 2023: turbina reversible La Muela II', [TRE, EU, PE], '', 3),
  (19, 'Examen de junio de 2023: turbina axial de bulbo', [TAX, EU], '', 4), (20, 'Parcial de noviembre de 2023 (A): bomba con pérdidas', [BCE, PE, HQ, GR], 'choque', 5), (21, 'Examen de noviembre de 2023 (v2): turbina centrípeta', [TCE, EU], '', 6),
  (22, 'Parcial de noviembre de 2024: turbina Kaplan', [TAX, GR, PE, EU], '', 0), (23, 'Parcial de noviembre de 2025 (A): turbina Francis', [TFR, GR, HQ, PE], '', 0), (24, 'Parcial de noviembre de 2025 (B): bomba mixta', [BMI, GR, HQ, PE], '', 0)]:
    pon(maq, t, tp, w, f'R {MR} ={n}. ' + (f' ; R {MCO} =P{c}:' if c else ''))
for n, t, tp in [(1, 'turbina Francis', [TFR, EU]), (2, 'bomba mixta', [BMI, EU])]:
    pon(maq, f'Examen de práctica {n}: {t}', tp, 'no oficial', f'E maquinas-hidraulicas/examen-practica-{n}-enunciado 1 ; R maquinas-hidraulicas/examen-practica-{n}-resuelto 1')
for t, n, tit, tp, w in [
  (6, 1, 'Semejanza 6.1: doble caudal y doble velocidad', [SE, NG], ''), (6, 2, 'Semejanza 6.2: modelo a escala con aire (UNED)', [SE], ''), (6, 3, 'Semejanza 6.3: ¿trabaja en rendimiento máximo? (UNED)', [SE, PE, BCE], ''),
  (6, 4, 'Semejanza 6.4: diseño de una bomba a partir de un modelo', [SE, HQ, BMI], ''), (6, 5, 'Semejanza 6.5: bomba multietapa', [SE, SP, BCE], 'rodetes'), (6, 6, 'Semejanza 6.6: velocidad para rendimiento máximo', [NG, PF], ''),
  (7, 1, 'Cavitación 7.1: bomba con agua a 60 °C', [CA, SE], 'Cordier'), (7, 2, 'Cavitación 7.2: turbina sobre el desagüe', [CA], 'altura límite'), (7, 3, 'Cavitación 7.3: caudal máximo y válvula (UNED)', [CA, PF, NG], ''), (7, 4, 'Cavitación 7.4: depósito que se vacía', [CA, LL], 'pozo'),
  (8, 1, 'Instalaciones 8.1: llenar un depósito, tiempo y energía', [LL, PF, NG], ''), (8, 2, 'Instalaciones 8.2: bomba con válvula de by-pass', [RA, PF, CA, NG], ''), (8, 3, 'Instalaciones 8.3: dos bombas en paralelo (UNED)', [SP, NG], ''), (8, 4, 'Instalaciones 8.4: tres bombas en serie (UNED)', [SP, NG], '')]:
    pon(maq, tit, tp, w, f'R maquinas-hidraulicas/tema{t}-apuntes ={t}.{n}. ')
for n, tit, tp, w in [
  (1, 'Final de enero de 2025, parte 2: central de bombeo', [PF, SP, NG, CA, LL, SE], 'embalse turbina'), (2, 'Final de enero de 2024, parte 2: circuito de refrigeración', [PF, NG, SP, LL, CA], 'circuito cerrado'),
  (3, 'Final de enero de 2023, parte 2: filtrado de salmuera', [PF, NG, SP, RA], 'sales filtro'), (4, 'Final de junio de 2022, parte 2: agua de un lago a un pueblo', [PF, NG, RA], 'gravedad'),
  (5, 'Final de enero de 2022, parte 2: flyboard', [PF, NG, SP, CA], 'moto de agua'), (6, 'Final de enero de 2020 (adaptado), parte 2: dos tanques', [PF, LL, NG, CA, RA], 'vaciado simultáneo')]:
    fin = 'maquinas-hidraulicas/final-' + ['2025-01', '2024-01', '2023-01', '2022-06', '2022-01', '2020-01'][n - 1] + '-parte2-'
    pon(maq, tit, tp, w, f'E {fin}enunciado 1 ; R {fin}resuelto 1')
pon(maq, 'Práctica de laboratorio: curvas de una bomba centrífuga', [SE, HQ, PE, BCE], 'ensayo', 'M maquinas-hidraulicas/practica1-guia 1')

# ---------- Procesos Químicos ----------
pro, Q = 'procesos-quimicos', 'procesos-quimicos/tema'
UN, AD, DI, BM, EV, RP, BR, CB, ELV, MCT, AV, AH, ABS, EX, II, CR, EVA, DF, OK, ARR, MEC, CAT, RD, RM, RS, RF, SEL = [l.split(':')[0] for l in TIPOS[pro].strip().split('\n')]
for n, t, tp in [
  (1, 'gas ideal en unidades del SI', [UN]), (2, 'constante de Boltzmann en sistema imperial', [UN]), (3, 'gravedad en pies y minutos', [UN]), (4, 'unidades de G', [AD]), (5, 'tiempo de decantación', [AD, UN]),
  (6, 'constantes de van der Waals', [AD]), (7, 'velocidad de caída libre', [AD]), (8, 'pérdida de presión en una tubería', [AD]), (9, 'número de Fourier', [AD]), (10, 'sulfato potásico', [DI]), (11, 'monoclorodecano', [DI]),
  (12, 'cloro por electrólisis', [DI]), (13, 'leer un diagrama', [DI]), (14, 'producción del compuesto B', [DI])]:
    pon(pro, f'Problema 1.{n}: {t}', tp, '', par(Q + '1-enunciados', Q + '1-problemas', f'P.1.{n}'))
for n, t, tp in [
  (1, 'separador de ácido acético', [BM]), (2, 'evaporación y cristalización de KNO3', [BM, EV]), (3, 'tres evaporadores para azúcar', [BM, EV]), (4, 'zumo de naranja con derivación', [BM, EV, RP]), (5, 'centrífuga y secado', [BM, EV]),
  (6, 'cristales de KNO3 con recirculación', [BM, RP, EV]), (7, 'dos secadores y un separador', [BM, EV]), (8, 'concentrado de naranja', [BM, EV, RP]), (9, 'evaporadores en serie', [BM, EV]), (10, 'depuración enzimática', [BR]),
  (11, 'gas natural: exceso de aire', [CB]), (12, 'biogás con exceso de aire', [CB]), (13, 'biogás: análisis de humos', [CB]), (14, 'gas residual con CS2', [CB, BR]), (15, 'bifenilo a partir de tolueno', [BR, RP]), (16, 'bifenilo: segunda parte', [BR, RP]),
  (17, 'acrilonitrilo', [BR]), (18, 'secuencia de reacciones con rendimientos', [BR])]:
    pon(pro, f'Problema 2.{n}: {t}', tp, '', par(Q + '2-enunciados', Q + '2-problemas', f'P.2.{n}'))
for n, t, tp in [
  (1, 'mezcla ideal de acetona y tolueno', [ELV]), (2, 'diagrama de benceno y tolueno', [ELV]), (3, 'temperatura de rocío', [AH, ELV]), (4, 'columna con reflujo', [MCT]), (5, 'xileno y ácido acético', [AV]), (6, 'benceno y tolueno al 50 %', [MCT]),
  (7, 'benceno y tolueno en columna de relleno', [MCT]), (8, 'propanona y etanol', [MCT]), (9, 'agua y amoniaco', [MCT]), (10, 'metanol y agua', [MCT]), (11, 'columna de 6 etapas', [MCT]), (12, 'aire húmedo: agua añadida', [AH]),
  (13, 'secar aire con ácido sulfúrico', [ABS, AH]), (14, 'extracción con disolvente', [EX]), (15, 'ablandamiento de aguas', [II]), (16, 'recuperar níquel con resina', [II]), (17, 'dicromato potásico', [CR]), (18, 'nitrato sódico', [CR]), (19, 'cristalizador en continuo', [CR]),
  (20, 'nitrato potásico enfriado con aire', [CR]), (21, 'nitrato de bario', [CR]), (22, 'melaza a vacío', [EVA]), (23, 'interpretar un diagrama de fases', [DF]), (24, 'absorber amoniaco', [ABS]), (25, 'horno de pintura en polvo', [AH]), (26, 'eliminar H2S de un gas', [ABS, II]),
  (27, 'secar aire en torre de absorción', [ABS, AH]), (28, 'recuperar acetona del aire', [ABS])]:
    pon(pro, f'Problema 3.{n}: {t}', tp, '', par(Q + '3-enunciados', Q + '3-problemas', f'3.{n}$'))
for i, t, tp in [
  ('E1.1', 'Parcial 2023, problema 2: dimensiones de una constante', [AD]), ('E1.2', 'Ordinario 2024, problema 1: coeficiente de arrastre', [AD]), ('E1.3', 'Número de potencia de un agitador', [AD]), ('E1.4', 'Examen 2024/25, problema 1: fuerza de arrastre (Stokes)', [AD]),
  ('E2.1', 'Parcial 2023, problema 1: acetonitrilo con reciclo y purga', [BR, RP]), ('E2.2', 'Parcial 2023/24, problema 3: dos columnas en serie', [BM]), ('E2.3', 'Ordinario 2024, problema 2: caldera de gas natural', [CB]), ('E2.4', 'NaCl en agua: concentraciones', [BM]),
  ('E2.5', 'Parcial 2017/18 A, problema 1: aceite de oliva', [BM]), ('E2.6', 'Parcial 2017/18 B, problema 1: absorción y rectificación en serie', [BM]), ('E2.7', 'Parcial 2017/18 C, problema 1: síntesis de amoniaco', [BR]), ('E2.8', 'Parcial 2017/18 D, problema 1: ósmosis inversa', [BM]),
  ('E2.9', 'Control 2018/19 A, problema 3: evaporador y cristalizador con reciclo', [BM, EV, RP]), ('E2.10', 'Control 2018/19 B, problema 3: caliza con ácido sulfúrico', [BR]),
  ('E3.1', 'Ordinario 2024, problema 3: CS2 y CCl4', [MCT]), ('E3.2', 'Final 2023/24, problema 3: CS2 y CCl4, otra versión', [MCT]), ('E3.3', 'Parcial 2023/24, problema 4: benceno y tolueno', [MCT]), ('E3.4', 'Examen 2024/25, problema 6: hexano', [MCT]),
  ('E3.5', 'Parcial 2017/18 A, problema 2: propanona y agua', [MCT]), ('E3.6', 'Parcial 2017/18 B, problema 2: columna de relleno', [MCT]), ('E3.7', 'Parcial 2017/18 C, problema 2: acetato de etilo', [MCT]), ('E3.8', 'Parcial 2017/18 D, problema 2: etanol y agua', [MCT]),
  ('E3.9', 'Control 2018/19 A, problema 2: benceno y tolueno en masa', [MCT]), ('E3.10', 'Control 2018/19 B, problema 2: secar aire y cristalizar', [ABS, AH, CR])]:
    pon(pro, t, tp, 'examen', par(Q + i[1] + '-enunciados', Q + i[1] + '-problemas', i))
def bol(t): return par(Q + f'{t[0]}-enunciados', Q + f'{t[0]}-problemas', t[1])
for n, t, tp in [
  (1, 'constante de velocidad y unidades', [OK]), (2, 'proceso elemental y orden', [OK]), (3, 'orden según las unidades de k', [OK]), (4, 'temperatura que cambia la velocidad', [ARR]), (5, 'energía de activación con dos temperaturas', [ARR]), (6, 'velocidad que se duplica', [ARR]),
  (7, 'orden y velocidad', [OK]), (8, 'etano: Arrhenius con tabla', [ARR]), (9, 'presión total en fase gas', [OK]), (10, 'deducir la ecuación del mecanismo', [MEC]), (11, 'orden y k con una tabla', [OK]), (12, 'orden con datos de presión', [OK]), (13, 'Arrhenius con tabla', [ARR]),
  (14, 'catalizador sólido, dos tramos', [CAT, ARR]), (15, 'órdenes parciales en fase gas', [OK])]:
    pon(pro, f'Boletín 4, problema {n}: {t}', tp, 'cinética', bol((4, f'Problema {n}$')))
for i, t, tp in [
  ('Examen 2.º parcial 2025/26 – Problema 1', 'Parcial 2025/26, problema 1: orden, k y energía de activación', [OK, ARR]), ('Examen ordinario 2022/23 (9-ene-2023) – Problema 4', 'Ordinario 2022/23, problema 4: cinética en fase gas', [OK, RD]),
  ('Examen extraordinario 2022/23 (20-jun-2023) – Problema 5', 'Extraordinario 2022/23, problema 5: etano', [ARR]), ('Examen ordinario 2021/22 (foto) – Problema 4', 'Ordinario 2021/22, problema 4: velocidades iniciales', [OK]),
  ('Examen ordinario 2021/22 (foto) – Problema 5', 'Ordinario 2021/22, problema 5: saponificación', [OK]), ('Examen ordinario 2022/23 – Problema 2', 'Ordinario 2022/23, problema 2: teoría de catálisis', [CAT]),
  ('Examen ordinario 2021 (manuscrito) – Problema 5', 'Ordinario 2021, problema 5: hidrólisis de sacarosa', [OK, RD]), ('Examen ordinario 2021 (manuscrito) – Problema 6', 'Ordinario 2021, problema 6: descomposición de NO2', [ARR]),
  ('Examen extraordinario 2021 (manuscrito) – Problema 7', 'Extraordinario 2021, problema 7: efecto del catalizador', [CAT, ARR])]:
    pon(pro, t, tp, 'examen cinética', bol((4, i)))
for n, t, tp in [(1, 'temperatura equivalente a un catalizador', [ARR, CAT]), (2, 'orden con tabla y conversión', [OK, ARR]), (3, 'catálisis heterogénea y control por difusión', [CAT, ARR]), (4, 'temperatura y energía de activación', [ARR])]:
    pon(pro, f'Hoja del profesor de cinética, problema {n}: {t}', tp, '', bol((4, f'Hoja del profesor – Problema {n}')))
for n, t, tp in [(1, 'discontinuo por ciclos', [RD]), (2, 'discontinuo de orden 2 frente a continuo', [RD, RM]), (3, 'flujo pistón', [RF]), (4, 'continuo de orden 2 con temperatura', [RM, ARR])]:
    pon(pro, f'Hoja del profesor de reactores, problema {n}: {t}', tp, '', bol((5, f'Hoja del profesor – Reactores, problema {n}')))
for n, t, tp in [
  (1, 'mezcla en tanque agitado', []), (2, 'reactor discontinuo', [RD]), (3, 'discontinuo con Arrhenius', [RD, ARR]), (4, 'Diels-Alder de orden 2', [RD]), (5, 'discontinuo frente a continuo', [RD, RM]), (6, 'tanque continuo', [RM]), (7, 'tanque cilíndrico', [RM]),
  (8, 'continuo con k según la temperatura', [RM, ARR]), (9, 'depuración de aguas', [RM]), (10, 'continuo de orden 2', [RM]), (11, 'orden a partir de dos tanques', [RM, OK]), (12, 'paso de discontinuo a continuo', [RD, RM]), (13, 'discontinuo y continuo con Arrhenius', [RD, RM, ARR]),
  (14, 'cascada de tanques', [RS, RM]), (15, 'flujo pistón', [RF]), (16, 'longitud del tubo', [RF]), (17, 'temperatura del flujo pistón', [RF, ARR]), (18, 'mezcla, pistón, serie y paralelo', [RM, RF, RS]), (19, 'dos reacciones en paralelo', [SEL]), (20, 'esquema, concentración y temperatura', [SEL]),
  (21, 'esquema ramificado', [SEL]), (22, 'fase gas con equilibrio', [SEL])]:
    pon(pro, f'Boletín 5, problema {n}: {t}', tp, 'reactores balance no estacionario' if n == 1 else 'reactores', bol((5, f'Problema {n}$')))
for i, t, tp in [
  ('Examen 2.º parcial 2025/26 – Problema 2', 'Parcial 2025/26, problema 2: orden con dos tanques', [RM, OK]), ('Examen 2.º parcial 2025/26 – Problema 3', 'Parcial 2025/26, problema 3: éter dietílico en continuo', [RM, RS]),
  ('Examen ordinario 2024/25 (22-ene-2025) – Problema 4', 'Ordinario 2024/25, problema 4: cascada de tanques', [RS, RM]), ('Examen ordinario 2024/25 – Problema 5', 'Ordinario 2024/25, problema 5: reacciones en serie', [SEL]),
  ('Examen ordinario 2023/24 (8-ene-2024) – Problema 4', 'Ordinario 2023/24, problema 4: dos tanques de distinto volumen', [RM, RS]), ('Examen ordinario 2023/24 – Problema 5', 'Ordinario 2023/24, problema 5: elegir el reactor', [SEL]),
  ('Examen extraordinario 2022/23 (20-jun-2023) – Problema 6', 'Extraordinario 2022/23, problema 6: anhídrido acético', [RM, RS, RF]), ('Examen extraordinario 2022/23 – Problema 7', 'Extraordinario 2022/23, problema 7: tres vías en paralelo', [SEL]),
  ('Examen ordinario 2022/23 (9-ene-2023) – Problema 5', 'Ordinario 2022/23, problema 5: selección con Arrhenius', [SEL, ARR]), ('Examen ordinario 2021/22 (foto) – Problema 6', 'Ordinario 2021/22, problema 6: reactor sectorizado', [SEL, RM, RF]),
  ('Examen extraordinario 2022 (foto) – Problema 3', 'Extraordinario 2022, problema 3: mezcla, pistón y selección', [RM, RF, SEL]), ('Examen ordinario 2021 (manuscrito) – Problema 7', 'Ordinario 2021, problema 7: elegir el reactor', [SEL]),
  ('Examen extraordinario 2021 (manuscrito) – Problemas 4 y 6', 'Extraordinario 2021, problemas 4 y 6: discontinuo, continuo y pistón', [RD, RM, RF])]:
    pon(pro, t, tp, 'examen reactores', bol((5, i)))
for f, t, tp in [('1-resumen', 'Guía: análisis dimensional y diagramas', [AD, DI]), ('2-resumen', 'Guía: método y balances de materia', [BM, BR, CB]), ('3-resumen', 'Guía: destilación y otras operaciones', [MCT, AH, ABS, EX, II]),
                 ('4-resumen', 'Guía: cinética, Arrhenius y orden', [OK, ARR]), ('5-resumen', 'Guía: ecuaciones de los reactores', [RD, RM, RF, RS])]:
    pon(pro, t, tp, 'método fórmulas', f'M {Q}{f} 1')

# ---------- Sistemas Electrónicos ----------
sis, S = 'sistemas-electronicos', 'sistemas-electronicos/'
GP, IT, TM, ADC, FLU, FI, ESP, SEN, SAT, FDI, WH, AIN = ['Sensor: sensibilidad y offset' if l.startswith('Sensor') else l.split(':')[0] for l in TIPOS[sis].strip().split('\n')]
for f, t, pags in [('parcial-cafetera-solucion', 'Parcial 23/24: cafetera', (3, 3, 4, 5, 6)), ('parcial-cinta-transportadora-solucion', 'Parcial 24/25: cinta transportadora', (3, 3, 4, 5, 6)), ('parcial-tren-aterrizaje-solucion', 'Parcial 25/26: tren de aterrizaje', (3, 4, 4, 6, 7))]:
    for (tp, n), p in zip([(GP, 'puertos'), (IT, 'interrupciones'), (TM, 'temporizadores'), (ADC, 'conversor A/D'), (FLU, 'diagrama de flujo')], pags):
        pon(sis, f'{t}, {n}', [tp], 'Arduino microcontrolador', f'R {S}{f} {p}')
pon(sis, 'Ordinario 25/26: nivel de un depósito', [FI, ESP, SEN, SAT, ADC], 'PT1000', f'E {S}final-ordinario-enunciado 1 ; R {S}final-ordinario-solucion 1 ; M {S}ejercicios-clase 11')
pon(sis, 'Extraordinario 25/26: sensor óptico de nivel', [FI, ESP, SEN, SAT, ADC], 'depósito', f'E {S}final-extraordinario-enunciado 1 ; R {S}ejercicios-clase 14')
pon(sis, 'Chuleta del problema analógico (de un compañero)', [FI, ESP, SEN, SAT, ADC], 'función de transferencia', f'M {S}companeros-chuleta-problema-analogico 1')
pon(sis, 'Chuleta: Wheatstone, galgas y amplificador de instrumentación (de un compañero)', [WH, AIN], 'PT100 NTC', f'M {S}companeros-chuleta-problema-analogico 2')
pon(sis, 'No inversor, inversor y comparador', [SAT], 'termostato operacional', f'R {S}ejercicios-clase 2')
pon(sis, 'Offset más ganancia: restador y sumador', [SEN], '2,73 V acondicionamiento operacional', f'R {S}ejercicios-clase 3')
pon(sis, 'Amplificador de instrumentación completo', [AIN], 'restador Rg', f'R {S}ejercicios-clase 4')
pon(sis, 'Filtros de primer orden, buffer y decibelios', [FI], 'atenuación dB década', f'R {S}ejercicios-clase 5')
pon(sis, 'Examen 2016: filtro de segundo orden', [FI], 'amortiguamiento pulsación natural', f'R {S}ejercicios-clase 6')
pon(sis, 'Paso banda con dos etapas', [FI], '1,6 nF', f'R {S}ejercicios-clase 6')
pon(sis, 'Rechazo de banda en paralelo', [FI], 'sumador notch', f'R {S}ejercicios-clase 7')
pon(sis, 'Galgas, amplificador y comparador de ventana', [WH, AIN], 'deformación umbrales', f'R {S}ejercicios-clase 7')
pon(sis, 'Problema de examen: PT1000 con ruido', [FI, ESP], 'lazo de corriente 1 kHz 100 kHz', f'E {S}ejercicios-clase 8 ; R {S}ejercicios-clase 9')
pon(sis, 'Enero 2023: repostaje en vuelo', [FI, ESP], 'emisor receptor 70 Hz 700 Hz', f'E {S}ejercicios-clase 16 ; R {S}ejercicios-clase 17')
pon(sis, 'Examen 2022: puente de Wheatstone con operacional', [WH], 'divisor de tensión', f'R {S}ejercicios-clase 18')
pon(sis, 'Examen 2020: divisor con inversor', [SAT], 'ganancia divisor de tensión', f'R {S}ejercicios-clase 18')
pon(sis, 'Conversión A/D con 4 sensores y multiplexor', [ADC], 'S/H tiempo frecuencia de muestreo', f'E {S}ejercicios-clase 19 ; R {S}ejercicios-clase 20')
pon(sis, 'Ganancia, offset y bits para un sensor de temperatura', [ADC, SEN], '20 bits 0,01 V/K', f'E {S}ejercicios-clase 19 ; R {S}ejercicios-clase 21')
pon(sis, 'Frecuencia de muestreo con slew rate', [ADC], 'memoria 12 bits', f'E {S}ejercicios-clase 19 ; R {S}ejercicios-clase 21')
pon(sis, 'Diapositivas clave por tema', [FI, SEN, ADC, WH], 'resumen teoría', f'M {S}diapositivas-clave 1')
pon(sis, 'Resumen del test digital (de un compañero)', [FDI, ADC], 'Nyquist muestreo', f'M {S}companeros-resumen-test-digital 1')

# ---------- Comprobar y escribir ----------
def llano(s): return re.sub(r'\s+', '', unicodedata.normalize('NFKC', s))

@lru_cache(None)
def lineas(f):
    """(página, tamaño de letra, texto) de cada línea; las de la misma altura se juntan."""
    out = []
    with pymupdf.open(RAIZ / 'pdf' / (f + '.pdf')) as d:
        for n, pag in enumerate(d, 1):
            filas = []
            for b in pag.get_text('dict')['blocks']:
                for l in b.get('lines', []):
                    s = [x for x in l['spans'] if x['text'].strip()]
                    if not s: continue
                    t, z, y = ''.join(x['text'] for x in s), max(x['size'] for x in s), l['bbox'][3]
                    if filas and abs(filas[-1][3] - y) < 3 and l['bbox'][0] > filas[-1][4]: filas[-1][2] += ' ' + t; filas[-1][1] = max(z, filas[-1][1]); filas[-1][4] = l['bbox'][0]
                    else: filas.append([n, z, t, y, l['bbox'][0]])
            out += [(a, z, llano(t), ' '.join(t.split())) for a, z, t, *_ in filas]
        return out, len(d)

def pagina(f, ref):
    ls, total = lineas(f)
    if not ref.startswith('='):
        assert 1 <= int(ref) <= total, (f, ref); return int(ref)
    busca, fin = llano(ref[1:]).rstrip('$'), ref.endswith('$')
    vale = [(z, -n) for n, z, t, _ in ls if (t == busca if fin else t.startswith(busca) and not (busca[-1].isdigit() and t[len(busca):len(busca) + 1].isdigit()))]
    if not vale: sys.exit(f'No encuentro «{busca}» en {f}')
    z = max(v[0] for v in vale); return min(-n for t, n in vale if t > z - 2)

docs = json.loads((RAIZ / 'apuntes.json').read_text())['documentos']
publicados = {d['archivo'] for d in docs} | {d.get('solucion') for d in docs}
sal = {'tipos': {}, 'problemas': []}
for asig, ps in P.items():
    ts = dict(l.rsplit(': ', 1) for l in TIPOS[asig].strip().split('\n')); usados = {t for p in ps for t in p[1]}
    assert usados == set(ts), (asig, usados ^ set(ts)); sal['tipos'][asig] = ts
    for titulo, tipos, palabras, donde in ps:
        refs = []  # un solo enlace de cada clase: el primero
        for r in donde.split(' ; '):
            k, f, ref = r.strip().split(' ', 2); a = f'pdf/{f}.pdf'
            if a not in publicados: sys.exit(f'{a} no está publicado')
            n = pagina(f, ref)
            if all(k != x[0] for x in refs): refs.append([k, a, n])
        sal['problemas'].append({'a': asig, 'n': titulo, 't': tipos, 'p': palabras, 'f': refs})
# Teoría de Gestión: los apartados salen de los propios PDF.
for d in docs:
    if d['asignatura'] == 'gestion-empresas' and d['tipo'] == 'apuntes' and re.search(r'/tema\d+', d['archivo']):
        ls, _ = lineas(d['archivo'][4:-4]); i = 0
        while i < len(ls):
            n, z, _, t = ls[i]; i += 1
            if z > 11.5 and re.match(r'\d+\. \S', t):
                while i < len(ls) and ls[i][1] == z and ls[i][0] == n and not re.match(r'\d+\. ', ls[i][3]): t += ' ' + ls[i][3]; i += 1
                sal['problemas'].append({'a': d['asignatura'], 'n': re.sub(r'^\d+\. ', '', t), 't': [], 'p': d['titulo'], 'f': [['M', d['archivo'], n]]})
(RAIZ / 'problemas.json').write_text(json.dumps(sal, ensure_ascii=False, separators=(',', ':')).replace('{"a"', '\n{"a"') + '\n')
print(len(sal['problemas']), 'entradas,', sum(map(len, sal['tipos'].values())), 'tipos')
