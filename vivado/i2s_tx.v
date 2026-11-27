// i2s_tx.v — I2S transmitter for the PYNQ-Z2 ADAU1761 codec (codec in slave mode)
//
// Everything is derived from aclk = 100 MHz with an 11-bit counter:
//   MCLK  = aclk / 8    = 12.5    MHz  (codec in direct-MCLK mode, 256 x fs)
//   BCLK  = aclk / 32   = 3.125   MHz  (64 BCLK per frame)
//   LRCLK = aclk / 2048 = 48.828  kHz  (= fs; 0 = left, 1 = right)
// Standard I2S format: MSB one BCLK after the LRCLK edge, 16 bits per channel,
// SDATA changes on the BCLK falling edge (the codec samples on the rising edge).
//
// 32-bit AXI4-Stream input: tdata[31:16] = left, tdata[15:0] = right
// (two's complement). One word is consumed per frame; no data -> silence.
//
// Added to the block design with "Add Module" (RTL module reference).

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
    output wire [1:0]  codec_addr      // ADDR1:ADDR0 = 11 -> I2C address 0x3B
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

    // The next sample is fetched at the end of each frame
    wire frame_end = (cnt == 11'd2047);
    assign s_axis_tready = frame_end;

    always @(posedge aclk) begin
        if (!aresetn)       sample <= 32'd0;
        else if (frame_end) sample <= s_axis_tvalid ? s_axis_tdata : 32'd0;
    end

    // Bit to send in the slot that is starting: pos 1..16 = channel bits 15..0
    wire [4:0]  pos      = cnt[9:5];
    wire [15:0] word     = cnt[10] ? sample[15:0] : sample[31:16];
    wire [4:0]  bitidx   = 5'd16 - pos;           // pos=1 -> 15 ... pos=16 -> 0
    wire        next_bit = (pos >= 5'd1 && pos <= 5'd16) ? word[bitidx[3:0]] : 1'b0;

    // Updated at the start of each BCLK period (BCLK goes to 0 = falling edge)
    always @(posedge aclk) begin
        if (!aresetn)               sdata <= 1'b0;
        else if (cnt[4:0] == 5'd0)  sdata <= next_bit;
    end

endmodule
