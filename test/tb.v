// Gives the chip's pins the signal names the test bench drives.
`default_nettype none
`timescale 1ns / 1ps

module tb ();
    reg        clk, rst_n;
    reg        s_valid, m_ready;
    reg  [7:0] s_data;

    wire [7:0] uo_out, uio_out, uio_oe;
    wire       s_ready = uio_out[4];
    wire       m_valid = uio_out[3];
    wire [10:0] m_data = {uo_out, uio_out[2:0]};

`ifdef GL_TEST
    wire VPWR = 1'b1;       // the finished circuit has power pins, and they need wires
    wire VGND = 1'b0;
`endif

    tt_um_sesuha_sagitta chip (
`ifdef GL_TEST
        .VPWR    (VPWR),
        .VGND    (VGND),
`endif
        .ui_in   (s_data),
        .uo_out  (uo_out),
        .uio_in  ({1'b0, m_ready, s_valid, 5'b0}),
        .uio_out (uio_out),
        .uio_oe  (uio_oe),
        .ena     (1'b1),
        .clk     (clk),
        .rst_n   (rst_n)
    );
endmodule
