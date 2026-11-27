// i2s_tx.v — Transmisor I2S para el códec ADAU1761 de la PYNQ-Z2 (códec en modo esclavo)
//
// Todo se genera a partir de aclk = 100 MHz con un contador de 11 bits:
//   MCLK  = aclk / 8    = 12.5    MHz  (códec en modo MCLK directo, 256 x fs)
//   BCLK  = aclk / 32   = 3.125   MHz  (64 BCLK por trama)
//   LRCLK = aclk / 2048 = 48.828  kHz  (= fs; 0 = izquierdo, 1 = derecho)
// Formato I2S estándar: MSB un BCLK después del flanco de LRCLK, 16 bits por canal,
// SDATA cambia en el flanco de bajada de BCLK (el códec muestrea en el de subida).
//
// Entrada AXI4-Stream de 32 bits: tdata[31:16] = izquierdo, tdata[15:0] = derecho
// (complemento a 2). Se consume una palabra por trama; si no hay datos -> silencio.
//
// Se añade al block design con "Add Module" (módulo RTL de referencia).

module i2s_tx (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 aclk CLK" *)
    (* X_INTERFACE_PARAMETER = "ASSOCIATED_BUSIF s_axis, ASSOCIATED_RESET aresetn" *)
    input  wire        aclk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 aresetn RST" *)
    (* X_INTERFACE_PARAMETER = "POLARITY ACTIVE_LOW" *)
    input  wire        aresetn,

    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_axis TDATA" *)
    input  wire [31:0] s_axis_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_axis TVALID" *)
    input  wire        s_axis_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_axis TREADY" *)
    output wire        s_axis_tready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_axis TLAST" *)
    input  wire        s_axis_tlast,

    output wire        mclk,
    output wire        bclk,
    output wire        lrclk,
    output reg         sdata,
    output wire [1:0]  codec_addr      // ADDR1:ADDR0 = 11 -> dirección I2C 0x3B
);

    reg  [10:0] cnt;
    reg  [31:0] sample;

    always @(posedge aclk) begin
        if (!aresetn) cnt <= 11'd0;
        else          cnt <= cnt + 11'd1;
    end

    assign mclk       = cnt[2];
    assign bclk       = cnt[4];
    assign lrclk      = cnt[10];
    assign codec_addr = 2'b11;

    // Al final de cada trama se recoge la siguiente muestra
    wire frame_end = (cnt == 11'd2047);
    assign s_axis_tready = frame_end;

    always @(posedge aclk) begin
        if (!aresetn)       sample <= 32'd0;
        else if (frame_end) sample <= s_axis_tvalid ? s_axis_tdata : 32'd0;
    end

    // Bit a enviar en la ranura que empieza: pos 1..16 = bits 15..0 del canal
    wire [4:0]  pos      = cnt[9:5];
    wire [15:0] word     = cnt[10] ? sample[15:0] : sample[31:16];
    wire [4:0]  bitidx   = 5'd16 - pos;           // pos=1 -> 15 ... pos=16 -> 0
    wire        next_bit = (pos >= 5'd1 && pos <= 5'd16) ? word[bitidx[3:0]] : 1'b0;

    // Se actualiza al empezar cada periodo de BCLK (BCLK pasa a 0 = flanco de bajada)
    always @(posedge aclk) begin
        if (!aresetn)               sdata <= 1'b0;
        else if (cnt[4:0] == 5'd0)  sdata <= next_bit;
    end

endmodule
