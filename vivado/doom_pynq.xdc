## =============================================================================
## Freakylab: DOOM on PYNQ-Z2 — Constraints (pins) for the complete design
## Pins taken from the official PYNQ-Z2 base.xdc (Xilinx/PYNQ v2.7)
## Port names must match the block design ports EXACTLY.
## =============================================================================

## --- HDMI OUT (rgb2dvi TMDS interface, external port "hdmi_out") -----------
set_property -dict {PACKAGE_PIN L17 IOSTANDARD TMDS_33} [get_ports hdmi_out_clk_n]
set_property -dict {PACKAGE_PIN L16 IOSTANDARD TMDS_33} [get_ports hdmi_out_clk_p]
set_property -dict {PACKAGE_PIN K18 IOSTANDARD TMDS_33} [get_ports {hdmi_out_data_n[0]}]
set_property -dict {PACKAGE_PIN K17 IOSTANDARD TMDS_33} [get_ports {hdmi_out_data_p[0]}]
set_property -dict {PACKAGE_PIN J19 IOSTANDARD TMDS_33} [get_ports {hdmi_out_data_n[1]}]
set_property -dict {PACKAGE_PIN K19 IOSTANDARD TMDS_33} [get_ports {hdmi_out_data_p[1]}]
set_property -dict {PACKAGE_PIN H18 IOSTANDARD TMDS_33} [get_ports {hdmi_out_data_n[2]}]
set_property -dict {PACKAGE_PIN J18 IOSTANDARD TMDS_33} [get_ports {hdmi_out_data_p[2]}]

## --- Debug LEDs (external port "leds[1:0]") ---------------------------------
## LD0 = clk_wiz_0/locked (pixel clock locked)
## LD1 = v_axi4s_vid_out_0/locked (video locked to the VTC)
set_property -dict {PACKAGE_PIN R14 IOSTANDARD LVCMOS33} [get_ports {leds[0]}]
set_property -dict {PACKAGE_PIN P14 IOSTANDARD LVCMOS33} [get_ports {leds[1]}]

## --- Audio: ADAU1761 codec ---------------------------------------------------
## Codec I2C: PS7 I2C 0 over EMIO, external interface "iic_codec"
set_property -dict {PACKAGE_PIN U9 IOSTANDARD LVCMOS33} [get_ports iic_codec_scl_io]
set_property PULLUP true [get_ports iic_codec_scl_io]
set_property -dict {PACKAGE_PIN T9 IOSTANDARD LVCMOS33} [get_ports iic_codec_sda_io]
set_property PULLUP true [get_ports iic_codec_sda_io]
## i2s_tx module outputs
set_property -dict {PACKAGE_PIN U5  IOSTANDARD LVCMOS33} [get_ports audio_mclk]
set_property -dict {PACKAGE_PIN R18 IOSTANDARD LVCMOS33} [get_ports audio_bclk]
set_property -dict {PACKAGE_PIN T17 IOSTANDARD LVCMOS33} [get_ports audio_lrclk]
set_property -dict {PACKAGE_PIN G18 IOSTANDARD LVCMOS33} [get_ports audio_sdata]
set_property -dict {PACKAGE_PIN M17 IOSTANDARD LVCMOS33} [get_ports {codec_addr[0]}]
set_property -dict {PACKAGE_PIN M18 IOSTANDARD LVCMOS33} [get_ports {codec_addr[1]}]

## --- Buttons BTN0-BTN3 --------------------------------------------------------
## Nothing needed here: the AXI GPIO uses the "btns_4bits" board interface, and
## the PYNQ-Z2 board files already assign its pins (D19, D20, L20, L19).
