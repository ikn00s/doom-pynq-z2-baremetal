#!/usr/bin/env python3
# Genera las figuras de los apartados «Cómo funciona» en castellano (es) e inglés (en)
import os
HERE = os.path.dirname(os.path.abspath(__file__))

HEAD = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 @W @H" width="@MMmm" font-family="Inter, DejaVu Sans, sans-serif">
<defs>
 <marker id="ar" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#5a1010"/></marker>
 <marker id="ab" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#2e6b9e"/></marker>
</defs>
<style>
 .b{fill:#fff;stroke:#7a0c0c;stroke-width:1.5}
 .ps{fill:#f3e3e0;stroke:#7a0c0c;stroke-width:1.5}
 .pl{fill:#fdeceb;stroke:#b3261e;stroke-width:1.5}
 .own{fill:#e7f4e8;stroke:#2e7d32;stroke-width:1.5}
 .brd{fill:#2a0707;stroke:#2a0707}
 .t{font-size:13px;fill:#1d1d1f;font-weight:600}
 .s{font-size:10.5px;fill:#555}
 .w{font-size:12px;fill:#fff;font-weight:600}
 .ws{font-size:10px;fill:#f0c9c1}
 .h{font-size:11.5px;fill:#7a0c0c;font-weight:700;letter-spacing:0.8px}
 .l{stroke:#5a1010;stroke-width:1.7;fill:none;marker-end:url(#ar)}
 .lb{stroke:#2e6b9e;stroke-width:1.7;fill:none;marker-end:url(#ab)}
 .lbd{stroke:#2e6b9e;stroke-width:1.4;fill:none;stroke-dasharray:4 3;marker-end:url(#ab)}
 .sig{stroke:#1d1d1f;stroke-width:1.6;fill:none}
 .grid{stroke:#d9cfcd;stroke-width:1;stroke-dasharray:3 3}
 .lbl{font-size:11px;fill:#444;font-style:italic}
 .mono{font-size:11px;fill:#1d1d1f;font-family:"DejaVu Sans Mono",monospace}
</style>
'''

T = {
 "es": dict(
  loop_main="main()", loop_main_s="monta la SD, prepara argumentos",
  loop_create="doomgeneric_Create()", loop_create_s="DG_Init(): temporizador y VDMA",
  loop_tick="doomgeneric_Tick()", loop_tick_s="se repite indefinidamente",
  loop_a="TryRunTics()", loop_a_s="espera al menos un tic (1/35 s) · lee teclas · avanza la lógica",
  loop_a2="DG_GetTicksMs / DG_SleepMs · DG_GetKey",
  loop_b="S_UpdateSounds()", loop_b_s="mezcla audio y rellena el FIFO",
  loop_b2="Zynq_Update() → audio_write()",
  loop_c="D_Display()", loop_c_s="dibuja 320×200 (8 bits) → 960×600 (32 bits)",
  loop_c2="I_FinishUpdate() → DG_DrawFrame()",
  loop_back="se vuelve al principio en cada vuelta",
  loop_dg="funciones del port (doomgeneric_zynq.c / i_zynqsound.c)",
  vt_title="Una imagen 720p: 1650 × 750 ciclos de reloj de píxel",
  vt_active="Zona visible 1280 × 720", vt_doom="DOOM 960 × 600", vt_black="borde negro",
  vt_hblank="borrado horizontal: 370 ciclos", vt_vblank="borrado vertical: 30 líneas",
  vt_calc="74,25 MHz ÷ (1650 × 750) = 60 imágenes por segundo",
  vt_off="160 px", vt_offv="60 líneas",
  i2s_title="Una trama I²S: 64 ciclos de BCLK por muestra estéreo (fs = 48,828 kHz)",
  i2s_l="canal izquierdo", i2s_r="canal derecho", i2s_msb="MSB un ciclo después del flanco de LRCLK",
  i2s_bits="16 bits", i2s_pad="relleno (0)",
  boot_title="", b1="BootROM", b1s="lee el jumper", b2="FSBL", b2s="en la OCM (256 KB)",
  b3="ps7_init", b3s="relojes, MIO y DDR", b4="Bitstream → PL", b4s="LED DONE encendido",
  b5="Doom.elf → DDR", b5s="copia el programa", b6="main()", b6s="arranca DOOM",
  bjtag="Con JTAG, el SDK hace los mismos pasos: ps7_init.tcl, Program FPGA y carga de Doom.elf",
 ),
 "en": dict(
  loop_main="main()", loop_main_s="mounts the SD card, prepares arguments",
  loop_create="doomgeneric_Create()", loop_create_s="DG_Init(): timer and VDMA",
  loop_tick="doomgeneric_Tick()", loop_tick_s="repeats forever",
  loop_a="TryRunTics()", loop_a_s="waits for at least one tic (1/35 s) · reads keys · advances logic",
  loop_a2="DG_GetTicksMs / DG_SleepMs · DG_GetKey",
  loop_b="S_UpdateSounds()", loop_b_s="mixes audio and refills the FIFO",
  loop_b2="Zynq_Update() → audio_write()",
  loop_c="D_Display()", loop_c_s="draws 320×200 (8-bit) → 960×600 (32-bit)",
  loop_c2="I_FinishUpdate() → DG_DrawFrame()",
  loop_back="back to the start on every iteration",
  loop_dg="port functions (doomgeneric_zynq.c / i_zynqsound.c)",
  vt_title="One 720p frame: 1650 × 750 pixel-clock cycles",
  vt_active="Visible area 1280 × 720", vt_doom="DOOM 960 × 600", vt_black="black border",
  vt_hblank="horizontal blanking: 370 cycles", vt_vblank="vertical blanking: 30 lines",
  vt_calc="74.25 MHz ÷ (1650 × 750) = 60 frames per second",
  vt_off="160 px", vt_offv="60 lines",
  i2s_title="One I²S frame: 64 BCLK cycles per stereo sample (fs = 48.828 kHz)",
  i2s_l="left channel", i2s_r="right channel", i2s_msb="MSB one cycle after the LRCLK edge",
  i2s_bits="16 bits", i2s_pad="padding (0)",
  boot_title="", b1="BootROM", b1s="reads the boot jumper", b2="FSBL", b2s="in OCM (256 KB)",
  b3="ps7_init", b3s="clocks, MIO and DDR", b4="Bitstream → PL", b4s="DONE LED lights up",
  b5="Doom.elf → DDR", b5s="copies the program", b6="main()", b6s="starts DOOM",
  bjtag="Over JTAG, the SDK performs the same steps: ps7_init.tcl, Program FPGA and loading Doom.elf",
 ),
}

def head(w, h, mm): return HEAD.replace('@W', str(w)).replace('@H', str(h)).replace('@MM', str(mm))

def fig_loop(t):
    s = head(800, 430, 165)
    s += f'<rect x="20" y="15" width="230" height="50" rx="6" class="b"/><text x="34" y="36" class="t">{t["loop_main"]}</text><text x="34" y="54" class="s">{t["loop_main_s"]}</text>'
    s += f'<rect x="20" y="85" width="230" height="50" rx="6" class="b"/><text x="34" y="106" class="t">{t["loop_create"]}</text><text x="34" y="124" class="s">{t["loop_create_s"]}</text>'
    s += '<path d="M135,65 L135,83" class="l"/><path d="M135,135 L135,165" class="l"/>'
    # tick frame
    s += f'<rect x="20" y="167" width="770" height="250" rx="10" fill="#fbf7f6" stroke="#b9a9a6" stroke-dasharray="6 4"/>'
    s += f'<text x="36" y="190" class="h">{t["loop_tick"]}</text><text x="210" y="190" class="s">{t["loop_tick_s"]}</text>'
    ys = [205, 275, 345]
    for y, a, a_s, a2 in [(ys[0], t["loop_a"], t["loop_a_s"], t["loop_a2"]), (ys[1], t["loop_b"], t["loop_b_s"], t["loop_b2"]), (ys[2], t["loop_c"], t["loop_c_s"], t["loop_c2"])]:
        s += f'<rect x="40" y="{y}" width="400" height="52" rx="6" class="b"/><text x="54" y="{y+22}" class="t">{a}</text><text x="54" y="{y+40}" class="s">{a_s}</text>'
        s += f'<rect x="480" y="{y+6}" width="295" height="40" rx="6" class="own"/><text x="492" y="{y+31}" class="mono">{a2}</text>'
        s += f'<path d="M440,{y+26} L478,{y+26}" class="lb"/>'
    s += f'<path d="M240,{ys[0]+52} L240,{ys[1]-2}" class="l"/><path d="M240,{ys[1]+52} L240,{ys[2]-2}" class="l"/>'
    s += f'<path d="M40,{ys[2]+26} L28,{ys[2]+26} L28,{ys[0]+26} L38,{ys[0]+26}" class="l"/>'
    s += f'<text x="48" y="{ys[2]+66}" class="lbl">↺ {t["loop_back"]}</text>'
    s += f'<rect x="400" y="182" width="14" height="10" rx="2" class="own"/><text x="420" y="191" class="s">{t["loop_dg"]}</text>'
    return s + "</svg>\n"

def fig_vtiming(t):
    s = head(900, 400, 170)
    X, Y, W, H = 60, 50, 1650 * 0.36, 750 * 0.36          # escala 0,36 px por ciclo
    aw, ah = 1280 * 0.36, 720 * 0.36
    s += f'<text x="{X}" y="30" class="t">{t["vt_title"]}</text>'
    s += f'<rect x="{X}" y="{Y}" width="{W:.0f}" height="{H:.0f}" fill="#ece7e6" stroke="#9a8e8c"/>'
    s += f'<rect x="{X}" y="{Y}" width="{aw:.0f}" height="{ah:.0f}" fill="#1b1414" stroke="#1b1414"/>'
    dx, dy = 160 * 0.36, 60 * 0.36
    s += f'<rect x="{X+dx:.0f}" y="{Y+dy:.0f}" width="{960*0.36:.0f}" height="{600*0.36:.0f}" fill="#fdeceb" stroke="#b3261e" stroke-width="1.5"/>'
    s += f'<text x="{X+dx+12:.0f}" y="{Y+dy+26:.0f}" class="t">{t["vt_doom"]}</text>'
    s += f'<text x="{X+10:.0f}" y="{Y+ah-10:.0f}" class="ws">{t["vt_active"]} · {t["vt_black"]}</text>'
    s += f'<path d="M{X},{Y+dy+40:.0f} L{X+dx-2:.0f},{Y+dy+40:.0f}" class="lb"/><text x="{X+6}" y="{Y+dy+34:.0f}" class="ws">{t["vt_off"]}</text>'
    s += f'<path d="M{X+dx+200:.0f},{Y} L{X+dx+200:.0f},{Y+dy-2:.0f}" class="lb"/><text x="{X+dx+206:.0f}" y="{Y+16}" class="ws">{t["vt_offv"]}</text>'
    s += f'<text x="{X+W+12:.0f}" y="{Y+40}" class="s">{t["vt_hblank"]}</text>'
    s += f'<text x="{X+W+12:.0f}" y="{Y+58}" class="mono">110 + 40 + 220</text>'
    s += f'<path d="M{X+W+8:.0f},{Y+36} L{X+aw+60:.0f},{Y+36}" class="lbd"/>'
    s += f'<text x="{X+W+12:.0f}" y="{Y+H-4:.0f}" class="s">{t["vt_vblank"]}</text>'
    s += f'<text x="{X+W+12:.0f}" y="{Y+H+14:.0f}" class="mono">5 + 5 + 20</text>'
    s += f'<path d="M{X+W+8:.0f},{Y+H-8:.0f} L{X+aw-40:.0f},{Y+ah+6:.0f}" class="lbd"/>'
    s += f'<text x="{X}" y="{Y+H+40:.0f}" class="t">{t["vt_calc"]}</text>'
    return s + "</svg>\n"

def fig_i2s(t):
    s = head(760, 250, 165)
    x0, x1 = 120, 740
    per = (x1 - x0) / 66.0          # 64 ciclos de trama + margen
    s += f'<text x="20" y="24" class="t">{t["i2s_title"]}</text>'
    # LRCLK
    y = 60
    s += f'<text x="20" y="{y+14}" class="mono">LRCLK</text>'
    xa = x0 + per * 1; xm = xa + per * 32; xb = xm + per * 32
    s += f'<path d="M{x0},{y} L{xa:.1f},{y} L{xa:.1f},{y+20} L{xm:.1f},{y+20} L{xm:.1f},{y} L{xb:.1f},{y} L{xb:.1f},{y+20} L{x1},{y+20}" class="sig"/>'
    s += f'<text x="{xa+6:.0f}" y="{y-6}" class="lbl">{t["i2s_l"]} (0)</text><text x="{xm+6:.0f}" y="{y-6}" class="lbl">{t["i2s_r"]} (1)</text>'
    # BCLK (comprimido: se dibujan todos los ciclos)
    y = 110
    s += f'<text x="20" y="{y+14}" class="mono">BCLK</text>'
    d = f"M{x0},{y+20}"
    for i in range(66):
        xs = x0 + per * i
        d += f" L{xs:.1f},{y+20} L{xs:.1f},{y} L{xs+per/2:.1f},{y} L{xs+per/2:.1f},{y+20}"
    s += f'<path d="{d}" class="sig" stroke-width="1"/>'
    # SDATA
    y = 160
    s += f'<text x="20" y="{y+14}" class="mono">SDATA</text>'
    for base, col in ((xa, "#fdeceb"), (xm, "#e9f1f8")):
        s += f'<rect x="{base+per:.1f}" y="{y}" width="{per*16:.1f}" height="20" fill="{col}" stroke="#1d1d1f"/>'
        s += f'<text x="{base+per+6:.1f}" y="{y+14}" class="s">{t["i2s_bits"]}</text>'
        s += f'<rect x="{base+per*17:.1f}" y="{y}" width="{per*15:.1f}" height="20" fill="#f4f4f4" stroke="#bbb"/>'
        s += f'<text x="{base+per*17+6:.1f}" y="{y+14}" class="s">{t["i2s_pad"]}</text>'
    s += f'<path d="M{xa:.1f},{y+34} L{xa+per-1:.1f},{y+34}" class="lb"/><text x="{xa:.1f}" y="{y+50}" class="lbl">{t["i2s_msb"]}</text>'
    s += f'<line x1="{xa:.1f}" y1="50" x2="{xa:.1f}" y2="{y+20}" class="grid"/><line x1="{xm:.1f}" y1="50" x2="{xm:.1f}" y2="{y+20}" class="grid"/>'
    return s + "</svg>\n"

def fig_boot(t):
    s = head(900, 130, 170)
    boxes = [(t["b1"], t["b1s"], "ps"), (t["b2"], t["b2s"], "ps"), (t["b3"], t["b3s"], "ps"),
             (t["b4"], t["b4s"], "pl"), (t["b5"], t["b5s"], "ps"), (t["b6"], t["b6s"], "own")]
    w, gap, x = 132, 17, 6
    for i, (a, b, cls) in enumerate(boxes):
        s += f'<rect x="{x}" y="20" width="{w}" height="56" rx="6" class="{cls}"/><text x="{x+9}" y="43" class="t">{a}</text><text x="{x+8}" y="62" class="s" font-size="10">{b}</text>'
        if i < len(boxes) - 1:
            s += f'<path d="M{x+w},48 L{x+w+gap-2},48" class="l"/>'
        x += w + gap
    s += f'<text x="12" y="110" class="lbl">{t["bjtag"]}</text>'
    return s + "</svg>\n"

for lang, t in T.items():
    for name, fn in (("loop", fig_loop), ("vtiming", fig_vtiming), ("i2s", fig_i2s), ("boot", fig_boot)):
        open(os.path.join(HERE, f"fig_{name}_{lang}.svg"), "w", encoding="utf-8").write(fn(t))
print("ok")
