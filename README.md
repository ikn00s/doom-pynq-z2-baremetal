# DOOM bare-metal en la PYNQ-Z2

🇬🇧 [English version](https://github.com/ikn00s/doom-pynq-z2-baremetal/tree/main)

**Freakypráctica: DOOM en PYNQ-Z2** es un port bare-metal (sin sistema operativo) del DOOM original (1993) a la placa **TUL PYNQ-Z2** (Zynq XC7Z020).

El juego se ejecuta en el ARM Cortex-A9 del Processing System del Zynq, y la lógica programable se encarga de lo que la placa no trae resuelto:

- **Vídeo HDMI a 1280×720 y 60 Hz.** La PL convierte en señal HDMI el framebuffer que el ARM escribe en la DDR: VDMA → AXI4-Stream to Video Out + VTC → rgb2dvi, con doble buffer y sin *tearing*.
- **Sonido** por el códec ADAU1761 de la placa. El códec se configura por I²C y recibe las muestras de audio por I²S, desde un transmisor escrito en Verilog.
- **Control** con el teclado del PC o con un mando, a través de la UART y un pequeño puente en Python.
- **Arranque autónomo** desde la tarjeta microSD (FSBL + `BOOT.bin`).
- **Acceso a ficheros** con FatFs conectado a las llamadas al sistema de newlib, para que el juego, sin modificar, lea el WAD con la E/S estándar de C.

Hasta donde se ha podido comprobar, es la primera vez que DOOM se ejecuta bare-metal en una PYNQ-Z2: no se ha encontrado ninguna publicación anterior que lo haga.

El repositorio incluye las fuentes de hardware y software y un **guion de prácticas paso a paso** (en castellano e inglés) para reproducir el proyecto completo, desde un proyecto vacío de Vivado hasta una placa que arranca DOOM por sí sola.

## Documentación

Cada etapa del guion empieza con un apartado «Cómo funciona» que explica la parte del sistema que se monta.

| Documento | Castellano | Inglés |
|---|---|---|
| Guion de prácticas paso a paso | [Freakypractica_DOOM_PYNQ-Z2_Guion.pdf](docs/Freakypractica_DOOM_PYNQ-Z2_Guion.pdf) | [Freakylab_DOOM_PYNQ-Z2_Guide.pdf](https://github.com/ikn00s/doom-pynq-z2-baremetal/blob/main/docs/Freakylab_DOOM_PYNQ-Z2_Guide.pdf) |
| Descripción de cada archivo de código fuente | [Freakypractica_DOOM_PYNQ-Z2_Archivos_src.pdf](docs/Freakypractica_DOOM_PYNQ-Z2_Archivos_src.pdf) | [Freakylab_DOOM_PYNQ-Z2_Source_Files.pdf](https://github.com/ikn00s/doom-pynq-z2-baremetal/blob/main/docs/Freakylab_DOOM_PYNQ-Z2_Source_Files.pdf) |

## Estructura

```
vivado/     doom_pynq.xdc            Restricciones (pines) del diseño completo
            i2s_tx.v                 Transmisor I2S para el códec ADAU1761 (Verilog)
            System_bd.tcl            Reconstruye el block design
            ip_repo/                 IP rgb2dvi de Digilent e interfaz TMDS
sdk/        doomgeneric/             Motor de DOOM (ozkl/doomgeneric)
            src_port/                Port a la PYNQ-Z2: vídeo, entrada, tiempo, syscalls de FatFs
            src_sonido/              Módulo de sonido: mezclador de 16 canales y driver del códec
pc/         keybridge.py             Puente de teclado que envía las teclas por la UART
            keybridge_joystick.py    Igual, con soporte de mando
sd/         Contenido de la tarjeta microSD
docs/       Guiones en PDF (castellano); los de inglés están en la rama main
```

Esta rama (`castellano`) contiene la versión íntegra en castellano: comentarios del código, mensajes de consola y documentación. La versión en inglés (*Freakylab*) está en la rama [`main`](https://github.com/ikn00s/doom-pynq-z2-baremetal/tree/main).

## Cómo reproducirlo

Se necesita:

- Vivado 2018.2 y Xilinx SDK 2018.2
- Placa PYNQ-Z2, tarjeta microSD en FAT32 y televisor o monitor HDMI
- Python 3 con `pygame-ce` y `pyserial` (para el teclado o el mando)
- `DOOM1.WAD` (shareware v1.9, 4.196.020 bytes, SHA-1 `5b2e249b9c5133ec987b3ea77596381dc0d6bc1d`). **No se incluye**; el enlace de descarga está en el guion.

Pasos:

1. Descarga esta rama (**Code → Download ZIP** con la rama `castellano` seleccionada, o [castellano.zip](https://github.com/ikn00s/doom-pynq-z2-baremetal/archive/refs/heads/castellano.zip)), descomprímela en `C:\xil\` y renombra la carpeta a **`freakypractica_doom_pynqz2`**. El guion y `vivado/System_bd.tcl` usan la ruta `C:\xil\freakypractica_doom_pynqz2`.
2. Sigue el guion desde la Etapa 0. En resumen:

| Etapa | Qué se hace | Archivos del repositorio |
|---|---|---|
| 0 | Instalar los board files de la PYNQ-Z2, formatear la SD en FAT32 y copiar `DOOM1.WAD` | `sd/` |
| 1 | Montar el block design a mano en Vivado 2018.2 o reconstruirlo con el script; generar el bitstream y exportar el hardware | `vivado/*` |
| 2 | Crear en el SDK el BSP (`standalone_bsp_0`, con `xilffs`) y la aplicación `Doom`, definir los símbolos de compilación y ejecutar por JTAG | `sdk/doomgeneric`, `sdk/src_port` |
| 3 | Jugar desde el PC | `pc/keybridge.py`, `pc/keybridge_joystick.py` |
| 4 | Añadir el sonido y el símbolo `FEATURE_SOUND` | `sdk/src_sonido` |
| 5 | Generar el FSBL y `BOOT.bin` y arrancar desde la SD | — |

Probado con Vivado y Xilinx SDK 2018.2 en Windows y una placa TUL PYNQ-Z2.

## Cifras clave

| Magnitud | Valor | Cálculo |
|---|---|---|
| Salida de vídeo | 1280×720, 60 Hz | 74,25 MHz ÷ (1650 × 750) |
| Tráfico de vídeo desde la DDR | ≈ 221 MB/s | 1280 × 720 × 4 B × 60 Hz |
| Capacidad teórica de HP0 | 800 MB/s | 100 MHz × 8 B |
| Velocidad por canal TMDS | 742,5 Mbit/s | 74,25 MHz × 10 bits |
| Imágenes de DOOM por segundo | ≤ 35 | una por tic (TICRATE = 35) |
| Audio en el FIFO | ≈ 60 ms | ≈ 2.930 muestras a 48.828 Hz (de 4.096) |
| Paquete de tecla por la UART | ≈ 0,26 ms | 3 bytes × 10 bits ÷ 115200 baudios |
| Framebuffers | 7,4 MB | 2 × 1280 × 720 × 4 B |

## Contexto

Proyecto personal desarrollado durante el Máster Multinacional en Microelectrónica de la Universitat de València. No forma parte de ninguna asignatura. La PYNQ-Z2 es la placa que se usa en la asignatura de Sistemas Embebidos del máster, y el proyecto fue una forma de practicar lo que se estaba aprendiendo. Desarrollarlo, con la depuración, la documentación y el repositorio de GitHub incluidos, llevó unas 20 horas. Reproducirlo siguiendo el guion lleva unas 5–7 horas; el guion indica la duración estimada de cada etapa.

## Autoría y origen del material

El port a la PYNQ-Z2, el módulo de sonido, el transmisor I²S, el block design, los puentes en Python y la documentación son obra del autor. El motor de DOOM procede de doomgeneric, el codificador HDMI es el IP rgb2dvi de Digilent, y los pines del XDC y la secuencia de configuración del códec se basan en Xilinx/PYNQ; su origen y sus licencias se detallan más abajo.

## Uso de inteligencia artificial

En la elaboración de este proyecto se ha utilizado un asistente de inteligencia artificial (Claude, de Anthropic) como apoyo en la escritura del código, la redacción de la documentación y la búsqueda de información. La definición de los requisitos, las decisiones finales, el montaje y la validación en la placa real, la depuración y la revisión de todo el material corresponden al autor, que asume la responsabilidad de su contenido.

**Por qué uso IA.** Trabajar con un asistente de IA me permite llegar a sitios a los que no llegaría solo, o al menos no en tan poco tiempo. Lo veo como un exoesqueleto para el cerebro: la diferencia entre labrar con azada o con tractor. El tractor no decide qué sembrar ni dónde; esas decisiones, la ejecución del trabajo en las herramientas reales y la responsabilidad del resultado siguen siendo mías. Por eso indico siempre qué partes de mi trabajo se han hecho con ayuda de IA: no pretendo adueñarme del trabajo de la IA ni hacerlo pasar por mío.

## Licencia

| Componente | Origen | Licencia |
|---|---|---|
| Port, módulo de sonido, `i2s_tx.v`, scripts de Python, XDC y Tcl | Este proyecto | GPL v2 ([`LICENSE_GPLv2.txt`](LICENSE_GPLv2.txt)) |
| Documentación y diagramas | Este proyecto | CC BY 4.0 ([`LICENSE_docs_CC-BY-4.0.txt`](LICENSE_docs_CC-BY-4.0.txt)) |
| doomgeneric | [ozkl/doomgeneric](https://github.com/ozkl/doomgeneric), commit `e257a09` | GPL v2 |
| rgb2dvi e interfaz TMDS | [Digilent vivado-library](https://github.com/Digilent/vivado-library) | MIT |
| Pines del XDC y configuración del ADAU1761 | [Xilinx/PYNQ](https://github.com/Xilinx/PYNQ) | BSD-3 |

DOOM es una marca registrada de id Software LLC, empresa de ZeniMax Media. Este es un proyecto independiente, no afiliado, patrocinado ni respaldado por id Software, ZeniMax Media, AMD/Xilinx, Digilent ni TUL. Todas las marcas pertenecen a sus respectivos propietarios. El proyecto no distribuye ningún archivo de datos del juego (WAD). Todo se ofrece «tal cual», sin garantía de ningún tipo.

## Cómo citar

> Sanchis Muñoz, J. (2026). *Freakypráctica: DOOM en PYNQ-Z2. Port bare-metal de DOOM a la placa PYNQ-Z2.* https://github.com/ikn00s/doom-pynq-z2-baremetal

Ver también [CITATION.cff](CITATION.cff).

## Autor

**Javier Sanchis Muñoz** · javio@javio.org · [github.com/ikn00s](https://github.com/ikn00s)
