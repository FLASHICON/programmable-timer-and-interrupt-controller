// Functional coverage (native SystemVerilog covergroup, reported by the simulator). Samples pre-edge state and bus inputs each clock.
module timer_cov #(parameter int WIDTH = 32) (
  input logic clk, rst_n, we, re,
  input logic [5:0] addr,
  input logic [31:0] wdata,
  input logic overflow_event, compare_event, irq,
  input logic enable_q, run_q, oneshot_q,
  input logic [15:0] prescale_q,
  input logic [1:0] irq_en_q, pending_q, irq_id,
  input logic tick, ovf_ev, cmp_ev, load_cmd, counting
);
  typedef enum logic [3:0] {K_CTRL, K_LV, K_RL, K_CP, K_PS, K_CNT, K_IE, K_PEND, K_IDR, K_UNALIGNED, K_UNMAPPED} kind_e;
  kind_e kind;
  always_comb begin
    if (addr[1:0] != 2'b00) kind = K_UNALIGNED;
    else if (addr > 6'h20)  kind = K_UNMAPPED;
    else                    kind = kind_e'(addr[5:2]);
  end
  covergroup cg @(posedge clk iff rst_n);
    option.per_instance = 1;
    cp_wr_reg: coverpoint kind iff (we) { bins reg_w[] = {[K_CTRL:K_UNMAPPED]}; }
    cp_rd_reg: coverpoint kind iff (re) { bins reg_r[] = {[K_CTRL:K_UNMAPPED]}; }
    cp_access: coverpoint {we, re} { bins idle = {2'b00}; bins read = {2'b01}; bins write = {2'b10}; bins both = {2'b11}; }
    cp_events: coverpoint {ovf_ev, cmp_ev} { bins none = {2'b00}; bins ovf_only = {2'b10}; bins cmp_only = {2'b01}; bins both = {2'b11}; }
    cp_mode:   coverpoint {enable_q, run_q, oneshot_q} {
      bins stopped = {3'b000, 3'b001}; bins enable_only = {3'b100, 3'b101}; bins run_only = {3'b010, 3'b011};
      bins counting_cont = {3'b110}; bins counting_oneshot = {3'b111}; }
    cp_prescale: coverpoint prescale_q { bins zero = {0}; bins one = {1}; bins ps_2_15 = {[2:15]}; bins ps_16_up = {[16:65535]}; }
    cp_irq_en: coverpoint irq_en_q { bins none = {0}; bins ovf = {1}; bins cmp = {2}; bins both = {3}; }
    cp_pending: coverpoint pending_q { bins none = {0}; bins ovf = {1}; bins cmp = {2}; bins both = {3}; }
    cp_irq_id: coverpoint irq_id { bins none = {0}; bins ovf = {1}; bins cmp = {2}; }
    cp_load: coverpoint {load_cmd, counting} { bins load_stopped = {2'b10}; bins load_counting = {2'b11}; bins no_load = {2'b00, 2'b01}; }
    cp_tick: coverpoint tick { bins no_tick = {0}; bins tick = {1}; }
    cp_w1c: coverpoint {we && addr == 6'h1C && wdata[1:0] != 2'b00, ovf_ev || cmp_ev} {
      bins clear_no_event = {2'b10}; bins clear_with_event = {2'b11}; }
    x_event_mode: cross cp_events, cp_mode { ignore_bins none_ev = binsof(cp_events.none);
      ignore_bins no_event_when_not_counting = binsof(cp_mode.stopped) || binsof(cp_mode.enable_only) || binsof(cp_mode.run_only); }
    x_event_irqen: cross cp_events, cp_irq_en;
    x_wr_event: cross cp_wr_reg, cp_events;
  endgroup
  cg cg_i = new();
endmodule
