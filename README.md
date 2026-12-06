# Bare-metal DOOM on the PYNQ-Z2

🇪🇸 [Versión en castellano](https://github.com/ikn00s/doom-pynq-z2-baremetal/tree/castellano)

**Freakylab: DOOM on PYNQ-Z2** (*Freakypráctica* in the original Spanish version) is a bare-metal port (no operating system) of the original DOOM (1993) to the **TUL PYNQ-Z2** board (Zynq XC7Z020).

The game runs on the ARM Cortex-A9 of the Zynq Processing System. The programmable logic takes care of everything the board does not provide out of the box:

- **HDMI video at 1280×720, 60 Hz.** The PL turns the framebuffer that the ARM writes into DDR into an HDMI signal: VDMA → AXI4-Stream to Video Out + VTC → rgb2dvi, with double buffering and no tearing.
- **Sound** through the on-board ADAU1761 codec. The codec is configured over I²C, and the audio samples reach it over I²S from a transmitter written in Verilog.
- **Controls** from the PC keyboard or a gamepad, sent over the UART by a small Python bridge.
- **Stand-alone boot** from the microSD card (FSBL + `BOOT.bin`).
- **File access** through FatFs hooked into newlib's system calls, so the unmodified game reads its WAD with standard C I/O.

To the best of the author's knowledge, this is the first time DOOM has run bare-metal on a PYNQ-Z2: no earlier public work doing so has been found.

The repository includes the hardware and software sources and a **step-by-step lab guide** (in Spanish and English) to reproduce the whole project, from an empty Vivado project to a board that boots DOOM on its own.

## Documentation

Every stage of the guide begins with a «How it works» section that explains the part of the system being built.

| Document | Spanish | English |
|---|---|---|
| Step-by-step lab guide | [Freakypractica_DOOM_PYNQ-Z2_Guion.pdf](https://github.com/ikn00s/doom-pynq-z2-baremetal/blob/castellano/docs/Freakypractica_DOOM_PYNQ-Z2_Guion.pdf) | [Freakylab_DOOM_PYNQ-Z2_Guide.pdf](docs/Freakylab_DOOM_PYNQ-Z2_Guide.pdf) |
| Description of every source file | [Freakypractica_DOOM_PYNQ-Z2_Archivos_src.pdf](https://github.com/ikn00s/doom-pynq-z2-baremetal/blob/castellano/docs/Freakypractica_DOOM_PYNQ-Z2_Archivos_src.pdf) | [Freakylab_DOOM_PYNQ-Z2_Source_Files.pdf](docs/Freakylab_DOOM_PYNQ-Z2_Source_Files.pdf) |

## Structure

```
vivado/     doom_pynq.xdc            Constraints (pins) for the complete design
            i2s_tx.v                 I2S transmitter for the ADAU1761 codec (Verilog)
            System_bd.tcl            Rebuilds the block design
            ip_repo/                 Digilent rgb2dvi IP and TMDS interface
sdk/        doomgeneric/             DOOM engine (ozkl/doomgeneric)
            src_port/                PYNQ-Z2 port: video, input, timing, FatFs syscalls
            src_sound/               Sound module: 16-channel mixer and codec driver
pc/         keybridge.py             Keyboard bridge that sends key events over the UART
            keybridge_joystick.py    Same, with gamepad support
sd/         Contents of the microSD card
docs/       PDF guides (English); the Spanish ones are in the castellano branch
```

This branch (`main`) contains the English version: code comments, console messages and documentation. The complete Spanish version is in the [`castellano`](https://github.com/ikn00s/doom-pynq-z2-baremetal/tree/castellano) branch.

## How to reproduce it

You need:

- Vivado 2018.2 and Xilinx SDK 2018.2
- PYNQ-Z2 board, microSD card formatted as FAT32, and an HDMI TV or monitor
- Python 3 with `pygame-ce` and `pyserial` (for keyboard or gamepad control)
- `DOOM1.WAD` (shareware v1.9, 4,196,020 bytes, SHA-1 `5b2e249b9c5133ec987b3ea77596381dc0d6bc1d`). **It is not included**; the download link is in the lab guide.

Steps:

1. Download this repository (**Code → Download ZIP**, or [main.zip](https://github.com/ikn00s/doom-pynq-z2-baremetal/archive/refs/heads/main.zip)), unzip it into `C:\xil\` and rename the folder to **`freakylab_doom_pynqz2`**. The guide and `vivado/System_bd.tcl` use the path `C:\xil\freakylab_doom_pynqz2`.
2. Follow the lab guide from Stage 0. In short:

| Stage | What is done | Repository files |
|---|---|---|
| 0 | Install the PYNQ-Z2 board files, format the SD card as FAT32 and copy `DOOM1.WAD` to it | `sd/` |
| 1 | Build the block design in Vivado 2018.2 by hand, or rebuild it with the script; generate the bitstream and export the hardware | `vivado/*` |
| 2 | Create the BSP (`standalone_bsp_0`, with `xilffs`) and the `Doom` application in the SDK, set the compiler symbols and run it over JTAG | `sdk/doomgeneric`, `sdk/src_port` |
| 3 | Play from the PC | `pc/keybridge.py`, `pc/keybridge_joystick.py` |
| 4 | Add sound and the `FEATURE_SOUND` symbol | `sdk/src_sound` |
| 5 | Build the FSBL and `BOOT.bin` and boot from the SD card | — |

Tested with Vivado and Xilinx SDK 2018.2 on Windows and a TUL PYNQ-Z2 board.

## Key figures

| Quantity | Value | Calculation |
|---|---|---|
| Video output | 1280×720, 60 Hz | 74.25 MHz ÷ (1650 × 750) |
| Video traffic from DDR | ≈ 221 MB/s | 1280 × 720 × 4 B × 60 Hz |
| Theoretical HP0 capacity | 800 MB/s | 100 MHz × 8 B |
| Rate per TMDS channel | 742.5 Mbit/s | 74.25 MHz × 10 bits |
| DOOM frames per second | ≤ 35 | one per tic (TICRATE = 35) |
| Audio in the FIFO | ≈ 60 ms | ≈ 2,930 samples at 48,828 Hz (out of 4,096) |
| Key packet over the UART | ≈ 0.26 ms | 3 bytes × 10 bits ÷ 115200 baud |
| Framebuffers | 7.4 MB | 2 × 1280 × 720 × 4 B |

## Context

Personal project developed while studying the Multinational Master's Degree in Microelectronics at the Universitat de València. It is not part of any course assignment. The PYNQ-Z2 is the board used in the master's Embedded Systems course, and the project was a way to practise what was being learned. Developing it, including debugging, the documentation and the GitHub repository, took about 20 hours. Reproducing it by following the guide takes about 5–7 hours; the guide gives the estimated time for each stage.

## Authorship and origin of the material

The port to the PYNQ-Z2, the sound module, the I²S transmitter, the block design, the Python bridges and the documentation are the author's own work. The DOOM engine comes from doomgeneric, the HDMI encoder is Digilent's rgb2dvi IP, and the XDC pins and the codec configuration sequence are based on Xilinx/PYNQ; their origin and licences are listed below.

## Use of artificial intelligence

An artificial intelligence assistant (Claude, by Anthropic) was used in preparing this project to help with writing the code, drafting the documentation and searching for information. The definition of the requirements, the final decisions, the assembly and validation on the real board, the debugging and the review of all the material are the author's, who takes responsibility for its content.

**Why I use AI.** Working with an AI assistant lets me reach places I could not reach on my own, or at least not in such a short time. I see it as an exoskeleton for the brain: the difference between ploughing with a hoe and ploughing with a tractor. The tractor does not decide what to sow or where; those decisions, running the work on the real tools and the responsibility for the result remain mine. That is why I always state which parts of my work were done with AI assistance: I do not intend to claim AI work as my own.

## License

| Component | Source | Licence |
|---|---|---|
| Port, sound module, `i2s_tx.v`, Python scripts, XDC and Tcl | This project | GPL v2 ([`LICENSE_GPLv2.txt`](LICENSE_GPLv2.txt)) |
| Documentation and diagrams | This project | CC BY 4.0 ([`LICENSE_docs_CC-BY-4.0.txt`](LICENSE_docs_CC-BY-4.0.txt)) |
| doomgeneric | [ozkl/doomgeneric](https://github.com/ozkl/doomgeneric), commit `e257a09` | GPL v2 |
| rgb2dvi and TMDS interface | [Digilent vivado-library](https://github.com/Digilent/vivado-library) | MIT |
| XDC pins and ADAU1761 configuration sequence | [Xilinx/PYNQ](https://github.com/Xilinx/PYNQ) | BSD-3 |

DOOM is a registered trademark of id Software LLC, a ZeniMax Media company. This is an independent project, not affiliated with, sponsored or endorsed by id Software, ZeniMax Media, AMD/Xilinx, Digilent or TUL. All trademarks belong to their respective owners. No game data (WAD) is distributed with this project. Everything is provided "as is", without warranty of any kind.

## How to cite

> Sanchis Muñoz, J. (2026). *Freakylab: DOOM on PYNQ-Z2. A bare-metal port of DOOM to the PYNQ-Z2 board.* https://github.com/ikn00s/doom-pynq-z2-baremetal

See also [CITATION.cff](CITATION.cff).

## Author

**Javier Sanchis Muñoz** · javio@javio.org · [github.com/ikn00s](https://github.com/ikn00s)
