#!/usr/bin/env python3
# Genera Freakypractica_DOOM_PYNQ-Z2_Guion.pdf
import html, re
from weasyprint import HTML
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from howto import HOW, ANNEX

TITLE = "Freakypráctica: DOOM en PYNQ-Z2"
AUTHOR = "Javier Sanchis Muñoz"
EMAIL = "javio@javio.org"
import os
VARIANT = os.environ.get("VARIANT", "es")          # es: código en castellano · en: código en inglés
def V(es, en): return en if VARIANT == "en" else es
HERE = os.path.dirname(os.path.abspath(__file__))   # docs/fuentes
OUTDIR = os.path.dirname(HERE)                       # docs

_steps = [0]
def reset(): _steps[0] = 0
def S(body):
    _steps[0] += 1
    return f'<div class="step"><div class="n">{_steps[0]}</div><div class="t">{body}</div></div>\n'
def box(kind, label, body): return f'<div class="box {kind}"><span class="lbl">{label}</span>{body}</div>\n'
def WARN(b): return box("warn", "ATENCIÓN", b)
def CHECK(b): return box("check", "COMPROBACIÓN", b)
def WHY(b): return box("why", "POR QUÉ", b)
def GOAL(b): return box("goal", "OBJETIVO", b)
def pre(t): return "<pre>" + html.escape(t.strip("\n")) + "</pre>\n"
def table(head, rows, cls=""):
    h = "".join(f"<th>{c}</th>" for c in head)
    r = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<table class="{cls}"><tr>{h}</tr>{r}</table>\n'
def c(t):
    cls = ' class="nw"' if (t.startswith("C:") and len(t) < 70) else ""
    return f"<code{cls}>{html.escape(t)}</code>"
def k(t): return f'<span class="kbd">{t}</span>'
def stage(num, title, ident, goal, minutes, result):
    reset()
    return (f'<h1 id="{ident}"><span class="num">{num}&#160;</span>{title}</h1>\n'
            f'<div class="stage-intro"><table>'
            f'<tr><td><b>Objetivo</b></td><td>{goal}</td></tr>'
            f'<tr><td><b>Duración</b></td><td>{minutes}</td></tr>'
            f'<tr><td><b>Resultado</b></td><td>{result}</td></tr></table></div>\n')

PKG = r"C:\xil\freakypractica_doom_pynqz2"
REPO = "https://github.com/ikn00s/doom-pynq-z2-baremetal"
H = []

# ------------------------------------------------------------------ PORTADA
H.append(f'''<div class="doctitle">{TITLE}</div>
<div class="cover"><div class="band"></div>
<div class="inner">
  <div class="kicker">PRÁCTICA DE SISTEMAS EMBEBIDOS · ZYNQ-7000</div>
  <div class="title">Freakypráctica:<br/>DOOM en PYNQ-Z2</div>
  <div class="subtitle">Port bare-metal del DOOM original al ARM Cortex-A9 del Zynq. La lógica programable genera la
  salida HDMI a 720p; el sonido sale por el códec ADAU1761, el control llega desde el teclado o un mando y la placa
  arranca sola desde la tarjeta SD.</div>
</div>
<div class="meta"><b>Autor:</b> {AUTHOR} · <a href="mailto:{EMAIL}" style="color:inherit">{EMAIL}</a><br/><b>Placa:</b> TUL PYNQ-Z2 (Zynq XC7Z020)<br/>
<b>Herramientas:</b> Vivado 2018.2 · Xilinx SDK 2018.2 · Python 3</div>
</div>''')

# ------------------------------------------------------------------ ÍNDICE
toc = [("intro","Introducción",[]),("material","Material, software y paquete de archivos",[]),
       ("e0","Etapa 0 · Preparación del entorno",[]),
       ("e1","Etapa 1 · Hardware completo en Vivado",[("e1-proj","Proyecto y fuentes"),("e1-ps","Subsistema procesador"),("e1-axi","Periféricos AXI"),("e1-vid","Subsistema de vídeo"),("e1-dbg","Depuración: LEDs"),("e1-aud","Subsistema de audio"),("e1-tabla","Tabla completa de conexiones"),("e1-val","Validación"),("e1-recup","En caso de fallo o desorientación"),("e1-bit","Bitstream y exportación")]),
       ("e2","Etapa 2 · Software: DOOM con vídeo",[]),
       ("e3","Etapa 3 · Control: teclado y mando",[]),
       ("e4","Etapa 4 · Sonido",[]),
       ("e5","Etapa 5 · Arranque autónomo desde la SD",[]),
       ("anexA","Anexo A · Problemas frecuentes",[]),
       ("anexB","Anexo B · Arquitectura y detalles técnicos",[]),
       ("anexC","Anexo C · Pines, controles y licencias",[("legal","Licencias y aviso legal")]),
       ("anexD","Anexo D · Un poco de historia: DOOM y doomgeneric",[])]
t = '<div class="toc"><h1 style="page-break-before:avoid">Índice</h1><ul>'
for i, n, subs in toc:
    t += f'<li><a href="#{i}">{n}</a></li>'
    for si, sn in subs: t += f'<li class="sub"><a href="#{si}">{sn}</a></li>'
t += "</ul></div>"
H.append(t)

# ------------------------------------------------------------------ INTRODUCCIÓN
H.append('<h1 id="intro">Introducción</h1>')
H.append(GOAL("""<p>Ejecutar el <b>DOOM original (1993)</b> en la PYNQ-Z2 <b>sin sistema operativo</b> (bare-metal).
El juego corre en el procesador ARM Cortex-A9 del <b>Processing System (PS)</b> del Zynq, y la
<b>lógica programable (PL)</b> se encarga de los periféricos que la placa no trae resueltos. Al terminar tendrás:</p>
<ul><li><b>imagen HDMI a 1280×720</b>: el ARM dibuja cada fotograma en la memoria y la PL lo convierte en señal HDMI;</li>
<li><b>sonido</b> por el jack de auriculares, a través del códec de audio de la placa;</li>
<li><b>control</b> con el teclado del PC o con un mando (por ejemplo, un VR-PARK Bluetooth);</li>
<li><b>arranque autónomo</b> desde la tarjeta microSD al encender la placa.</li></ul>"""))
H.append("""<h2>La primera vez de DOOM bare-metal en una PYNQ-Z2</h2>
<p>Hasta donde se ha podido comprobar, esta Freakypráctica es <b>la primera vez que DOOM se ejecuta bare-metal en una
PYNQ-Z2</b>, es decir, directamente sobre el hardware y sin sistema operativo. No se ha encontrado ninguna publicación
anterior que lo haga. Sí existe un port previo para esta placa, pero funciona sobre el Linux de la imagen PYNQ, que ya
proporciona el acceso a ficheros, la gestión de memoria, la temporización y los drivers.</p>
<p>Sin sistema operativo, cada una de esas piezas forma parte del trabajo de la práctica:</p>
<ul><li>el <b>vídeo HDMI 1280×720 a 60 Hz</b> lo produce una cadena de bloques en la PL (VDMA, VTC y codificación TMDS)
que lee el framebuffer que el ARM escribe en la memoria DDR;</li>
<li>el <b>sonido</b> sale por el códec ADAU1761 de la placa, que se configura por I²C y recibe las muestras de audio por I²S, generado por un transmisor escrito en Verilog;</li>
<li>el <b>acceso a la tarjeta SD</b> se resuelve conectando FatFs con las llamadas de entrada/salida de newlib, para que el
juego lea el WAD con las funciones estándar de C;</li>
<li>y la placa <b>arranca de forma autónoma</b> desde la SD.</li></ul>
<p>El punto de partida es <b>doomgeneric</b>, una versión de DOOM preparada para llevarla a otras plataformas
implementando unas pocas funciones: dibujar un fotograma, leer el tiempo y leer el teclado. El resto consiste en
construir el hardware que DOOM necesita y conectar ese código con él. La historia del juego y de doomgeneric está en el
<a href="#anexD">Anexo D</a>.</p>
<h2>Arquitectura en una imagen</h2>""")
H.append('<div class="fig"><img src="arch.svg"/><div class="cap">Figura 1. Arquitectura del sistema. El color de cada bloque indica su origen y el de cada flecha, el tipo de señal.</div></div>')
H.append("""<p>El <b>ARM</b> del PS ejecuta DOOM y dibuja cada fotograma en un <i>framebuffer</i> situado en la memoria DDR. En la
PL, el <b>VDMA</b> lee ese framebuffer de forma continua y lo convierte en un flujo de píxeles; el <b>VTC</b> aporta los
tiempos de vídeo de 720p y <b>rgb2dvi</b> genera la señal HDMI. Con el audio ocurre algo parecido: el ARM mezcla los
efectos de sonido y deja las muestras en un <b>FIFO</b>, y el módulo <b>i2s_tx</b> (en Verilog) se las envía al códec.
El teclado llega por la UART, a través del mismo cable USB de la consola, y el WAD del juego se lee de la SD.</p>
<h2>Organización de la práctica</h2>
<p>El <b>hardware se construye completo una sola vez</b>, en la Etapa 1. A partir de ahí, el software se va ampliando
<b>por etapas</b> sin volver a Vivado, y cada etapa termina con una comprobación que confirma que todo va bien. Cada etapa empieza con un apartado <b>«Cómo funciona»</b> que explica la parte del sistema que se va a montar; el Anexo B reúne los detalles técnicos como referencia.</p>""")
H.append(table(["Etapa","Qué se hace","Resultado visible"],[
 ["0 · Preparación","Board files, paquete, tarjeta SD, WAD","Entorno listo"],
 ["1 · Hardware","Block design completo, bitstream","Diseño validado y exportado"],
 ["2 · Vídeo","Proyecto SDK, BSP, port de Doom","DOOM en pantalla a 720p; botones de prueba"],
 ["3 · Control","Puente teclado / mando en Python","Jugar con teclado o mando"],
 ["4 · Sonido","Módulo de sonido, FEATURE_SOUND","Efectos por los auriculares"],
 ["5 · Arranque","FSBL + BOOT.bin","La placa arranca DOOM sola"]]))
H.append("""<h2>Convenciones de este guion</h2>""")
H.append(table(["Marca","Significado"],[
 ["Pasos numerados","Se hacen en orden; cada paso es una acción concreta."],
 ['<span style="color:#1f5f23;font-weight:700">COMPROBACIÓN</span>',"Lo que deberías ver antes de continuar. Si no coincide, consulta el Anexo A."],
 ['<span style="color:#9a5b00;font-weight:700">ATENCIÓN</span>',"Errores frecuentes que conviene evitar."],
 ['<span style="color:#24477e;font-weight:700">POR QUÉ</span>',"Explicación técnica de lo que se acaba de hacer."],
 [c("texto así"),"Nombres exactos de archivos, puertos, comandos u opciones de menú."]]))
H.append(WARN(f"<p>Conviene trabajar siempre en rutas <b>cortas y sin espacios, tildes ni eñes</b>, por ejemplo {c('C:\\xil\\...')}. "
              "El SDK 2018.2, basado en una versión antigua de Eclipse, falla o se cierra con rutas como <i>C:\\Users\\José\\Máster\\Proyecto Doom</i>.</p>"))

# ------------------------------------------------------------------ MATERIAL
H.append('<h1 id="material">Material, software y paquete de archivos</h1>')
reset(); H.append("<h2>Hardware</h2>")
H.append(table(["Elemento","Notas"],[
 ["Placa TUL PYNQ-Z2","Con su cable micro-USB (alimentación + JTAG + UART por el mismo cable)."],
 ["Tarjeta microSD","Cualquier capacidad. Se formateará en FAT32 (ver Etapa 0)."],
 ["Cable HDMI y televisor o monitor","Que admita 1280×720 a 60 Hz (cualquier televisor HD)."],
 ["Auriculares o altavoces","Con jack de 3,5 mm (Etapa 4)."],
 ["PC con Windows","Con Vivado 2018.2 y Xilinx SDK 2018.2 instalados."],
 ["Mando (opcional)","Cualquier mando reconocido por Windows. Probado con un VR-PARK Bluetooth."]]))
reset(); H.append("<h2>Software</h2>")
H.append(table(["Programa","Uso","Dónde"],[
 ["Vivado 2018.2 + SDK 2018.2","Hardware y software de la placa","Instalación de Xilinx"],
 ["Board files PYNQ-Z2","Describen la placa a Vivado",'<a href="https://github.com/xupsh/pynq-supported-board-file">github.com/xupsh/pynq-supported-board-file</a> (carpeta <code>pynq-z2</code>)'],
 ["Python 3 (3.10 o superior)","Puente teclado/mando",'<a href="https://www.python.org/downloads/">python.org</a>'],
 ["pygame-ce y pyserial","Librerías de Python",c("py -m pip install pygame-ce pyserial")],
 ["Terminal serie","Ver la consola de la placa","SDK Terminal, PuTTY o Tera Term"]]))
H.append(WARN("<p>El script de reconstrucción del diseño (apartado 1.12, «En caso de fallo o desorientación») está generado con Vivado <b>2018.2</b> y solo funciona con esa versión. "
              "El montaje manual del block design también funciona en otras versiones, pero los menús pueden variar.</p>"))
reset(); H.append("<h2>Paquete de archivos de la práctica</h2>")
H.append(f"<p>El paquete se obtiene del repositorio de GitHub del proyecto (rama <code>castellano</code>) o como zip (<code>freakypractica_doom_pynqz2_es.zip</code>); el apartado 0.2 explica cómo. En ambos casos se descomprime en {c('C:\\xil\\')} con el nombre de carpeta {c('freakypractica_doom_pynqz2')}, de modo que queda en {c(PKG)}, que es la ruta que se usa en todo el guion.</p>")
H.append(pre(r"""
C:\xil\freakypractica_doom_pynqz2\
├── LEEME.txt
├── LICENSE_GPLv2.txt            licencia del código (GPL v2)
├── LICENSE_docs_CC-BY-4.0.txt   licencia de la documentación (CC BY 4.0)
├── vivado\
│   ├── doom_pynq.xdc          restricciones (pines) del diseño completo   [Etapa 1]
│   ├── i2s_tx.v               transmisor I2S para el códec (Verilog)       [Etapa 1]
│   ├── System_bd.tcl          reconstruye el block design (apartado 1.12)  [Etapa 1]
│   └── ip_repo\               IP rgb2dvi de Digilent + interfaz TMDS       [Etapa 1]
├── sdk\
│   ├── doomgeneric\           código de Doom: 80 .c + 97 .h               [Etapa 2]
│   ├── src_port\              port a PYNQ-Z2 (vídeo, teclado, botones, SD) [Etapa 2]
│   └── src_sonido\            módulo de sonido + driver del códec          [Etapa 4]
├── pc\
│   ├── keybridge.py           teclado del PC -> placa                     [Etapa 3]
│   └── keybridge_joystick.py  mando + teclado -> placa                    [Etapa 3]
└── sd\
    └── LEEME_SD.txt           contenido de la tarjeta microSD
"""))
reset(); H.append("<h2>Descargas externas</h2>")
H.append(table(["Archivo","Enlace y verificación"],[
 ["Board files PYNQ-Z2",'Repositorio del Xilinx University Program:<br/><a href="https://github.com/xupsh/pynq-supported-board-file">https://github.com/xupsh/pynq-supported-board-file</a><br/>Descarga directa:<br/><a href="https://github.com/xupsh/pynq-supported-board-file/archive/master.zip">https://github.com/xupsh/pynq-supported-board-file/archive/master.zip</a><br/>Identificador de la placa: <code>tul.com.tw:pynq-z2:part0:1.0</code>'],
 ["DOOM1.WAD (shareware v1.9)",'<a href="https://www.wad-archive.com/wad/5b2e249b9c5133ec987b3ea77596381dc0d6bc1d/download/DOOM1.WAD">https://www.wad-archive.com/wad/5b2e249b9c5133ec987b3ea77596381dc0d6bc1d/download/DOOM1.WAD</a><br/>Tamaño: <b>4.196.020 bytes</b>. SHA-1: <code>5b2e249b9c5133ec987b3ea77596381dc0d6bc1d</code><br/>Si el enlace deja de funcionar, sirve cualquier copia de <code>DOOM1.WAD</code> shareware v1.9 con ese tamaño y ese SHA-1.']]))

# ------------------------------------------------------------------ ETAPA 0
H.append(stage("0","Preparación del entorno","e0","Preparar todo lo que se usará en las etapas siguientes.","20–30 min",
               "Board files instalados, paquete descomprimido, SD en FAT32 con DOOM1.WAD."))
reset(); H.append("<h2>0.1 Board files de la PYNQ-Z2</h2>")
H.append(S("Descarga el repositorio de board files del Xilinx University Program con el enlace de descarga directa de la tabla de descargas externas (<code>master.zip</code>) y descomprímelo en cualquier carpeta temporal."))
H.append(S(f"Dentro de la carpeta descomprimida (<code>pynq-supported-board-file-master</code>) hay una carpeta por placa. Copia la carpeta {c('pynq-z2')} en {c('C:\\Xilinx\\Vivado\\2018.2\\data\\boards\\board_files\\')}. Debe quedar {c('board_files\\pynq-z2\\A.0')} con <code>board.xml</code>, <code>part0_pins.xml</code> y <code>preset.xml</code>."))
H.append(S("Si Vivado estaba abierto, ciérralo y vuelve a abrirlo."))
H.append(CHECK("<p>Al crear un proyecto nuevo (Etapa 1), en la pestaña <b>Boards</b> aparece <b>PYNQ-Z2</b>.</p>"))
reset(); H.append("<h2>0.2 Paquete de la práctica</h2>")
H.append(S(f"Descarga el paquete de una de estas dos formas:" + table(["Origen","Cómo"],[
 ["Repositorio de GitHub", f'<a href="{REPO}">{REPO}</a> → selector de ramas → <b>castellano</b> → <b>Code → Download ZIP</b>.<br/>Descarga directa:<br/><a href="{REPO}/archive/refs/heads/castellano.zip">{REPO}/archive/refs/heads/castellano.zip</a>'],
 ["Zip del paquete", "<code>freakypractica_doom_pynqz2_es.zip</code>, si se ha facilitado directamente (por ejemplo, en el aula virtual)."]])))
H.append(S(f"Descomprímelo en {c('C:\\xil\\')}. Si la carpeta resultante tiene otro nombre (desde GitHub se llama <code>doom-pynq-z2-baremetal-castellano</code>), renómbrala a {c('freakypractica_doom_pynqz2')}."))
H.append(S(f"Comprueba que existe {c(PKG + '\\LEEME.txt')}."))
H.append(WARN("<p>El nombre de la carpeta importa: el guion y el script <code>System_bd.tcl</code> usan la ruta <code>C:\\xil\\freakypractica_doom_pynqz2</code>. Si usas otra, tenlo en cuenta en cada paso que la cite.</p>"))
reset(); H.append("<h2>0.3 Tarjeta microSD en FAT32</h2>")
H.append(S("Inserta la tarjeta en el PC. Clic derecho sobre la unidad → <b>Propiedades</b> → <i>Sistema de archivos</i>. Si indica <b>FAT32</b>, pasa directamente al apartado 0.4."))
H.append(S("<b>Tarjeta de 32 GB o menos:</b> clic derecho → <b>Formatear</b> → Sistema de archivos <b>FAT32</b> → Iniciar."))
H.append(S("""<b>Tarjeta de más de 32 GB:</b> Windows solo ofrece exFAT o NTFS. Abre <code>cmd</code> <b>como administrador</b> y crea una partición FAT32 de 2 GB:"""
           + pre("""diskpart
list disk
select disk N            (N = número de la SD; identifícala por el tamaño)
clean
create partition primary size=2048
format fs=fat32 quick
assign
exit""") + "<p>Alternativa gráfica: <b>Rufus</b> (rufus.ie) → Selección de arranque <i>No arrancable</i> → Sistema de archivos <i>FAT32</i>.</p>"))
H.append(WARN("<p><code>clean</code> borra el disco seleccionado <b>entero</b>. Comprueba dos veces que <code>N</code> es la SD y no tu disco duro (normalmente el <i>Disco 0</i>). "
              "No uses el <i>SD Card Formatter</i>: formatea las tarjetas grandes en exFAT, que no sirve.</p>"))
reset(); H.append("<h2>0.4 DOOM1.WAD</h2>")
H.append(S("Descarga <code>DOOM1.WAD</code> con el enlace de la tabla de descargas externas."))
H.append(S("Comprueba que es el archivo correcto. En <code>cmd</code>, en la carpeta de descarga:" + pre("certutil -hashfile DOOM1.WAD SHA1") +
           "<p>Debe salir <code>5b2e249b9c5133ec987b3ea77596381dc0d6bc1d</code> y el archivo debe pesar <b>4.196.020 bytes</b>.</p>"))
H.append(S("Copia <code>DOOM1.WAD</code> a la <b>raíz</b> de la SD (no dentro de ninguna carpeta)."))
H.append(WARN("<p>Si el archivo ocupa unos 275 KB, lo que se ha guardado es <b>una página web</b>, no el juego. Puedes comprobarlo con el Bloc de notas: si empieza por <code>&lt;!DOCTYPE html&gt;</code>, no sirve.</p>"))
reset(); H.append("<h2>0.5 Jumpers de la placa</h2>")
H.append(table(["Jumper","Posición para las Etapas 1 a 4"],[
 ["Modo de arranque (JTAG / QSPI / SD)","<b>JTAG</b>"],["Alimentación (USB / REG)","<b>USB</b> (alimentada por el cable micro-USB)"]]))
H.append(CHECK("<ul><li>PYNQ-Z2 instalada en Vivado.</li><li>Paquete en <code>"+PKG+"</code>.</li><li>SD en FAT32 con <code>DOOM1.WAD</code> verificado en la raíz.</li><li>Jumper de arranque en JTAG.</li></ul>"))

# ------------------------------------------------------------------ ETAPA 1
H.append(stage("1","Hardware completo en Vivado","e1",
  "Construir el block design completo (vídeo 720p, audio, LEDs, botones), generar el bitstream y exportarlo.",
  "2–3 h (más 20–30 min de síntesis e implementación)",
  "Archivo de hardware (<code>.hdf</code> con bitstream) listo para el SDK. Es la <b>única</b> vez que se sintetiza."))
H.append(HOW["es"][1])
H.append(WHY("""<p>En cada subsistema se explica la función de cada bloque. Si te atascas o necesitas ahorrar tiempo, el apartado
<b>1.12 En caso de fallo o desorientación</b> reconstruye el diseño completo con un script; aun así, merece la pena leer los apartados para entender qué hace cada parte.</p>"""))

reset(); H.append('<h2 id="e1-proj">1.1 Crear el proyecto</h2>')
reset()
H.append(S("Abre Vivado 2018.2 → <b>Create Project</b> (o <i>File → Project → New</i>) → Next."))
H.append(S(f"<b>Project name:</b> <code>Doom_PYNQ</code>. <b>Project location:</b> <code>C:\\xil</code>. Deja marcado <i>Create project subdirectory</i>. Next."))
H.append(S("<b>Project type:</b> <i>RTL Project</i>. <b>No</b> marques <i>Do not specify sources at this time</i>. Next."))
H.append(S(f"<b>Add Sources:</b> pulsa <i>Add Files</i> y selecciona {c(PKG+'\\vivado\\i2s_tx.v')}. Marca <b>Copy sources into project</b>. Next."))
H.append(S(f"<b>Add Constraints:</b> pulsa <i>Add Files</i> y selecciona {c(PKG+'\\vivado\\doom_pynq.xdc')}. Marca <b>Copy constraints files into project</b>. Next."))
H.append(S("<b>Default Part:</b> pestaña <b>Boards</b> → busca <code>pynq</code> → selecciona <b>PYNQ-Z2</b>. Next → Finish."))
reset(); H.append('<h2>1.2 Añadir el repositorio de IP (rgb2dvi)</h2>')
H.append(S("En el <i>Flow Navigator</i> (izquierda) → <b>Settings</b> → <b>Project Settings → IP → Repository</b>."))
H.append(S(f"Pulsa <b>+</b> y selecciona la carpeta {c(PKG+'\\vivado\\ip_repo')}. Vivado debe indicar que ha encontrado la IP <i>RGB to DVI</i> y la interfaz <i>tmds</i>. OK → Apply → OK."))
H.append(WHY("<p><b>rgb2dvi</b> (de Digilent) convierte el vídeo paralelo en la señal serie TMDS del conector HDMI. No viene con Vivado; por eso se añade como repositorio externo. La interfaz <code>tmds</code> define el tipo de puerto HDMI.</p>"))
reset(); H.append('<h2>1.3 Crear el block design</h2>')
H.append(S("<i>Flow Navigator</i> → <b>IP INTEGRATOR → Create Block Design</b>. <b>Design name:</b> <code>System</code>. OK."))
H.append("<p>En los apartados siguientes se añaden los bloques con el botón <b>+</b> del diagrama (o <span class='kbd'>Ctrl</span>+<span class='kbd'>I</span>), buscando el nombre indicado. Para configurar un bloque, <b>doble clic</b> sobre él. Para conectar, se arrastra de un pin a otro.</p>")

reset(); H.append('<h2 id="e1-ps">1.4 Subsistema procesador: ZYNQ7 Processing System</h2>')
reset()
H.append(S("Añade <b>ZYNQ7 Processing System</b>."))
H.append(S("Pulsa el aviso verde <b>Run Block Automation</b> → deja marcado <i>Apply Board Preset</i> → OK. Aparecen los puertos externos <code>DDR</code> y <code>FIXED_IO</code>."))
H.append(S("Doble clic en el bloque y configura:" + table(["Página","Opción","Valor"],[
 ["PS-PL Configuration → HP Slave AXI Interface","S AXI HP0 interface","<b>Marcado</b>"],
 ["Clock Configuration → PL Fabric Clocks","FCLK_CLK0","<b>100</b> MHz (por defecto)"],
 ["MIO Configuration → I/O Peripherals","I2C 0","<b>Marcado</b>, IO = <b>EMIO</b>"],
 ["MIO Configuration → I/O Peripherals","UART 0 (MIO 14..15), SD 0 (MIO 40..45)","<b>Marcados</b> (los pone el preset). <b>No los quites.</b>"],
 ["MIO Configuration → I/O Peripherals","Quad SPI Flash, ENET 0, USB 0, GPIO MIO","Desmárcalos (no se usan)"]]) + "Pulsa OK."))
H.append(S("Aparece la interfaz <code>IIC_0</code> en el bloque. Clic derecho sobre él → <b>Make External</b>. Selecciona el puerto nuevo (<code>IIC_0_0</code>) y, en <b>External Interface Properties</b>, cambia <i>Name</i> a <code>iic_codec</code>."))
H.append(WHY("<p>UART 0 lleva la consola y las teclas; SD 0 lee el WAD; I2C 0 configura el códec de audio y, como el códec está conectado a pines de la PL, se saca por <b>EMIO</b>. El puerto <b>HP0</b> permite que el VDMA, que está en la PL, lea directamente la memoria DDR del PS.</p>"))

reset(); H.append('<h2 id="e1-axi">1.5 Periféricos AXI: VDMA, GPIO y FIFO de audio</h2>')
reset()
H.append(S("Añade <b>AXI Video Direct Memory Access</b>. Doble clic y configura:" + table(["Pestaña","Opción","Valor"],[
 ["Basic","Frame Buffers","<b>2</b>"],
 ["Basic","Enable Write Channel","<b>Desmarcado</b>"],
 ["Basic → Read Channel","Memory Map Data Width / Stream Data Width","<b>64</b> / <b>32</b> (por defecto)"],
 ["Basic → Read Channel","Line Buffer Depth","<b>1024</b>"],
 ["Advanced → Read Channel","GenLock Mode","<b>Master</b>"]]) + "OK."))
H.append(WARN("<p><b>GenLock Mode = Master es imprescindible.</b> Al desactivar el canal de escritura, Vivado deja el canal de lectura en <i>Dynamic Slave</i>; en ese modo el VDMA ignora el registro con el que el software elige qué framebuffer mostrar y el doble buffer no funciona.</p>"))
H.append(S("Añade <b>AXI GPIO</b>. Doble clic → pestaña <b>Board</b> → <i>GPIO</i> = <b>btns_4bits</b>. OK."))
H.append(S("""El FIFO de audio se añade desde la consola Tcl porque el buscador puede no mostrarlo. En la pestaña <b>Tcl Console</b> (abajo) escribe:"""
           + pre("create_bd_cell -type ip -vlnv xilinx.com:ip:axi_fifo_mm_s:4.1 axi_fifo_mm_s_0")
           + "<p>Aparece el bloque <code>axi_fifo_mm_s_0</code>. Doble clic y configura:</p>" + table(["Opción","Valor"],[
 ["Interface Type","<b>AXI4-Lite</b> (por defecto)"],["Transmit FIFO Depth","<b>4096</b>"],
 ["Enable Receive Data (recepción)","<b>Desmarcado</b>"],["Enable Transmit Control","<b>Desmarcado</b>"]]) + "OK."))
H.append(WARN("<p>No confundas el <b>AXI4-Stream FIFO</b> (<code>axi_fifo_mm_s</code>, con puertos <code>S_AXI</code> y <code>AXI_STR_TXD</code>) con el <b>AXI4-Stream Data FIFO</b> (<code>axis_data_fifo</code>, con <code>S_AXIS</code>/<code>M_AXIS</code>). El segundo no sirve: la CPU no puede escribir en él.</p>"))
H.append(S("Pulsa <b>Run Connection Automation</b> → marca <b>All Automation</b> → OK. Vivado crea un interconnect (<code>ps7_0_axi_periph</code>), un <code>axi_smc</code>, el reset <code>rst_ps7_0_100M</code> y el puerto externo <code>btns_4bits</code>, y conecta todo a <code>FCLK_CLK0</code>."))
H.append(S("Comprueba que los tres relojes del VDMA (<code>s_axi_lite_aclk</code>, <code>m_axi_mm2s_aclk</code>, <code>m_axis_mm2s_aclk</code>) están conectados a <code>FCLK_CLK0</code>. Si <code>m_axis_mm2s_aclk</code> está suelto, conéctalo a mano."))
H.append(S("Abre la pestaña <b>Address Editor</b> y comprueba las direcciones:" + table(["Bloque","Dirección base"],[
 ["axi_vdma_0","<code>0x4300_0000</code>"],["axi_gpio_0","<code>0x4120_0000</code>"],["axi_fifo_mm_s_0","<code>0x43C0_0000</code>"]]) +
 "<p class='small'>El software no depende de estos números (los lee de <code>xparameters.h</code>), pero si coinciden sabrás que todo está igual que en el diseño de referencia.</p>"))

reset(); H.append('<h2 id="e1-vid">1.6 Subsistema de vídeo (720p)</h2>')
H.append(WHY("""<p>La cadena es: <b>VDMA</b> (lee píxeles de la DDR) → <b>Subset Converter</b> (32 → 24 bits) → <b>AXI4-Stream to Video Out</b>
(convierte el flujo en vídeo paralelo sincronizado) → <b>rgb2dvi</b> (HDMI). El <b>Video Timing Controller</b> genera los tiempos de 720p
y el <b>Clocking Wizard</b> los relojes de píxel (74,25 MHz) y serie (371,25 MHz = 5 × píxel).</p>"""))
reset()
H.append(S("Añade <b>AXI4-Stream Subset Converter</b>. Doble clic:" + table(["Opción","Valor"],[
 ["TDATA Width (bytes): Slave / Master","<b>4</b> / <b>3</b>"],["TUSER Width: Slave / Master","<b>1</b> / <b>1</b>"],
 ["Has TLAST: Slave / Master","<b>Yes</b> / <b>Yes</b>"],["TDATA Remap String","<code>tdata[23:0]</code>"]]) + "OK."))
H.append(S("Añade <b>Clocking Wizard</b>. Doble clic:" + table(["Pestaña","Opción","Valor"],[
 ["Clocking Options","Input clock: Source","<b>No buffer</b> (frecuencia 100 MHz)"],
 ["Output Clocks","clk_out1","<b>74.25</b> MHz"],
 ["Output Clocks","clk_out2","<b>Marcado</b>, <b>371.25</b> MHz"],
 ["Output Clocks","Reset Type","<b>Active Low</b> (con <i>reset</i> y <i>locked</i> activados)"],
 ["MMCM Settings","Allow Override Mode","<b>Marcado</b>"],
 ["MMCM Settings","DIVCLK_DIVIDE / CLKFBOUT_MULT_F","<b>5</b> / <b>37.125</b>"],
 ["MMCM Settings","clk_out1 Divide / clk_out2 Divide","<b>10</b> / <b>2</b>"]]) + "Antes de pulsar OK, abre la pestaña <b>Summary</b> y comprueba que pone <b>74.250</b> y <b>371.250</b> MHz."))
H.append(WHY("<p>100 MHz ÷ 5 × 37,125 = 742,5 MHz (VCO del MMCM, dentro del rango 600–1200 MHz). ÷ 10 = 74,25 MHz (píxel de 720p) y ÷ 2 = 371,25 MHz (serie). Los dos salen del mismo MMCM, en fase y exactamente en relación 5:1, como necesita rgb2dvi.</p>"))
H.append(S("Añade un <b>Processor System Reset</b> (se llamará <code>proc_sys_reset_0</code>). Es el reset del <b>dominio de píxel</b>; no necesita configuración."))
H.append(S("Añade <b>Video Timing Controller</b>. Doble clic:" + table(["Pestaña","Opción","Valor"],[
 ["Detection/Generation","Enable Detection","<b>Desmarcado</b>"],["Detection/Generation","Enable Generation","Marcado"],
 ["Detection/Generation","Include AXI4-Lite Interface","<b>Desmarcado</b>"],
 ["Default/Constant","Video Mode","<b>720p</b>"],["Default/Constant","Horizontal / Vertical Sync Polarity","<b>Active High</b> (lo que pone el modo 720p; no lo cambies)"]]) + "OK."))
H.append(S("Añade <b>AXI4-Stream to Video Out</b>. Doble clic:" + table(["Opción","Valor"],[
 ["Pixels per Clock","1"],["Input / Output Component Width","8 / 8"],["Clock Mode","<b>Independent</b>"],
 ["Timing Mode","<b>Slave</b>"],["FIFO Depth","1024"],["Hysteresis Level","12"]]) + "OK."))
H.append(S("Añade <b>Constant</b> (valor <b>1</b>, ancho <b>1</b>, por defecto)."))
H.append(S("Añade <b>RGB to DVI Video Encoder (Source)</b>. Doble clic:" + table(["Opción","Valor"],[
 ["Generate SerialClk internally from pixel clock","<b>Desmarcado</b>"],["Reset active high","<b>Desmarcado</b>"],
 ["TMDS clock range","Indiferente (solo afecta si el reloj serie es interno)"]]) +
 "OK. Clic derecho sobre su interfaz <code>TMDS</code> → <b>Make External</b>. Selecciona el puerto nuevo y renómbralo a <code>hdmi_out</code>."))
H.append(WARN("<p>El reloj serie <b>debe</b> venir del Clocking Wizard. Con el reloj interno de rgb2dvi, su MMCM interno no admite relojes de píxel bajos (su VCO quedaría por debajo de 600 MHz).</p>"))
H.append(S("Conecta el subsistema de vídeo según esta tabla:" + table(["Desde","Hacia"],[
 ["<code>axi_vdma_0/M_AXIS_MM2S</code>","<code>axis_subset_converter_0/S_AXIS</code>"],
 ["<code>axis_subset_converter_0/M_AXIS</code>","<code>v_axi4s_vid_out_0/video_in</code>"],
 ["<code>FCLK_CLK0</code>","<code>axis_subset_converter_0/aclk</code>, <code>v_axi4s_vid_out_0/aclk</code>, <code>clk_wiz_0/clk_in1</code>"],
 ["<code>rst_ps7_0_100M/peripheral_aresetn</code>","<code>axis_subset_converter_0/aresetn</code>, <code>v_axi4s_vid_out_0/aresetn</code>"],
 ["<code>FCLK_RESET0_N</code> (Zynq)","<code>clk_wiz_0/resetn</code>, <code>proc_sys_reset_0/ext_reset_in</code>"],
 ["<code>clk_wiz_0/clk_out1</code>","<code>proc_sys_reset_0/slowest_sync_clk</code>, <code>v_tc_0/clk</code>, <code>v_axi4s_vid_out_0/vid_io_out_clk</code>, <code>rgb2dvi_0/PixelClk</code>"],
 ["<code>clk_wiz_0/clk_out2</code>","<code>rgb2dvi_0/SerialClk</code>"],
 ["<code>clk_wiz_0/locked</code>","<code>proc_sys_reset_0/dcm_locked</code>"],
 ["<code>proc_sys_reset_0/peripheral_aresetn</code>","<code>v_tc_0/resetn</code>, <code>rgb2dvi_0/aRst_n</code>"],
 ["<code>proc_sys_reset_0/peripheral_reset</code>","<code>v_axi4s_vid_out_0/vid_io_out_reset</code>"],
 ["<code>v_tc_0/vtiming_out</code>","<code>v_axi4s_vid_out_0/vtiming_in</code>"],
 ["<code>v_axi4s_vid_out_0/vtg_ce</code>","<code>v_tc_0/gen_clken</code>"],
 ["<code>xlconstant_0/dout</code>","<code>v_axi4s_vid_out_0/aclken</code>, <code>v_axi4s_vid_out_0/vid_io_out_ce</code>, <code>v_tc_0/clken</code>"],
 ["<code>v_axi4s_vid_out_0/vid_io_out</code>","<code>rgb2dvi_0/RGB</code>"]])))
H.append(WARN("<p>Las entradas de habilitación (<code>aclken</code>, <code>vid_io_out_ce</code>, <code>clken</code>) <b>deben</b> ir a la constante 1. Si se quedan sueltas, Vivado puede ponerlas a 0 y no saldría imagen. <i>Validate Design</i> no avisa de esto.</p>"))

reset(); H.append('<h2 id="e1-dbg">1.7 Depuración: LEDs LD0 y LD1</h2>')
reset()
H.append(S("Clic derecho en el lienzo → <b>Create Port</b>: <i>Port name</i> <code>leds</code>, <i>Direction</i> <b>Output</b>, <i>Type</i> <b>Other</b>, marca <b>Create vector</b> de <b>1</b> a <b>0</b>. OK."))
H.append(S("Añade <b>Concat</b> (2 entradas de 1 bit, por defecto) y conecta:" + table(["Desde","Hacia"],[
 ["<code>clk_wiz_0/locked</code>","<code>xlconcat_0/In0</code> (del mismo pin que ya va al reset)"],
 ["<code>v_axi4s_vid_out_0/locked</code>","<code>xlconcat_0/In1</code>"],["<code>xlconcat_0/dout</code>","puerto <code>leds</code>"]])))
H.append(table(["LED","Encendido significa","Apagado significa"],[
 ["<b>LD0</b>","El reloj de píxel funciona (MMCM enganchado)","Problema de relojes/reset del Clocking Wizard"],
 ["<b>LD1</b>","El vídeo sale sincronizado (Video Out enganchado al VTC)","No llegan píxeles del VDMA o el VTC no genera tiempos"]]))

reset(); H.append('<h2 id="e1-aud">1.8 Subsistema de audio</h2>')
H.append(WHY("<p>La CPU escribe muestras de audio en el <b>AXI4-Stream FIFO</b>. El módulo <b>i2s_tx</b> (Verilog, incluido en el paquete) genera los relojes del códec "
             "a partir de los 100 MHz (MCLK 12,5 MHz, BCLK 3,125 MHz, LRCLK 48,828 kHz) y le envía cada muestra en formato I2S. El códec ADAU1761 se configura por I2C.</p>"))
reset()
H.append(S("Clic derecho en el lienzo → <b>Add Module…</b> → selecciona <b>i2s_tx</b> → OK. Aparece el bloque <code>i2s_tx_0</code>."))
H.append(S("Conecta:" + table(["Desde","Hacia"],[
 ["<code>axi_fifo_mm_s_0/AXI_STR_TXD</code>","<code>i2s_tx_0/s_axis</code>"],
 ["<code>FCLK_CLK0</code>","<code>i2s_tx_0/aclk</code>"],
 ["<code>rst_ps7_0_100M/peripheral_aresetn</code>","<code>i2s_tx_0/aresetn</code>"]])))
H.append(S("Saca cada salida de <code>i2s_tx_0</code> a un puerto externo: clic derecho sobre el pin → <b>Make External</b> → selecciona el puerto nuevo → <b>External Port Properties</b> → <i>Name</i>:" + table(["Pin de i2s_tx_0","Nombre del puerto externo"],[
 ["<code>mclk</code>","<code>audio_mclk</code>"],["<code>bclk</code>","<code>audio_bclk</code>"],["<code>lrclk</code>","<code>audio_lrclk</code>"],
 ["<code>sdata</code>","<code>audio_sdata</code>"],["<code>codec_addr</code>","<code>codec_addr</code>"]])))
H.append(WARN("<p>Los nombres de <b>todos</b> los puertos externos (<code>hdmi_out</code>, <code>leds</code>, <code>iic_codec</code>, <code>audio_*</code>, <code>codec_addr</code>) deben coincidir <b>exactamente</b> con los de <code>doom_pynq.xdc</code>. Si no, la generación del bitstream fallará con un error de puerto inexistente.</p>"))

reset(); H.append('<h2 id="e1-tabla">1.9 Tabla completa de conexiones</h2>')
H.append("<p>Esta tabla recoge todas las conexiones del diseño de referencia y sirve para comprobar que no falta ninguna.</p>")
H.append(table(["Señal / interfaz","Conectada a"],[
 ["<code>FCLK_CLK0</code> (100 MHz)","Zynq <code>M_AXI_GP0_ACLK</code>, <code>S_AXI_HP0_ACLK</code>; <code>ps7_0_axi_periph</code> (ACLK, S00/M00/M01/M02_ACLK); <code>axi_smc/aclk</code>; <code>rst_ps7_0_100M/slowest_sync_clk</code>; VDMA (3 relojes); <code>axi_gpio_0</code>, <code>axi_fifo_mm_s_0</code> (<code>s_axi_aclk</code>); <code>axis_subset_converter_0/aclk</code>; <code>v_axi4s_vid_out_0/aclk</code>; <code>clk_wiz_0/clk_in1</code>; <code>i2s_tx_0/aclk</code>"],
 ["<code>FCLK_RESET0_N</code>","<code>rst_ps7_0_100M/ext_reset_in</code>, <code>proc_sys_reset_0/ext_reset_in</code>, <code>clk_wiz_0/resetn</code>"],
 ["<code>rst_ps7_0_100M/peripheral_aresetn</code>","Resets de VDMA, GPIO, FIFO, <code>axi_smc</code>, interconnect (S00/M00/M01/M02), Subset Converter, <code>v_axi4s_vid_out_0/aresetn</code>, <code>i2s_tx_0/aresetn</code>"],
 ["<code>rst_ps7_0_100M/interconnect_aresetn</code>","<code>ps7_0_axi_periph/ARESETN</code>"],
 ["<code>clk_wiz_0/clk_out1</code> (74,25 MHz)","<code>proc_sys_reset_0/slowest_sync_clk</code>, <code>v_tc_0/clk</code>, <code>v_axi4s_vid_out_0/vid_io_out_clk</code>, <code>rgb2dvi_0/PixelClk</code>"],
 ["<code>clk_wiz_0/clk_out2</code> (371,25 MHz)","<code>rgb2dvi_0/SerialClk</code>"],
 ["<code>clk_wiz_0/locked</code>","<code>proc_sys_reset_0/dcm_locked</code>, <code>xlconcat_0/In0</code>"],
 ["<code>proc_sys_reset_0/peripheral_aresetn</code>","<code>v_tc_0/resetn</code>, <code>rgb2dvi_0/aRst_n</code>"],
 ["<code>proc_sys_reset_0/peripheral_reset</code>","<code>v_axi4s_vid_out_0/vid_io_out_reset</code>"],
 ["<code>xlconstant_0/dout</code>","<code>v_axi4s_vid_out_0/aclken</code>, <code>vid_io_out_ce</code>, <code>v_tc_0/clken</code>"],
 ["<code>v_axi4s_vid_out_0/vtg_ce</code>","<code>v_tc_0/gen_clken</code>"],
 ["<code>v_axi4s_vid_out_0/locked</code>","<code>xlconcat_0/In1</code>"],
 ["<code>xlconcat_0/dout</code>","puerto <code>leds[1:0]</code>"],
 ["Zynq <code>M_AXI_GP0</code>","<code>ps7_0_axi_periph/S00_AXI</code> → M00: VDMA <code>S_AXI_LITE</code>, M01: GPIO <code>S_AXI</code>, M02: FIFO <code>S_AXI</code>"],
 ["VDMA <code>M_AXI_MM2S</code>","<code>axi_smc/S00_AXI</code> → <code>axi_smc/M00_AXI</code> → Zynq <code>S_AXI_HP0</code>"],
 ["VDMA <code>M_AXIS_MM2S</code>","Subset <code>S_AXIS</code>; Subset <code>M_AXIS</code> → Video Out <code>video_in</code>"],
 ["<code>v_tc_0/vtiming_out</code>","<code>v_axi4s_vid_out_0/vtiming_in</code>"],
 ["<code>v_axi4s_vid_out_0/vid_io_out</code>","<code>rgb2dvi_0/RGB</code>; <code>rgb2dvi_0/TMDS</code> → puerto <code>hdmi_out</code>"],
 ["FIFO <code>AXI_STR_TXD</code>","<code>i2s_tx_0/s_axis</code>"],
 ["<code>i2s_tx_0</code> mclk, bclk, lrclk, sdata, codec_addr","puertos <code>audio_mclk</code>, <code>audio_bclk</code>, <code>audio_lrclk</code>, <code>audio_sdata</code>, <code>codec_addr[1:0]</code>"],
 ["Zynq <code>IIC_0</code>","puerto <code>iic_codec</code>"],["<code>axi_gpio_0/GPIO</code>","puerto <code>btns_4bits</code>"],
 ["Zynq <code>DDR</code>, <code>FIXED_IO</code>","puertos <code>DDR</code>, <code>FIXED_IO</code>"]], "long"))

reset(); H.append('<h2 id="e1-val">1.10 Validación</h2>')
reset()
H.append(S("Pulsa <b>Validate Design</b> (<span class='kbd'>F6</span>). Debe terminar sin errores (algún <i>warning</i> es normal)."))
H.append(S("Comprueba que no queda ninguna entrada suelta pegando esto en la <b>Tcl Console</b>:" + pre("""puts "=== Entradas sin conectar ==="
foreach c [get_bd_cells] {
  foreach p [get_bd_pins -quiet -of_objects $c -filter {DIR == I}] {
    if {[llength [get_bd_nets -quiet -of_objects $p]] == 0} { puts "  $p" }
  }
  foreach p [get_bd_intf_pins -quiet -of_objects $c -filter {MODE == Slave}] {
    if {[llength [get_bd_intf_nets -quiet -of_objects $p]] == 0} { puts "  (interfaz) $p" }
  }
}""") + "<p>Es normal que salgan: <code>aux_reset_in</code>, <code>mb_debug_sys_rst</code> (de los dos <i>Processor System Reset</i>), <code>rst_ps7_0_100M/dcm_locked</code> y entradas sin uso de los IP de vídeo (como <code>fid</code> del Video Out o <code>mm2s_frame_ptr_in</code> del VDMA). Si aparece cualquier <b>reloj, reset, ce/clken o interfaz</b>, falta una conexión: revisa la tabla 1.9.</p>"))
H.append(S("Guarda el diseño (<span class='kbd'>Ctrl</span>+<span class='kbd'>S</span>)."))

reset(); H.append('<h2>1.11 (Opcional) Exportar tu diseño para revisarlo</h2>')
H.append("<p><i>File → Export → Export Block Design</i> genera un <code>.tcl</code> con todo el diseño. Resulta útil para compararlo con <code>vivado\\System_bd.tcl</code> del paquete o para entregarlo al profesor.</p>")
reset(); H.append('<h2 id="e1-recup">1.12 En caso de fallo o desorientación: reconstruir el diseño con el script</h2>')
H.append("<p>Si el diseño manual no funciona y no encuentras el error, o prefieres partir de un diseño ya probado:</p>")
reset()
H.append(S("Haz los apartados <b>1.1 y 1.2</b> (proyecto con <code>i2s_tx.v</code> y <code>doom_pynq.xdc</code>, y repositorio <code>ip_repo</code>). <b>No</b> crees el block design."))
H.append(S("En la <b>Tcl Console</b>:" + pre(r"source C:/xil/freakypractica_doom_pynqz2/vivado/System_bd.tcl") + "<p>Usa barras <code>/</code>, no <code>\\</code>. Se crea el block design <code>System</code> completo, idéntico al de referencia.</p>"))
H.append(S("Continúa en el apartado 1.13."))

reset(); H.append('<h2 id="e1-bit">1.13 Wrapper, bitstream y exportación</h2>')
reset()
H.append(S("En la ventana <b>Sources</b>, clic derecho sobre <code>System.bd</code> → <b>Create HDL Wrapper</b> → <i>Let Vivado manage wrapper and auto-update</i> → OK."))
H.append(S("<i>Flow Navigator</i> → <b>Generate Bitstream</b>. Acepta lanzar síntesis e implementación. Tarda 20–30 minutos."))
H.append(S("Al terminar, abre el <b>Implemented Design</b> y mira <b>Report Timing Summary</b>: <b>WNS</b> y <b>WHS</b> no deben ser negativos (debe poner <i>All user specified timing constraints are met</i>)."))
H.append(S("<b>File → Export → Export Hardware</b> → marca <b>Include bitstream</b> → OK."))
H.append(S("<b>File → Launch SDK</b> → OK (con las rutas por defecto: <i>Local to Project</i>)."))
H.append(CHECK("<ul><li>Bitstream generado sin errores y con el timing cumplido.</li><li>Existe <code>C:\\xil\\Doom_PYNQ\\Doom_PYNQ.sdk\\System_wrapper.hdf</code>.</li><li>El SDK se abre y muestra el proyecto <code>System_wrapper_hw_platform_0</code>.</li></ul>"))
H.append(WARN("<p>Si el SDK se cierra nada más abrirse: revisa que la ruta no tenga espacios ni tildes. Si había llegado a abrirse antes y ahora se cierra, borra la carpeta <code>Doom_PYNQ.sdk\\.metadata</code> y vuelve a lanzarlo (ver Anexo A).</p>"))

# ------------------------------------------------------------------ ETAPA 2
H.append(stage("2","Software: DOOM con vídeo","e2","Compilar DOOM con el port a PYNQ-Z2 y verlo en pantalla a 720p.","1–1,5 h",
               "DOOM en pantalla, LEDs LD0 y LD1 encendidos y botones de la placa operativos para navegar por el menú."))
H.append(HOW["es"][2])
reset(); H.append("<h2>2.1 Board Support Package: standalone_bsp_0</h2>")
H.append(S("En el SDK: <b>File → New → Board Support Package</b>."))
H.append(S("<b>Project name:</b> deja el nombre que propone el SDK, <code>standalone_bsp_0</code>. <i>Hardware Platform</i>: <code>System_wrapper_hw_platform_0</code>. <i>CPU</i>: <code>ps7_cortexa9_0</code>. <i>Board Support Package OS</i>: <b>standalone</b>. Finish."))
H.append(S("Se abre la ventana de configuración del BSP. En <b>Overview</b>, marca la librería <b>xilffs</b>."))
H.append(S("En <b>Overview → standalone</b>: comprueba que <code>stdin</code> y <code>stdout</code> son <b>ps7_uart_0</b>."))
H.append(S("En el árbol de la izquierda aparece <b>xilffs</b> al marcarla; selecciónala y pon: <code>fs_interface</code> = <b>1</b> (SD), <code>read_only</code> = <b>false</b>, <code>use_lfn</code> = <b>true</b>. OK."))
H.append(WHY("<p><b>xilffs</b> es la librería FatFs para leer la SD. Doom guarda su configuración y partidas con nombres que no caben en el formato 8.3 (<code>.default.cfg</code>, <code>.savegame/</code>), por eso hacen falta los nombres largos (<i>LFN</i>). Se mantiene el nombre por defecto, <code>standalone_bsp_0</code>, que es el que usa el proyecto de referencia; el BSP del bootloader de la Etapa 5 se llamará <code>fsbl_bsp</code>.</p>"))
reset(); H.append("<h2>2.2 Proyecto de aplicación Doom</h2>")
reset()
H.append(S("<b>File → New → Application Project</b>."))
H.append(S("<b>Project name:</b> <code>Doom</code>. <i>OS Platform</i>: standalone. <i>Hardware Platform</i>: <code>System_wrapper_hw_platform_0</code>. <i>Processor</i>: <code>ps7_cortexa9_0</code>. <i>Language</i>: C. <b>Board Support Package: Use existing → standalone_bsp_0</b>. Next."))
H.append(S("Plantilla: <b>Empty Application</b>. Finish."))
reset(); H.append("<h2>2.3 Copiar las fuentes</h2>")
reset()
H.append(S("Localiza la carpeta <code>src</code> del proyecto: <code>C:\\xil\\Doom_PYNQ\\Doom_PYNQ.sdk\\Doom\\src</code>. Solo contiene <code>lscript.ld</code>."))
H.append(S(f"Copia ahí <b>todo</b> el contenido de {c(PKG+'\\sdk\\doomgeneric')} (80 <code>.c</code> + 97 <code>.h</code> + licencia)."))
H.append(S(f"Copia ahí también los 2 archivos de {c(PKG+'\\sdk\\src_port')}: <code>doomgeneric_zynq.c</code> y <code>zynq_syscalls.c</code>."))
H.append(S("Comprueba el número de archivos <code>.c</code> abriendo <code>cmd</code> en esa carpeta:" + pre("dir /b *.c | find /c /v \"\"") + "<p>Debe salir <b>82</b>.</p>"))
H.append(S("En el SDK, selecciona el proyecto <code>Doom</code> y pulsa <span class='kbd'>F5</span> (<i>Refresh</i>) para que vea los archivos."))
H.append(WARN("<p>No borres <code>lscript.ld</code>. Si desaparece, el error es <i>No hay ninguna regla para construir el objetivo ../src/lscript.ld</i>: regenéralo con el apartado 2.5.</p>"))
reset(); H.append("<h2>2.4 Opciones de compilación</h2>")
reset()
H.append(S("Clic derecho sobre <code>Doom</code> → <b>C/C++ Build Settings</b>. Arriba, <i>Configuration</i>: <b>[ All configurations ]</b>."))
H.append(S("<b>Tool Settings → ARM v7 gcc compiler → Symbols</b>. En <i>Defined symbols (-D)</i>, pulsa el icono <b>+</b> y añade, <b>uno a uno</b>:" + table(["Símbolo","Para qué"],[
 ["<code>DOOMGENERIC_RESX=960</code>","Doom escalado ×3 en horizontal"],
 ["<code>DOOMGENERIC_RESY=600</code>","Doom escalado ×3 en vertical"],["<code>BTN_GPIO_BASEADDR=XPAR_AXI_GPIO_0_BASEADDR</code>","Activa los botones BTN0–BTN3"]])))
H.append(S("<b>ARM v7 gcc compiler → Optimization</b>: <b>Optimize more (-O2)</b>. Apply → OK."))
reset(); H.append("<h2>2.5 Heap y stack</h2>")
H.append(S("Clic derecho sobre <code>Doom</code> → <b>Generate Linker Script</b>. <b>Heap Size:</b> <code>0x4000000</code> (64 MB). <b>Stack Size:</b> <code>0x100000</code> (1 MB). Todas las secciones en <code>ps7_ddr_0</code>. <b>Generate</b> → sobrescribir: Yes."))
reset(); H.append("<h2>2.6 Compilar</h2>")
H.append(S("<b>Project → Clean</b> → OK, y después <span class='kbd'>Ctrl</span>+<span class='kbd'>B</span>. Salen unas decenas de <i>warnings</i> del código original de Doom: es normal. No debe haber errores."))
H.append(CHECK("<p>En <code>Doom → Debug</code> (o <i>Binaries</i>) aparece <b>Doom.elf</b>.</p>"))
reset(); H.append("<h2>2.7 Configuración de lanzamiento</h2>")
H.append(S("Clic derecho sobre <code>Doom</code> → <b>Run As → Run Configurations…</b> → doble clic en <b>Xilinx C/C++ application (System Debugger)</b> para crear una configuración."))
H.append(S("Pestaña <b>Target Setup</b>: <i>Hardware Platform</i> <code>System_wrapper_hw_platform_0</code>, <i>Bitstream File</i> <code>System_wrapper.bit</code>, <i>Initialization File</i> <code>ps7_init.tcl</code>. Marca:" + table(["Opción","Estado"],[
 ["Reset entire system","<b>Marcado</b>"],["Program FPGA","<b>Marcado</b>"],["Run ps7_init","<b>Marcado</b>"],["Run ps7_post_config","<b>Marcado</b>"]]) + "Apply."))
H.append(S("Pestaña <b>Application</b>: comprueba que <code>ps7_cortexa9_0</code> está marcado con <i>Project</i> <code>Doom</code> y <i>Application</i> <code>Debug/Doom.elf</code>. Apply. A partir de ahora puedes relanzar con esta configuración desde <i>Run As</i> o el botón verde ▶."))
H.append(WARN("<p>Sin <b>Program FPGA</b> o sin <b>ps7_post_config</b>, el programa se cuelga justo después de <code>" + V("VDMA: accediendo a 0x43000000…","VDMA: accessing 0x43000000…") + "</code>: el ARM intenta acceder a una PL sin programar o con los puentes PS–PL cerrados.</p>"))
reset(); H.append("<h2>2.8 Conexiones y prueba</h2>")
H.append(S("Placa: jumper de arranque en <b>JTAG</b>, SD con <code>DOOM1.WAD</code> insertada y cable micro-USB conectado al PC."))
H.append(S("Conecta el cable HDMI al conector serigrafiado como <b>HDMI OUT</b> y selecciona esa entrada en el televisor o monitor."))
H.append(WARN("<p>La PYNQ-Z2 tiene <b>dos conectores HDMI idénticos</b>. Si usas el <b>HDMI IN</b>, la pantalla indicará «No hay señal» aunque todo funcione. Es uno de los errores más frecuentes.</p>"))
H.append(S("Identifica el puerto COM de la consola de la placa. Al conectarla por USB, Windows crea <b>dos</b> puertos serie "
           "(<i>USB Serial Port</i>): uno lo usa el JTAG y el otro es la UART de la consola. <b>El de la consola es siempre el de número más alto</b>. "
           "Puedes verlos en el <i>Administrador de dispositivos → Puertos (COM y LPT)</i>, con la placa conectada y encendida."))
H.append(WARN("<p>El número de puerto <b>depende de cada ordenador</b>: la misma placa puede aparecer como COM3 y COM4 en un PC y como "
              "COM5 y COM6 en otro. Por eso, en este guion el puerto se escribe como <code>COMx</code>; sustitúyelo siempre por el número "
              "más alto de los dos que veas en tu equipo. Si cambias la placa de conector USB, Windows puede asignarle números distintos.</p>"))
H.append(S("Abre una consola serie a <b>115200</b> baudios en ese puerto con <i>SDK Terminal</i>, PuTTY o Tera Term."))
H.append(S("En la ventana de <i>Run Configurations</i>, pulsa <b>Run</b>. El SDK programa la PL, inicializa el PS y carga <code>Doom.elf</code>."))
H.append(CHECK("<p>En la consola serie:</p>" + pre(V("""*** DOOM bare-metal para PYNQ-Z2 ***
SD montada.
Arrancando Doom (argc=1)...
VDMA: accediendo a 0x43000000 (si se cuelga aqui: FPGA sin programar o sin ps7_post_config)...
VDMA: CR=0x00010002 SR=0x00010001
VDMA: 1280x720, 2 buffers en 0x...., SR=0x00010000""", """*** Bare-metal DOOM for PYNQ-Z2 ***
SD card mounted.
Starting Doom (argc=1)...
VDMA: accessing 0x43000000 (if it hangs here: PL not programmed or no ps7_post_config)...
VDMA: CR=0x00010002 SR=0x00010001
VDMA: 1280x720, 2 buffers at 0x...., SR=0x00010000""") + """
                           Doom Generic 0.1
Z_Init: Init zone memory allocation daemon.
...
W_Init: Init WADfiles.
 adding doom1.wad
...
I_InitGraphics: DOOM screen size: w x h: 320 x 200
I_InitGraphics: Auto-scaling factor: 3
""" + V("""VDMA frame 100: SR=0x00011000  pedido=0 leyendo=1  -> frames saliendo OK
VDMA frame 101: SR=0x00011000  pedido=1 leyendo=0  -> frames saliendo OK""", """VDMA frame 100: SR=0x00011000  requested=0 reading=1  -> frames flowing OK
VDMA frame 101: SR=0x00011000  requested=1 reading=0  -> frames flowing OK""")) +
"<ul><li><b>LD0 y LD1 encendidos.</b></li><li>La pantalla muestra el título de DOOM a 1280×720 (el juego ocupa 960×600, centrado y con bordes negros).</li></ul>"))
reset(); H.append("<h2>2.9 Prueba con los botones de la placa</h2>")
H.append("<p>Los botones tienen funciones limitadas, pensadas para comprobar la placa sin necesidad del PC:</p>")
H.append(table(["Botón","Función"],[["BTN0","Disparar"],["BTN1","Usar / abrir puertas"],["BTN2","Enter (aceptar en menús)"],["BTN3","Esc (abrir menú)"]]))
H.append(S("Pulsa <b>BTN3</b> (abre el menú) y después <b>BTN2</b> tres veces (<i>New Game</i> → episodio 1 → dificultad por defecto). Empieza la partida."))
H.append(S("Pulsa <b>BTN0</b>: el marine dispara. Para moverse hace falta la Etapa 3."))
H.append(CHECK("<ul><li>Imagen estable, sin parpadeo ni cortes (doble buffer: <code>" + V("leyendo","reading") + "</code> alterna entre 0 y 1).</li><li>Los botones responden.</li><li>Colores correctos: sangre roja, marine con armadura verde.</li></ul>"))

# ------------------------------------------------------------------ ETAPA 3
H.append(stage("3","Control: teclado y mando","e3","Jugar con el teclado del PC o con un mando, enviando las teclas a la placa por la UART.","30–45 min",
               "DOOM se juega con teclado o mando, sin modificar el diseño ni el programa."))
H.append(HOW["es"][3])
reset(); H.append("<h2>3.1 Python y librerías</h2>")
H.append(S("Instala Python 3 desde python.org (marca <i>Add Python to PATH</i>). Comprueba en <code>cmd</code>:" + pre("py --version")))
H.append(S("Instala las librerías:" + pre("py -m pip install pygame-ce pyserial")))
H.append(WARN("<p>Usa <b>pygame-ce</b>, no <b>pygame</b>. El pygame clásico no tiene paquetes para Python 3.14 y la instalación falla con un error largo de compilación (<i>distutils.msvccompiler</i>). pygame-ce se usa exactamente igual (<code>import pygame</code>). Los avisos de pip sobre el PATH se pueden ignorar.</p>"))
H.append(S("Comprueba el puerto COM de la consola, el mismo que usaste en el apartado 2.8, también desde Python:" + pre("py -m serial.tools.list_ports -v") +
           "<p>Aparecen dos <i>USB Serial Port</i>. El de la consola es el de <b>número más alto</b>, que varía de un ordenador a otro "
           "(por ejemplo, COM4 en uno y COM5 en otro). En los comandos siguientes, sustituye <code>COMx</code> por ese número.</p>"))
reset(); H.append("<h2>3.2 Jugar con el teclado</h2>")
reset()
H.append(S("Lanza Doom desde el SDK (Etapa 2) y <b>cierra la consola serie</b> (SDK Terminal, PuTTY…): el puerto no puede estar abierto en dos programas."))
H.append(S("En <code>cmd</code>:" + pre(f"cd {PKG}\\pc\npy keybridge.py COMx") + "<p>Escribe tu puerto en lugar de <code>COMx</code>, por ejemplo <code>py keybridge.py COM5</code>.</p>"))
H.append(S("Se abre una pequeña ventana roja. <b>Haz clic en ella</b>: mientras tenga el foco, el teclado controla DOOM. En la consola de <code>cmd</code> aparecerán los mensajes de la placa."))
H.append(table(["Acción","Tecla"],[
 ["Avanzar / retroceder","<b>W</b> / <b>S</b> o flechas ↑ ↓"],["Girar","Flechas ← →"],["Desplazarse de lado","<b>A</b> / <b>D</b> (también <code>,</code> y <code>.</code>)"],
 ["Disparar","<b>Ctrl</b>"],["Usar / abrir puertas","<b>Espacio</b> o <b>E</b>"],["Correr","<b>Shift</b> (mantener)"],["Cambiar de arma","<b>1</b> – <b>7</b>"],
 ["Mapa","<b>Tab</b> (zoom con <code>-</code> / <code>=</code>)"],["Menú / aceptar","<b>Esc</b> / <b>Enter</b>"],["Guardar / cargar partida","<b>F2</b> / <b>F3</b>"]]))
H.append("<p class='small'>Para escribir nombres de partida con W, A, S, D o E, lanza el script con <code>--classic</code> (WASD deja de mover).</p>")
reset(); H.append("<h2>3.3 Jugar con un mando (opcional)</h2>")
reset()
H.append(S("Empareja el mando con el PC por Bluetooth. Un <b>VR-PARK</b> debe estar en <b>modo mando (gamepad)</b>: en muchos modelos se activa manteniendo <b>@ + B</b> al encenderlo (según el modelo puede ser @ + A o @ + C). En modo ratón o música, Windows no lo ve como mando."))
H.append(S("Comprueba qué número envía cada botón (no necesita la placa):" + pre(f"cd {PKG}\\pc\npy keybridge_joystick.py --test") +
           V("<p>Verás líneas como <code>Botón 0 pulsado</code> o <code>Eje 1 = -1.0</code>. Si sale <i>No se detecta ningún mando</i>, no está en modo mando.</p>",
              "<p>Verás líneas como <code>Button 0 pressed</code> o <code>Axis 1 = -1.0</code>. Si sale <i>No gamepad detected</i>, no está en modo mando.</p>")))
H.append(S("""El script del paquete viene configurado para un <b>VR-PARK sujeto en vertical</b>. Si tu mando es otro, edita al principio de <code>keybridge_joystick.py</code> el diccionario <code>BUTTON_MAP</code> (número de botón → acción) y los ejes:""" + pre(V("""BUTTON_MAP = {
    0: KEY_FIRE,       # disparar
    3: KEY_USE,        # usar / abrir puertas
    4: KEY_RSHIFT,     # correr
    1: KEY_ENTER,      # aceptar (menús)
    11: KEY_ESCAPE,    # menú
}
AXIS_X = 1           # en vertical, los ejes del stick se intercambian...
AXIS_Y = 0
INVERT_X = True      # ...y la izquierda/derecha queda invertida
INVERT_Y = False""", """BUTTON_MAP = {
    0: KEY_FIRE,       # fire
    3: KEY_USE,        # use / open doors
    4: KEY_RSHIFT,     # run
    1: KEY_ENTER,      # accept (menus)
    11: KEY_ESCAPE,    # menu
}
AXIS_X = 1           # held vertically, the stick axes are swapped...
AXIS_Y = 0
INVERT_X = True      # ...and left/right is inverted
INVERT_Y = False"""))))
H.append(S("Lanza el script (el teclado funciona mientras la ventana tenga el foco; el mando, siempre):" + pre("py keybridge_joystick.py COMx")))
H.append(table(["Opción","Efecto"],[["<code>--strafe</code>","El eje horizontal del stick desplaza de lado en vez de girar"],
 ["<code>--invert-x</code> / <code>--invert-y</code>","Invierte un eje sin editar el script"],["<code>--deadzone 0.3</code>","Stick más sensible (por defecto 0.5)"]]))
H.append(WARN("<p>Algunos mandos baratos envían <b>el mismo código desde dos botones físicos distintos</b>. No hay forma de distinguirlos por software, así que asigna funciones solo a los códigos distintos que veas con <code>--test</code>. Deja <code>keybridge.py</code> y <code>keybridge_joystick.py</code> en la misma carpeta: el segundo usa los códigos de tecla del primero.</p>"))
H.append(CHECK("<ul><li>Te mueves, disparas y abres puertas con teclado y/o mando.</li><li>Puedes correr, girar y disparar a la vez.</li></ul>"))

# ------------------------------------------------------------------ ETAPA 4
H.append(stage("4","Sonido","e4","Activar los efectos de sonido por el códec ADAU1761 de la placa.","20–30 min",
               "Disparos, puertas y monstruos suenan por los auriculares. El hardware ya está hecho desde la Etapa 1."))
H.append(HOW["es"][4])
reset()
H.append(S(f"Copia a <code>Doom\\src</code> los 4 archivos de {c(PKG+'\\sdk\\src_sonido')}: <code>i_zynqsound.c</code>, <code>zynq_audio.c</code>, <code>zynq_audio.h</code> y <code>SDL_mixer.h</code>. Ahora debe haber <b>84</b> archivos <code>.c</code>."))
H.append(S("Clic derecho sobre <code>Doom</code> → <b>C/C++ Build Settings</b> → <i>[All configurations]</i> → <b>Symbols</b> → <b>+</b> → <code>FEATURE_SOUND</code>. Apply → OK."))
H.append(S("<span class='kbd'>F5</span> sobre el proyecto → <b>Project → Clean</b> → <span class='kbd'>Ctrl</span>+<span class='kbd'>B</span>."))
H.append(S("Conecta los auriculares al jack <b>HP + MIC</b> de la placa y lanza como en la Etapa 2."))
H.append(WARN("""<p><code>SDL_mixer.h</code> está vacío a propósito: <code>i_sound.c</code> lo incluye cuando <code>FEATURE_SOUND</code> está definido. En el código original la línea es <code>#include &lt;SDL_mixer.h&gt;</code> (con ángulos), que <b>no</b> busca en la carpeta del propio archivo; el <code>i_sound.c</code> del paquete ya está corregido a <code>#include "SDL_mixer.h"</code>. Si algún día usas doomgeneric descargado de GitHub, haz ese mismo cambio o añade <code>../src</code> en <i>ARM v7 gcc compiler → Directories</i>.</p>"""))
H.append(CHECK("<p>En la consola, durante el arranque:</p>" + pre(V("""AUDIO: codec ADAU1761 detectado (R0=0x01)
AUDIO: FIFO de 4092 muestras, fs = 48828 Hz      (el número de muestras puede variar ligeramente)
...
I_Zynq: N efectos de sonido cargados""", """AUDIO: ADAU1761 codec detected (R0=0x01)
AUDIO: FIFO of 4092 samples, fs = 48828 Hz      (el número de muestras puede variar ligeramente)
...
I_Zynq: N sound effects loaded""")) + "<p>Al disparar o abrir una puerta se oye por los auriculares.</p>"))

# ------------------------------------------------------------------ ETAPA 5
H.append(stage("5","Arranque autónomo desde la SD","e5","Conseguir que la placa arranque DOOM por sí sola al encenderla, sin el SDK.","20–30 min",
               "Al encender con el jumper en SD, DOOM aparece en pantalla en pocos segundos."))
H.append(HOW["es"][5])
reset(); H.append("<h2>5.1 FSBL</h2>")
reset()
H.append(S("<b>File → New → Application Project</b>. <b>Project name:</b> <code>fsbl</code>. Hardware Platform <code>System_wrapper_hw_platform_0</code>, procesador <code>ps7_cortexa9_0</code>, OS standalone."))
H.append(S("<b>Board Support Package: Create New</b> (nombre por defecto <code>fsbl_bsp</code>). <b>No</b> reutilices <code>standalone_bsp_0</code>: el FSBL necesita librerías propias que la plantilla configura en su BSP. Next."))
H.append(S("Plantilla <b>Zynq FSBL</b> → Finish. Se compila solo y genera <code>fsbl/Debug/fsbl.elf</code>."))
reset(); H.append("<h2>5.2 BOOT.bin</h2>")
reset()
H.append(S("Clic derecho sobre <code>Doom</code> → <b>Create Boot Image</b>."))
H.append(S("En <i>Boot image partitions</i> debe quedar <b>exactamente</b> este orden (usa <i>Add</i>, <i>Up</i> y <i>Down</i> si hace falta):" + table(["#","Archivo","Tipo"],[
 ["1","<code>fsbl\\Debug\\fsbl.elf</code>","<b>bootloader</b>"],["2","<code>System_wrapper_hw_platform_0\\System_wrapper.bit</code>","datafile"],["3","<code>Doom\\Debug\\Doom.elf</code>","datafile"]])))
H.append(S("<b>Create Image</b>. Se genera <code>Doom\\bootimage\\BOOT.bin</code> (unos 4,7 MB)."))
reset(); H.append("<h2>5.3 Tarjeta SD y arranque</h2>")
reset()
H.append(S("Copia <code>BOOT.bin</code> a la <b>raíz</b> de la SD, junto a <code>DOOM1.WAD</code>."))
H.append(S("Apaga la placa, pon el jumper de arranque en <b>SD</b>, inserta la tarjeta, conecta el HDMI OUT y enciende."))
H.append(S("Para jugar, lanza <code>keybridge.py</code> o <code>keybridge_joystick.py</code> en el PC: las teclas siguen llegando por el cable USB."))
H.append(CHECK("<ul><li>Se enciende el LED <b>DONE</b> (PL programada) y después LD0 y LD1.</li><li>DOOM aparece en pantalla sin usar el SDK.</li><li>Una consola serie abierta antes de encender muestra primero los mensajes del FSBL y luego los de Doom.</li></ul>"))
H.append(WARN("<p>Cada vez que cambies el bitstream o <code>Doom.elf</code>, vuelve a generar <code>BOOT.bin</code> y cópialo a la SD. Para volver a trabajar con el SDK, pon el jumper otra vez en <b>JTAG</b>.</p>"))

# ------------------------------------------------------------------ ANEXO A
H.append('<h1 id="anexA">Anexo A · Problemas frecuentes</h1>')
H.append("<p>Todos estos problemas surgieron durante el desarrollo de la práctica.</p>")
H.append(table(["Síntoma","Causa","Solución"],[
 ["<b>Vivado</b>: el AXI4-Stream FIFO no aparece en el buscador","El buscador lo muestra con otro nombre","Créalo por Tcl: <code>create_bd_cell -type ip -vlnv xilinx.com:ip:axi_fifo_mm_s:4.1 axi_fifo_mm_s_0</code>"],
 ["Error al generar el bitstream: puerto no encontrado","El nombre de un puerto externo no coincide con el XDC","Renombra el puerto exactamente como en <code>doom_pynq.xdc</code>"],
 ["Timing no cumplido (WNS o WHS negativo)","Configuración de relojes distinta","Revisa el Clocking Wizard (MMCM 5 / 37,125 / 10 / 2) o reconstruye el diseño con el apartado 1.12"],
 ["<b>SDK</b> se cierra nada más abrirlo","Ruta con espacios/tildes o workspace corrupto","Ruta sencilla (<code>C:\\xil</code>). Borra <code>Doom_PYNQ.sdk\\.metadata</code> y reimporta los proyectos con <i>File → Import → General → Existing Projects into Workspace</i> (sin <i>Copy projects</i>)"],
 ["<i>No hay ninguna regla para construir ../src/lscript.ld</i>","Se borró el linker script","<i>Generate Linker Script</i> (apartado 2.5)"],
 ["Errores de <code>SDL.h</code>, <code>windows.h</code>, <code>allegro</code>…","Hay archivos de otras plataformas en <code>src</code>","Solo deben estar los archivos del paquete: 82 <code>.c</code> (84 con sonido)"],
 ["<code>SDL_mixer.h: No such file</code>","<code>#include &lt;SDL_mixer.h&gt;</code> con ángulos","Usa el <code>i_sound.c</code> del paquete o añade <code>../src</code> a <i>Directories</i>"],
 ["<code>f_mount error 13</code>","La SD no está en FAT32 (exFAT/NTFS)","Formatea en FAT32 (Etapa 0)"],
 ["<code>Game mode indeterminate. No IWAD file was found</code>","No hay WAD válido en la raíz de la SD","Copia <code>DOOM1.WAD</code> verificado (4.196.020 bytes)"],
 ["Se cuelga tras <code>" + V("VDMA: accediendo a 0x43000000","VDMA: accessing 0x43000000") + "</code>","PL sin programar o puentes PS–PL cerrados","Marca <i>Program FPGA</i> y <i>Run ps7_post_config</i> (apartado 2.7)"],
 ["<code>" + V("VDMA: el reset no termina","VDMA: reset does not complete") + "</code>","Falta reloj o reset del VDMA","Revisa sus 3 relojes y <code>axi_resetn</code>"],
 ["Pantalla: <b>No hay señal</b>, con LD0 y LD1 encendidos","Cable en <b>HDMI IN</b>, o la pantalla no acepta el modo","Usa <b>HDMI OUT</b>. El diseño usa 720p, que admite cualquier televisor HD"],
 ["LD0 apagado","El MMCM no engancha","Revisa <code>clk_in1</code> = FCLK_CLK0, <code>resetn</code> = FCLK_RESET0_N, Source = No buffer"],
 ["LD0 encendido, LD1 apagado","El Video Out no se sincroniza","Constante 1 en <code>aclken</code>/<code>vid_io_out_ce</code>/<code>clken</code>; <code>vtg_ce</code> → <code>gen_clken</code>; resets del dominio de píxel"],
 ["<code>" + V("VDMA frame…: el video NO consume frames","VDMA frame…: video is NOT consuming frames") + "</code>","El Video Out no pide píxeles","Mismo caso que LD1 apagado"],
 ["Imagen con parpadeo o cortes, <code>" + V("leyendo","reading") + "</code> no alterna","VDMA en GenLock <i>Dynamic Slave</i>","GenLock Mode = <b>Master</b> (apartado 1.5)"],
 ["Colores cambiados","Orden de componentes distinto","Cambia la macro <code>SWIZZLE()</code> en <code>doomgeneric_zynq.c</code>"],
 ["<b>Python</b>: falla <code>pip install pygame</code>","No hay pygame para tu Python (3.14)","<code>py -m pip install pygame-ce</code>"],
 ["<code>could not open port</code> / <i>Access is denied</i>","Puerto equivocado o abierto en otro programa","Usa el otro COM; cierra SDK Terminal/PuTTY"],
 ["El teclado no hace nada","La ventana del script no tiene el foco","Haz clic en la ventana roja"],
 ["<i>" + V("No se detecta ningún mando","No gamepad detected") + "</i>","El mando no está en modo gamepad","VR-PARK: @ + B al encender (ver folleto)"],
 ["Izquierda/derecha del stick invertidas","Mando girado 90°","<code>INVERT_X = True</code> o <code>--invert-x</code>"],
 ["<b>Audio</b>: <code>" + V("AUDIO: hardware no presente","AUDIO: hardware not present") + "</code>","El BSP no ve el FIFO o el I2C","Regenera <code>standalone_bsp_0</code> (clic derecho → <i>Re-generate BSP Sources</i>)"],
 ["<code>" + V("AUDIO: el codec no responde por I2C","AUDIO: codec not responding on I2C") + "</code>","Interfaz I2C mal sacada","Puerto <code>iic_codec</code> (I2C 0 por EMIO) y pines U9/T9 en el XDC"],
 ["Todo correcto pero no se oye","Jack equivocado","Auriculares en el jack <b>HP + MIC</b>"],
 ["<b>Arranque</b>: no se enciende DONE","No encuentra <code>BOOT.bin</code>","Jumper en SD, <code>BOOT.bin</code> en la raíz, SD en FAT32"],
 ["Mensajes del FSBL y se para","Particiones en orden incorrecto","FSBL primero (bootloader), luego <code>.bit</code> y <code>Doom.elf</code>"]], "long"))

# ------------------------------------------------------------------ ANEXO B
H.append('<h1 id="anexB">Anexo B · Arquitectura y detalles técnicos</h1>')
reset(); H.append("<h2>Relojes</h2>")
H.append(table(["Reloj","Frecuencia","Origen","Lo usan"],[
 ["CPU","650 MHz","PS","ARM Cortex-A9 (Doom)"],["FCLK_CLK0","100 MHz","PS","Todo el lado AXI/AXI-Stream, i2s_tx"],
 ["clk_out1 (píxel)","74,25 MHz","Clocking Wizard","VTC, Video Out (lado de vídeo), rgb2dvi"],["clk_out2 (serie)","371,25 MHz","Clocking Wizard","Serializadores de rgb2dvi"],
 ["MCLK / BCLK / LRCLK","12,5 MHz / 3,125 MHz / 48,828 kHz","i2s_tx (100 MHz ÷ 8 / 32 / 2048)","Códec ADAU1761"]]))
reset(); H.append("<h2>Mapa de direcciones</h2>")
H.append(table(["Periférico","Dirección","Acceso desde el software"],[
 ["AXI VDMA","0x4300_0000","Registros directos (<code>Xil_Out32</code>) en <code>doomgeneric_zynq.c</code>"],
 ["AXI GPIO (botones)","0x4120_0000","Lectura directa del registro de datos"],["AXI4-Stream FIFO","0x43C0_0000","Registros TDFV/TDFD/TLR en <code>zynq_audio.c</code>"],
 ["I2C 0 (PS)","0xE000_4000","Driver <code>XIicPs</code> de Xilinx"],["UART 0 (PS)","0xE000_0000","Consola y teclas"],["DDR","0x0000_0000 – 0x1FFF_FFFF","Programa, heap (64 MB), framebuffers"]]))
reset(); H.append("<h2>Flujo de vídeo</h2>")
H.append("""<ol><li>Doom dibuja cada frame (320×200 escalado ×3 = 960×600, formato 0x00RRGGBB) en <code>DG_ScreenBuffer</code>.</li>
<li><code>DG_DrawFrame()</code> lo copia, centrado y reordenando los colores, al framebuffer «trasero» de 1280×720 y vuelca la caché a la DDR.</li>
<li>Escribe el número de ese buffer en el registro <i>park</i> del VDMA: el VDMA cambia de buffer al empezar el siguiente frame (sin <i>tearing</i>).</li>
<li>El VDMA lee el framebuffer por HP0 y lo envía como AXI-Stream de 32 bits; el Subset Converter lo deja en 24 bits.</li>
<li>El Video Out lo sincroniza con los tiempos del VTC (1650×750 totales, 60 Hz) y rgb2dvi lo serializa en TMDS.</li></ol>""")
reset(); H.append("<h2>Flujo de audio</h2>")
H.append("""<ol><li>Doom pide reproducir un efecto (<code>StartSound</code>) indicando canal, volumen y separación estéreo.</li>
<li>En cada tic, <code>Zynq_Update()</code> mezcla los canales activos con interpolación lineal (11.025 → 48.828 Hz) y escribe las muestras (16 bits izquierda | 16 bits derecha) en el FIFO.</li>
<li><code>i2s_tx</code> recoge una palabra por trama y la envía en formato I2S; si el FIFO se vacía, envía silencio.</li></ol>""")
reset(); H.append("<h2>Protocolo del teclado por la UART</h2>")
H.append(table(["Byte","Valor"],[["0","<code>0xFA</code> (cabecera)"],["1","<code>1</code> = pulsada, <code>0</code> = soltada"],["2","Código de tecla de Doom (<code>doomkeys.h</code>)"]]))
H.append("<p>Cualquier otro byte se interpreta como una tecla de terminal (modo de prueba con PuTTY: W/S/A/D, Q/E, F, espacio, Enter, Esc), con un «soltar» simulado a los 180 ms.</p>")
reset(); H.append("<h2>Memoria y archivos</h2>")
H.append("<p>Las funciones <code>_open</code>, <code>_read</code>, <code>_write</code>, <code>_lseek</code>… del BSP de Xilinx son <i>weak</i>. <code>zynq_syscalls.c</code> las redefine sobre FatFs, de modo que el <code>fopen()</code> de Doom lee y escribe directamente en la SD sin modificar el código del juego.</p>")

H.append(ANNEX["es"])

# ------------------------------------------------------------------ ANEXO C
H.append('<h1 id="anexC">Anexo C · Pines, controles y licencias</h1>')
reset(); H.append("<h2>Pines (doom_pynq.xdc)</h2>")
H.append(table(["Puerto","Pin(es)","Estándar","Función"],[
 ["hdmi_out_clk_p / _n","L16 / L17","TMDS_33","Reloj TMDS (HDMI OUT)"],["hdmi_out_data_p/n[0]","K17 / K18","TMDS_33","Canal 0"],
 ["hdmi_out_data_p/n[1]","K19 / J19","TMDS_33","Canal 1"],["hdmi_out_data_p/n[2]","J18 / H18","TMDS_33","Canal 2"],
 ["leds[0] / leds[1]","R14 / P14","LVCMOS33","LD0 / LD1"],["iic_codec_scl_io / sda_io","U9 / T9","LVCMOS33 + pull-up","I2C del códec"],
 ["audio_mclk","U5","LVCMOS33","MCLK del códec"],["audio_bclk / audio_lrclk","R18 / T17","LVCMOS33","Relojes I2S"],["audio_sdata","G18","LVCMOS33","Datos I2S hacia el DAC"],
 ["codec_addr[0] / [1]","M17 / M18","LVCMOS33","Dirección I2C del códec (0x3B)"],["btns_4bits","D19, D20, L20, L19","(board files)","BTN0–BTN3"]]))
reset(); H.append("<h2>Resumen de controles</h2>")
H.append(table(["Acción","Teclado","Mando VR-PARK (vertical)","Botón de la placa"],[
 ["Mover / girar","WASD, flechas","Stick","—"],["Disparar","Ctrl","Botón 0","BTN0"],["Usar / abrir","Espacio, E","Botón 3","BTN1"],
 ["Correr","Shift","Botón 4","—"],["Aceptar","Enter","Botón 1","BTN2"],["Menú","Esc","Botón 11","BTN3"],["Mapa","Tab","—","—"]]))
reset(); H.append("<h2>Créditos y licencias</h2>")
H.append(table(["Componente","Origen","Licencia"],[
 ["DOOM / DOOM1.WAD (shareware)","id Software","Shareware de libre distribución"],
 ["doomgeneric","github.com/ozkl/doomgeneric (commit e257a09)","GPL v2"],
 ["rgb2dvi + interfaz TMDS","Digilent vivado-library","MIT"],
 ["Pines del XDC","base.xdc oficial de PYNQ-Z2 (Xilinx/PYNQ)","BSD-3"],
 ["Secuencia de configuración del ADAU1761","Driver audio_adau1761 de PYNQ","BSD-3"],
 ["Port, i2s_tx, módulo de sonido, keybridge, XDC y script Tcl","Esta práctica","GPL v2"],
 ["Guion, descripción de archivos y diagramas","Esta práctica","CC BY 4.0"]]))
reset(); H.append("<h2 id='legal'>Licencias y aviso legal</h2>")
H.append(f"""<p><b>Licencias.</b> El código propio de la práctica (el port a PYNQ-Z2, el módulo de sonido, <code>i2s_tx.v</code>,
los scripts de Python, el XDC y el script Tcl) se distribuye bajo la <b>GNU General Public License v2</b>, la misma licencia
que doomgeneric, con el que se enlaza. Esta documentación (guion, descripción de archivos y diagramas) se distribuye bajo la
licencia <b>Creative Commons Reconocimiento 4.0 Internacional (CC BY 4.0)</b>: puede copiarse, adaptarse y redistribuirse
siempre que se cite al autor, {AUTHOR}. Los componentes de terceros conservan sus licencias originales, indicadas en la
tabla anterior.</p>
<p><b>Aviso legal.</b> DOOM es una marca registrada de id Software LLC, empresa de ZeniMax Media. Esta práctica es un
proyecto independiente y no está afiliada, patrocinada ni respaldada por id Software, ZeniMax Media, AMD/Xilinx, Digilent
ni TUL; todas las marcas citadas pertenecen a sus respectivos propietarios. El paquete no incluye ningún archivo de datos
del juego: <code>DOOM1.WAD</code> se descarga por separado y su uso está sujeto a las condiciones de id Software.</p>
<p>El material se ofrece «tal cual», sin garantía de ningún tipo. El autor no se hace responsable de daños en el hardware,
pérdidas de datos ni de cualquier otro perjuicio derivado de su uso. Antes de ponerte los auriculares en la Etapa 4,
conviene bajar el volumen.</p>
<p><b>Uso de inteligencia artificial.</b> En la elaboración de esta práctica se ha utilizado un asistente de inteligencia
artificial (Claude, de Anthropic) como apoyo en la escritura del código, la redacción de la documentación y la búsqueda de
información. La definición de los requisitos, las decisiones finales, el montaje y la validación en la placa real, la
depuración y la revisión de todo el material corresponden al autor, que asume la responsabilidad de su contenido.</p>
<p>Contacto: {AUTHOR} · <a href="mailto:{EMAIL}">{EMAIL}</a></p>""")

# ------------------------------------------------------------------ ANEXO D
H.append('<h1 id="anexD">Anexo D · Un poco de historia: DOOM y doomgeneric</h1>')
H.append("""<h2>El DOOM original</h2>
<p>El 10 de diciembre de 1993, id Software, el estudio de John Carmack y John Romero que un año antes había lanzado
<i>Wolfenstein 3D</i>, publicó el primer episodio de <b>DOOM</b>, <i>Knee-Deep in the Dead</i>, como shareware. DOOM no
inventó los juegos de disparos en primera persona, pero fijó sus bases: un motor 3D muy rápido para los PC de la época,
partidas en red y un formato de datos separado del ejecutable, los ficheros <b>WAD</b>, que permitió a miles de
aficionados crear sus propios niveles y modificaciones.</p>
<p>Su papel en la historia de la programación llegó unos años después. El <b>código fuente se publicó el 23 de diciembre
de 1997</b>, primero con una licencia sin ánimo de lucro, y John Carmack permitió relanzarlo bajo la <b>GNU GPL el 3 de
octubre de 1999</b>. Ese mismo día de 1997 apareció el primer <i>source port</i>, y después llegaron Boom, ZDoom y muchos
otros. Con el código disponible, cualquiera podía modificar el juego, eliminar sus limitaciones técnicas y añadir
funciones nuevas.</p>
<h2>«¿Pero corre DOOM?»</h2>
<p>El código de DOOM está escrito en C portable, cabe en pocos megabytes de RAM y, en esencia, solo necesita un
framebuffer y un reloj. Por eso se convirtió en la prueba de referencia para cualquier aparato con pantalla, hasta el
punto de que la pregunta «¿corre DOOM?» es ya una broma clásica entre ingenieros. Se ha ejecutado en calculadoras,
cajeros automáticos, frigoríficos, osciloscopios, adaptadores HDMI y hasta en un <b>test de embarazo</b>.</p>
<p>En septiembre de 2020, Foone Turing mostró DOOM en la pantalla de un test de embarazo digital Equate. El caso tiene
matices que vale la pena conocer. El primer vídeo no era el juego, sino una grabación reproducida, y para conseguirlo
hubo que sustituir la pantalla y el microcontrolador: según su autor, la CPU original no se podía reprogramar y el LCD
solo era capaz de mostrar cuatro símbolos. El 7 de septiembre publicó un segundo vídeo en el que sí se jugaba, con un
teclado externo y una pantalla monocroma de 128×32. Del test original solo se conservaba la carcasa, pero el ejemplo se
hizo enormemente popular.</p>
<h2>doomgeneric: DOOM listo para portar</h2>
<p>Esta práctica no parte del código de 1993, sino de <b>doomgeneric</b>, de ozkl (GPLv2), que es el resultado de una
cadena de ports: <i>Chocolate Doom</i>, un port muy fiel al original, dio lugar a <i>fbDOOM</i> (Maxime Vincent),
pensado para el framebuffer de Linux; doomgeneric es un fork de fbDOOM que se presenta como «Easily portable doom».</p>
<p>Su idea principal es aislar todo lo que depende de la plataforma detrás de unas pocas funciones. Un port implementa
<code>DG_Init</code>, <code>DG_DrawFrame</code>, <code>DG_SleepMs</code>, <code>DG_GetTicksMs</code> y
<code>DG_GetKey</code> (más <code>DG_SetWindowTitle</code>, opcional), y el programa principal llama una vez a
<code>doomgeneric_Create()</code> y después a <code>doomgeneric_Tick()</code> en bucle. El port de esta práctica implementa las seis
en <code>doomgeneric_zynq.c</code>; la mayor parte del trabajo consiste en que detrás de esas funciones haya un hardware
real: VDMA, temporizador, UART y tarjeta SD.</p>
<h2>Precedentes en Zynq</h2>
<p>DOOM ya se había ejecutado en una PYNQ-Z2, pero <b>bajo Linux</b>: el port de tintotint (2025) usa la librería
libpynq de la TU/e y una pequeña pantalla LCD. En una Zynq UltraScale+ (ZCU102) se aceleró parte del juego en la lógica programable,
también con Linux en el ARM. No se ha encontrado ningún port bare-metal en la PYNQ-Z2.</p>
<h2>Referencias</h2>
<ul class="small">
<li>DoomWiki, «Doom source code»: doomwiki.org/wiki/Doom_source_code</li>
<li>TechSpot, «Is this Doom running on a pregnancy test kit?» (sept. 2020)</li>
<li>GameLuster, «Programmer makes original Doom playable on pregnancy test» (sept. 2020)</li>
<li>ozkl, doomgeneric: github.com/ozkl/doomgeneric</li>
<li>tintotint, «Rocking My Baby to Industrial Metal»: tintotint.eu/programming/doom-libpynq/</li>
<li>Hackster, «Doom with hardware accelerators on FPGA» (ZCU102)</li>
<li>Can It Run Doom? — archivo de ports: canitrundoom.org</li>
</ul>""")
H.append(f"<p class='small' style='margin-top:8mm'>{TITLE} · {AUTHOR} · {EMAIL}</p>")

doc = f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="author" content="{AUTHOR}"><meta name="description" content="Guion de practicas"><title>{TITLE}</title><link rel="stylesheet" href="style.css"></head><body>{"".join(H)}</body></html>'
open(os.path.join(HERE, "guion.html"), "w", encoding="utf-8").write(doc)
HTML(os.path.join(HERE, "guion.html"), base_url=HERE + "/").write_pdf(
    OUTDIR + "/Freakypractica_DOOM_PYNQ-Z2_Guion.pdf")
print("ok")
