#!/usr/bin/env python3
# Genera Freakypractica_DOOM_PYNQ-Z2_Archivos_src.pdf
import os, html
from weasyprint import HTML

TITLE = "Freakypráctica: DOOM en PYNQ-Z2"
SUB = "Descripción de los archivos de src"
AUTHOR = "Javier Sanchis Muñoz"
EMAIL = "javio@javio.org"
import os
VARIANT = os.environ.get("VARIANT", "es")          # es: código en castellano · en: código en inglés
def V(es, en): return en if VARIANT == "en" else es
HERE = os.path.dirname(os.path.abspath(__file__))   # docs/fuentes
OUTDIR = os.path.dirname(HERE)                       # docs
DG = os.path.join(HERE, "..", "..", "sdk", "doomgeneric")

def c(t): return f"<code>{html.escape(t)}</code>"
def table(head, rows, cls=""):
    h = "".join(f"<th>{x}</th>" for x in head)
    r = "".join("<tr>" + "".join(f"<td>{x}</td>" for x in row) + "</tr>" for row in rows)
    return f'<table class="{cls}"><tr>{h}</tr>{r}</table>\n'
def box(kind, label, body): return f'<div class="box {kind}"><span class="lbl">{label}</span>{body}</div>\n'

H = []
H.append(f'''<div class="doctitle">{TITLE} · {SUB}</div>
<div class="cover"><div class="band"></div>
<div class="inner"><div class="kicker">DOCUMENTACIÓN COMPLEMENTARIA</div>
<div class="title">Freakypráctica:<br/>DOOM en PYNQ-Z2</div>
<div class="subtitle">Descripción de cada archivo de la carpeta <b>src</b> del proyecto Doom: qué hace,
qué funciones contiene y cómo encaja con el hardware de la PYNQ-Z2.</div></div>
<div class="meta"><b>Autor:</b> {AUTHOR}<br/><b>Contacto:</b> <a href="mailto:{EMAIL}" style="color:inherit">{EMAIL}</a><br/><b>Complemento de:</b> guion de la práctica</div></div>''')

# --------------------------------------------------------------- Visión general
H.append('<h1 id="vg">Visión general de la carpeta src</h1>')
H.append("""<p>Al terminar la Etapa 4, la carpeta <code>Doom\\src</code> del SDK contiene <b>84 archivos <code>.c</code>, 99 cabeceras <code>.h</code>
y el script del enlazador</b>. Se dividen en cuatro grupos:</p>""")
H.append(table(["Grupo","Archivos","Origen","Se copian en"],[
 ["Port a PYNQ-Z2","<code>doomgeneric_zynq.c</code>, <code>zynq_syscalls.c</code>","Escritos para esta práctica","Etapa 2 (<code>sdk\\src_port</code>)"],
 ["Sonido","<code>i_zynqsound.c</code>, <code>zynq_audio.c</code>, <code>zynq_audio.h</code>, <code>SDL_mixer.h</code>","Escritos para esta práctica","Etapa 4 (<code>sdk\\src_sonido</code>)"],
 ["Motor de DOOM","80 <code>.c</code> + 97 <code>.h</code>","doomgeneric (GPL v2), commit e257a09","Etapa 2 (<code>sdk\\doomgeneric</code>)"],
 ["Enlazador","<code>lscript.ld</code>","Generado por el SDK","Automático (apartado 2.5)"]]))
H.append("<h2>Cómo se conectan las piezas</h2>")
H.append("""<p>doomgeneric separa el juego de la plataforma mediante <b>seis funciones</b> que cada port debe implementar. En esta práctica
están en <code>doomgeneric_zynq.c</code>:</p>""")
H.append(table(["Función","La llama","Qué hace en la PYNQ-Z2"],[
 ["<code>DG_Init()</code>","<code>doomgeneric_Create()</code>","Arranca el temporizador y configura el VDMA (framebuffers)"],
 ["<code>DG_DrawFrame()</code>","<code>i_video.c</code> (cada frame)","Copia la imagen al framebuffer de 1280×720 y lo muestra"],
 ["<code>DG_GetTicksMs()</code> / <code>DG_SleepMs()</code>","<code>i_timer.c</code>","Tiempo en ms con el Global Timer del Cortex-A9"],
 ["<code>DG_GetKey()</code>","<code>i_input.c</code> (cada tic)","Devuelve pulsaciones de la UART (teclado/mando) y de los botones"],
 ["<code>DG_SetWindowTitle()</code>","<code>d_main.c</code>","Imprime el título del juego por la consola"]]))
H.append("""<p>Además, Doom usa la biblioteca C estándar (<code>fopen</code>, <code>fread</code>, <code>malloc</code>, <code>printf</code>…). <code>zynq_syscalls.c</code>
redirige las operaciones de archivo a la tarjeta SD, y el sonido entra por la interfaz <code>sound_module_t</code> de <code>i_sound.c</code>,
que implementa <code>i_zynqsound.c</code>.</p>""")
H.append("<h2>Símbolos de compilación</h2>")
H.append(table(["Símbolo","Archivos afectados","Efecto"],[
 ["<code>DOOMGENERIC_RESX=960</code>, <code>DOOMGENERIC_RESY=600</code>","doomgeneric.h y todo el motor","Tamaño de la imagen de Doom (320×200 escalado ×3)"],
 ["<code>BTN_GPIO_BASEADDR=…</code>","doomgeneric_zynq.c","Activa la lectura de BTN0–BTN3"],
 ["<code>FEATURE_SOUND</code>","i_sound.c, m_config.c","Registra el módulo de sonido <code>DG_sound_module</code>"]]))

# --------------------------------------------------------------- Port
H.append('<h1 id="port">Archivos del port (Etapa 2)</h1>')
H.append("<h2>doomgeneric_zynq.c</h2>")
H.append(box("goal","PAPEL","<p>Es el «pegamento» entre Doom y el hardware: vídeo por VDMA, tiempo, teclado por UART, botones y la función <code>main()</code>. ~380 líneas.</p>"))
H.append(table(["Función","Descripción"],[
 ["<code>main()</code>","Monta la SD (<code>zynq_fs_init</code>), añade <code>@doomargs.txt</code> si existe en la SD, llama a <code>doomgeneric_Create()</code> y después a <code>doomgeneric_Tick()</code> en un bucle infinito."],
 ["<code>vdma_init()</code>","Reset suave del VDMA (con timeout y mensaje de diagnóstico), borra los 2 framebuffers, activa el modo <i>park</i> y programa direcciones, <i>stride</i>, HSIZE y VSIZE (escribir VSIZE arranca la transferencia)."],
 ["<code>DG_Init()</code>","Guarda el instante inicial del Global Timer y llama a <code>vdma_init()</code>."],
 ["<code>DG_DrawFrame()</code>","Copia <code>DG_ScreenBuffer</code> (960×600) centrado en el framebuffer trasero aplicando <code>SWIZZLE()</code>, vuelca la caché de datos a DDR (<code>Xil_DCacheFlushRange</code>) y escribe el registro <i>park</i> para mostrarlo en el siguiente frame. Imprime el estado del VDMA en los frames 100–104 y cada 2000."],
 ["<code>DG_GetTicksMs()</code>, <code>DG_SleepMs()</code>","Milisegundos desde el arranque con <code>XTime_GetTime()</code>; espera activa."],
 ["<code>DG_GetKey()</code>","Llama a <code>uart_poll()</code> y <code>buttons_poll()</code> y entrega el siguiente evento de la cola (pulsado/soltado + tecla)."],
 ["<code>uart_poll()</code>","Lee el FIFO de la UART0 por registros. Máquina de estados para paquetes <code>[0xFA, pulsado, tecla]</code>; cualquier otro byte se trata como tecla de terminal."],
 ["<code>term_map()</code>, <code>hold_key()</code>, <code>term_release_expired()</code>","Modo terminal (PuTTY): traduce WASD/QE/F/espacio… a teclas de Doom y genera el «soltar» 180 ms después de la última repetición."],
 ["<code>buttons_poll()</code>","Lee el registro de datos del AXI GPIO y genera eventos al cambiar un botón: BTN0 disparar, BTN1 usar, BTN2 Enter, BTN3 Esc."],
 ["<code>key_push()</code>","Cola circular de 64 eventos de teclado."],
 ["<code>DG_SetWindowTitle()</code>","Imprime el título por la consola."]], "long"))
H.append(table(["Constante / macro","Valor","Significado"],[
 ["<code>VDMA_BASEADDR</code>","<code>XPAR_AXI_VDMA_0_BASEADDR</code>","Base del VDMA (de <code>xparameters.h</code>)"],
 ["<code>UART_BASEADDR</code>","<code>STDIN_BASEADDRESS</code> (UART0, 0xE000_0000)","UART de consola y teclas"],
 ["<code>SCREEN_W</code> × <code>SCREEN_H</code>","1280 × 720 (720p, fijo)","Tamaño del framebuffer"],
 ["<code>FB_COUNT</code>","2","Framebuffers (= <i>Frame Buffers</i> del VDMA)"],
 ["<code>SWIZZLE(p)</code>","0x00RRGGBB → {R,B,G}","Orden de color que esperan AXI4-Stream Video y rgb2dvi"],
 ["Registros VDMA","CR 0x00, SR 0x04, PARK 0x28, VSIZE 0x50, HSIZE 0x54, STRIDE 0x58, ADDR 0x5C+","Mapa de registros MM2S (PG020)"]]))
H.append(box("why","DETALLE","<p>El VDMA se maneja por registros en lugar de con el driver de Xilinx para no depender de la versión del SDK. La caché se vuelca porque el VDMA lee la DDR directamente, sin pasar por las cachés L1/L2 del ARM.</p>"))
H.append("<h2>zynq_syscalls.c</h2>")
H.append(box("goal","PAPEL","<p>Hace que <code>fopen()</code>, <code>fread()</code>, <code>fwrite()</code>, <code>remove()</code>, <code>rename()</code> y <code>mkdir()</code> de Doom trabajen sobre la tarjeta SD (FatFs/xilffs), sin modificar el código del juego. ~250 líneas.</p>"))
H.append(table(["Función","Descripción"],[
 ["<code>zynq_fs_init()</code>","Monta la unidad <code>0:/</code> con <code>f_mount</code>. Si falla imprime <code>f_mount error N</code> (13 = la SD no es FAT)."],
 ["<code>_open()</code>, <code>_close()</code>","Traducen los flags POSIX (<code>O_RDONLY</code>, <code>O_CREAT</code>, <code>O_TRUNC</code>, <code>O_APPEND</code>…) a modos FatFs. Hasta 8 archivos abiertos (descriptores 3 a 10)."],
 ["<code>_read()</code>, <code>_write()</code>","Descriptores 1 y 2 (stdout/stderr): <code>_write</code> envía a la UART y añade <code>\\r</code> antes de <code>\\n</code>; leer de stdin devuelve 0 (las teclas van por otro camino). Resto de descriptores: <code>f_read</code>/<code>f_write</code> sobre la SD."],
 ["<code>_lseek()</code>, <code>_fstat()</code>, <code>_stat()</code>, <code>_isatty()</code>","Posicionamiento, tamaño y tipo de archivo."],
 ["<code>_rename()</code>, <code>_link()</code>, <code>_unlink()</code>, <code>unlink()</code>","newlib implementa <code>rename()</code> como <code>_link</code> + <code>_unlink</code>: <code>_link</code> hace el renombrado real y «absorbe» el borrado posterior del nombre antiguo. Lo usa Doom al guardar partida."],
 ["<code>mkdir()</code>","Crea directorios (Doom crea <code>.savegame/</code>)."],
 ["<code>norm_path()</code>","Normaliza rutas de Doom: <code>./a/./b/</code> → <code>a/b</code>, <code>.</code> → raíz."],
 ["<code>fr_to_errno()</code>","Convierte códigos de error de FatFs en <code>errno</code>."]], "long"))
H.append(box("why","DETALLE","<p>Funciona porque el BSP standalone de Xilinx declara estas funciones como <code>__attribute__((weak))</code>: una definición normal en el proyecto las sustituye. Incluye una capa de compatibilidad para la FatFs R0.11 del SDK 2018.x (sin <code>FSIZE_t</code> ni <code>f_size</code>) y la R0.13+ de Vitis.</p>"))

# --------------------------------------------------------------- Sonido
H.append('<h1 id="snd">Archivos de sonido (Etapa 4)</h1>')
H.append("<h2>i_zynqsound.c</h2>")
H.append(box("goal","PAPEL","<p>Módulo de sonido de Doom (<code>DG_sound_module</code>): mezclador software de efectos. También define un módulo de música vacío (<code>DG_music_module</code>) y las variables <code>use_libsamplerate</code> y <code>libsamplerate_scale</code> que el motor espera con <code>FEATURE_SOUND</code>. ~250 líneas.</p>"))
H.append(table(["Función","Descripción"],[
 ["<code>Zynq_Init()</code>","Llama a <code>audio_init()</code>. Si el hardware no responde, devuelve falso y Doom sigue en silencio."],
 ["<code>Zynq_CacheSounds()</code>, <code>CacheSFX()</code>","Al arrancar carga todos los efectos del WAD (formato DMX: cabecera 0x0003, frecuencia, longitud, 16 bytes de relleno) y los copia a memoria propia. Imprime <code>" + V("I_Zynq: N efectos de sonido cargados","I_Zynq: N sound effects loaded") + "</code>."],
 ["<code>Zynq_StartSound()</code>","Asigna un efecto a un canal (16 canales) con su paso de remuestreo (frecuencia del efecto / 48.828 Hz, en coma fija 16.16)."],
 ["<code>Zynq_UpdateSoundParams()</code>, <code>SetVolume()</code>","Volumen izquierdo/derecho a partir de volumen (0–127) y separación (0–254), igual que Chocolate Doom."],
 ["<code>Zynq_Update()</code>","En cada tic: calcula cuántas muestras faltan para tener 60 ms en el FIFO, mezcla los canales activos con interpolación lineal, satura a 16 bits y escribe las tramas estéreo con <code>audio_write()</code>."],
 ["<code>Zynq_StopSound()</code>, <code>Zynq_SoundIsPlaying()</code>","Control de canales."],
 ["<code>GetSfxLumpName()</code>, <code>Zynq_GetSfxLumpNum()</code>","Nombre del efecto en el WAD (prefijo <code>ds</code>, p. ej. <code>dspistol</code>)."]], "long"))
H.append("<h2>zynq_audio.c / zynq_audio.h</h2>")
H.append(box("goal","PAPEL","<p>Driver del hardware de audio: configura el códec ADAU1761 por I2C y escribe muestras en el AXI4-Stream FIFO. Si <code>xparameters.h</code> no contiene el FIFO o el I2C, compila una versión vacía. ~140 líneas.</p>"))
H.append(table(["Función / definición","Descripción"],[
 ["<code>AUDIO_RATE</code> (48828)","Frecuencia de muestreo: 100 MHz / 2048, generada por <code>i2s_tx.v</code>."],
 ["<code>audio_init()</code>","Inicia el I2C del PS (<code>XIicPs</code>, 100 kHz), escribe el registro R0 del códec (MCLK directo, 256×fs); si el códec no responde (sin ACK), desactiva el audio. Si responde, lee R0 y lo muestra por consola. Luego configura relojes, puerto serie esclavo I2S, mezcladores, DAC y salida de auriculares (0 dB), y resetea el FIFO."],
 ["<code>codec_write()</code>, <code>codec_read()</code>","Escritura y lectura de registros del ADAU1761 (dirección I2C 0x3B, subdirección 0x40xx)."],
 ["<code>audio_fill_level()</code>, <code>audio_capacity()</code>","Muestras pendientes y capacidad del FIFO (registro TDFV)."],
 ["<code>audio_write()</code>","Escribe N tramas en TDFD y la longitud en bytes en TLR, que envía el paquete al <code>i2s_tx</code>."]]))
H.append(table(["Registro FIFO","Offset","Uso"],[["ISR","0x00","Borrar interrupciones"],["TDFR","0x08","Reset del FIFO de transmisión (0xA5)"],
 ["TDFV","0x0C","Huecos libres"],["TDFD","0x10","Datos"],["TLR","0x14","Longitud del paquete → envío"],["SRR","0x28","Reset del core (0xA5)"]]))
H.append("<h2>SDL_mixer.h</h2>")
H.append("<p>Cabecera <b>vacía a propósito</b>. <code>i_sound.c</code> la incluye cuando <code>FEATURE_SOUND</code> está definido porque el port original de doomgeneric usaba SDL. Aquí no se usa SDL; el archivo solo evita el error de cabecera inexistente.</p>")
H.append(box("warn","ATENCIÓN","<p>En el doomgeneric original la línea es <code>#include &lt;SDL_mixer.h&gt;</code>; con ángulos el compilador no busca en la carpeta del propio archivo. El <code>i_sound.c</code> del paquete está cambiado a <code>#include \"SDL_mixer.h\"</code>.</p>"))
H.append("<h2>Relacionado: i2s_tx.v (Vivado, no está en src)</h2>")
H.append("<p>Módulo Verilog de 73 líneas. Con un contador de 11 bits a 100 MHz genera MCLK (÷8 = 12,5 MHz), BCLK (÷32 = 3,125 MHz) y LRCLK (÷2048 = 48,828 kHz). En cada trama acepta una palabra del FIFO (<code>tdata[31:16]</code> = izquierdo, <code>[15:0]</code> = derecho) y la envía en formato I2S estándar, cambiando SDATA en el flanco de bajada de BCLK. Si no hay datos, envía silencio. Fija <code>codec_addr = 11</code> (dirección I2C 0x3B).</p>")

# --------------------------------------------------------------- lscript
H.append('<h1 id="ld">lscript.ld</h1>')
H.append("<p>Script del enlazador generado por el SDK (<i>Generate Linker Script</i>). Coloca todo el programa en la DDR (<code>ps7_ddr_0</code>) y fija:</p>")
H.append(table(["Parámetro","Valor","Motivo"],[["<code>_HEAP_SIZE</code>","0x4000000 (64 MB)","Zona de memoria de Doom, efectos de sonido, buffers de FatFs y de newlib"],
 ["<code>_STACK_SIZE</code>","0x100000 (1 MB)","El renderizador de Doom usa bastante pila"],
 ["Framebuffers","~7,4 MB en <code>.bss</code>","2 × 1280 × 720 × 4 bytes, alineados a 64 bytes"]]))
H.append(box("warn","ATENCIÓN","<p>Si se borra <code>lscript.ld</code>, la compilación falla con <i>No hay ninguna regla para construir el objetivo ../src/lscript.ld</i>. Se regenera con <i>Generate Linker Script</i>.</p>"))

# --------------------------------------------------------------- doomgeneric
DESC = {
 "am_map":"Automapa (tecla Tab): dibuja el plano del nivel en pantalla, zoom y seguimiento del jugador.",
 "config":"Configuración de compilación generada originalmente por autotools (nombre y versión del paquete). Solo cabecera.",
 "d_englsh":"Todos los textos del juego en inglés (mensajes, menús, finales). Solo cabecera.",
 "d_event":"Cola de eventos de entrada (teclado, ratón, joystick) que el juego consume en cada tic.",
 "d_items":"Tabla de armas: munición que usan y estados de animación de cada arma.",
 "d_iwad":"Busca el archivo IWAD (doom1.wad, doom.wad, doom2.wad, freedoom…) y detecta qué juego es.",
 "d_loop":"Bucle principal de tics: ejecuta la lógica a 35 tics por segundo y sincroniza con el tiempo real.",
 "d_main":"Programa principal: <code>D_DoomMain()</code> inicializa todos los subsistemas y <code>D_Display()</code> dibuja cada frame.",
 "d_mode":"Tipos de juego y modos (shareware, registrado, Doom II…) y sus límites.",
 "d_net":"Gestión de la partida en red (aquí siempre un único jugador local).",
 "d_player":"Estructura <code>player_t</code>: estado completo del jugador. Solo cabecera.",
 "d_textur":"Definiciones de texturas. Solo cabecera.",
 "d_think":"Estructura base <code>thinker_t</code> de los objetos que «piensan» cada tic. Solo cabecera.",
 "d_ticcmd":"Estructura <code>ticcmd_t</code>: órdenes del jugador en un tic (moverse, girar, disparar). Solo cabecera.",
 "deh_main":"Interfaz de DeHackEd (parches del ejecutable). Desactivado; solo cabecera.",
 "deh_misc":"Valores modificables por DeHackEd. Solo cabecera.",
 "deh_str":"Sustitución de textos de DeHackEd; sin DeHackEd, <code>DEH_String(x)</code> devuelve <code>x</code>. Solo cabecera.",
 "doom":"Cabecera general que agrupa las definiciones básicas. Solo cabecera.",
 "doomdata":"Estructuras de los datos de mapa del WAD (vértices, líneas, sectores, cosas). Solo cabecera.",
 "doomdef":"Constantes básicas: versión, dificultades, resolución original 320×200 y estados del juego.",
 "doomfeatures":"Activa o desactiva funciones (DeHackEd, multijugador, sonido). Solo cabecera.",
 "doomgeneric":"Núcleo de doomgeneric: reserva <code>DG_ScreenBuffer</code> y define <code>doomgeneric_Create()</code> y <code>doomgeneric_Tick()</code>. La cabecera declara las funciones <code>DG_*</code> que implementa el port.",
 "doomkeys":"Códigos de tecla de Doom (<code>KEY_FIRE</code>, <code>KEY_USE</code>, flechas…). Los usan el port y <code>keybridge.py</code>. Solo cabecera.",
 "doomstat":"Variables globales del estado del juego (modo, episodio, nivel, jugadores).",
 "doomtype":"Tipos básicos (<code>boolean</code>, <code>byte</code>, <code>pixel_t</code>…). Solo cabecera.",
 "dstrings":"Cadenas globales (mensajes de salida, nombres de archivo de partidas).",
 "dummy":"Funciones vacías de subsistemas no usados (p. ej. configuración de Timidity).",
 "f_finale":"Pantallas y textos finales al completar un episodio.",
 "f_wipe":"Efecto de «derretido» de pantalla al empezar o terminar un nivel.",
 "g_game":"Lógica de partida: nuevo juego, carga y guardado, cambio de nivel, construcción de <code>ticcmd</code> desde las teclas.",
 "gusconf":"Configuración de la Gravis UltraSound (no usada). Solo cabecera.",
 "hu_lib":"Biblioteca de widgets de texto del HUD (líneas de mensaje, entrada de texto).",
 "hu_stuff":"HUD: mensajes en pantalla, nombre del nivel, chat.",
 "i_cdmus":"Música desde CD de audio (no se usa en este port).",
 "i_endoom":"Pantalla de texto ENDOOM al salir (no se muestra en este port).",
 "i_input":"Entrada: llama a <code>DG_GetKey()</code> en cada tic y convierte las teclas en eventos de Doom.",
 "i_joystick":"Joystick nativo (no usado: el mando llega como teclas por la UART).",
 "i_scale":"Rutinas de escalado de pantalla de Chocolate Doom (1× a 5×). El escalado ×3 de este port lo hace <code>i_video.c</code>.",
 "i_sound":"Capa de sonido: elige el módulo de efectos y música y reenvía las llamadas. Con <code>FEATURE_SOUND</code> usa <code>DG_sound_module</code> de <code>i_zynqsound.c</code>. <b>Modificado:</b> <code>#include \"SDL_mixer.h\"</code>.",
 "i_swap":"Conversión de orden de bytes (el ARM es little-endian como el PC). Solo cabecera.",
 "i_system":"Servicios de sistema: reserva de la zona de memoria (<code>I_ZoneBase</code>, 6 MB), errores fatales y salida.",
 "i_timer":"Tiempo del juego: <code>I_GetTime()</code> y <code>I_GetTimeMS()</code> a partir de <code>DG_GetTicksMs()</code>.",
 "i_video":"Vídeo: convierte la pantalla de 8 bits con paleta a 32 bits, la escala ×3 en <code>DG_ScreenBuffer</code> y llama a <code>DG_DrawFrame()</code>.",
 "info":"Tablas de estados, sprites y propiedades de todos los objetos (monstruos, objetos, proyectiles).",
 "m_argv":"Argumentos de línea de comandos y archivos de respuesta (<code>@doomargs.txt</code>).",
 "m_bbox":"Cajas de colisión (<i>bounding boxes</i>).",
 "m_cheat":"Detección de trucos (iddqd, idkfa…).",
 "m_config":"Lectura y escritura de la configuración (<code>.default.cfg</code>) y asociación de variables.",
 "m_controls":"Variables de controles: qué tecla hace cada acción.",
 "m_fixed":"Aritmética de coma fija 16.16 que usa todo el motor.",
 "m_menu":"Menús del juego: principal, opciones, guardar y cargar, sliders.",
 "m_misc":"Utilidades: archivos (<code>M_FileExists</code>, <code>M_MakeDirectory</code>), cadenas y conversiones.",
 "m_random":"Tabla de números pseudoaleatorios del juego original (comportamiento determinista).",
 "memio":"Archivos en memoria (lectura y escritura de buffers como si fueran archivos).",
 "mus2mid":"Conversión de música MUS a MIDI. Solo cabecera: el <code>.c</code> no se compila (no hay música).",
 "net_client":"Multijugador (desactivado). Solo cabecera.","net_dedicated":"Multijugador (desactivado). Solo cabecera.",
 "net_defs":"Definiciones de red (desactivado). Solo cabecera.","net_gui":"Multijugador (desactivado). Solo cabecera.",
 "net_io":"Multijugador (desactivado). Solo cabecera.","net_loop":"Multijugador (desactivado). Solo cabecera.",
 "net_packet":"Multijugador (desactivado). Solo cabecera.","net_query":"Multijugador (desactivado). Solo cabecera.",
 "net_sdl":"Multijugador (desactivado). Solo cabecera.","net_server":"Multijugador (desactivado). Solo cabecera.",
 "p_ceilng":"Techos móviles: bajar, aplastar y subir.","p_doors":"Puertas: abrir, cerrar, puertas con llave.",
 "p_enemy":"Inteligencia artificial de los monstruos y funciones de acción (atacar, perseguir, morir).",
 "p_floor":"Suelos móviles y escaleras que se elevan.","p_inter":"Interacciones: recoger objetos, recibir daño, muertes.",
 "p_lights":"Efectos de iluminación de sectores (parpadeo, destellos, brillo).",
 "p_local":"Definiciones compartidas de la simulación. Solo cabecera.",
 "p_map":"Movimiento y colisiones de objetos; disparos y puntería.","p_maputl":"Utilidades de geometría del mapa para colisiones.",
 "p_mobj":"Objetos móviles (<code>mobj_t</code>): crear, mover y eliminar.","p_plats":"Plataformas y ascensores.",
 "p_pspr":"Sprites del arma en primera persona y su animación.","p_saveg":"Guardado y carga del estado de partida.",
 "p_setup":"Carga de un nivel desde el WAD: geometría, cosas, BSP.","p_sight":"Línea de visión (si un monstruo ve al jugador).",
 "p_spec":"Sectores y líneas especiales: daño, secretos, activadores.","p_switch":"Interruptores y botones de las paredes.",
 "p_telept":"Teletransportadores.","p_tick":"Ejecuta todos los <i>thinkers</i> en cada tic.","p_user":"Movimiento del jugador a partir de sus órdenes.",
 "r_bsp":"Recorrido del árbol BSP para decidir qué se dibuja.","r_data":"Carga de texturas, flats y colormaps.",
 "r_defs":"Estructuras del renderizador. Solo cabecera.","r_draw":"Dibujo de columnas y tramos de píxeles (el bucle más caliente).",
 "r_local":"Definiciones compartidas del renderizador. Solo cabecera.","r_main":"Renderizador principal: cámara, proyección, frame.",
 "r_plane":"Suelos y techos (<i>visplanes</i>).","r_segs":"Paredes (segmentos).","r_sky":"Cielo.",
 "r_state":"Estado del renderizador. Solo cabecera.","r_things":"Sprites de objetos y monstruos.",
 "s_sound":"Lógica de sonido del juego: qué efecto suena, en qué canal, con qué volumen y panorama según la distancia. Llama a <code>I_StartSound()</code> e <code>I_UpdateSound()</code>.",
 "sha1":"Hash SHA-1 (comprobaciones de WAD).","sounds":"Tablas de efectos de sonido y músicas del juego.",
 "st_lib":"Widgets de la barra de estado (números, porcentajes, iconos).","st_stuff":"Barra de estado: salud, munición, armadura, cara del marine.",
 "statdump":"Volcado de estadísticas de partida (depuración).","tables":"Tablas trigonométricas precalculadas (seno, tangente).",
 "v_patch":"Formato de imagen <i>patch</i> del WAD. Solo cabecera.","v_video":"Primitivas de dibujo en la pantalla de 320×200 (patches, bloques).",
 "w_checksum":"Suma de comprobación de los WAD cargados.","w_file":"Abstracción de acceso a archivos WAD.",
 "w_file_stdc":"Acceso a WAD con <code>fopen</code>/<code>fread</code>; gracias a <code>zynq_syscalls.c</code> lee de la SD.",
 "w_main":"Carga de los WAD indicados al arrancar.","w_merge":"Mezcla de PWAD (no usada). Solo cabecera.",
 "w_wad":"Gestión de <i>lumps</i> del WAD: buscar por nombre, cargar en memoria.","wi_stuff":"Pantalla de intermedio entre niveles (estadísticas).",
 "z_zone":"Gestor de memoria por zonas de Doom (etiquetas <code>PU_STATIC</code>, <code>PU_CACHE</code>…).",
}
groups = [("Arranque y bucle principal (d_*, doom*)", ["d_","doom","dstrings","dummy","config","info","sounds","tables"]),
          ("Interfaz con la plataforma (i_*)", ["i_"]),
          ("Simulación del juego (p_*, g_game)", ["p_","g_game"]),
          ("Renderizador (r_*, v_*)", ["r_","v_"]),
          ("Interfaz de usuario (m_*, hu_*, st_*, am_map, f_*, wi_stuff)", ["m_","hu_","st_","am_map","f_","wi_"]),
          ("Sonido, WAD y memoria (s_*, w_*, z_zone, memio)", ["s_","w_","z_","memio"]),
          ("Otros (deh_*, net_*, sha1, statdump, gusconf, mus2mid)", ["deh_","net_","sha1","statdump","gusconf","mus2mid"])]
files = sorted(os.listdir(DG))
bases = sorted({f[:-2] for f in files if f.endswith((".c", ".h"))})
used = set()
H.append('<h1 id="dg">Motor de DOOM: archivos de doomgeneric</h1>')
H.append(f"""<p>Código fuente de doomgeneric (basado en Chocolate Doom), sin cambios salvo una línea de <code>i_sound.c</code>. No es necesario modificarlos
para la práctica, pero conviene saber qué hace cada uno. La columna <b>Archivos</b> indica si existe <code>.c</code>, <code>.h</code> o ambos.
En total: <b>{sum(f.endswith('.c') for f in files)} .c</b> y <b>{sum(f.endswith('.h') for f in files)} .h</b>. Los marcados en negrita son los
que tocan directamente al port.</p>""")
KEY = {"doomgeneric","doomkeys","i_input","i_video","i_timer","i_sound","i_system","w_file_stdc","m_misc","s_sound","d_main","m_argv","d_iwad"}
for gname, prefixes in groups:
    rows = []
    for b in bases:
        if b in used: continue
        if any(b.startswith(p) for p in prefixes):
            used.add(b)
            ext = " + ".join(e for e in (".c", ".h") if f"{b}{e}" in files)
            name = f"<b>{b}</b>" if b in KEY else b
            rows.append([f"<code>{name}</code>", ext, DESC.get(b, "—")])
    H.append(f"<h2>{gname}</h2>")
    H.append(table(["Módulo", "Archivos", "Descripción"], rows, "long"))
left = [b for b in bases if b not in used]
assert not left, left
missing = [b for b in bases if b not in DESC]
assert not missing, missing
H.append("<h2>Archivos de doomgeneric que NO se incluyen</h2>")
H.append(table(["Archivo","Motivo"],[["<code>doomgeneric_sdl.c</code>, <code>_win.c</code>, <code>_xlib.c</code>, <code>_allegro.c</code>, <code>_emscripten.c</code>, <code>_linuxvt.c</code>, <code>_soso.c</code>, <code>_sosox.c</code>","Ports a otras plataformas; los sustituye <code>doomgeneric_zynq.c</code>"],
 ["<code>i_sdlsound.c</code>, <code>i_sdlmusic.c</code>, <code>i_allegrosound.c</code>, <code>i_allegromusic.c</code>","Sonido con SDL o Allegro; los sustituye <code>i_zynqsound.c</code>"],
 ["<code>gusconf.c</code>, <code>mus2mid.c</code>, <code>icon.c</code>","Dependen de bibliotecas no disponibles o no se usan"]]))

H.append("<h1 id='legal'>Licencias y aviso legal</h1>")
H.append(f"""<p>El código propio de la práctica se distribuye bajo la <b>GNU General Public License v2</b>, la misma licencia
que doomgeneric. Este documento se distribuye bajo la licencia <b>Creative Commons Reconocimiento 4.0 Internacional
(CC BY 4.0)</b>. Los componentes de terceros (doomgeneric, rgb2dvi de Digilent, archivos derivados de Xilinx/PYNQ)
conservan sus licencias originales, detalladas en el Anexo C del guion.</p>
<p>DOOM es una marca registrada de id Software LLC, empresa de ZeniMax Media. Esta práctica es un proyecto independiente y
no está afiliada, patrocinada ni respaldada por id Software, ZeniMax Media, AMD/Xilinx, Digilent ni TUL. El material se
ofrece «tal cual», sin garantía de ningún tipo.</p>
<p>En la elaboración de esta práctica se ha utilizado un asistente de inteligencia artificial (Claude, de Anthropic) como
apoyo en la escritura del código, la redacción de la documentación y la búsqueda de información. La definición de los
requisitos, las decisiones finales, la validación en la placa real y la revisión de todo el material corresponden al
autor.</p>
<p>Autor: {AUTHOR} · <a href="mailto:{EMAIL}">{EMAIL}</a></p>""")
doc = f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="author" content="{AUTHOR}"><title>{TITLE} · {SUB}</title><link rel="stylesheet" href="style.css"></head><body>{"".join(H)}</body></html>'
open(os.path.join(HERE, "archivos.html"),"w",encoding="utf-8").write(doc)
HTML(os.path.join(HERE, "archivos.html"), base_url=HERE + "/").write_pdf(OUTDIR + "/Freakypractica_DOOM_PYNQ-Z2_Archivos_src.pdf")
print("ok")
