# Apartados «Cómo funciona» de cada etapa y ampliación del Anexo B, en castellano (es) e inglés (en).
# Los importan build_guion.py y build_guide_en.py.

def _fig(src, cap):
    return f'<div class="fig"><img src="{src}"/><div class="cap">{cap}</div></div>'

def _tbl(head, rows):
    h = "".join(f"<th>{x}</th>" for x in head)
    r = "".join("<tr>" + "".join(f"<td>{x}</td>" for x in row) + "</tr>" for row in rows)
    return f"<table><tr>{h}</tr>{r}</table>"

HOW = {"es": {}, "en": {}}
ANNEX = {"es": "", "en": ""}

# =============================================================================== ETAPA 1
HOW["es"][1] = """<h2 class="how">Cómo funciona: el reparto entre PS y PL</h2>
<p>El Zynq-7020 reúne en un solo chip dos mundos. El <b>Processing System (PS)</b> es silicio fijo: dos núcleos ARM
Cortex-A9 a 650 MHz, el controlador de la memoria DDR y periféricos como la UART, el controlador de tarjetas SD, el I²C y
los temporizadores. La <b>lógica programable (PL)</b> es una FPGA de la familia Artix-7 en la que el bitstream crea los
circuitos que se necesiten. En esta práctica, DOOM se ejecuta en un núcleo del PS y la PL construye lo que la placa no
trae hecho: la PYNQ-Z2 no tiene ningún chip transmisor de HDMI, así que la señal sale directamente de los pines de la
FPGA, y el códec de audio necesita un flujo I²S que tampoco genera el PS.</p>
<p>PS y PL se comunican por buses <b>AXI</b>, y en el diseño se usan dos puertos con papeles distintos:</p>
""" + _tbl(["Puerto", "Quién manda", "Para qué se usa"], [
    ["<code>M_AXI_GP0</code>", "El ARM (maestro) hacia la PL", "Leer y escribir los registros de control del VDMA, del GPIO y del FIFO de audio. Cada bloque aparece en una dirección de memoria (0x4300_0000, 0x4120_0000, 0x43C0_0000)."],
    ["<code>S_AXI_HP0</code>", "La PL (maestro) hacia la DDR", "Que el VDMA lea los framebuffers directamente de la memoria, sin pasar por el procesador. Es un puerto de 64 bits pensado para mover mucho tráfico."]]) + """
<p>Mostrar 1280×720 píxeles de 4 bytes 60 veces por segundo supone leer unos <b>221 MB/s</b> de la DDR. El puerto HP0, a
100 MHz y 64 bits, admite en teoría 800 MB/s, así que va holgado y el ARM sigue teniendo acceso a la memoria para el juego.</p>
<p>El diseño tiene <b>tres dominios de reloj</b>: 100 MHz (<code>FCLK_CLK0</code>) para todo lo que habla AXI y para el
módulo de audio; 74,25 MHz, el reloj de píxel de 720p; y 371,25 MHz, el reloj serie de rgb2dvi. El paso del flujo de
píxeles del dominio de 100 MHz al de 74,25 MHz lo resuelve el FIFO interno del bloque <i>AXI4-Stream to Video Out</i>,
y por eso se configura en modo <i>Independent</i>. Por último, <b>EMIO</b> es el mecanismo que permite sacar un periférico
del PS por pines de la PL: el I²C del códec usa esa vía porque el códec está cableado a pines de la FPGA.</p>"""

HOW["en"][1] = """<h2 class="how">How it works: splitting the work between PS and PL</h2>
<p>The Zynq-7020 brings two worlds together on a single chip. The <b>Processing System (PS)</b> is fixed silicon: two ARM
Cortex-A9 cores at 650 MHz, the DDR memory controller and peripherals such as the UART, the SD card controller, I²C and
timers. The <b>programmable logic (PL)</b> is an Artix-7-class FPGA in which the bitstream creates whatever circuits are
needed. In this lab, DOOM runs on one PS core and the PL builds what the board does not provide: the PYNQ-Z2 has no HDMI
transmitter chip, so the signal comes straight out of the FPGA pins, and the audio codec needs an I²S stream that the PS
cannot generate either.</p>
<p>The PS and the PL talk over <b>AXI</b> buses, and the design uses two ports with different roles:</p>
""" + _tbl(["Port", "Who is in charge", "What it is used for"], [
    ["<code>M_AXI_GP0</code>", "The ARM (master) towards the PL", "Reading and writing the control registers of the VDMA, the GPIO and the audio FIFO. Each block appears at a memory address (0x4300_0000, 0x4120_0000, 0x43C0_0000)."],
    ["<code>S_AXI_HP0</code>", "The PL (master) towards DDR", "Letting the VDMA read the framebuffers straight from memory, without going through the processor. It is a 64-bit port designed for heavy traffic."]]) + """
<p>Showing 1280×720 pixels of 4 bytes 60 times per second means reading about <b>221 MB/s</b> from DDR. The HP0 port, at
100 MHz and 64 bits, can in theory handle 800 MB/s, so there is plenty of headroom and the ARM still has access to memory
for the game.</p>
<p>The design has <b>three clock domains</b>: 100 MHz (<code>FCLK_CLK0</code>) for everything that speaks AXI and for the
audio module; 74.25 MHz, the 720p pixel clock; and 371.25 MHz, rgb2dvi's serial clock. The pixel stream crosses from the
100 MHz domain to the 74.25 MHz domain through the internal FIFO of the <i>AXI4-Stream to Video Out</i> block, which is
why it is set to <i>Independent</i> mode. Finally, <b>EMIO</b> is the mechanism that routes a PS peripheral through PL
pins: the codec's I²C uses it because the codec is wired to FPGA pins.</p>"""

# =============================================================================== ETAPA 2
HOW["es"][2] = """<h2 class="how">Cómo funciona: el programa y la imagen</h2>
<p><b>Sin sistema operativo.</b> Al arrancar, el procesador ejecuta directamente la función <code>main()</code> del
programa. No hay procesos, hilos ni interrupciones: todo se resuelve por <i>sondeo</i> (<i>polling</i>), comprobando en
cada vuelta del bucle si hay teclas, si hay que mandar audio o si ha pasado el tiempo necesario. El <b>BSP</b>
(<i>Board Support Package</i>) aporta los drivers de Xilinx y la biblioteca C estándar (newlib), y el programa es el
único dueño de la máquina.</p>
<p><b>El bucle del juego.</b> doomgeneric organiza el juego en un bucle que llama una y otra vez a
<code>doomgeneric_Tick()</code>. La lógica de DOOM avanza en <i>tics</i> de 1/35 s: <code>TryRunTics()</code> espera
hasta que ha pasado al menos un tic (con <code>DG_GetTicksMs()</code> y <code>DG_SleepMs()</code>), lee las teclas
pendientes con <code>DG_GetKey()</code> y mueve jugadores, monstruos y puertas. Después se actualiza el sonido y se
dibuja la imagen. Como cada imagen corresponde a un tic, el juego genera como máximo <b>35 imágenes por segundo</b>,
igual que el DOOM original.</p>
""" + _fig("fig_loop_es.svg", "Figura 2. Una vuelta del bucle principal. En verde, las funciones del port que conectan el motor con el hardware.") + """
<p><b>De la imagen de DOOM a la pantalla.</b> El motor dibuja en una pantalla de 320×200 píxeles de 8 bits con paleta.
<code>i_video.c</code> convierte cada píxel al color de 32 bits que le corresponde y escala la imagen ×3, hasta
960×600, en <code>DG_ScreenBuffer</code>. Entonces <code>DG_DrawFrame()</code> la copia centrada en el framebuffer
<i>trasero</i> de 1280×720 (con 160 píxeles de borde a cada lado y 60 líneas arriba y abajo), reordenando los colores
con <code>SWIZZLE()</code> al orden R, B, G que espera el estándar AXI4-Stream Video.</p>
<p><b>Doble buffer.</b> Hay dos framebuffers en la DDR. Mientras el VDMA envía uno a la pantalla, el ARM dibuja en el
otro. Al terminar, el programa <b>vuelca la caché</b> de datos a la DDR (el VDMA lee la memoria por HP0 y no ve lo que
siga en las cachés del ARM) y escribe el número del buffer nuevo en el registro <i>park</i> del VDMA. El VDMA no cambia
de buffer a mitad de imagen, sino al empezar la siguiente, así que nunca se ve media imagen vieja y media nueva
(<i>tearing</i>). Como la pantalla se refresca a 60 Hz y el juego genera 35 imágenes por segundo, el VDMA repite el
mismo buffer hasta que llega uno nuevo.</p>
<p><b>La señal de vídeo.</b> El VTC genera los tiempos de 720p: cada imagen ocupa 1650×750 ciclos del reloj de píxel,
de los que solo 1280×720 son visibles; el resto son intervalos de borrado con los pulsos de sincronismo. El bloque
<i>Video Out</i> sincroniza el flujo de píxeles con esos tiempos, y rgb2dvi codifica cada componente de color de 8 bits
en un símbolo TMDS de 10 bits que se transmite en serie: 74,25 MHz × 10 = 742,5 Mbit/s por canal. Los serializadores
de la FPGA envían dos bits por ciclo de reloj, de ahí que el reloj serie sea 371,25 MHz, cinco veces el de píxel.</p>
""" + _fig("fig_vtiming_es.svg", "Figura 3. Temporización de una imagen 720p y posición de la imagen de DOOM dentro de la zona visible.") + """
<p><b>Archivos en la SD.</b> DOOM abre el WAD y guarda su configuración con las funciones estándar de C
(<code>fopen</code>, <code>fread</code>…). Esas funciones acaban llamando a <code>_open</code>, <code>_read</code> y
compañía, que en el BSP de Xilinx son <i>débiles</i> (<i>weak</i>): <code>zynq_syscalls.c</code> las sustituye por
versiones que trabajan con FatFs, la librería de sistema de ficheros que habla con el controlador SD del PS. El código
del juego no sabe que está leyendo una tarjeta SD sin sistema operativo.</p>
<p><b>Memoria.</b> El programa vive entero en la DDR de 512 MB. Los dos framebuffers ocupan 7,4 MB en la sección
<code>.bss</code>; el <i>heap</i> de 64 MB aloja la zona de memoria de DOOM (6 MB, donde se cargan los datos del WAD a
medida que se necesitan), los efectos de sonido y los buffers de FatFs y newlib.</p>"""

HOW["en"][2] = """<h2 class="how">How it works: the program and the image</h2>
<p><b>No operating system.</b> At start-up, the processor runs the program's <code>main()</code> function directly. There
are no processes, threads or interrupts: everything is done by <i>polling</i>, checking on every pass of the loop whether
there are keys, whether audio needs to be sent or whether enough time has elapsed. The <b>BSP</b> (<i>Board Support
Package</i>) provides the Xilinx drivers and the standard C library (newlib), and the program is the sole owner of the
machine.</p>
<p><b>The game loop.</b> doomgeneric organises the game as a loop that calls <code>doomgeneric_Tick()</code> over and
over. DOOM's logic advances in <i>tics</i> of 1/35 s: <code>TryRunTics()</code> waits until at least one tic has elapsed
(using <code>DG_GetTicksMs()</code> and <code>DG_SleepMs()</code>), reads the pending keys with <code>DG_GetKey()</code>
and moves players, monsters and doors. Sound is then updated and the image is drawn. Since each image corresponds to a
tic, the game produces at most <b>35 frames per second</b>, just like the original DOOM.</p>
""" + _fig("fig_loop_en.svg", "Figure 2. One iteration of the main loop. In green, the port functions that connect the engine to the hardware.") + """
<p><b>From DOOM's image to the screen.</b> The engine draws into a 320×200, 8-bit palettised screen. <code>i_video.c</code>
converts each pixel into its 32-bit colour and scales the image ×3, up to 960×600, into <code>DG_ScreenBuffer</code>.
<code>DG_DrawFrame()</code> then copies it, centred, into the 1280×720 <i>back</i> framebuffer (with a 160-pixel border on
each side and 60 lines above and below), reordering the colours with <code>SWIZZLE()</code> into the R, B, G order
expected by the AXI4-Stream Video standard.</p>
<p><b>Double buffering.</b> There are two framebuffers in DDR. While the VDMA sends one to the screen, the ARM draws into
the other. When it finishes, the program <b>flushes the data cache</b> to DDR (the VDMA reads memory through HP0 and does
not see anything still sitting in the ARM's caches) and writes the number of the new buffer into the VDMA's <i>park</i>
register. The VDMA does not switch buffers halfway through a frame but at the start of the next one, so half an old
image and half a new one are never seen together (<i>tearing</i>). Since the screen refreshes at 60 Hz and the game
produces 35 frames per second, the VDMA repeats the same buffer until a new one arrives.</p>
<p><b>The video signal.</b> The VTC generates the 720p timing: each frame takes 1650×750 pixel-clock cycles, of which only
1280×720 are visible; the rest are blanking intervals containing the sync pulses. The <i>Video Out</i> block
synchronises the pixel stream with that timing, and rgb2dvi encodes each 8-bit colour component into a 10-bit TMDS
symbol that is transmitted serially: 74.25 MHz × 10 = 742.5 Mbit/s per channel. The FPGA serialisers send two bits per
clock cycle, which is why the serial clock is 371.25 MHz, five times the pixel clock.</p>
""" + _fig("fig_vtiming_en.svg", "Figure 3. Timing of a 720p frame and position of the DOOM image within the visible area.") + """
<p><b>Files on the SD card.</b> DOOM opens the WAD and saves its configuration with the standard C functions
(<code>fopen</code>, <code>fread</code>…). Those functions end up calling <code>_open</code>, <code>_read</code> and so on,
which are <i>weak</i> symbols in the Xilinx BSP: <code>zynq_syscalls.c</code> replaces them with versions that work on top
of FatFs, the file system library that talks to the PS SD controller. The game code does not know it is reading an SD
card without an operating system.</p>
<p><b>Memory.</b> The whole program lives in the 512 MB DDR. The two framebuffers take 7.4 MB in the <code>.bss</code>
section; the 64 MB <i>heap</i> holds DOOM's memory zone (6 MB, where WAD data is loaded as it is needed), the sound
effects and the FatFs and newlib buffers.</p>"""

# =============================================================================== ETAPA 3
HOW["es"][3] = """<h2 class="how">Cómo funciona: del teclado del PC al juego</h2>
<p>La placa no tiene Bluetooth, y usar su puerto USB host sin sistema operativo exigiría escribir una pila USB completa.
La solución aprovecha algo que ya está conectado: el cable USB de la consola, que en la placa es un puerto serie (UART)
a 115200 baudios.</p>
<p>En el PC, un script de Python con pygame lee el teclado y el mando. DOOM necesita saber no solo qué tecla se pulsa,
sino también cuándo se suelta, para poder correr, girar y disparar a la vez. Por eso el script envía cada pulsación y
cada liberación como un paquete de tres bytes: la cabecera <code>0xFA</code>, un <code>1</code> o un <code>0</code>
(pulsada o soltada) y el código de tecla de DOOM. A 115200 baudios, un paquete tarda unos 0,26 ms en llegar.</p>
<p>En la placa, <code>DG_GetKey()</code> comprueba en cada tic si hay bytes en el FIFO de recepción de la UART. Una
pequeña máquina de estados reconoce los paquetes y los convierte en eventos que se guardan en una cola; si llega un byte
que no forma parte de un paquete, se trata como una tecla escrita en un terminal (PuTTY o Tera Term) y el programa
simula que se suelta 180 ms después. Los botones de la placa siguen el mismo camino: se leen del AXI GPIO y generan
eventos cuando cambian de estado.</p>"""

HOW["en"][3] = """<h2 class="how">How it works: from the PC keyboard to the game</h2>
<p>The board has no Bluetooth, and using its USB host port without an operating system would mean writing a complete USB
stack. The solution makes use of something already connected: the console USB cable, which on the board is a 115200-baud
serial port (UART).</p>
<p>On the PC, a Python script using pygame reads the keyboard and the gamepad. DOOM needs to know not only which key is
pressed but also when it is released, so that the player can run, turn and fire at the same time. That is why the script
sends every press and every release as a three-byte packet: the <code>0xFA</code> header, a <code>1</code> or a
<code>0</code> (pressed or released) and the DOOM key code. At 115200 baud, a packet takes about 0.26 ms to arrive.</p>
<p>On the board, <code>DG_GetKey()</code> checks on every tic whether there are bytes in the UART receive FIFO. A small
state machine recognises the packets and turns them into events stored in a queue; if a byte arrives that is not part of
a packet, it is treated as a key typed in a terminal (PuTTY or Tera Term) and the program simulates its release 180 ms
later. The board buttons follow the same path: they are read from the AXI GPIO and generate events when their state
changes.</p>"""

# =============================================================================== ETAPA 4
HOW["es"][4] = """<h2 class="how">Cómo funciona: el camino del sonido</h2>
<p><b>Mezcla en el ARM.</b> Los efectos de sonido del WAD están grabados a 8 bits y unos 11 kHz. Cuando el juego pide un
sonido, <code>s_sound.c</code> decide en qué canal suena y con qué volumen y separación estéreo según la distancia y la
posición de la fuente. El módulo <code>i_zynqsound.c</code> mezcla hasta 16 canales a la vez. Como la frecuencia del
WAD no coincide con la de salida, cada efecto se <b>remuestrea</b> a 48.828 Hz: se avanza por las muestras originales con
un paso en coma fija (frecuencia del efecto ÷ 48.828) y se interpola linealmente entre dos muestras vecinas. El
resultado se satura a 16 bits y se empaqueta como una palabra de 32 bits: canal izquierdo en los 16 bits altos y derecho
en los bajos.</p>
<p><b>El FIFO como colchón.</b> El ARM no puede entregar las muestras una a una a 48.828 Hz, porque está ocupado con el
juego. En su lugar, en cada tic calcula cuántas muestras faltan para tener unos <b>60 ms de audio</b> en el AXI4-Stream
FIFO (unas 2.900 muestras de las 4.096 que caben) y las escribe de golpe. Como entre dos tics pasan unos 29 ms, el FIFO
nunca llega a vaciarse durante el juego normal.</p>
<p><b>La trama I²S.</b> El módulo <code>i2s_tx.v</code> divide los 100 MHz con un contador de 11 bits: MCLK = 12,5 MHz
(el reloj maestro del códec, 256 veces la frecuencia de muestreo), BCLK = 3,125 MHz y LRCLK = 48,828 kHz. Cada periodo
de LRCLK es una trama de 64 ciclos de BCLK: 32 para el canal izquierdo y 32 para el derecho. En cada mitad se envían los
16 bits de la muestra empezando por el más significativo, un ciclo después del cambio de LRCLK, como marca el formato
I²S, y el resto de la ranura se rellena con ceros. Al final de cada trama el módulo recoge la siguiente palabra del FIFO;
si no hay ninguna, envía silencio.</p>
""" + _fig("fig_i2s_es.svg", "Figura 4. Una trama I²S tal como la genera i2s_tx.v. LRCLK = 0 selecciona el canal izquierdo.") + """
<p><b>El códec.</b> El ADAU1761 se configura una sola vez al arrancar, por I²C en la dirección 0x3B: se le indica que use
MCLK directamente como reloj (sin su PLL interno), que su puerto serie sea esclavo en formato I²S, y se activan los
mezcladores, el DAC y el amplificador de auriculares. Desde ese momento convierte cada trama que recibe en sonido
analógico en el jack de auriculares. La frecuencia de 48,828 kHz, y no los 48 kHz habituales, sale de dividir 100 MHz
entre números enteros; como el mezclador ya remuestrea a esa frecuencia, el tono de los efectos es el correcto.</p>"""

HOW["en"][4] = """<h2 class="how">How it works: the sound path</h2>
<p><b>Mixing on the ARM.</b> The sound effects in the WAD are recorded at 8 bits and about 11 kHz. When the game requests
a sound, <code>s_sound.c</code> decides which channel it plays on and at what volume and stereo separation, depending on
the distance and position of the source. The <code>i_zynqsound.c</code> module mixes up to 16 channels at once. Since the
WAD's sample rate does not match the output rate, each effect is <b>resampled</b> to 48,828 Hz: the original samples are
stepped through with a fixed-point step (effect rate ÷ 48,828) and two neighbouring samples are linearly interpolated.
The result is saturated to 16 bits and packed as a 32-bit word: the left channel in the upper 16 bits and the right
channel in the lower 16 bits.</p>
<p><b>The FIFO as a cushion.</b> The ARM cannot hand over the samples one by one at 48,828 Hz, because it is busy with
the game. Instead, on every tic it works out how many samples are needed to keep about <b>60 ms of audio</b> in the
AXI4-Stream FIFO (some 2,900 samples out of the 4,096 that fit) and writes them in one go. Since about 29 ms pass
between two tics, the FIFO never runs dry during normal play.</p>
<p><b>The I²S frame.</b> The <code>i2s_tx.v</code> module divides the 100 MHz clock with an 11-bit counter: MCLK =
12.5 MHz (the codec's master clock, 256 times the sample rate), BCLK = 3.125 MHz and LRCLK = 48.828 kHz. Each LRCLK period
is a frame of 64 BCLK cycles: 32 for the left channel and 32 for the right. In each half, the 16 bits of the sample are
sent most significant bit first, one cycle after LRCLK changes, as the I²S format requires, and the rest of the slot is
filled with zeros. At the end of each frame the module takes the next word from the FIFO; if there is none, it sends
silence.</p>
""" + _fig("fig_i2s_en.svg", "Figure 4. An I²S frame as generated by i2s_tx.v. LRCLK = 0 selects the left channel.") + """
<p><b>The codec.</b> The ADAU1761 is configured once at start-up over I²C at address 0x3B: it is told to use MCLK
directly as its clock (without its internal PLL) and to run its serial port as an I²S slave, and the mixers, the DAC and
the headphone amplifier are enabled. From then on it turns every frame it receives into analogue sound at the headphone
jack. The 48.828 kHz sample rate, rather than the usual 48 kHz, comes from dividing 100 MHz by whole numbers; since the
mixer already resamples to that rate, the pitch of the effects is correct.</p>"""

# =============================================================================== ETAPA 5
HOW["es"][5] = """<h2 class="how">Cómo funciona: el arranque del Zynq</h2>
<p>Hasta ahora, el SDK hacía por JTAG todo el trabajo de preparar la placa antes de ejecutar DOOM. Para que la placa
arranque sola, esos pasos tienen que estar en la tarjeta SD, empaquetados en <code>BOOT.bin</code>, y ejecutarse en este
orden:</p>
""" + _fig("fig_boot_es.svg", "Figura 5. Secuencia de arranque desde la tarjeta SD.") + """
<ol>
<li>Al encenderse, el Zynq ejecuta la <b>BootROM</b>, un pequeño programa grabado en el chip. Lee los pines de modo de
arranque (el jumper JTAG/QSPI/SD) y, en modo SD, busca <code>BOOT.bin</code> en la tarjeta.</li>
<li>La BootROM copia el <b>FSBL</b> (<i>First Stage Boot Loader</i>) a la memoria interna del chip (OCM, 256 KB), porque
la DDR todavía no funciona, y le cede el control.</li>
<li>El FSBL ejecuta <b>ps7_init</b>: configura los relojes, los pines MIO y el controlador de la DDR con los valores del
diseño de Vivado. Es lo mismo que hacía el SDK con <code>ps7_init.tcl</code>.</li>
<li>El FSBL carga el <b>bitstream</b> en la PL a través del puerto de configuración del PS. Al terminar, se enciende el
LED <b>DONE</b> y abre los puentes entre PS y PL (lo que en JTAG hacía <code>ps7_post_config</code>).</li>
<li>El FSBL copia <b>Doom.elf</b> a la DDR y salta a su punto de entrada, que acaba llamando a <code>main()</code>.</li>
</ol>"""

HOW["en"][5] = """<h2 class="how">How it works: how the Zynq boots</h2>
<p>Until now, the SDK did all the work of preparing the board over JTAG before running DOOM. For the board to boot on its
own, those steps must be on the SD card, bundled into <code>BOOT.bin</code>, and run in this order:</p>
""" + _fig("fig_boot_en.svg", "Figure 5. Boot sequence from the SD card.") + """
<ol>
<li>At power-on, the Zynq runs the <b>BootROM</b>, a small program stored in the chip. It reads the boot mode pins (the
JTAG/QSPI/SD jumper) and, in SD mode, looks for <code>BOOT.bin</code> on the card.</li>
<li>The BootROM copies the <b>FSBL</b> (<i>First Stage Boot Loader</i>) into the chip's internal memory (OCM, 256 KB),
because DDR is not working yet, and hands control to it.</li>
<li>The FSBL runs <b>ps7_init</b>: it configures the clocks, the MIO pins and the DDR controller with the values from the
Vivado design. This is what the SDK did with <code>ps7_init.tcl</code>.</li>
<li>The FSBL loads the <b>bitstream</b> into the PL through the PS configuration port. When it finishes, the <b>DONE</b>
LED lights up and it opens the bridges between PS and PL (what <code>ps7_post_config</code> did over JTAG).</li>
<li>The FSBL copies <b>Doom.elf</b> into DDR and jumps to its entry point, which ends up calling <code>main()</code>.</li>
</ol>"""

# =============================================================================== ANEXO B (ampliación)
ANNEX["es"] = """<h2>Temporización de vídeo 720p (CEA-861)</h2>
""" + _tbl(["", "Visible", "Pórtico anterior", "Sincronismo", "Pórtico posterior", "Total"], [
    ["Horizontal (píxeles)", "1280", "110", "40", "220", "1650"],
    ["Vertical (líneas)", "720", "5", "5", "20", "750"]]) + """
<p>Reloj de píxel: 74,25 MHz → 74,25 MHz ÷ (1650 × 750) = 60,00 Hz. Los pulsos de sincronismo son de polaridad positiva.</p>
<h2>Cifras clave del sistema</h2>
""" + _tbl(["Magnitud", "Valor", "Cálculo"], [
    ["Tráfico de vídeo desde la DDR", "≈ 221 MB/s", "1280 × 720 × 4 B × 60 Hz"],
    ["Capacidad teórica de HP0", "800 MB/s", "100 MHz × 8 B"],
    ["Velocidad por canal TMDS", "742,5 Mbit/s", "74,25 MHz × 10 bits"],
    ["Imágenes de DOOM por segundo", "≤ 35", "una por tic (TICRATE = 35)"],
    ["Audio en el FIFO", "≈ 60 ms", "≈ 2.930 muestras a 48.828 Hz (de 4.096)"],
    ["Paquete de tecla por la UART", "≈ 0,26 ms", "3 bytes × 10 bits ÷ 115200 baudios"],
    ["Framebuffers", "7,4 MB", "2 × 1280 × 720 × 4 B"]])

ANNEX["en"] = """<h2>720p video timing (CEA-861)</h2>
""" + _tbl(["", "Visible", "Front porch", "Sync", "Back porch", "Total"], [
    ["Horizontal (pixels)", "1280", "110", "40", "220", "1650"],
    ["Vertical (lines)", "720", "5", "5", "20", "750"]]) + """
<p>Pixel clock: 74.25 MHz → 74.25 MHz ÷ (1650 × 750) = 60.00 Hz. The sync pulses have positive polarity.</p>
<h2>Key system figures</h2>
""" + _tbl(["Quantity", "Value", "Calculation"], [
    ["Video traffic from DDR", "≈ 221 MB/s", "1280 × 720 × 4 B × 60 Hz"],
    ["Theoretical HP0 capacity", "800 MB/s", "100 MHz × 8 B"],
    ["Rate per TMDS channel", "742.5 Mbit/s", "74.25 MHz × 10 bits"],
    ["DOOM frames per second", "≤ 35", "one per tic (TICRATE = 35)"],
    ["Audio in the FIFO", "≈ 60 ms", "≈ 2,930 samples at 48,828 Hz (out of 4,096)"],
    ["Key packet over the UART", "≈ 0.26 ms", "3 bytes × 10 bits ÷ 115200 baud"],
    ["Framebuffers", "7.4 MB", "2 × 1280 × 720 × 4 B"]])
