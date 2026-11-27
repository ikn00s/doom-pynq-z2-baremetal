FREAKYLAB: DOOM ON PYNQ-Z2
Author: Javier Sanchis Muñoz <javio@javio.org>
Repository: https://github.com/ikn00s/doom-pynq-z2-baremetal ("main" branch)
(Freakylab is the English name of this lab; the original Spanish version is "Freakypráctica".)
=====================================================================

Unzip this folder into a SHORT path with NO spaces or accented characters, with this name:
    C:\xil\freakylab_doom_pynqz2\

Follow the lab guide (PDF "Freakylab_DOOM_PYNQ-Z2_Guide.pdf") stage by stage.
In the guide, each file in this folder is used in a specific step.

CONTENTS
--------
vivado\
    doom_pynq.xdc        Constraints (pins) for the complete design      -> Stage 1
    i2s_tx.v             I2S transmitter in Verilog for the codec        -> Stage 1
    System_bd.tcl        Rebuilds the block design (in case of failure)  -> Stage 1
    ip_repo\             Digilent rgb2dvi IP + TMDS interface            -> Stage 1
sdk\
    doomgeneric\         Doom source code (doomgeneric), 80 .c + 97 .h   -> Stage 2
    src_port\            PYNQ-Z2 port: video, keyboard, buttons, SD      -> Stage 2
    src_sound\           Sound module + codec driver                     -> Stage 4
pc\
    keybridge.py         PC keyboard -> board                            -> Stage 3
    keybridge_joystick.py  Gamepad (VR-PARK, vertical) + keyboard -> board -> Stage 3
docs\
    Freakylab_DOOM_PYNQ-Z2_Guide.pdf         Lab guide
    Freakylab_DOOM_PYNQ-Z2_Source_Files.pdf  Description of the src files
sd\
    README_SD.txt        What the microSD card must contain              -> Stages 0 and 5

EXTERNAL DOWNLOADS (not included)
---------------------------------
* PYNQ-Z2 board files (Xilinx University Program repository):
  https://github.com/xupsh/pynq-supported-board-file
  Direct download: https://github.com/xupsh/pynq-supported-board-file/archive/master.zip
  (copy the "pynq-z2" folder into <Vivado>\data\boards\board_files)
* DOOM1.WAD (shareware v1.9, 4,196,020 bytes, SHA-1 5b2e249b9c5133ec987b3ea77596381dc0d6bc1d):
  https://www.wad-archive.com/wad/5b2e249b9c5133ec987b3ea77596381dc0d6bc1d/download/DOOM1.WAD
* Python 3: https://www.python.org/downloads/
* Python packages:   py -m pip install pygame-ce pyserial

ORIGIN AND LICENCES
-------------------
* The lab's own code (src_port, src_sound, i2s_tx.v, pc, XDC and Tcl):
  GNU GPL v2 (LICENSE_GPLv2.txt), the same licence as doomgeneric.
* Documentation (docs folder): CC BY 4.0 (LICENSE_docs_CC-BY-4.0.txt).
* sdk\doomgeneric: doomgeneric (https://github.com/ozkl/doomgeneric),
  commit e257a09527062bfb986b6e5e0780839b6cbd5b71. GPLv2 licence.
  Only change: in i_sound.c, #include <SDL_mixer.h> -> #include "SDL_mixer.h".
* vivado\ip_repo: Digilent vivado-library (rgb2dvi v1.4 + tmds_v1_0 interface). MIT licence.
* XDC pins: official PYNQ-Z2 base.xdc (Xilinx/PYNQ project, BSD-3).
* ADAU1761 configuration sequence: based on the PYNQ audio_adau1761 driver (BSD-3).

LEGAL NOTICE
------------
DOOM is a registered trademark of id Software LLC, a ZeniMax Media company. This
project is independent and is not affiliated with, sponsored or endorsed by
id Software, ZeniMax Media, AMD/Xilinx, Digilent or TUL. No game data file (WAD)
is included. The material is provided "as is", without warranty of any kind.

USE OF ARTIFICIAL INTELLIGENCE
------------------------------
An artificial intelligence assistant (Claude, by Anthropic) was used in preparing
this lab to help with writing the code, drafting the documentation and searching
for information. The definition of the requirements, the final decisions, the
assembly and validation on the real board, the debugging and the review of all the
material are the author's.
