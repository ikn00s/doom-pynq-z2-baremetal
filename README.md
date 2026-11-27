# Bare-metal DOOM on the PYNQ-Z2

**Freakylab: DOOM on PYNQ-Z2** (*Freakypráctica* in the original Spanish version) — a bare-metal port (no operating system) of the original DOOM (1993) to the **TUL PYNQ-Z2** board (Zynq XC7Z020).

The game runs on the ARM Cortex-A9 of the Zynq Processing System. The programmable logic takes care of everything the board does not provide out of the box:

- **HDMI video at 1280×720, 60 Hz.** The PL turns the framebuffer that the ARM writes into DDR into an HDMI signal: VDMA → AXI4-Stream to Video Out + VTC → rgb2dvi, with double buffering and no tearing.
- **Sound** through the on-board ADAU1761 codec. The codec is configured over I²C, and the audio samples reach it over I²S from a transmitter written in Verilog.
- **Controls** from the PC keyboard or a gamepad, sent over the UART by a small Python bridge.
- **Stand-alone boot** from the microSD card (FSBL + `BOOT.bin`).
- **File access** through FatFs hooked into newlib's system calls, so the unmodified game reads its WAD with standard C I/O.

To the best of the author's knowledge, this is the first time DOOM has run bare-metal on a PYNQ-Z2: no earlier public work doing so has been found.

> Author: **Javier Sanchis Muñoz** · [javio@javio.org](mailto:javio@javio.org)
> Personal project developed while studying the Multinational Master's Degree in Microelectronics at the Universitat de València (not part of any course assignment).

## Documentation

The lab guide walks through the whole build, stage by stage, from an empty Vivado project to a board that boots DOOM on its own. Every stage begins with a «How it works» section that explains the part of the system being built.

| Document | Contents |
|---|---|
| [`docs/Freakylab_DOOM_PYNQ-Z2_Guide.pdf`](docs/Freakylab_DOOM_PYNQ-Z2_Guide.pdf) | Step-by-step lab guide |
| [`docs/Freakylab_DOOM_PYNQ-Z2_Source_Files.pdf`](docs/Freakylab_DOOM_PYNQ-Z2_Source_Files.pdf) | Description of every source file |

## Reproducing the project

1. Download this repository (**Code → Download ZIP**, or [main.zip](https://github.com/ikn00s/doom-pynq-z2-baremetal/archive/refs/heads/main.zip)), unzip it into `C:\xil\` and rename the folder to **`freakylab_doom_pynqz2`**. The guide and `vivado/System_bd.tcl` use the path `C:\xil\freakylab_doom_pynqz2`.
2. Follow the lab guide from Stage 0. In short:
   - **Stage 0** — install the PYNQ-Z2 board files, format the SD card as FAT32 and copy `DOOM1.WAD` to it.
   - **Stage 1** — build the block design in Vivado 2018.2 by hand, or rebuild it with `vivado/System_bd.tcl`; generate the bitstream and export the hardware.
   - **Stage 2** — create the BSP (`standalone_bsp_0`, with `xilffs`) and the `Doom` application in the SDK, copy `sdk/doomgeneric` and `sdk/src_port`, set the compiler symbols and run it over JTAG.
   - **Stage 3** — play from the PC with `pc/keybridge.py` or `pc/keybridge_joystick.py`.
   - **Stage 4** — add `sdk/src_sound` and the `FEATURE_SOUND` symbol.
   - **Stage 5** — build the FSBL and `BOOT.bin` and boot from the SD card.

Tested with Vivado and Xilinx SDK 2018.2 on Windows and a TUL PYNQ-Z2 board.

## Repository layout

```
vivado/        Hardware: XDC, I2S transmitter (Verilog), block design rebuild script, rgb2dvi IP
sdk/           Software: doomgeneric, PYNQ-Z2 port (src_port) and sound module (src_sound)
pc/            Keyboard / gamepad bridge (Python) that sends key events over the UART
sd/            Contents of the microSD card
docs/          Lab guide and source file description (PDF), plus their sources (docs/fuentes)
```

## Requirements

- Vivado 2018.2 and Xilinx SDK 2018.2
- PYNQ-Z2 board, microSD card formatted as FAT32, and an HDMI TV or monitor
- Python 3 with `pygame-ce` and `pyserial` (for keyboard or gamepad control)
- `DOOM1.WAD` (shareware v1.9, 4,196,020 bytes, SHA-1 `5b2e249b9c5133ec987b3ea77596381dc0d6bc1d`). It is not included; the download link is in the lab guide.

## Rebuilding the PDFs

```
pip install weasyprint pyphen
cd docs/fuentes
python figs.py
python build_guide_en.py
python build_files_en.py
```

The PDFs use the Inter and DejaVu Sans Mono fonts; if they are not installed, WeasyPrint falls back to other fonts.

## Licences

| Component | Source | Licence |
|---|---|---|
| Port, sound module, `i2s_tx.v`, Python scripts, XDC and Tcl | This project | GPL v2 ([`LICENSE_GPLv2.txt`](LICENSE_GPLv2.txt)) |
| Documentation and diagrams | This project | CC BY 4.0 ([`LICENSE_docs_CC-BY-4.0.txt`](LICENSE_docs_CC-BY-4.0.txt)) |
| doomgeneric | [ozkl/doomgeneric](https://github.com/ozkl/doomgeneric), commit `e257a09` | GPL v2 |
| rgb2dvi and TMDS interface | [Digilent vivado-library](https://github.com/Digilent/vivado-library) | MIT |
| XDC pins and ADAU1761 configuration sequence | [Xilinx/PYNQ](https://github.com/Xilinx/PYNQ) | BSD-3 |

## Disclaimer

DOOM is a registered trademark of id Software LLC, a ZeniMax Media company. This is an independent project, not affiliated with, sponsored or endorsed by id Software, ZeniMax Media, AMD/Xilinx, Digilent or TUL. All trademarks belong to their respective owners. No game data (WAD) is distributed with this project. Everything is provided "as is", without warranty of any kind.

## Use of artificial intelligence

An artificial intelligence assistant (Claude, by Anthropic) was used in preparing this project to help with writing the code, drafting the documentation and searching for information. The definition of the requirements, the final decisions, the assembly and validation on the real board, the debugging and the review of all the material are the author's, who takes responsibility for its content.

---

## En castellano

Port **bare-metal** del DOOM original a la **PYNQ-Z2**. El juego se ejecuta en el ARM Cortex-A9 del Processing System. La lógica programable genera la salida HDMI a 720p, el sonido sale por el códec ADAU1761 (configurado por I²C y alimentado por I²S) y la placa arranca sola desde la tarjeta SD.

El proyecto se llama *Freakypráctica* en castellano. La versión íntegra en castellano (código comentado, mensajes de consola, guion de prácticas y descripción de archivos) está en la rama [`castellano`](../../tree/castellano).

Autor: **Javier Sanchis Muñoz** · [javio@javio.org](mailto:javio@javio.org)
