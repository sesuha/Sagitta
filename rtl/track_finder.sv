// Track finder: is there a nearly straight path through the hits?
//
// Works on one event at a time and tests one bend per clock:
//
//   accept    store the 96 hits and clear the best path
//   5 clocks  for bend -2, -1, 0, 1, 2: slide the layers so that every path with
//             this bend becomes a straight column, count the hits in all 16
//             columns, and keep the highest count if it beats the best so far
//   answer    m_valid rises and the best path holds until it is taken
//
// Ties: both comparisons ask for strictly more hits before they replace anything.
// Bends run from -2 upwards and the lower start is always the one being
// challenged, so the lower bend wins, then the lower start. An empty event never
// beats the cleared best path, which makes its answer 0.
module track_finder (
    input  logic        clk,
    input  logic        rst_n,      // synchronous, active-low

    input  logic        s_valid,
    output logic        s_ready,
    input  logic [95:0] s_data,     // hit in layer L, strip S is bit L*16 + S

    output logic        m_valid,
    input  logic        m_ready,
    output logic [10:0] m_data      // {keep, count[2:0], start[3:0], bend[2:0]}
);
    logic              busy;        // testing bends
    logic signed [2:0] bend;        // the bend being tested
    logic [95:0]       hits;

    logic [2:0]        best_count;
    logic [3:0]        best_start;
    logic signed [2:0] best_bend;

    // Slide a layer so that strip (start + shift) lands in column (start).
    // The zeros shifted in are the strips outside the detector.
    function automatic logic [15:0] slide(input logic [15:0] row, input logic signed [2:0] shift);
        case (shift)
            -3'sd2:  slide = row << 2;
            -3'sd1:  slide = row << 1;
            3'sd1:   slide = row >> 1;
            3'sd2:   slide = row >> 2;
            default: slide = row;
        endcase
    endfunction

    // The path table in docs/spec.md. Layers 0 and 1 never move, and layers 4
    // and 5 move by exactly the bend, so only layers 2 and 3 need looking up.
    logic signed [2:0] shift2, shift3;
    always_comb begin
        case (bend)
            -3'sd2:  begin shift2 = -3'sd1; shift3 = -3'sd1; end
            -3'sd1:  begin shift2 =  3'sd0; shift3 = -3'sd1; end
            3'sd1:   begin shift2 =  3'sd0; shift3 =  3'sd1; end
            3'sd2:   begin shift2 =  3'sd1; shift3 =  3'sd1; end
            default: begin shift2 =  3'sd0; shift3 =  3'sd0; end
        endcase
    end

    wire [15:0] row0 = hits[15:0];
    wire [15:0] row1 = hits[31:16];
    wire [15:0] row2 = slide(hits[47:32], shift2);
    wire [15:0] row3 = slide(hits[63:48], shift3);
    wire [15:0] row4 = slide(hits[79:64], bend);
    wire [15:0] row5 = slide(hits[95:80], bend);

    // Knockout tree over the 16 columns. Each entry is {count, start}. Entries 16
    // to 31 are the columns, entry i is the winner of 2i and 2i+1, and entry 1 is
    // the overall winner. Entry 2i always holds the lower start.
    logic [6:0] tree [1:31];
    always_comb begin
        for (int s = 0; s < 16; s++)
            tree[16 + s] = {3'(row0[s]) + 3'(row1[s]) + 3'(row2[s])
                          + 3'(row3[s]) + 3'(row4[s]) + 3'(row5[s]), 4'(s)};
        for (int i = 15; i >= 1; i--)
            tree[i] = tree[2*i + 1][6:4] > tree[2*i][6:4] ? tree[2*i + 1] : tree[2*i];
    end

    wire [2:0] top_count = tree[1][6:4];
    wire [3:0] top_start = tree[1][3:0];

    // A new event waits until the last answer has gone, so nothing can disturb a
    // stalled answer and backpressure never changes the latency.
    assign s_ready = !busy && !m_valid;
    assign m_data  = {best_count >= 3'd5, best_count, best_start, best_bend};

    always_ff @(posedge clk) begin
        if (!rst_n) begin
            busy    <= 1'b0;
            m_valid <= 1'b0;
        end else if (s_valid && s_ready) begin
            busy <= 1'b1;
        end else if (busy && bend == 3'sd2) begin
            busy    <= 1'b0;
            m_valid <= 1'b1;
        end else if (m_valid && m_ready) begin
            m_valid <= 1'b0;
        end
    end

    // No reset needed: accepting an event sets all of these.
    always_ff @(posedge clk) begin
        if (s_valid && s_ready) begin
            hits       <= s_data;
            bend       <= -3'sd2;
            best_count <= 3'd0;
            best_start <= 4'd0;
            best_bend  <= 3'sd0;
        end else if (busy) begin
            bend <= bend + 3'sd1;
            if (top_count > best_count) begin
                best_count <= top_count;
                best_start <= top_start;
                best_bend  <= bend;
            end
        end
    end
endmodule
