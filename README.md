# DOOM bare-metal en la PYNQ-Z2

**Freakypráctica: DOOM en PYNQ-Z2** — port **bare-metal** (sin sistema operativo) del DOOM original (1993) a la placa **TUL PYNQ-Z2** (Zynq XC7Z020).

> *English version (Freakylab): see the [`main`](../../tree/main) branch.*

El juego se ejecuta en el ARM Cortex-A9 del Processing System del Zynq, y la lógica programable se encarga de lo que la placa no trae resuelto:

- **Vídeo HDMI a 1280×720 y 60 Hz.** La PL convierte en señal HDMI el framebuffer que el ARM escribe en la DDR: VDMA → AXI4-Stream to Video Out + VTC → rgb2dvi, con doble buffer y sin *tearing*.
- **Sonido** por el códec ADAU1761 de la placa. El códec se configura por I²C y recibe las muestras de audio por I²S, desde un transmisor escrito en Verilog.
- **Control** con el teclado del PC o con un mando, a través de la UART y un pequeño puente en Python.
- **Arranque autónomo** desde la tarjeta microSD (FSBL + `BOOT.bin`).
- **Acceso a ficheros** con FatFs conectado a las llamadas al sistema de newlib, para que el juego, sin modificar, lea el WAD con la E/S estándar de C.

Hasta donde se ha podido comprobar, es la primera vez que DOOM se ejecuta bare-metal en una PYNQ-Z2: no se ha encontrado ninguna publicación anterior que lo haga.

> Autor: **Javier Sanchis Muñoz** · [javio@javio.org](mailto:javio@javio.org)
> Proyecto personal desarrollado durante el Máster Multinacional en Microelectrónica de la Universitat de València (no forma parte de ninguna asignatura).

## Documentación

El guion de prácticas recorre todo el proceso, etapa por etapa, desde un proyecto vacío de Vivado hasta una placa que arranca DOOM por sí sola. Cada etapa empieza con un apartado «Cómo funciona» que explica la parte del sistema que se monta.

| Documento | Contenido |
|---|---|
| [`docs/Freakypractica_DOOM_PYNQ-Z2_Guion.pdf`](docs/Freakypractica_DOOM_PYNQ-Z2_Guion.pdf) | Guion de prácticas paso a paso |
| [`docs/Freakypractica_DOOM_PYNQ-Z2_Archivos_src.pdf`](docs/Freakypractica_DOOM_PYNQ-Z2_Archivos_src.pdf) | Descripción de cada archivo de código fuente |

## Reproducir el proyecto

1. Descarga esta rama (**Code → Download ZIP** con la rama `castellano` seleccionada, o [castellano.zip](https://github.com/ikn00s/doom-pynq-z2-baremetal/archive/refs/heads/castellano.zip)), descomprímela en `C:\xil\` y renombra la carpeta a **`freakypractica_doom_pynqz2`**. El guion y `vivado/System_bd.tcl` usan la ruta `C:\xil\freakypractica_doom_pynqz2`.
2. Sigue el guion desde la Etapa 0. En resumen:
   - **Etapa 0**: instalar los board files de la PYNQ-Z2, formatear la SD en FAT32 y copiar `DOOM1.WAD`.
   - **Etapa 1**: montar el block design a mano en Vivado 2018.2 o reconstruirlo con `vivado/System_bd.tcl`; generar el bitstream y exportar el hardware.
   - **Etapa 2**: crear en el SDK el BSP (`standalone_bsp_0`, con `xilffs`) y la aplicación `Doom`, copiar `sdk/doomgeneric` y `sdk/src_port`, definir los símbolos de compilación y ejecutar por JTAG.
   - **Etapa 3**: jugar desde el PC con `pc/keybridge.py` o `pc/keybridge_joystick.py`.
   - **Etapa 4**: añadir `sdk/src_sonido` y el símbolo `FEATURE_SOUND`.
   - **Etapa 5**: generar el FSBL y `BOOT.bin` y arrancar desde la SD.

Probado con Vivado y Xilinx SDK 2018.2 en Windows y una placa TUL PYNQ-Z2.

## Estructura del repositorio

```
vivado/        Hardware: XDC, transmisor I2S (Verilog), script del block design, IP rgb2dvi
sdk/           Software: doomgeneric, port a PYNQ-Z2 (src_port) y módulo de sonido (src_sonido)
pc/            Puente teclado / mando (Python) que envía las teclas por la UART
sd/            Contenido de la tarjeta microSD
docs/          Guion y descripción de archivos (PDF) y sus fuentes (docs/fuentes)
```

## Requisitos

- Vivado 2018.2 y Xilinx SDK 2018.2
- Placa PYNQ-Z2, tarjeta microSD en FAT32 y televisor o monitor HDMI
- Python 3 con `pygame-ce` y `pyserial` (para el teclado o el mando)
- `DOOM1.WAD` (shareware v1.9, 4.196.020 bytes, SHA-1 `5b2e249b9c5133ec987b3ea77596381dc0d6bc1d`). No se incluye; el enlace de descarga está en el guion.

## Regenerar los PDF

```
pip install weasyprint pyphen
cd docs/fuentes
python figs.py
python build_guion.py
python build_archivos.py
```

Los PDF usan las fuentes Inter y DejaVu Sans Mono; si no están instaladas, WeasyPrint las sustituye por otras.

## Licencias

| Componente | Origen | Licencia |
|---|---|---|
| Port, módulo de sonido, `i2s_tx.v`, scripts de Python, XDC y Tcl | Este proyecto | GPL v2 ([`LICENSE_GPLv2.txt`](LICENSE_GPLv2.txt)) |
| Documentación y diagramas | Este proyecto | CC BY 4.0 ([`LICENSE_docs_CC-BY-4.0.txt`](LICENSE_docs_CC-BY-4.0.txt)) |
| doomgeneric | [ozkl/doomgeneric](https://github.com/ozkl/doomgeneric), commit `e257a09` | GPL v2 |
| rgb2dvi e interfaz TMDS | [Digilent vivado-library](https://github.com/Digilent/vivado-library) | MIT |
| Pines del XDC y configuración del ADAU1761 | [Xilinx/PYNQ](https://github.com/Xilinx/PYNQ) | BSD-3 |

## Aviso legal

DOOM es una marca registrada de id Software LLC, empresa de ZeniMax Media. Este es un proyecto independiente, no afiliado, patrocinado ni respaldado por id Software, ZeniMax Media, AMD/Xilinx, Digilent ni TUL. Todas las marcas pertenecen a sus respectivos propietarios. El proyecto no distribuye ningún archivo de datos del juego (WAD). Todo se ofrece «tal cual», sin garantía de ningún tipo.

## Uso de inteligencia artificial

En la elaboración de este proyecto se ha utilizado un asistente de inteligencia artificial (Claude, de Anthropic) como apoyo en la escritura del código, la redacción de la documentación y la búsqueda de información. La definición de los requisitos, las decisiones finales, el montaje y la validación en la placa real, la depuración y la revisión de todo el material corresponden al autor, que asume la responsabilidad de su contenido.
