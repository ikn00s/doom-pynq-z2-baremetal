## =============================================================================
## Freakypráctica: DOOM en PYNQ-Z2 — Restricciones (pines) del diseño completo
## Pines tomados del base.xdc oficial de PYNQ-Z2 (Xilinx/PYNQ v2.7)
## Los nombres de puerto deben coincidir EXACTAMENTE con los del block design.
## =============================================================================

## --- HDMI OUT (interfaz TMDS de rgb2dvi, puerto externo "hdmi_out") ---------
set_property -dict {PACKAGE_PIN L17 IOSTANDARD TMDS_33} [get_ports hdmi_out_clk_n]
set_property -dict {PACKAGE_PIN L16 IOSTANDARD TMDS_33} [get_ports hdmi_out_clk_p]
set_property -dict {PACKAGE_PIN K18 IOSTANDARD TMDS_33} [get_ports {hdmi_out_data_n[0]}]
set_property -dict {PACKAGE_PIN K17 IOSTANDARD TMDS_33} [get_ports {hdmi_out_data_p[0]}]
set_property -dict {PACKAGE_PIN J19 IOSTANDARD TMDS_33} [get_ports {hdmi_out_data_n[1]}]
set_property -dict {PACKAGE_PIN K19 IOSTANDARD TMDS_33} [get_ports {hdmi_out_data_p[1]}]
set_property -dict {PACKAGE_PIN H18 IOSTANDARD TMDS_33} [get_ports {hdmi_out_data_n[2]}]
set_property -dict {PACKAGE_PIN J18 IOSTANDARD TMDS_33} [get_ports {hdmi_out_data_p[2]}]

## --- LEDs de depuración (puerto externo "leds[1:0]") --------------------------
## LD0 = clk_wiz_0/locked (reloj de píxel enganchado)
## LD1 = v_axi4s_vid_out_0/locked (vídeo sincronizado con el VTC)
set_property -dict {PACKAGE_PIN R14 IOSTANDARD LVCMOS33} [get_ports {leds[0]}]
set_property -dict {PACKAGE_PIN P14 IOSTANDARD LVCMOS33} [get_ports {leds[1]}]

## --- Audio: códec ADAU1761 ---------------------------------------------------
## I2C del códec: PS7 I2C 0 por EMIO, interfaz externa "iic_codec"
set_property -dict {PACKAGE_PIN U9 IOSTANDARD LVCMOS33} [get_ports iic_codec_scl_io]
set_property PULLUP true [get_ports iic_codec_scl_io]
set_property -dict {PACKAGE_PIN T9 IOSTANDARD LVCMOS33} [get_ports iic_codec_sda_io]
set_property PULLUP true [get_ports iic_codec_sda_io]
## Salidas del módulo i2s_tx
set_property -dict {PACKAGE_PIN U5  IOSTANDARD LVCMOS33} [get_ports audio_mclk]
set_property -dict {PACKAGE_PIN R18 IOSTANDARD LVCMOS33} [get_ports audio_bclk]
set_property -dict {PACKAGE_PIN T17 IOSTANDARD LVCMOS33} [get_ports audio_lrclk]
set_property -dict {PACKAGE_PIN G18 IOSTANDARD LVCMOS33} [get_ports audio_sdata]
set_property -dict {PACKAGE_PIN M17 IOSTANDARD LVCMOS33} [get_ports {codec_addr[0]}]
set_property -dict {PACKAGE_PIN M18 IOSTANDARD LVCMOS33} [get_ports {codec_addr[1]}]

## --- Botones BTN0-BTN3 ---------------------------------------------------------
## No hace falta nada: el AXI GPIO usa el board interface "btns_4bits", y los
## board files de la PYNQ-Z2 ya asignan sus pines (D19, D20, L20, L19).
