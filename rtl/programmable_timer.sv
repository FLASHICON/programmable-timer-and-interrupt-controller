// Programmable Timer and Interrupt Controller - synthesizable RTL, specification/FROZEN_SPECIFICATION.md v1.0
// One timer channel (prescaler, reload, compare, one-shot) and a two-source interrupt block behind a simple we/re bus.
module programmable_timer #(
  parameter int unsigned WIDTH = 32               // COUNT / LOAD_VAL / RELOAD / COMPARE width, 1..32
) (
  input  logic        clk,
  input  logic        rst_n,                      // active low, asynchronous assert, synchronous release
  input  logic        we,
  input  logic        re,
  input  logic [5:0]  addr,                       // byte address
  /* verilator lint_off UNUSEDSIGNAL */ // upper wdata bits are unused when WIDTH < 16 (by design)
  input  logic [31:0] wdata,
  /* verilator lint_on UNUSEDSIGNAL */
  output logic [31:0] rdata,                      // combinational read data, 0 when re = 0
  output logic        overflow_event,             // registered one-cycle pulse
  output logic        compare_event,              // registered one-cycle pulse
  output logic        irq                         // level, |(IRQ_PENDING & IRQ_EN)
);

  if (WIDTH < 1 || WIDTH > 32) begin : g_width_check
    $error("programmable_timer: WIDTH must be 1..32, got %0d", WIDTH);
  end

  localparam logic [5:0] A_CTRL = 6'h00, A_LOAD_VAL = 6'h04, A_RELOAD = 6'h08, A_COMPARE = 6'h0C, A_PRESCALE = 6'h10,
                         A_COUNT = 6'h14, A_IRQ_EN = 6'h18, A_IRQ_PENDING = 6'h1C, A_IRQ_ID = 6'h20;
  localparam logic [WIDTH-1:0] ALL_ONES = '1;

  // ---------------- state ----------------
  logic             enable_q, run_q, oneshot_q;
  logic [WIDTH-1:0] load_val_q, reload_q, compare_q, count_q;
  logic [15:0]      prescale_q, pre_cnt_q;
  logic [1:0]       irq_en_q, pending_q;

  // ---------------- decode and event detection (all from pre-edge state) ----------------
  logic w_ctrl, w_load_val, w_reload, w_compare, w_prescale, w_irq_en, w_pending;
  assign w_ctrl     = we && (addr == A_CTRL);
  assign w_load_val = we && (addr == A_LOAD_VAL);
  assign w_reload   = we && (addr == A_RELOAD);
  assign w_compare  = we && (addr == A_COMPARE);
  assign w_prescale = we && (addr == A_PRESCALE);
  assign w_irq_en   = we && (addr == A_IRQ_EN);
  assign w_pending  = we && (addr == A_IRQ_PENDING);

  logic counting, load_cmd, tick, ovf_ev, cmp_ev;
  assign counting = enable_q && run_q;
  assign load_cmd = w_ctrl && wdata[2];
  assign tick     = counting && (pre_cnt_q >= prescale_q);
  assign ovf_ev   = tick && (count_q == ALL_ONES)  && !load_cmd;
  assign cmp_ev   = tick && (count_q == compare_q) && !load_cmd;

  // ---------------- sequential ----------------
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      enable_q <= 1'b0;  run_q <= 1'b0;  oneshot_q <= 1'b0;
      load_val_q <= '0;  reload_q <= '0; compare_q <= '0; count_q <= '0;
      prescale_q <= '0;  pre_cnt_q <= '0;
      irq_en_q <= '0;    pending_q <= '0;
      overflow_event <= 1'b0; compare_event <= 1'b0;
    end else begin
      // counter and prescaler
      if (load_cmd) begin
        count_q   <= load_val_q;
        pre_cnt_q <= '0;
      end else if (counting) begin
        if (tick) begin
          pre_cnt_q <= '0;
          count_q   <= ovf_ev ? reload_q : count_q + WIDTH'(1);
        end else begin
          pre_cnt_q <= pre_cnt_q + 16'd1;
        end
      end
      // control register: LOAD (bit 2) is a command and is never stored
      if (w_ctrl) begin
        enable_q  <= wdata[0];
        run_q     <= wdata[1];
        oneshot_q <= wdata[3];
      end
      if (ovf_ev && oneshot_q) run_q <= 1'b0;       // hardware clear wins over a simultaneous software write
      if (w_load_val) load_val_q <= wdata[WIDTH-1:0];
      if (w_reload)   reload_q   <= wdata[WIDTH-1:0];
      if (w_compare)  compare_q  <= wdata[WIDTH-1:0];
      if (w_prescale) prescale_q <= wdata[15:0];
      if (w_irq_en)   irq_en_q   <= wdata[1:0];
      // pending: write-one-to-clear, hardware set wins
      pending_q <= (pending_q & ~(w_pending ? wdata[1:0] : 2'b00)) | {cmp_ev, ovf_ev};
      // event pulses are re-evaluated at every edge
      overflow_event <= ovf_ev;
      compare_event  <= cmp_ev;
    end
  end

  // ---------------- read side ----------------
  logic [1:0] act_irq, irq_id;
  assign act_irq = pending_q & irq_en_q;
  assign irq     = |act_irq;
  assign irq_id  = act_irq[0] ? 2'd1 : (act_irq[1] ? 2'd2 : 2'd0);

  // the nine readable register values (index = byte offset / 4); also used by the testbench
  logic [287:0] rd_all;
  assign rd_all[0 +: 32] = {28'd0, oneshot_q, 1'b0, run_q, enable_q};
  assign rd_all[32 +: 32] = 32'(load_val_q);
  assign rd_all[64 +: 32] = 32'(reload_q);
  assign rd_all[96 +: 32] = 32'(compare_q);
  assign rd_all[128 +: 32] = {16'd0, prescale_q};
  assign rd_all[160 +: 32] = 32'(count_q);
  assign rd_all[192 +: 32] = {30'd0, irq_en_q};
  assign rd_all[224 +: 32] = {30'd0, pending_q};
  assign rd_all[256 +: 32] = {30'd0, irq_id};

  always_comb begin
    rdata = 32'd0;
    if (re) begin
      case (addr)
        A_CTRL:        rdata = rd_all[0 +: 32];
        A_LOAD_VAL:    rdata = rd_all[32 +: 32];
        A_RELOAD:      rdata = rd_all[64 +: 32];
        A_COMPARE:     rdata = rd_all[96 +: 32];
        A_PRESCALE:    rdata = rd_all[128 +: 32];
        A_COUNT:       rdata = rd_all[160 +: 32];
        A_IRQ_EN:      rdata = rd_all[192 +: 32];
        A_IRQ_PENDING: rdata = rd_all[224 +: 32];
        A_IRQ_ID:      rdata = rd_all[256 +: 32];
        default:       rdata = 32'd0;
      endcase
    end
  end

endmodule
