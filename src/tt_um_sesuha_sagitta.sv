// The track finder behind Tiny Tapeout's pins.
//
// An event is 96 bits but there are only 8 input pins, so it arrives as 12 bytes,
// lowest strips of layer 0 first: byte i is s_data[8*i+7 : 8*i]. The first 11 are
// held here. The 12th goes straight to the track finder together with them, so the
// answer comes a fixed 6 cycles after the last byte.
//
// The next event can load while the last one is being worked on. Loading takes 12
// clocks and finding the track takes 7, so the pins set the speed.
//
// Only a reset restarts the byte count. If a byte is lost, reset the chip.
module tt_um_sesuha_sagitta (
    input  logic [7:0] ui_in,       // event byte
    output logic [7:0] uo_out,      // {keep, count[2:0], start[3:0]}
    input  logic [7:0] uio_in,      // 6: m_ready, 5: s_valid
    output logic [7:0] uio_out,     // 4: s_ready, 3: m_valid, 2:0: bend
    output logic [7:0] uio_oe,      // 1 = output
    input  logic       ena,         // always 1 when powered
    input  logic       clk,
    input  logic       rst_n        // synchronous, active-low
);
    localparam logic [3:0] LAST = 4'd11;

    logic [3:0]  index;             // which byte comes next, 0 to 11
    logic [87:0] held;
    logic        event_ready;

    wire s_valid = uio_in[5];
    wire m_ready = uio_in[6];
    wire last    = index == LAST;
    wire s_ready = !last || event_ready;

    always_ff @(posedge clk) begin
        if (!rst_n)
            index <= 4'd0;
        else if (s_valid && s_ready)
            index <= last ? 4'd0 : index + 4'd1;
    end

    // No reset needed: all 11 bytes are replaced before they are used.
    always_ff @(posedge clk)
        if (s_valid && s_ready)
            held <= {ui_in, held[87:8]};

    logic        m_valid;
    logic [10:0] m_data;

    track_finder u_finder (
        .clk, .rst_n,
        .s_valid (s_valid && last),
        .s_ready (event_ready),
        .s_data  ({ui_in, held}),
        .m_valid, .m_ready, .m_data
    );

    assign uo_out  = m_data[10:3];
    assign uio_out = {3'b000, s_ready, m_valid, m_data[2:0]};
    assign uio_oe  = 8'b0001_1111;

    wire unused = &{1'b0, ena, uio_in[7], uio_in[4:0]};
endmodule
