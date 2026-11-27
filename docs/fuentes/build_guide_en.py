#!/usr/bin/env python3
# Builds Freakylab_DOOM_PYNQ-Z2_Guide.pdf (English version of the lab guide)
import html, re, os
from weasyprint import HTML
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from howto import HOW, ANNEX

TITLE = "Freakylab: DOOM on PYNQ-Z2"
AUTHOR = "Javier Sanchis Muñoz"
EMAIL = "javio@javio.org"
HERE = os.path.dirname(os.path.abspath(__file__))   # docs/fuentes
OUTDIR = os.path.dirname(HERE)                       # docs

_steps = [0]
def reset(): _steps[0] = 0
def S(body):
    _steps[0] += 1
    return f'<div class="step"><div class="n">{_steps[0]}</div><div class="t">{body}</div></div>\n'
def box(kind, label, body): return f'<div class="box {kind}"><span class="lbl">{label}</span>{body}</div>\n'
def WARN(b): return box("warn", "WARNING", b)
def CHECK(b): return box("check", "CHECK", b)
def WHY(b): return box("why", "WHY", b)
def GOAL(b): return box("goal", "GOAL", b)
def pre(t): return "<pre>" + html.escape(t.strip("\n")) + "</pre>\n"
def table(head, rows, cls=""):
    h = "".join(f"<th>{c}</th>" for c in head)
    r = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<table class="{cls}"><tr>{h}</tr>{r}</table>\n'
def c(t):
    cls = ' class="nw"' if (t.startswith("C:") and len(t) < 70) else ""
    return f"<code{cls}>{html.escape(t)}</code>"
def stage(num, title, ident, goal, minutes, result):
    reset()
    return (f'<h1 id="{ident}"><span class="num">{num}&#160;</span>{title}</h1>\n'
            f'<div class="stage-intro"><table>'
            f'<tr><td><b>Goal</b></td><td>{goal}</td></tr>'
            f'<tr><td><b>Duration</b></td><td>{minutes}</td></tr>'
            f'<tr><td><b>Result</b></td><td>{result}</td></tr></table></div>\n')

PKG = r"C:\xil\freakylab_doom_pynqz2"
ZIP = "freakylab_doom_pynqz2_en.zip"
REPO = "https://github.com/ikn00s/doom-pynq-z2-baremetal"
H = []

# ------------------------------------------------------------------ COVER
H.append(f'''<div class="doctitle">{TITLE}</div>
<div class="cover"><div class="band"></div>
<div class="inner">
  <div class="kicker">EMBEDDED SYSTEMS LAB · ZYNQ-7000</div>
  <div class="title">Freakylab:<br/>DOOM on PYNQ-Z2</div>
  <div class="subtitle">Bare-metal port of the original DOOM to the Zynq's ARM Cortex-A9. The programmable logic generates
  the 720p HDMI output; sound comes out of the ADAU1761 codec, control comes from the keyboard or a gamepad, and the board
  boots on its own from the SD card.</div>
</div>
<div class="meta"><b>Author:</b> {AUTHOR} · <a href="mailto:{EMAIL}" style="color:inherit">{EMAIL}</a><br/><b>Board:</b> TUL PYNQ-Z2 (Zynq XC7Z020)<br/>
<b>Tools:</b> Vivado 2018.2 · Xilinx SDK 2018.2 · Python 3</div>
</div>''')

# ------------------------------------------------------------------ CONTENTS
toc = [("intro","Introduction",[]),("material","Hardware, software and file package",[]),
       ("e0","Stage 0 · Setting up the environment",[]),
       ("e1","Stage 1 · Complete hardware in Vivado",[("e1-proj","Project and sources"),("e1-ps","Processor subsystem"),("e1-axi","AXI peripherals"),("e1-vid","Video subsystem"),("e1-dbg","Debugging: LEDs"),("e1-aud","Audio subsystem"),("e1-tabla","Complete connection table"),("e1-val","Validation"),("e1-recup","In case of failure or confusion"),("e1-bit","Bitstream and export")]),
       ("e2","Stage 2 · Software: DOOM with video",[]),
       ("e3","Stage 3 · Control: keyboard and gamepad",[]),
       ("e4","Stage 4 · Sound",[]),
       ("e5","Stage 5 · Stand-alone boot from the SD card",[]),
       ("anexA","Appendix A · Troubleshooting",[]),
       ("anexB","Appendix B · Architecture and technical details",[]),
       ("anexC","Appendix C · Pins, controls and licences",[("legal","Licences and legal notice")]),
       ("anexD","Appendix D · A little history: DOOM and doomgeneric",[])]
t = '<div class="toc"><h1 style="page-break-before:avoid">Contents</h1><ul>'
for i, n, subs in toc:
    t += f'<li><a href="#{i}">{n}</a></li>'
    for si, sn in subs: t += f'<li class="sub"><a href="#{si}">{sn}</a></li>'
t += "</ul></div>"
H.append(t)

# ------------------------------------------------------------------ INTRODUCTION
H.append('<h1 id="intro">Introduction</h1>')
H.append(GOAL("""<p>Run the <b>original DOOM (1993)</b> on the PYNQ-Z2 <b>without an operating system</b> (bare-metal).
The game runs on the ARM Cortex-A9 processor of the Zynq <b>Processing System (PS)</b>, and the
<b>programmable logic (PL)</b> handles the peripherals the board does not provide out of the box. By the end you will have:</p>
<ul><li><b>HDMI output at 1280×720</b>: the ARM draws each frame into memory and the PL turns it into an HDMI signal;</li>
<li><b>sound</b> through the headphone jack, via the board's audio codec;</li>
<li><b>control</b> from the PC keyboard or a gamepad (for example, a Bluetooth VR-PARK);</li>
<li><b>stand-alone boot</b> from the microSD card when the board is powered on.</li></ul>"""))
H.append("""<h2>The first bare-metal DOOM on a PYNQ-Z2</h2>
<p>To the best of the author's knowledge, this Freakylab is <b>the first time DOOM has run bare-metal on a
PYNQ-Z2</b>, that is, directly on the hardware without an operating system. No earlier public work doing so has been
found. There is a previous port for this board, but it runs on the Linux of the PYNQ image, which already provides file
access, memory management, timing and drivers.</p>
<p>Without an operating system, each of those pieces is part of the work in this lab:</p>
<ul><li>the <b>1280×720, 60 Hz HDMI video</b> is produced by a chain of blocks in the PL (VDMA, VTC and TMDS encoding)
that reads the framebuffer the ARM writes into DDR memory;</li>
<li>the <b>sound</b> comes out of the board's ADAU1761 codec, which is configured over I²C and receives the audio samples over I²S, generated by a transmitter written in Verilog;</li>
<li><b>SD card access</b> is solved by hooking FatFs into newlib's input/output calls, so that the game reads the WAD
with the standard C functions;</li>
<li>and the board <b>boots on its own</b> from the SD card.</li></ul>
<p>The starting point is <b>doomgeneric</b>, a version of DOOM prepared to be ported to other platforms by implementing a
handful of functions: draw a frame, read the time and read the keyboard. The rest consists of building the hardware DOOM
needs and connecting that code to it. The history of the game and of doomgeneric is told in
<a href="#anexD">Appendix D</a>.</p>
<h2>Architecture at a glance</h2>""")
H.append('<div class="fig"><img src="arch_en.svg"/><div class="cap">Figure 1. System architecture. The colour of each block shows its origin, and the colour of each arrow the type of signal.</div></div>')
H.append("""<p>The PS <b>ARM</b> runs DOOM and draws each frame into a <i>framebuffer</i> in DDR memory. In the PL, the
<b>VDMA</b> continuously reads that framebuffer and turns it into a stream of pixels; the <b>VTC</b> provides the 720p
video timing and <b>rgb2dvi</b> generates the HDMI signal. Audio works in a similar way: the ARM mixes the sound effects
and leaves the samples in a <b>FIFO</b>, and the <b>i2s_tx</b> module (in Verilog) sends them to the codec. Keyboard
input arrives over the UART, through the same USB cable as the console, and the game's WAD is read from the SD card.</p>
<h2>How the lab is organised</h2>
<p>The <b>complete hardware is built only once</b>, in Stage 1. From then on, the software is extended <b>stage by
stage</b> without going back to Vivado, and every stage ends with a check that confirms everything is working. Every stage begins with a <b>«How it works»</b> section that explains the part of the system about to be built; Appendix B gathers the technical details for reference.</p>""")
H.append(table(["Stage","What is done","Visible result"],[
 ["0 · Setup","Board files, package, SD card, WAD","Environment ready"],
 ["1 · Hardware","Complete block design, bitstream","Design validated and exported"],
 ["2 · Video","SDK project, BSP, Doom port","DOOM on screen at 720p; test buttons"],
 ["3 · Control","Keyboard / gamepad bridge in Python","Play with keyboard or gamepad"],
 ["4 · Sound","Sound module, FEATURE_SOUND","Sound effects in the headphones"],
 ["5 · Boot","FSBL + BOOT.bin","The board boots DOOM on its own"]]))
H.append("<p class='small'><b>Freakylab</b> is the English name of this lab; the original Spanish version is called <i>Freakypráctica</i>.</p>")
H.append("""<h2>Conventions used in this guide</h2>""")
H.append(table(["Marker","Meaning"],[
 ["Numbered steps","Done in order; each step is one concrete action."],
 ['<span style="color:#1f5f23;font-weight:700">CHECK</span>',"What you should see before carrying on. If it does not match, see Appendix A."],
 ['<span style="color:#9a5b00;font-weight:700">WARNING</span>',"Common mistakes worth avoiding."],
 ['<span style="color:#24477e;font-weight:700">WHY</span>',"Technical explanation of what has just been done."],
 [c("text like this"),"Exact names of files, ports, commands or menu options."]]))
H.append(WARN(f"<p>Always work in <b>short paths with no spaces or accented characters</b>, for example {c('C:\\xil\\...')}. "
              "SDK 2018.2, based on an old version of Eclipse, fails or closes with paths such as <i>C:\\Users\\José\\Máster\\Proyecto Doom</i>.</p>"))

# ------------------------------------------------------------------ MATERIAL
H.append('<h1 id="material">Hardware, software and file package</h1>')
reset(); H.append("<h2>Hardware</h2>")
H.append(table(["Item","Notes"],[
 ["TUL PYNQ-Z2 board","With its micro-USB cable (power + JTAG + UART over the same cable)."],
 ["microSD card","Any capacity. It will be formatted as FAT32 (see Stage 0)."],
 ["HDMI cable and TV or monitor","Must support 1280×720 at 60 Hz (any HD TV)."],
 ["Headphones or speakers","With a 3.5 mm jack (Stage 4)."],
 ["Windows PC","With Vivado 2018.2 and Xilinx SDK 2018.2 installed."],
 ["Gamepad (optional)","Any gamepad recognised by Windows. Tested with a Bluetooth VR-PARK."]]))
reset(); H.append("<h2>Software</h2>")
H.append(table(["Program","Purpose","Where"],[
 ["Vivado 2018.2 + SDK 2018.2","Board hardware and software","Xilinx installation"],
 ["PYNQ-Z2 board files","Describe the board to Vivado",'<a href="https://github.com/xupsh/pynq-supported-board-file">github.com/xupsh/pynq-supported-board-file</a> (<code>pynq-z2</code> folder)'],
 ["Python 3 (3.10 or later)","Keyboard/gamepad bridge",'<a href="https://www.python.org/downloads/">python.org</a>'],
 ["pygame-ce and pyserial","Python libraries",c("py -m pip install pygame-ce pyserial")],
 ["Serial terminal","Show the board console","SDK Terminal, PuTTY or Tera Term"]]))
H.append(WARN("<p>The design rebuild script (section 1.12, «In case of failure or confusion») was generated with Vivado <b>2018.2</b> and only works with that version. "
              "Building the block design by hand also works in other versions, although the menus may differ.</p>"))
reset(); H.append("<h2>Lab file package</h2>")
H.append(f"<p>The package is obtained from the project's GitHub repository (<code>main</code> branch) or as a zip (<code>{ZIP}</code>); section 0.2 explains how. Either way, it is unzipped into {c('C:\\xil\\')} with the folder name {c('freakylab_doom_pynqz2')}, so it ends up in {c(PKG)}, which is the path used throughout this guide.</p>")
H.append(pre(r"""
C:\xil\freakylab_doom_pynqz2\
├── README.txt
├── LICENSE_GPLv2.txt            code licence (GPL v2)
├── LICENSE_docs_CC-BY-4.0.txt   documentation licence (CC BY 4.0)
├── vivado\
│   ├── doom_pynq.xdc          constraints (pins) for the complete design    [Stage 1]
│   ├── i2s_tx.v               I2S transmitter for the codec (Verilog)       [Stage 1]
│   ├── System_bd.tcl          rebuilds the block design (section 1.12)      [Stage 1]
│   └── ip_repo\               Digilent rgb2dvi IP + TMDS interface          [Stage 1]
├── sdk\
│   ├── doomgeneric\           Doom source code: 80 .c + 97 .h              [Stage 2]
│   ├── src_port\              PYNQ-Z2 port (video, keyboard, buttons, SD)   [Stage 2]
│   └── src_sound\             sound module + codec driver                   [Stage 4]
├── pc\
│   ├── keybridge.py           PC keyboard -> board                          [Stage 3]
│   └── keybridge_joystick.py  gamepad + keyboard -> board                   [Stage 3]
└── sd\
    └── README_SD.txt          contents of the microSD card
"""))
reset(); H.append("<h2>External downloads</h2>")
H.append(table(["File","Link and verification"],[
 ["PYNQ-Z2 board files",'Xilinx University Program repository:<br/><a href="https://github.com/xupsh/pynq-supported-board-file">https://github.com/xupsh/pynq-supported-board-file</a><br/>Direct download:<br/><a href="https://github.com/xupsh/pynq-supported-board-file/archive/master.zip">https://github.com/xupsh/pynq-supported-board-file/archive/master.zip</a><br/>Board identifier: <code>tul.com.tw:pynq-z2:part0:1.0</code>'],
 ["DOOM1.WAD (shareware v1.9)",'<a href="https://www.wad-archive.com/wad/5b2e249b9c5133ec987b3ea77596381dc0d6bc1d/download/DOOM1.WAD">https://www.wad-archive.com/wad/5b2e249b9c5133ec987b3ea77596381dc0d6bc1d/download/DOOM1.WAD</a><br/>Size: <b>4,196,020 bytes</b>. SHA-1: <code>5b2e249b9c5133ec987b3ea77596381dc0d6bc1d</code><br/>If the link stops working, any copy of the <code>DOOM1.WAD</code> shareware v1.9 with that size and SHA-1 will do.']]))

# ------------------------------------------------------------------ STAGE 0
H.append(stage("0","Setting up the environment","e0","Prepare everything that will be used in the following stages.","20–30 min",
               "Board files installed, package unzipped, FAT32 SD card with DOOM1.WAD."))
reset(); H.append("<h2>0.1 PYNQ-Z2 board files</h2>")
H.append(S("Download the Xilinx University Program board files repository using the direct download link in the external downloads table (<code>master.zip</code>) and unzip it into any temporary folder."))
H.append(S(f"Inside the unzipped folder (<code>pynq-supported-board-file-master</code>) there is one folder per board. Copy the {c('pynq-z2')} folder into {c('C:\\Xilinx\\Vivado\\2018.2\\data\\boards\\board_files\\')}. The result must be {c('board_files\\pynq-z2\\A.0')} containing <code>board.xml</code>, <code>part0_pins.xml</code> and <code>preset.xml</code>."))
H.append(S("If Vivado was open, close it and open it again."))
H.append(CHECK("<p>When creating a new project (Stage 1), <b>PYNQ-Z2</b> appears in the <b>Boards</b> tab.</p>"))
reset(); H.append("<h2>0.2 Lab package</h2>")
H.append(S(f"Download the package in one of these two ways:" + table(["Source","How"],[
 ["GitHub repository", f'<a href="{REPO}">{REPO}</a> → <b>Code → Download ZIP</b> (<code>main</code> branch).<br/>Direct download:<br/><a href="{REPO}/archive/refs/heads/main.zip">{REPO}/archive/refs/heads/main.zip</a>'],
 ["Package zip", f"<code>{ZIP}</code>, if it has been provided directly (for example, on the course website)."]])))
H.append(S(f"Unzip it into {c('C:\\xil\\')}. If the resulting folder has a different name (from GitHub it is called <code>doom-pynq-z2-baremetal-main</code>), rename it to {c('freakylab_doom_pynqz2')}."))
H.append(S(f"Check that {c(PKG + '\\README.txt')} exists."))
H.append(WARN("<p>The folder name matters: the guide and the <code>System_bd.tcl</code> script use the path <code>C:\\xil\\freakylab_doom_pynqz2</code>. If you use a different one, bear it in mind in every step that mentions it.</p>"))
reset(); H.append("<h2>0.3 microSD card in FAT32</h2>")
H.append(S("Insert the card into the PC. Right-click the drive → <b>Properties</b> → <i>File system</i>. If it says <b>FAT32</b>, go straight to section 0.4."))
H.append(S("<b>Card of 32 GB or less:</b> right-click → <b>Format</b> → File system <b>FAT32</b> → Start."))
H.append(S("""<b>Card larger than 32 GB:</b> Windows only offers exFAT or NTFS. Open <code>cmd</code> <b>as administrator</b> and create a 2 GB FAT32 partition:"""
           + pre("""diskpart
list disk
select disk N            (N = SD card number; identify it by its size)
clean
create partition primary size=2048
format fs=fat32 quick
assign
exit""") + "<p>Graphical alternative: <b>Rufus</b> (rufus.ie) → Boot selection <i>Non bootable</i> → File system <i>FAT32</i>.</p>"))
H.append(WARN("<p><code>clean</code> erases the <b>whole</b> selected disk. Double-check that <code>N</code> is the SD card and not your hard drive (usually <i>Disk 0</i>). "
              "Do not use <i>SD Card Formatter</i>: it formats large cards as exFAT, which does not work.</p>"))
reset(); H.append("<h2>0.4 DOOM1.WAD</h2>")
H.append(S("Download <code>DOOM1.WAD</code> using the link in the external downloads table."))
H.append(S("Check that it is the right file. In <code>cmd</code>, in the download folder:" + pre("certutil -hashfile DOOM1.WAD SHA1") +
           "<p>It must print <code>5b2e249b9c5133ec987b3ea77596381dc0d6bc1d</code>, and the file must be <b>4,196,020 bytes</b> long.</p>"))
H.append(S("Copy <code>DOOM1.WAD</code> to the <b>root</b> of the SD card (not inside any folder)."))
H.append(WARN("<p>If the file is about 275 KB, what has been saved is <b>a web page</b>, not the game. You can check it with Notepad: if it starts with <code>&lt;!DOCTYPE html&gt;</code>, it will not work.</p>"))
reset(); H.append("<h2>0.5 Board jumpers</h2>")
H.append(table(["Jumper","Position for Stages 1 to 4"],[
 ["Boot mode (JTAG / QSPI / SD)","<b>JTAG</b>"],["Power (USB / REG)","<b>USB</b> (powered from the micro-USB cable)"]]))
H.append(CHECK("<ul><li>PYNQ-Z2 installed in Vivado.</li><li>Package in <code>"+PKG+"</code>.</li><li>FAT32 SD card with a verified <code>DOOM1.WAD</code> in the root.</li><li>Boot jumper set to JTAG.</li></ul>"))

# ------------------------------------------------------------------ STAGE 1
H.append(stage("1","Complete hardware in Vivado","e1",
  "Build the complete block design (720p video, audio, LEDs, buttons), generate the bitstream and export it.",
  "2–3 h (plus 20–30 min of synthesis and implementation)",
  "Hardware file (<code>.hdf</code> with bitstream) ready for the SDK. This is the <b>only</b> time synthesis is run."))
H.append(HOW["en"][1])
H.append(WHY("""<p>Each subsystem explains the role of each block. If you get stuck or need to save time, section
<b>1.12 In case of failure or confusion</b> rebuilds the complete design with a script; even so, it is worth reading the sections to understand what each part does.</p>"""))

reset(); H.append('<h2 id="e1-proj">1.1 Create the project</h2>')
reset()
H.append(S("Open Vivado 2018.2 → <b>Create Project</b> (or <i>File → Project → New</i>) → Next."))
H.append(S(f"<b>Project name:</b> <code>Doom_PYNQ</code>. <b>Project location:</b> <code>C:\\xil</code>. Leave <i>Create project subdirectory</i> ticked. Next."))
H.append(S("<b>Project type:</b> <i>RTL Project</i>. Do <b>not</b> tick <i>Do not specify sources at this time</i>. Next."))
H.append(S(f"<b>Add Sources:</b> click <i>Add Files</i> and select {c(PKG+'\\vivado\\i2s_tx.v')}. Tick <b>Copy sources into project</b>. Next."))
H.append(S(f"<b>Add Constraints:</b> click <i>Add Files</i> and select {c(PKG+'\\vivado\\doom_pynq.xdc')}. Tick <b>Copy constraints files into project</b>. Next."))
H.append(S("<b>Default Part:</b> <b>Boards</b> tab → search for <code>pynq</code> → select <b>PYNQ-Z2</b>. Next → Finish."))
reset(); H.append('<h2>1.2 Add the IP repository (rgb2dvi)</h2>')
H.append(S("In the <i>Flow Navigator</i> (left) → <b>Settings</b> → <b>Project Settings → IP → Repository</b>."))
H.append(S(f"Click <b>+</b> and select the folder {c(PKG+'\\vivado\\ip_repo')}. Vivado should report that it has found the <i>RGB to DVI</i> IP and the <i>tmds</i> interface. OK → Apply → OK."))
H.append(WHY("<p><b>rgb2dvi</b> (from Digilent) converts parallel video into the serial TMDS signal of the HDMI connector. It does not ship with Vivado, so it is added as an external repository. The <code>tmds</code> interface defines the HDMI port type.</p>"))
reset(); H.append('<h2>1.3 Create the block design</h2>')
H.append(S("<i>Flow Navigator</i> → <b>IP INTEGRATOR → Create Block Design</b>. <b>Design name:</b> <code>System</code>. OK."))
H.append("<p>In the following sections, blocks are added with the diagram's <b>+</b> button (or <span class='kbd'>Ctrl</span>+<span class='kbd'>I</span>) by searching for the name given. To configure a block, <b>double-click</b> it. To connect, drag from one pin to another.</p>")

reset(); H.append('<h2 id="e1-ps">1.4 Processor subsystem: ZYNQ7 Processing System</h2>')
reset()
H.append(S("Add <b>ZYNQ7 Processing System</b>."))
H.append(S("Click the green <b>Run Block Automation</b> banner → leave <i>Apply Board Preset</i> ticked → OK. The external ports <code>DDR</code> and <code>FIXED_IO</code> appear."))
H.append(S("Double-click the block and configure:" + table(["Page","Option","Value"],[
 ["PS-PL Configuration → HP Slave AXI Interface","S AXI HP0 interface","<b>Ticked</b>"],
 ["Clock Configuration → PL Fabric Clocks","FCLK_CLK0","<b>100</b> MHz (default)"],
 ["MIO Configuration → I/O Peripherals","I2C 0","<b>Ticked</b>, IO = <b>EMIO</b>"],
 ["MIO Configuration → I/O Peripherals","UART 0 (MIO 14..15), SD 0 (MIO 40..45)","<b>Ticked</b> (set by the preset). <b>Do not untick them.</b>"],
 ["MIO Configuration → I/O Peripherals","Quad SPI Flash, ENET 0, USB 0, GPIO MIO","Untick them (not used)"]]) + "Click OK."))
H.append(S("The <code>IIC_0</code> interface appears on the block. Right-click it → <b>Make External</b>. Select the new port (<code>IIC_0_0</code>) and, in <b>External Interface Properties</b>, change <i>Name</i> to <code>iic_codec</code>."))
H.append(WHY("<p>UART 0 carries the console and the keys; SD 0 reads the WAD; I2C 0 configures the audio codec and, since the codec is wired to PL pins, it is routed through <b>EMIO</b>. The <b>HP0</b> port lets the VDMA, which lives in the PL, read the PS DDR memory directly.</p>"))

reset(); H.append('<h2 id="e1-axi">1.5 AXI peripherals: VDMA, GPIO and audio FIFO</h2>')
reset()
H.append(S("Add <b>AXI Video Direct Memory Access</b>. Double-click and configure:" + table(["Tab","Option","Value"],[
 ["Basic","Frame Buffers","<b>2</b>"],
 ["Basic","Enable Write Channel","<b>Unticked</b>"],
 ["Basic → Read Channel","Memory Map Data Width / Stream Data Width","<b>64</b> / <b>32</b> (default)"],
 ["Basic → Read Channel","Line Buffer Depth","<b>1024</b>"],
 ["Advanced → Read Channel","GenLock Mode","<b>Master</b>"]]) + "OK."))
H.append(WARN("<p><b>GenLock Mode = Master is essential.</b> When the write channel is disabled, Vivado leaves the read channel in <i>Dynamic Slave</i>; in that mode the VDMA ignores the register the software uses to choose which framebuffer to display, and double buffering does not work.</p>"))
H.append(S("Add <b>AXI GPIO</b>. Double-click → <b>Board</b> tab → <i>GPIO</i> = <b>btns_4bits</b>. OK."))
H.append(S("""The audio FIFO is added from the Tcl console because the IP search may not show it. In the <b>Tcl Console</b> tab (bottom) type:"""
           + pre("create_bd_cell -type ip -vlnv xilinx.com:ip:axi_fifo_mm_s:4.1 axi_fifo_mm_s_0")
           + "<p>The <code>axi_fifo_mm_s_0</code> block appears. Double-click and configure:</p>" + table(["Option","Value"],[
 ["Interface Type","<b>AXI4-Lite</b> (default)"],["Transmit FIFO Depth","<b>4096</b>"],
 ["Enable Receive Data","<b>Unticked</b>"],["Enable Transmit Control","<b>Unticked</b>"]]) + "OK."))
H.append(WARN("<p>Do not confuse the <b>AXI4-Stream FIFO</b> (<code>axi_fifo_mm_s</code>, with <code>S_AXI</code> and <code>AXI_STR_TXD</code> ports) with the <b>AXI4-Stream Data FIFO</b> (<code>axis_data_fifo</code>, with <code>S_AXIS</code>/<code>M_AXIS</code>). The latter does not work here: the CPU cannot write to it.</p>"))
H.append(S("Click <b>Run Connection Automation</b> → tick <b>All Automation</b> → OK. Vivado creates an interconnect (<code>ps7_0_axi_periph</code>), an <code>axi_smc</code>, the <code>rst_ps7_0_100M</code> reset and the external port <code>btns_4bits</code>, and connects everything to <code>FCLK_CLK0</code>."))
H.append(S("Check that the three VDMA clocks (<code>s_axi_lite_aclk</code>, <code>m_axi_mm2s_aclk</code>, <code>m_axis_mm2s_aclk</code>) are connected to <code>FCLK_CLK0</code>. If <code>m_axis_mm2s_aclk</code> is unconnected, connect it by hand."))
H.append(S("Open the <b>Address Editor</b> tab and check the addresses:" + table(["Block","Base address"],[
 ["axi_vdma_0","<code>0x4300_0000</code>"],["axi_gpio_0","<code>0x4120_0000</code>"],["axi_fifo_mm_s_0","<code>0x43C0_0000</code>"]]) +
 "<p class='small'>The software does not depend on these numbers (it reads them from <code>xparameters.h</code>), but if they match you know everything is the same as in the reference design.</p>"))

reset(); H.append('<h2 id="e1-vid">1.6 Video subsystem (720p)</h2>')
H.append(WHY("""<p>The chain is: <b>VDMA</b> (reads pixels from DDR) → <b>Subset Converter</b> (32 → 24 bits) → <b>AXI4-Stream to Video Out</b>
(turns the stream into synchronised parallel video) → <b>rgb2dvi</b> (HDMI). The <b>Video Timing Controller</b> generates the 720p timing
and the <b>Clocking Wizard</b> the pixel clock (74.25 MHz) and the serial clock (371.25 MHz = 5 × pixel).</p>"""))
reset()
H.append(S("Add <b>AXI4-Stream Subset Converter</b>. Double-click:" + table(["Option","Value"],[
 ["TDATA Width (bytes): Slave / Master","<b>4</b> / <b>3</b>"],["TUSER Width: Slave / Master","<b>1</b> / <b>1</b>"],
 ["Has TLAST: Slave / Master","<b>Yes</b> / <b>Yes</b>"],["TDATA Remap String","<code>tdata[23:0]</code>"]]) + "OK."))
H.append(S("Add <b>Clocking Wizard</b>. Double-click:" + table(["Tab","Option","Value"],[
 ["Clocking Options","Input clock: Source","<b>No buffer</b> (100 MHz frequency)"],
 ["Output Clocks","clk_out1","<b>74.25</b> MHz"],
 ["Output Clocks","clk_out2","<b>Ticked</b>, <b>371.25</b> MHz"],
 ["Output Clocks","Reset Type","<b>Active Low</b> (with <i>reset</i> and <i>locked</i> enabled)"],
 ["MMCM Settings","Allow Override Mode","<b>Ticked</b>"],
 ["MMCM Settings","DIVCLK_DIVIDE / CLKFBOUT_MULT_F","<b>5</b> / <b>37.125</b>"],
 ["MMCM Settings","clk_out1 Divide / clk_out2 Divide","<b>10</b> / <b>2</b>"]]) + "Before clicking OK, open the <b>Summary</b> tab and check that it shows <b>74.250</b> and <b>371.250</b> MHz."))
H.append(WHY("<p>100 MHz ÷ 5 × 37.125 = 742.5 MHz (MMCM VCO, within the 600–1200 MHz range). ÷ 10 = 74.25 MHz (720p pixel clock) and ÷ 2 = 371.25 MHz (serial clock). Both come from the same MMCM, in phase and in an exact 5:1 ratio, as rgb2dvi requires.</p>"))
H.append(S("Add a <b>Processor System Reset</b> (it will be called <code>proc_sys_reset_0</code>). It is the reset for the <b>pixel domain</b>; it needs no configuration."))
H.append(S("Add <b>Video Timing Controller</b>. Double-click:" + table(["Tab","Option","Value"],[
 ["Detection/Generation","Enable Detection","<b>Unticked</b>"],["Detection/Generation","Enable Generation","Ticked"],
 ["Detection/Generation","Include AXI4-Lite Interface","<b>Unticked</b>"],
 ["Default/Constant","Video Mode","<b>720p</b>"],["Default/Constant","Horizontal / Vertical Sync Polarity","<b>Active High</b> (set by the 720p mode; do not change it)"]]) + "OK."))
H.append(S("Add <b>AXI4-Stream to Video Out</b>. Double-click:" + table(["Option","Value"],[
 ["Pixels per Clock","1"],["Input / Output Component Width","8 / 8"],["Clock Mode","<b>Independent</b>"],
 ["Timing Mode","<b>Slave</b>"],["FIFO Depth","1024"],["Hysteresis Level","12"]]) + "OK."))
H.append(S("Add <b>Constant</b> (value <b>1</b>, width <b>1</b>, the defaults)."))
H.append(S("Add <b>RGB to DVI Video Encoder (Source)</b>. Double-click:" + table(["Option","Value"],[
 ["Generate SerialClk internally from pixel clock","<b>Unticked</b>"],["Reset active high","<b>Unticked</b>"],
 ["TMDS clock range","Any (only matters if the serial clock is internal)"]]) +
 "OK. Right-click its <code>TMDS</code> interface → <b>Make External</b>. Select the new port and rename it to <code>hdmi_out</code>."))
H.append(WARN("<p>The serial clock <b>must</b> come from the Clocking Wizard. With rgb2dvi's internal clock, its internal MMCM cannot handle low pixel clocks (its VCO would fall below 600 MHz).</p>"))
H.append(S("Connect the video subsystem according to this table:" + table(["From","To"],[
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
H.append(WARN("<p>The enable inputs (<code>aclken</code>, <code>vid_io_out_ce</code>, <code>clken</code>) <b>must</b> be tied to constant 1. If left unconnected, Vivado may tie them to 0 and no image would come out. <i>Validate Design</i> does not warn about this.</p>"))

reset(); H.append('<h2 id="e1-dbg">1.7 Debugging: LEDs LD0 and LD1</h2>')
reset()
H.append(S("Right-click the canvas → <b>Create Port</b>: <i>Port name</i> <code>leds</code>, <i>Direction</i> <b>Output</b>, <i>Type</i> <b>Other</b>, tick <b>Create vector</b> from <b>1</b> to <b>0</b>. OK."))
H.append(S("Add <b>Concat</b> (2 inputs of 1 bit, the defaults) and connect:" + table(["From","To"],[
 ["<code>clk_wiz_0/locked</code>","<code>xlconcat_0/In0</code> (from the same pin that already goes to the reset)"],
 ["<code>v_axi4s_vid_out_0/locked</code>","<code>xlconcat_0/In1</code>"],["<code>xlconcat_0/dout</code>","port <code>leds</code>"]])))
H.append(table(["LED","On means","Off means"],[
 ["<b>LD0</b>","The pixel clock works (MMCM locked)","Clocking Wizard clock/reset problem"],
 ["<b>LD1</b>","Video is coming out synchronised (Video Out locked to the VTC)","No pixels from the VDMA, or the VTC is not generating timing"]]))

reset(); H.append('<h2 id="e1-aud">1.8 Audio subsystem</h2>')
H.append(WHY("<p>The CPU writes audio samples into the <b>AXI4-Stream FIFO</b>. The <b>i2s_tx</b> module (Verilog, included in the package) generates the codec clocks "
             "from the 100 MHz clock (MCLK 12.5 MHz, BCLK 3.125 MHz, LRCLK 48.828 kHz) and sends it each sample in I2S format. The ADAU1761 codec is configured over I2C.</p>"))
reset()
H.append(S("Right-click the canvas → <b>Add Module…</b> → select <b>i2s_tx</b> → OK. The <code>i2s_tx_0</code> block appears."))
H.append(S("Connect:" + table(["From","To"],[
 ["<code>axi_fifo_mm_s_0/AXI_STR_TXD</code>","<code>i2s_tx_0/s_axis</code>"],
 ["<code>FCLK_CLK0</code>","<code>i2s_tx_0/aclk</code>"],
 ["<code>rst_ps7_0_100M/peripheral_aresetn</code>","<code>i2s_tx_0/aresetn</code>"]])))
H.append(S("Make each output of <code>i2s_tx_0</code> an external port: right-click the pin → <b>Make External</b> → select the new port → <b>External Port Properties</b> → <i>Name</i>:" + table(["i2s_tx_0 pin","External port name"],[
 ["<code>mclk</code>","<code>audio_mclk</code>"],["<code>bclk</code>","<code>audio_bclk</code>"],["<code>lrclk</code>","<code>audio_lrclk</code>"],
 ["<code>sdata</code>","<code>audio_sdata</code>"],["<code>codec_addr</code>","<code>codec_addr</code>"]])))
H.append(WARN("<p>The names of <b>all</b> external ports (<code>hdmi_out</code>, <code>leds</code>, <code>iic_codec</code>, <code>audio_*</code>, <code>codec_addr</code>) must match those in <code>doom_pynq.xdc</code> <b>exactly</b>. Otherwise, bitstream generation will fail with a non-existent port error.</p>"))

reset(); H.append('<h2 id="e1-tabla">1.9 Complete connection table</h2>')
H.append("<p>This table lists every connection in the reference design and can be used to check that none is missing.</p>")
H.append(table(["Signal / interface","Connected to"],[
 ["<code>FCLK_CLK0</code> (100 MHz)","Zynq <code>M_AXI_GP0_ACLK</code>, <code>S_AXI_HP0_ACLK</code>; <code>ps7_0_axi_periph</code> (ACLK, S00/M00/M01/M02_ACLK); <code>axi_smc/aclk</code>; <code>rst_ps7_0_100M/slowest_sync_clk</code>; VDMA (3 clocks); <code>axi_gpio_0</code>, <code>axi_fifo_mm_s_0</code> (<code>s_axi_aclk</code>); <code>axis_subset_converter_0/aclk</code>; <code>v_axi4s_vid_out_0/aclk</code>; <code>clk_wiz_0/clk_in1</code>; <code>i2s_tx_0/aclk</code>"],
 ["<code>FCLK_RESET0_N</code>","<code>rst_ps7_0_100M/ext_reset_in</code>, <code>proc_sys_reset_0/ext_reset_in</code>, <code>clk_wiz_0/resetn</code>"],
 ["<code>rst_ps7_0_100M/peripheral_aresetn</code>","Resets of VDMA, GPIO, FIFO, <code>axi_smc</code>, interconnect (S00/M00/M01/M02), Subset Converter, <code>v_axi4s_vid_out_0/aresetn</code>, <code>i2s_tx_0/aresetn</code>"],
 ["<code>rst_ps7_0_100M/interconnect_aresetn</code>","<code>ps7_0_axi_periph/ARESETN</code>"],
 ["<code>clk_wiz_0/clk_out1</code> (74.25 MHz)","<code>proc_sys_reset_0/slowest_sync_clk</code>, <code>v_tc_0/clk</code>, <code>v_axi4s_vid_out_0/vid_io_out_clk</code>, <code>rgb2dvi_0/PixelClk</code>"],
 ["<code>clk_wiz_0/clk_out2</code> (371.25 MHz)","<code>rgb2dvi_0/SerialClk</code>"],
 ["<code>clk_wiz_0/locked</code>","<code>proc_sys_reset_0/dcm_locked</code>, <code>xlconcat_0/In0</code>"],
 ["<code>proc_sys_reset_0/peripheral_aresetn</code>","<code>v_tc_0/resetn</code>, <code>rgb2dvi_0/aRst_n</code>"],
 ["<code>proc_sys_reset_0/peripheral_reset</code>","<code>v_axi4s_vid_out_0/vid_io_out_reset</code>"],
 ["<code>xlconstant_0/dout</code>","<code>v_axi4s_vid_out_0/aclken</code>, <code>vid_io_out_ce</code>, <code>v_tc_0/clken</code>"],
 ["<code>v_axi4s_vid_out_0/vtg_ce</code>","<code>v_tc_0/gen_clken</code>"],
 ["<code>v_axi4s_vid_out_0/locked</code>","<code>xlconcat_0/In1</code>"],
 ["<code>xlconcat_0/dout</code>","port <code>leds[1:0]</code>"],
 ["Zynq <code>M_AXI_GP0</code>","<code>ps7_0_axi_periph/S00_AXI</code> → M00: VDMA <code>S_AXI_LITE</code>, M01: GPIO <code>S_AXI</code>, M02: FIFO <code>S_AXI</code>"],
 ["VDMA <code>M_AXI_MM2S</code>","<code>axi_smc/S00_AXI</code> → <code>axi_smc/M00_AXI</code> → Zynq <code>S_AXI_HP0</code>"],
 ["VDMA <code>M_AXIS_MM2S</code>","Subset <code>S_AXIS</code>; Subset <code>M_AXIS</code> → Video Out <code>video_in</code>"],
 ["<code>v_tc_0/vtiming_out</code>","<code>v_axi4s_vid_out_0/vtiming_in</code>"],
 ["<code>v_axi4s_vid_out_0/vid_io_out</code>","<code>rgb2dvi_0/RGB</code>; <code>rgb2dvi_0/TMDS</code> → port <code>hdmi_out</code>"],
 ["FIFO <code>AXI_STR_TXD</code>","<code>i2s_tx_0/s_axis</code>"],
 ["<code>i2s_tx_0</code> mclk, bclk, lrclk, sdata, codec_addr","ports <code>audio_mclk</code>, <code>audio_bclk</code>, <code>audio_lrclk</code>, <code>audio_sdata</code>, <code>codec_addr[1:0]</code>"],
 ["Zynq <code>IIC_0</code>","port <code>iic_codec</code>"],["<code>axi_gpio_0/GPIO</code>","port <code>btns_4bits</code>"],
 ["Zynq <code>DDR</code>, <code>FIXED_IO</code>","ports <code>DDR</code>, <code>FIXED_IO</code>"]], "long"))

reset(); H.append('<h2 id="e1-val">1.10 Validation</h2>')
reset()
H.append(S("Click <b>Validate Design</b> (<span class='kbd'>F6</span>). It must finish without errors (a few <i>warnings</i> are normal)."))
H.append(S("Check that no input is left unconnected by pasting this into the <b>Tcl Console</b>:" + pre("""puts "=== Unconnected inputs ==="
foreach c [get_bd_cells] {
  foreach p [get_bd_pins -quiet -of_objects $c -filter {DIR == I}] {
    if {[llength [get_bd_nets -quiet -of_objects $p]] == 0} { puts "  $p" }
  }
  foreach p [get_bd_intf_pins -quiet -of_objects $c -filter {MODE == Slave}] {
    if {[llength [get_bd_intf_nets -quiet -of_objects $p]] == 0} { puts "  (interface) $p" }
  }
}""") + "<p>It is normal to see: <code>aux_reset_in</code>, <code>mb_debug_sys_rst</code> (from the two <i>Processor System Reset</i> blocks), <code>rst_ps7_0_100M/dcm_locked</code> and unused inputs of the video IPs (such as <code>fid</code> on the Video Out or <code>mm2s_frame_ptr_in</code> on the VDMA). If any <b>clock, reset, ce/clken or interface</b> appears, a connection is missing: check table 1.9.</p>"))
H.append(S("Save the design (<span class='kbd'>Ctrl</span>+<span class='kbd'>S</span>)."))

reset(); H.append('<h2>1.11 (Optional) Export your design for review</h2>')
H.append("<p><i>File → Export → Export Block Design</i> generates a <code>.tcl</code> with the whole design. It is useful for comparing it with <code>vivado\\System_bd.tcl</code> from the package or for handing it in to the lecturer.</p>")
reset(); H.append('<h2 id="e1-recup">1.12 In case of failure or confusion: rebuild the design with the script</h2>')
H.append("<p>If the hand-built design does not work and you cannot find the error, or you would rather start from a tested design:</p>")
reset()
H.append(S("Complete sections <b>1.1 and 1.2</b> (project with <code>i2s_tx.v</code> and <code>doom_pynq.xdc</code>, and the <code>ip_repo</code> repository). Do <b>not</b> create the block design."))
H.append(S("In the <b>Tcl Console</b>:" + pre(r"source C:/xil/freakylab_doom_pynqz2/vivado/System_bd.tcl") + "<p>Use forward slashes <code>/</code>, not <code>\\</code>. The complete <code>System</code> block design is created, identical to the reference one.</p>"))
H.append(S("Carry on with section 1.13."))

reset(); H.append('<h2 id="e1-bit">1.13 Wrapper, bitstream and export</h2>')
reset()
H.append(S("In the <b>Sources</b> window, right-click <code>System.bd</code> → <b>Create HDL Wrapper</b> → <i>Let Vivado manage wrapper and auto-update</i> → OK."))
H.append(S("<i>Flow Navigator</i> → <b>Generate Bitstream</b>. Accept running synthesis and implementation. It takes 20–30 minutes."))
H.append(S("When it finishes, open the <b>Implemented Design</b> and look at <b>Report Timing Summary</b>: <b>WNS</b> and <b>WHS</b> must not be negative (it should say <i>All user specified timing constraints are met</i>)."))
H.append(S("<b>File → Export → Export Hardware</b> → tick <b>Include bitstream</b> → OK."))
H.append(S("<b>File → Launch SDK</b> → OK (with the default paths: <i>Local to Project</i>)."))
H.append(CHECK("<ul><li>Bitstream generated without errors and with timing met.</li><li><code>C:\\xil\\Doom_PYNQ\\Doom_PYNQ.sdk\\System_wrapper.hdf</code> exists.</li><li>The SDK opens and shows the <code>System_wrapper_hw_platform_0</code> project.</li></ul>"))
H.append(WARN("<p>If the SDK closes as soon as it opens: check that the path has no spaces or accented characters. If it had opened before and now closes, delete the <code>Doom_PYNQ.sdk\\.metadata</code> folder and launch it again (see Appendix A).</p>"))

# ------------------------------------------------------------------ STAGE 2
H.append(stage("2","Software: DOOM with video","e2","Build DOOM with the PYNQ-Z2 port and see it on screen at 720p.","1–1.5 h",
               "DOOM on screen, LEDs LD0 and LD1 on, and the board buttons working to navigate the menu."))
H.append(HOW["en"][2])
reset(); H.append("<h2>2.1 Board Support Package: standalone_bsp_0</h2>")
H.append(S("In the SDK: <b>File → New → Board Support Package</b>."))
H.append(S("<b>Project name:</b> keep the name the SDK suggests, <code>standalone_bsp_0</code>. <i>Hardware Platform</i>: <code>System_wrapper_hw_platform_0</code>. <i>CPU</i>: <code>ps7_cortexa9_0</code>. <i>Board Support Package OS</i>: <b>standalone</b>. Finish."))
H.append(S("The BSP settings window opens. In <b>Overview</b>, tick the <b>xilffs</b> library."))
H.append(S("In <b>Overview → standalone</b>: check that <code>stdin</code> and <code>stdout</code> are <b>ps7_uart_0</b>."))
H.append(S("Once ticked, <b>xilffs</b> appears in the tree on the left; select it and set: <code>fs_interface</code> = <b>1</b> (SD), <code>read_only</code> = <b>false</b>, <code>use_lfn</code> = <b>true</b>. OK."))
H.append(WHY("<p><b>xilffs</b> is the FatFs library used to read the SD card. Doom saves its configuration and saved games with names that do not fit the 8.3 format (<code>.default.cfg</code>, <code>.savegame/</code>), which is why long file names (<i>LFN</i>) are needed. The default name, <code>standalone_bsp_0</code>, is kept because it is the one used in the reference project; the bootloader BSP in Stage 5 will be called <code>fsbl_bsp</code>.</p>"))
reset(); H.append("<h2>2.2 Doom application project</h2>")
reset()
H.append(S("<b>File → New → Application Project</b>."))
H.append(S("<b>Project name:</b> <code>Doom</code>. <i>OS Platform</i>: standalone. <i>Hardware Platform</i>: <code>System_wrapper_hw_platform_0</code>. <i>Processor</i>: <code>ps7_cortexa9_0</code>. <i>Language</i>: C. <b>Board Support Package: Use existing → standalone_bsp_0</b>. Next."))
H.append(S("Template: <b>Empty Application</b>. Finish."))
reset(); H.append("<h2>2.3 Copy the sources</h2>")
reset()
H.append(S("Locate the project's <code>src</code> folder: <code>C:\\xil\\Doom_PYNQ\\Doom_PYNQ.sdk\\Doom\\src</code>. It only contains <code>lscript.ld</code>."))
H.append(S(f"Copy <b>all</b> the contents of {c(PKG+'\\sdk\\doomgeneric')} into it (80 <code>.c</code> + 97 <code>.h</code> + licence)."))
H.append(S(f"Also copy the 2 files from {c(PKG+'\\sdk\\src_port')}: <code>doomgeneric_zynq.c</code> and <code>zynq_syscalls.c</code>."))
H.append(S("Check the number of <code>.c</code> files by opening <code>cmd</code> in that folder:" + pre("dir /b *.c | find /c /v \"\"") + "<p>It must print <b>82</b>.</p>"))
H.append(S("In the SDK, select the <code>Doom</code> project and press <span class='kbd'>F5</span> (<i>Refresh</i>) so it sees the files."))
H.append(WARN("<p>Do not delete <code>lscript.ld</code>. If it disappears, the error is <i>No rule to make target ../src/lscript.ld</i>: regenerate it as in section 2.5.</p>"))
reset(); H.append("<h2>2.4 Build options</h2>")
reset()
H.append(S("Right-click <code>Doom</code> → <b>C/C++ Build Settings</b>. At the top, <i>Configuration</i>: <b>[ All configurations ]</b>."))
H.append(S("<b>Tool Settings → ARM v7 gcc compiler → Symbols</b>. In <i>Defined symbols (-D)</i>, click the <b>+</b> icon and add, <b>one at a time</b>:" + table(["Symbol","Purpose"],[
 ["<code>DOOMGENERIC_RESX=960</code>","Doom scaled ×3 horizontally"],
 ["<code>DOOMGENERIC_RESY=600</code>","Doom scaled ×3 vertically"],["<code>BTN_GPIO_BASEADDR=XPAR_AXI_GPIO_0_BASEADDR</code>","Enables buttons BTN0–BTN3"]])))
H.append(S("<b>ARM v7 gcc compiler → Optimization</b>: <b>Optimize more (-O2)</b>. Apply → OK."))
reset(); H.append("<h2>2.5 Heap and stack</h2>")
H.append(S("Right-click <code>Doom</code> → <b>Generate Linker Script</b>. <b>Heap Size:</b> <code>0x4000000</code> (64 MB). <b>Stack Size:</b> <code>0x100000</code> (1 MB). All sections in <code>ps7_ddr_0</code>. <b>Generate</b> → overwrite: Yes."))
reset(); H.append("<h2>2.6 Build</h2>")
H.append(S("<b>Project → Clean</b> → OK, then <span class='kbd'>Ctrl</span>+<span class='kbd'>B</span>. A few dozen <i>warnings</i> appear from the original Doom code: this is normal. There must be no errors."))
H.append(CHECK("<p><b>Doom.elf</b> appears under <code>Doom → Debug</code> (or <i>Binaries</i>).</p>"))
reset(); H.append("<h2>2.7 Run configuration</h2>")
H.append(S("Right-click <code>Doom</code> → <b>Run As → Run Configurations…</b> → double-click <b>Xilinx C/C++ application (System Debugger)</b> to create a configuration."))
H.append(S("<b>Target Setup</b> tab: <i>Hardware Platform</i> <code>System_wrapper_hw_platform_0</code>, <i>Bitstream File</i> <code>System_wrapper.bit</code>, <i>Initialization File</i> <code>ps7_init.tcl</code>. Tick:" + table(["Option","State"],[
 ["Reset entire system","<b>Ticked</b>"],["Program FPGA","<b>Ticked</b>"],["Run ps7_init","<b>Ticked</b>"],["Run ps7_post_config","<b>Ticked</b>"]]) + "Apply."))
H.append(S("<b>Application</b> tab: check that <code>ps7_cortexa9_0</code> is ticked with <i>Project</i> <code>Doom</code> and <i>Application</i> <code>Debug/Doom.elf</code>. Apply. From now on you can relaunch with this configuration from <i>Run As</i> or the green ▶ button."))
H.append(WARN("<p>Without <b>Program FPGA</b> or without <b>ps7_post_config</b>, the program hangs right after <code>VDMA: accessing 0x43000000…</code>: the ARM is trying to access an unprogrammed PL or one with the PS–PL bridges closed.</p>"))
reset(); H.append("<h2>2.8 Connections and test</h2>")
H.append(S("Board: boot jumper set to <b>JTAG</b>, SD card with <code>DOOM1.WAD</code> inserted and micro-USB cable connected to the PC."))
H.append(S("Connect the HDMI cable to the connector labelled <b>HDMI OUT</b> and select that input on the TV or monitor."))
H.append(WARN("<p>The PYNQ-Z2 has <b>two identical HDMI connectors</b>. If you use <b>HDMI IN</b>, the screen will show «No signal» even though everything works. This is one of the most common mistakes.</p>"))
H.append(S("Identify the COM port of the board console. When the board is connected over USB, Windows creates <b>two</b> serial ports "
           "(<i>USB Serial Port</i>): one is used by JTAG and the other is the console UART. <b>The console is always the higher-numbered one</b>. "
           "You can see them in <i>Device Manager → Ports (COM &amp; LPT)</i>, with the board connected and powered on."))
H.append(WARN("<p>The port number <b>depends on each computer</b>: the same board can show up as COM3 and COM4 on one PC and as "
              "COM5 and COM6 on another. That is why this guide writes the port as <code>COMx</code>; always replace it with the higher of "
              "the two numbers you see on your machine. If you plug the board into a different USB socket, Windows may assign different numbers.</p>"))
H.append(S("Open a serial console at <b>115200</b> baud on that port with <i>SDK Terminal</i>, PuTTY or Tera Term."))
H.append(S("In the <i>Run Configurations</i> window, click <b>Run</b>. The SDK programs the PL, initialises the PS and loads <code>Doom.elf</code>."))
H.append(CHECK("<p>In the serial console:</p>" + pre("""*** Bare-metal DOOM for PYNQ-Z2 ***
SD card mounted.
Starting Doom (argc=1)...
VDMA: accessing 0x43000000 (if it hangs here: PL not programmed or no ps7_post_config)...
VDMA: CR=0x00010002 SR=0x00010001
VDMA: 1280x720, 2 buffers at 0x...., SR=0x00010000
                           Doom Generic 0.1
Z_Init: Init zone memory allocation daemon.
...
W_Init: Init WADfiles.
 adding doom1.wad
...
I_InitGraphics: DOOM screen size: w x h: 320 x 200
I_InitGraphics: Auto-scaling factor: 3
VDMA frame 100: SR=0x00011000  requested=0 reading=1  -> frames flowing OK
VDMA frame 101: SR=0x00011000  requested=1 reading=0  -> frames flowing OK""") +
"<ul><li><b>LD0 and LD1 on.</b></li><li>The screen shows the DOOM title at 1280×720 (the game fills 960×600, centred with black borders).</li></ul>"))
reset(); H.append("<h2>2.9 Test with the board buttons</h2>")
H.append("<p>The buttons have limited functions, intended for checking the board without the PC:</p>")
H.append(table(["Button","Function"],[["BTN0","Fire"],["BTN1","Use / open doors"],["BTN2","Enter (accept in menus)"],["BTN3","Esc (open menu)"]]))
H.append(S("Press <b>BTN3</b> (opens the menu) and then <b>BTN2</b> three times (<i>New Game</i> → episode 1 → default difficulty). The game starts."))
H.append(S("Press <b>BTN0</b>: the marine fires. Moving around requires Stage 3."))
H.append(CHECK("<ul><li>Stable image, with no flicker or tearing (double buffering: <code>reading</code> alternates between 0 and 1).</li><li>The buttons respond.</li><li>Correct colours: red blood, marine in green armour.</li></ul>"))

# ------------------------------------------------------------------ STAGE 3
H.append(stage("3","Control: keyboard and gamepad","e3","Play with the PC keyboard or a gamepad, sending the keys to the board over the UART.","30–45 min",
               "DOOM is played with keyboard or gamepad, without changing the design or the program."))
H.append(HOW["en"][3])
reset(); H.append("<h2>3.1 Python and libraries</h2>")
H.append(S("Install Python 3 from python.org (tick <i>Add Python to PATH</i>). Check in <code>cmd</code>:" + pre("py --version")))
H.append(S("Install the libraries:" + pre("py -m pip install pygame-ce pyserial")))
H.append(WARN("<p>Use <b>pygame-ce</b>, not <b>pygame</b>. Classic pygame has no packages for Python 3.14 and the installation fails with a long build error (<i>distutils.msvccompiler</i>). pygame-ce is used in exactly the same way (<code>import pygame</code>). pip's warnings about PATH can be ignored.</p>"))
H.append(S("Check the console COM port, the same one used in section 2.8, from Python as well:" + pre("py -m serial.tools.list_ports -v") +
           "<p>Two <i>USB Serial Port</i> entries appear. The console is the <b>higher-numbered</b> one, which varies from one computer to another "
           "(for example, COM4 on one and COM5 on another). In the following commands, replace <code>COMx</code> with that number.</p>"))
reset(); H.append("<h2>3.2 Playing with the keyboard</h2>")
reset()
H.append(S("Launch Doom from the SDK (Stage 2) and <b>close the serial console</b> (SDK Terminal, PuTTY…): the port cannot be open in two programs."))
H.append(S("In <code>cmd</code>:" + pre(f"cd {PKG}\\pc\npy keybridge.py COMx") + "<p>Type your port instead of <code>COMx</code>, for example <code>py keybridge.py COM5</code>.</p>"))
H.append(S("A small red window opens. <b>Click it</b>: while it has focus, the keyboard controls DOOM. The board's messages appear in the <code>cmd</code> console."))
H.append(table(["Action","Key"],[
 ["Forward / back","<b>W</b> / <b>S</b> or arrows ↑ ↓"],["Turn","Arrows ← →"],["Strafe","<b>A</b> / <b>D</b> (also <code>,</code> and <code>.</code>)"],
 ["Fire","<b>Ctrl</b>"],["Use / open doors","<b>Space</b> or <b>E</b>"],["Run","<b>Shift</b> (hold)"],["Change weapon","<b>1</b> – <b>7</b>"],
 ["Map","<b>Tab</b> (zoom with <code>-</code> / <code>=</code>)"],["Menu / accept","<b>Esc</b> / <b>Enter</b>"],["Save / load game","<b>F2</b> / <b>F3</b>"]]))
H.append("<p class='small'>To type saved-game names containing W, A, S, D or E, launch the script with <code>--classic</code> (WASD no longer moves).</p>")
reset(); H.append("<h2>3.3 Playing with a gamepad (optional)</h2>")
reset()
H.append(S("Pair the gamepad with the PC over Bluetooth. A <b>VR-PARK</b> must be in <b>gamepad mode</b>: on many models it is enabled by holding <b>@ + B</b> while switching it on (depending on the model it may be @ + A or @ + C). In mouse or music mode, Windows does not see it as a gamepad."))
H.append(S("Check which number each button sends (no board needed):" + pre(f"cd {PKG}\\pc\npy keybridge_joystick.py --test") +
           "<p>You will see lines such as <code>Button 0 pressed</code> or <code>Axis 1 = -1.0</code>. If it says <i>No gamepad detected</i>, it is not in gamepad mode.</p>"))
H.append(S("""The script in the package is configured for a <b>VR-PARK held vertically</b>. If you have a different gamepad, edit the <code>BUTTON_MAP</code> dictionary (button number → action) and the axes at the top of <code>keybridge_joystick.py</code>:""" + pre("""BUTTON_MAP = {
    0: KEY_FIRE,       # fire
    3: KEY_USE,        # use / open doors
    4: KEY_RSHIFT,     # run
    1: KEY_ENTER,      # accept (menus)
    11: KEY_ESCAPE,    # menu
}
AXIS_X = 1           # held vertically, the stick axes are swapped...
AXIS_Y = 0
INVERT_X = True      # ...and left/right is inverted
INVERT_Y = False""")))
H.append(S("Launch the script (the keyboard works while the window has focus; the gamepad, always):" + pre("py keybridge_joystick.py COMx")))
H.append(table(["Option","Effect"],[["<code>--strafe</code>","The stick's horizontal axis strafes instead of turning"],
 ["<code>--invert-x</code> / <code>--invert-y</code>","Inverts an axis without editing the script"],["<code>--deadzone 0.3</code>","More sensitive stick (default 0.5)"]]))
H.append(WARN("<p>Some cheap gamepads send <b>the same code from two different physical buttons</b>. There is no way to tell them apart in software, so only assign functions to the distinct codes you see with <code>--test</code>. Keep <code>keybridge.py</code> and <code>keybridge_joystick.py</code> in the same folder: the second one uses the key codes of the first.</p>"))
H.append(CHECK("<ul><li>You can move, fire and open doors with keyboard and/or gamepad.</li><li>You can run, turn and fire at the same time.</li></ul>"))

# ------------------------------------------------------------------ STAGE 4
H.append(stage("4","Sound","e4","Enable sound effects through the board's ADAU1761 codec.","20–30 min",
               "Shots, doors and monsters can be heard in the headphones. The hardware has been ready since Stage 1."))
H.append(HOW["en"][4])
reset()
H.append(S(f"Copy the 4 files from {c(PKG+'\\sdk\\src_sound')} into <code>Doom\\src</code>: <code>i_zynqsound.c</code>, <code>zynq_audio.c</code>, <code>zynq_audio.h</code> and <code>SDL_mixer.h</code>. There should now be <b>84</b> <code>.c</code> files."))
H.append(S("Right-click <code>Doom</code> → <b>C/C++ Build Settings</b> → <i>[All configurations]</i> → <b>Symbols</b> → <b>+</b> → <code>FEATURE_SOUND</code>. Apply → OK."))
H.append(S("<span class='kbd'>F5</span> on the project → <b>Project → Clean</b> → <span class='kbd'>Ctrl</span>+<span class='kbd'>B</span>."))
H.append(S("Plug the headphones into the board's <b>HP + MIC</b> jack and launch as in Stage 2."))
H.append(WARN("""<p><code>SDL_mixer.h</code> is intentionally empty: <code>i_sound.c</code> includes it when <code>FEATURE_SOUND</code> is defined. In the original code the line is <code>#include &lt;SDL_mixer.h&gt;</code> (with angle brackets), which does <b>not</b> search the file's own folder; the <code>i_sound.c</code> in the package is already changed to <code>#include "SDL_mixer.h"</code>. If you ever use doomgeneric downloaded from GitHub, make the same change or add <code>../src</code> in <i>ARM v7 gcc compiler → Directories</i>.</p>"""))
H.append(CHECK("<p>In the console, during start-up:</p>" + pre("""AUDIO: ADAU1761 codec detected (R0=0x01)
AUDIO: FIFO of 4092 samples, fs = 48828 Hz      (the number of samples may vary slightly)
...
I_Zynq: N sound effects loaded""") + "<p>Firing or opening a door can be heard in the headphones.</p>"))

# ------------------------------------------------------------------ STAGE 5
H.append(stage("5","Stand-alone boot from the SD card","e5","Make the board boot DOOM by itself when powered on, without the SDK.","20–30 min",
               "When powered on with the jumper set to SD, DOOM appears on screen within a few seconds."))
H.append(HOW["en"][5])
reset(); H.append("<h2>5.1 FSBL</h2>")
reset()
H.append(S("<b>File → New → Application Project</b>. <b>Project name:</b> <code>fsbl</code>. Hardware Platform <code>System_wrapper_hw_platform_0</code>, processor <code>ps7_cortexa9_0</code>, OS standalone."))
H.append(S("<b>Board Support Package: Create New</b> (default name <code>fsbl_bsp</code>). Do <b>not</b> reuse <code>standalone_bsp_0</code>: the FSBL needs its own libraries, which the template configures in its BSP. Next."))
H.append(S("<b>Zynq FSBL</b> template → Finish. It builds automatically and generates <code>fsbl/Debug/fsbl.elf</code>."))
reset(); H.append("<h2>5.2 BOOT.bin</h2>")
reset()
H.append(S("Right-click <code>Doom</code> → <b>Create Boot Image</b>."))
H.append(S("<i>Boot image partitions</i> must end up in <b>exactly</b> this order (use <i>Add</i>, <i>Up</i> and <i>Down</i> if needed):" + table(["#","File","Type"],[
 ["1","<code>fsbl\\Debug\\fsbl.elf</code>","<b>bootloader</b>"],["2","<code>System_wrapper_hw_platform_0\\System_wrapper.bit</code>","datafile"],["3","<code>Doom\\Debug\\Doom.elf</code>","datafile"]])))
H.append(S("<b>Create Image</b>. <code>Doom\\bootimage\\BOOT.bin</code> is generated (about 4.7 MB)."))
reset(); H.append("<h2>5.3 SD card and boot</h2>")
reset()
H.append(S("Copy <code>BOOT.bin</code> to the <b>root</b> of the SD card, next to <code>DOOM1.WAD</code>."))
H.append(S("Power the board off, set the boot jumper to <b>SD</b>, insert the card, connect HDMI OUT and power on."))
H.append(S("To play, launch <code>keybridge.py</code> or <code>keybridge_joystick.py</code> on the PC: the keys still arrive over the USB cable."))
H.append(CHECK("<ul><li>The <b>DONE</b> LED lights up (PL programmed), followed by LD0 and LD1.</li><li>DOOM appears on screen without using the SDK.</li><li>A serial console opened before powering on shows the FSBL messages first and then Doom's.</li></ul>"))
H.append(WARN("<p>Every time you change the bitstream or <code>Doom.elf</code>, regenerate <code>BOOT.bin</code> and copy it to the SD card. To work with the SDK again, set the jumper back to <b>JTAG</b>.</p>"))

# ------------------------------------------------------------------ APPENDIX A
H.append('<h1 id="anexA">Appendix A · Troubleshooting</h1>')
H.append("<p>All of these problems came up while developing the lab.</p>")
H.append(table(["Symptom","Cause","Solution"],[
 ["<b>Vivado</b>: the AXI4-Stream FIFO does not appear in the IP search","The search lists it under another name","Create it with Tcl: <code>create_bd_cell -type ip -vlnv xilinx.com:ip:axi_fifo_mm_s:4.1 axi_fifo_mm_s_0</code>"],
 ["Bitstream generation error: port not found","An external port name does not match the XDC","Rename the port exactly as in <code>doom_pynq.xdc</code>"],
 ["Timing not met (negative WNS or WHS)","Different clock configuration","Check the Clocking Wizard (MMCM 5 / 37.125 / 10 / 2) or rebuild the design with section 1.12"],
 ["<b>SDK</b> closes as soon as it opens","Path with spaces/accents or corrupt workspace","Simple path (<code>C:\\xil</code>). Delete <code>Doom_PYNQ.sdk\\.metadata</code> and re-import the projects with <i>File → Import → General → Existing Projects into Workspace</i> (without <i>Copy projects</i>)"],
 ["<i>No rule to make target ../src/lscript.ld</i>","The linker script was deleted","<i>Generate Linker Script</i> (section 2.5)"],
 ["Errors about <code>SDL.h</code>, <code>windows.h</code>, <code>allegro</code>…","There are files for other platforms in <code>src</code>","Only the package files must be there: 82 <code>.c</code> (84 with sound)"],
 ["<code>SDL_mixer.h: No such file</code>","<code>#include &lt;SDL_mixer.h&gt;</code> with angle brackets","Use the package's <code>i_sound.c</code> or add <code>../src</code> to <i>Directories</i>"],
 ["<code>f_mount error 13</code>","The SD card is not FAT32 (exFAT/NTFS)","Format it as FAT32 (Stage 0)"],
 ["<code>Game mode indeterminate. No IWAD file was found</code>","No valid WAD in the root of the SD card","Copy a verified <code>DOOM1.WAD</code> (4,196,020 bytes)"],
 ["Hangs after <code>VDMA: accessing 0x43000000</code>","PL not programmed or PS–PL bridges closed","Tick <i>Program FPGA</i> and <i>Run ps7_post_config</i> (section 2.7)"],
 ["<code>VDMA: reset does not complete</code>","A VDMA clock or reset is missing","Check its 3 clocks and <code>axi_resetn</code>"],
 ["Screen: <b>No signal</b>, with LD0 and LD1 on","Cable in <b>HDMI IN</b>, or the screen does not accept the mode","Use <b>HDMI OUT</b>. The design uses 720p, which any HD TV supports"],
 ["LD0 off","The MMCM does not lock","Check <code>clk_in1</code> = FCLK_CLK0, <code>resetn</code> = FCLK_RESET0_N, Source = No buffer"],
 ["LD0 on, LD1 off","The Video Out does not lock","Constant 1 on <code>aclken</code>/<code>vid_io_out_ce</code>/<code>clken</code>; <code>vtg_ce</code> → <code>gen_clken</code>; pixel-domain resets"],
 ["<code>VDMA frame…: video is NOT consuming frames</code>","The Video Out is not requesting pixels","Same case as LD1 off"],
 ["Flickering or torn image, <code>reading</code> does not alternate","VDMA in GenLock <i>Dynamic Slave</i>","GenLock Mode = <b>Master</b> (section 1.5)"],
 ["Wrong colours","Different component order","Change the <code>SWIZZLE()</code> macro in <code>doomgeneric_zynq.c</code>"],
 ["<b>Python</b>: <code>pip install pygame</code> fails","No pygame for your Python (3.14)","<code>py -m pip install pygame-ce</code>"],
 ["<code>could not open port</code> / <i>Access is denied</i>","Wrong port or port open in another program","Use the other COM; close SDK Terminal/PuTTY"],
 ["The keyboard does nothing","The script window does not have focus","Click the red window"],
 ["<i>No gamepad detected</i>","The gamepad is not in gamepad mode","VR-PARK: @ + B while switching on (see leaflet)"],
 ["Stick left/right inverted","Gamepad rotated 90°","<code>INVERT_X = True</code> or <code>--invert-x</code>"],
 ["<b>Audio</b>: <code>AUDIO: hardware not present</code>","The BSP does not see the FIFO or the I2C","Regenerate <code>standalone_bsp_0</code> (right-click → <i>Re-generate BSP Sources</i>)"],
 ["<code>AUDIO: codec not responding on I2C</code>","I2C interface not routed correctly","Port <code>iic_codec</code> (I2C 0 over EMIO) and pins U9/T9 in the XDC"],
 ["Everything looks right but there is no sound","Wrong jack","Headphones in the <b>HP + MIC</b> jack"],
 ["<b>Boot</b>: DONE does not light up","<code>BOOT.bin</code> not found","Jumper on SD, <code>BOOT.bin</code> in the root, FAT32 SD card"],
 ["FSBL messages and then it stops","Partitions in the wrong order","FSBL first (bootloader), then <code>.bit</code> and <code>Doom.elf</code>"]], "long"))

# ------------------------------------------------------------------ APPENDIX B
H.append('<h1 id="anexB">Appendix B · Architecture and technical details</h1>')
reset(); H.append("<h2>Clocks</h2>")
H.append(table(["Clock","Frequency","Source","Used by"],[
 ["CPU","650 MHz","PS","ARM Cortex-A9 (Doom)"],["FCLK_CLK0","100 MHz","PS","Whole AXI/AXI-Stream side, i2s_tx"],
 ["clk_out1 (pixel)","74.25 MHz","Clocking Wizard","VTC, Video Out (video side), rgb2dvi"],["clk_out2 (serial)","371.25 MHz","Clocking Wizard","rgb2dvi serialisers"],
 ["MCLK / BCLK / LRCLK","12.5 MHz / 3.125 MHz / 48.828 kHz","i2s_tx (100 MHz ÷ 8 / 32 / 2048)","ADAU1761 codec"]]))
reset(); H.append("<h2>Address map</h2>")
H.append(table(["Peripheral","Address","Software access"],[
 ["AXI VDMA","0x4300_0000","Direct register access (<code>Xil_Out32</code>) in <code>doomgeneric_zynq.c</code>"],
 ["AXI GPIO (buttons)","0x4120_0000","Direct read of the data register"],["AXI4-Stream FIFO","0x43C0_0000","TDFV/TDFD/TLR registers in <code>zynq_audio.c</code>"],
 ["I2C 0 (PS)","0xE000_4000","Xilinx <code>XIicPs</code> driver"],["UART 0 (PS)","0xE000_0000","Console and keys"],["DDR","0x0000_0000 – 0x1FFF_FFFF","Program, heap (64 MB), framebuffers"]]))
reset(); H.append("<h2>Video flow</h2>")
H.append("""<ol><li>Doom draws each frame (320×200 scaled ×3 = 960×600, 0x00RRGGBB format) into <code>DG_ScreenBuffer</code>.</li>
<li><code>DG_DrawFrame()</code> copies it, centred and with the colours reordered, into the 1280×720 «back» framebuffer and flushes the cache to DDR.</li>
<li>It writes that buffer's number into the VDMA <i>park</i> register: the VDMA switches buffer when the next frame starts (no <i>tearing</i>).</li>
<li>The VDMA reads the framebuffer through HP0 and sends it as a 32-bit AXI-Stream; the Subset Converter reduces it to 24 bits.</li>
<li>The Video Out synchronises it with the VTC timing (1650×750 total, 60 Hz) and rgb2dvi serialises it into TMDS.</li></ol>""")
reset(); H.append("<h2>Audio flow</h2>")
H.append("""<ol><li>Doom requests a sound effect (<code>StartSound</code>) giving the channel, volume and stereo separation.</li>
<li>On every tic, <code>Zynq_Update()</code> mixes the active channels with linear interpolation (11,025 → 48,828 Hz) and writes the samples (16-bit left | 16-bit right) into the FIFO.</li>
<li><code>i2s_tx</code> takes one word per frame and sends it in I2S format; if the FIFO runs empty, it sends silence.</li></ol>""")
reset(); H.append("<h2>Keyboard protocol over the UART</h2>")
H.append(table(["Byte","Value"],[["0","<code>0xFA</code> (header)"],["1","<code>1</code> = pressed, <code>0</code> = released"],["2","Doom key code (<code>doomkeys.h</code>)"]]))
H.append("<p>Any other byte is treated as a terminal key (test mode with PuTTY: W/S/A/D, Q/E, F, space, Enter, Esc), with a simulated release after 180 ms.</p>")
reset(); H.append("<h2>Memory and files</h2>")
H.append("<p>The <code>_open</code>, <code>_read</code>, <code>_write</code>, <code>_lseek</code>… functions of the Xilinx BSP are <i>weak</i>. <code>zynq_syscalls.c</code> redefines them on top of FatFs, so Doom's <code>fopen()</code> reads and writes directly on the SD card without modifying the game code.</p>")

H.append(ANNEX["en"])

# ------------------------------------------------------------------ APPENDIX C
H.append('<h1 id="anexC">Appendix C · Pins, controls and licences</h1>')
reset(); H.append("<h2>Pins (doom_pynq.xdc)</h2>")
H.append(table(["Port","Pin(s)","Standard","Function"],[
 ["hdmi_out_clk_p / _n","L16 / L17","TMDS_33","TMDS clock (HDMI OUT)"],["hdmi_out_data_p/n[0]","K17 / K18","TMDS_33","Channel 0"],
 ["hdmi_out_data_p/n[1]","K19 / J19","TMDS_33","Channel 1"],["hdmi_out_data_p/n[2]","J18 / H18","TMDS_33","Channel 2"],
 ["leds[0] / leds[1]","R14 / P14","LVCMOS33","LD0 / LD1"],["iic_codec_scl_io / sda_io","U9 / T9","LVCMOS33 + pull-up","Codec I2C"],
 ["audio_mclk","U5","LVCMOS33","Codec MCLK"],["audio_bclk / audio_lrclk","R18 / T17","LVCMOS33","I2S clocks"],["audio_sdata","G18","LVCMOS33","I2S data to the DAC"],
 ["codec_addr[0] / [1]","M17 / M18","LVCMOS33","Codec I2C address (0x3B)"],["btns_4bits","D19, D20, L20, L19","(board files)","BTN0–BTN3"]]))
reset(); H.append("<h2>Controls summary</h2>")
H.append(table(["Action","Keyboard","VR-PARK gamepad (vertical)","Board button"],[
 ["Move / turn","WASD, arrows","Stick","—"],["Fire","Ctrl","Button 0","BTN0"],["Use / open","Space, E","Button 3","BTN1"],
 ["Run","Shift","Button 4","—"],["Accept","Enter","Button 1","BTN2"],["Menu","Esc","Button 11","BTN3"],["Map","Tab","—","—"]]))
reset(); H.append("<h2>Credits and licences</h2>")
H.append(table(["Component","Source","Licence"],[
 ["DOOM / DOOM1.WAD (shareware)","id Software","Freely distributable shareware"],
 ["doomgeneric","github.com/ozkl/doomgeneric (commit e257a09)","GPL v2"],
 ["rgb2dvi + TMDS interface","Digilent vivado-library","MIT"],
 ["XDC pins","Official PYNQ-Z2 base.xdc (Xilinx/PYNQ)","BSD-3"],
 ["ADAU1761 configuration sequence","PYNQ audio_adau1761 driver","BSD-3"],
 ["Port, i2s_tx, sound module, keybridge, XDC and Tcl script","This lab","GPL v2"],
 ["Lab guide, file description and diagrams","This lab","CC BY 4.0"]]))
reset(); H.append("<h2 id='legal'>Licences and legal notice</h2>")
H.append(f"""<p><b>Licences.</b> The lab's own code (the PYNQ-Z2 port, the sound module, <code>i2s_tx.v</code>,
the Python scripts, the XDC and the Tcl script) is distributed under the <b>GNU General Public License v2</b>, the same licence
as doomgeneric, which it links against. This documentation (lab guide, file description and diagrams) is distributed under
the <b>Creative Commons Attribution 4.0 International (CC BY 4.0)</b> licence: it may be copied, adapted and redistributed
as long as the author, {AUTHOR}, is credited. Third-party components keep their original licences, listed in the table
above.</p>
<p><b>Legal notice.</b> DOOM is a registered trademark of id Software LLC, a ZeniMax Media company. This lab is an
independent project and is not affiliated with, sponsored or endorsed by id Software, ZeniMax Media, AMD/Xilinx, Digilent
or TUL; all trademarks mentioned belong to their respective owners. The package does not include any game data file:
<code>DOOM1.WAD</code> is downloaded separately and its use is subject to id Software's terms.</p>
<p>The material is provided «as is», without warranty of any kind. The author accepts no liability for damage to hardware,
loss of data or any other harm arising from its use. Before putting on the headphones in Stage 4, it is advisable to turn
the volume down.</p>
<p><b>Use of artificial intelligence.</b> An artificial intelligence assistant (Claude, by Anthropic) was used in preparing
this lab to help with writing the code, drafting the documentation and searching for information. The definition of the
requirements, the final decisions, the assembly and validation on the real board, the debugging and the review of all
the material are the author's, who takes responsibility for its content.</p>
<p>Contact: {AUTHOR} · <a href="mailto:{EMAIL}">{EMAIL}</a></p>""")

# ------------------------------------------------------------------ APPENDIX D
H.append('<h1 id="anexD">Appendix D · A little history: DOOM and doomgeneric</h1>')
H.append("""<h2>The original DOOM</h2>
<p>On 10 December 1993, id Software, the studio of John Carmack and John Romero that had released <i>Wolfenstein 3D</i>
the year before, published the first episode of <b>DOOM</b>, <i>Knee-Deep in the Dead</i>, as shareware. DOOM did not
invent first-person shooters, but it laid their foundations: a very fast 3D engine for the PCs of the time, network play
and a data format separate from the executable, the <b>WAD</b> files, which allowed thousands of fans to create their own
levels and modifications.</p>
<p>Its place in programming history came a few years later. The <b>source code was released on 23 December 1997</b>,
first under a non-profit licence, and John Carmack allowed it to be re-released under the <b>GNU GPL on 3 October
1999</b>. The first <i>source port</i> appeared on that same day in 1997, followed by Boom, ZDoom and many others. With
the code available, anyone could modify the game, remove its technical limits and add new features.</p>
<h2>«But can it run DOOM?»</h2>
<p>DOOM's code is written in portable C, fits in a few megabytes of RAM and essentially needs only a framebuffer and a
clock. That is why it became the benchmark for any device with a screen, to the point that the question «can it run
DOOM?» is now a classic engineering joke. It has run on calculators, cash machines, fridges, oscilloscopes, HDMI adapters
and even a <b>pregnancy test</b>.</p>
<p>In September 2020, Foone Turing showed DOOM on the screen of an Equate digital pregnancy test. The case has nuances
worth knowing. The first video was not the game but a recording being played back, and making it work required
replacing the screen and the microcontroller: according to its author, the original CPU could not be reprogrammed and
the LCD could only show four symbols. On 7 September a second video was published in which the game was actually played,
with an external keyboard and a 128×32 monochrome screen. Only the casing of the original test remained, but the example
became hugely popular.</p>
<h2>doomgeneric: DOOM ready to port</h2>
<p>This lab does not start from the 1993 code but from <b>doomgeneric</b>, by ozkl (GPLv2), which is the result of a
chain of ports: <i>Chocolate Doom</i>, a port very faithful to the original, gave rise to <i>fbDOOM</i> (Maxime Vincent),
designed for the Linux framebuffer; doomgeneric is a fork of fbDOOM that describes itself as «Easily portable doom».</p>
<p>Its main idea is to hide everything platform-dependent behind a handful of functions. A port implements
<code>DG_Init</code>, <code>DG_DrawFrame</code>, <code>DG_SleepMs</code>, <code>DG_GetTicksMs</code> and
<code>DG_GetKey</code> (plus the optional <code>DG_SetWindowTitle</code>), and the main program calls
<code>doomgeneric_Create()</code> once and then <code>doomgeneric_Tick()</code> in a loop. This lab's port implements all
six in <code>doomgeneric_zynq.c</code>; most of the work lies in having real hardware behind those functions: VDMA,
timer, UART and SD card.</p>
<h2>Precedents on Zynq</h2>
<p>DOOM had already run on a PYNQ-Z2, but <b>under Linux</b>: tintotint's port (2025) uses TU/e's libpynq library and a
small LCD screen. On a Zynq UltraScale+ (ZCU102), part of the game was accelerated in the programmable logic, also with
Linux on the ARM. No bare-metal port on the PYNQ-Z2 has been found.</p>
<h2>References</h2>
<ul class="small">
<li>DoomWiki, «Doom source code»: doomwiki.org/wiki/Doom_source_code</li>
<li>TechSpot, «Is this Doom running on a pregnancy test kit?» (Sept. 2020)</li>
<li>GameLuster, «Programmer makes original Doom playable on pregnancy test» (Sept. 2020)</li>
<li>ozkl, doomgeneric: github.com/ozkl/doomgeneric</li>
<li>tintotint, «Rocking My Baby to Industrial Metal»: tintotint.eu/programming/doom-libpynq/</li>
<li>Hackster, «Doom with hardware accelerators on FPGA» (ZCU102)</li>
<li>Can It Run Doom? — port archive: canitrundoom.org</li>
</ul>""")
H.append(f"<p class='small' style='margin-top:8mm'>{TITLE} · {AUTHOR} · {EMAIL}</p>")

doc = f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="author" content="{AUTHOR}"><meta name="description" content="Lab guide"><title>{TITLE}</title><link rel="stylesheet" href="style.css"></head><body>{"".join(H)}</body></html>'
open(os.path.join(HERE, "guide_en.html"), "w", encoding="utf-8").write(doc)
HTML(os.path.join(HERE, "guide_en.html"), base_url=HERE + "/").write_pdf(
    os.path.join(OUTDIR, "Freakylab_DOOM_PYNQ-Z2_Guide.pdf"))
print("ok")
