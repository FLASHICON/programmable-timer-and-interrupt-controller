// SVA assertions and covers for programmable_timer (bound into the DUT by tb/timer_bind.sv).
// Every assertion with an antecedent has a companion cover on the antecedent ("*_ante"): a run is only accepted when every
// antecedent was hit at least once, i.e. no assertion was vacuous (checked by scripts/check_sva.py from the simulator's coverage.dat).
module timer_sva #(parameter int WIDTH = 32) (
  input logic clk, rst_n, we, re,
  input logic [5:0] addr,
  input logic [31:0] wdata, rdata,
  input logic overflow_event, compare_event, irq,
  input logic enable_q, run_q, oneshot_q,
  input logic [WIDTH-1:0] load_val_q, reload_q, compare_q, count_q,
  input logic [15:0] prescale_q, pre_cnt_q,
  input logic [1:0] irq_en_q, pending_q, irq_id,
  input logic tick, ovf_ev, cmp_ev, load_cmd, counting
);
  default clocking cb @(posedge clk); endclocking
  default disable iff (!rst_n);
  localparam logic [WIDTH-1:0] ONE = WIDTH'(1);

  wire w_pend0 = we && addr == 6'h1C && wdata[0];
  wire w_pend1 = we && addr == 6'h1C && wdata[1];
  wire w_ctrl  = we && addr == 6'h00;

  // ---- reset (asynchronous: values are already zero when the clock edge samples them)
  a_reset_vals: assert property (@(posedge clk) disable iff (1'b0) !rst_n |-> (count_q == '0 && pending_q == 2'b0 && irq_en_q == 2'b0 && !enable_q && !run_q
                                  && !oneshot_q && prescale_q == 16'd0 && load_val_q == '0 && reload_q == '0 && compare_q == '0
                                  && !overflow_event && !compare_event && !irq && pre_cnt_q == 16'd0));
  c_reset_seen: cover property (@(posedge clk) disable iff (1'b0) !rst_n);

  // ---- interrupt block
  a_irq_eq:     assert property (irq == |(pending_q & irq_en_q));
  c_irq_eq_hi:  cover  property (irq);
  a_id_ovf:     assert property ((pending_q[0] && irq_en_q[0]) |-> irq_id == 2'd1);
  c_id_ovf_ante: cover property (pending_q[0] && irq_en_q[0]);
  a_id_cmp:     assert property ((!(pending_q[0] && irq_en_q[0]) && pending_q[1] && irq_en_q[1]) |-> irq_id == 2'd2);
  c_id_cmp_ante: cover property (!(pending_q[0] && irq_en_q[0]) && pending_q[1] && irq_en_q[1]);
  a_id_none:    assert property (!irq |-> irq_id == 2'd0);
  c_id_none_ante: cover property (!irq);
  a_id_prio:    assert property ((pending_q == 2'b11 && irq_en_q == 2'b11) |-> irq_id == 2'd1);
  c_id_prio_ante: cover property (pending_q == 2'b11 && irq_en_q == 2'b11);

  // ---- pending: write-one-to-clear, hardware set beats software clear
  a_w1c0:       assert property (w_pend0 |=> pending_q[0] == overflow_event);
  c_w1c0_ante:  cover  property (w_pend0 && !ovf_ev);
  a_w1c1:       assert property (w_pend1 |=> pending_q[1] == compare_event);
  c_w1c1_ante:  cover  property (w_pend1 && !cmp_ev);
  c_set_beats_clear0: cover property (w_pend0 && ovf_ev);
  c_set_beats_clear1: cover property (w_pend1 && cmp_ev);
  a_w0_keeps:   assert property ((we && addr == 6'h1C && !wdata[0] && !ovf_ev && pending_q[0]) |=> pending_q[0]);
  c_w0_keeps_ante: cover property (we && addr == 6'h1C && !wdata[0] && !ovf_ev && pending_q[0]);
  a_pend_set_ovf: assert property (ovf_ev |=> pending_q[0]);
  a_pend_set_cmp: assert property (cmp_ev |=> pending_q[1]);
  c_ovf_ante:   cover  property (ovf_ev);
  c_cmp_ante:   cover  property (cmp_ev);
  c_both_ante:  cover  property (ovf_ev && cmp_ev);

  // ---- event pulses
  a_ovf_pulse:  assert property (ovf_ev |=> overflow_event);
  a_ovf_low:    assert property (!ovf_ev |=> !overflow_event);
  c_ovf_low_ante: cover property (!ovf_ev);
  a_cmp_pulse:  assert property (cmp_ev |=> compare_event);
  a_cmp_low:    assert property (!cmp_ev |=> !compare_event);
  c_cmp_low_ante: cover property (!cmp_ev);
  c_ovf_b2b:    cover  property (overflow_event ##1 overflow_event);
  a_ovf_needs_tick: assert property (ovf_ev |-> tick && count_q == '1);

  // ---- counter
  a_load:       assert property (load_cmd |=> count_q == $past(load_val_q) && pre_cnt_q == 16'd0 && !overflow_event && !compare_event);
  c_load_ante:  cover  property (load_cmd);
  c_load_stopped: cover property (load_cmd && !counting);
  c_load_running: cover property (load_cmd && counting);
  a_hold:       assert property ((!counting && !load_cmd) |=> $stable(count_q) && $stable(pre_cnt_q));
  c_hold_ante:  cover  property (!counting && !load_cmd);
  a_inc:        assert property ((tick && !ovf_ev && !load_cmd) |=> count_q == WIDTH'($past(count_q) + ONE) && pre_cnt_q == 16'd0);
  c_inc_ante:   cover  property (tick && !ovf_ev && !load_cmd);
  a_reload:     assert property ((ovf_ev) |=> count_q == $past(reload_q) && pre_cnt_q == 16'd0);
  a_prescale_wait: assert property ((counting && !tick && !load_cmd) |=> pre_cnt_q == $past(pre_cnt_q) + 16'd1 && $stable(count_q));
  c_prescale_wait_ante: cover property (counting && !tick && !load_cmd);
  a_pre_bound:  assert property (counting |-> pre_cnt_q <= prescale_q || tick);   // prescaler never runs past a tick unnoticed
  c_pre_bound_ante: cover property (counting);
  c_tick_ps0:   cover  property (tick && prescale_q == 16'd0);
  c_tick_ps_gt0: cover property (tick && prescale_q != 16'd0);
  c_prescale_lowered: cover property (counting && !tick && pre_cnt_q > 16'd1 && we && addr == 6'h10 && wdata[15:0] < pre_cnt_q);

  // ---- control register
  a_ctrl_write: assert property (w_ctrl |=> enable_q == $past(wdata[0]) && oneshot_q == $past(wdata[3])
                                  && run_q == ($past(wdata[1]) && !($past(ovf_ev) && $past(oneshot_q))));
  c_ctrl_write_ante: cover property (w_ctrl);
  a_oneshot:    assert property ((ovf_ev && oneshot_q) |=> !run_q);
  c_oneshot_stop: cover property (ovf_ev && oneshot_q);
  c_oneshot_vs_write: cover property (ovf_ev && oneshot_q && w_ctrl && wdata[1]);
  a_continuous: assert property ((ovf_ev && !oneshot_q && !w_ctrl) |=> run_q == $past(run_q));
  c_continuous_ante: cover property (ovf_ev && !oneshot_q && !w_ctrl);
  a_ctrl_load_read0: assert property ((re && addr == 6'h00) |-> !rdata[2]);
  c_ctrl_load_read_ante: cover property (re && addr == 6'h00);

  // ---- bus
  a_re_low:     assert property (!re |-> rdata == 32'd0);
  c_re_low_ante: cover property (!re);
  a_unmapped:   assert property ((re && (addr[1:0] != 2'b00 || addr > 6'h20)) |-> rdata == 32'd0);
  c_unmapped_rd: cover property (re && addr[1:0] != 2'b00);
  c_unmapped_rd2: cover property (re && addr > 6'h20);
  c_unmapped_wr: cover property (we && (addr[1:0] != 2'b00 || addr > 6'h20));
  a_unmapped_wr: assert property ((we && (addr[1:0] != 2'b00 || addr > 6'h20) && !load_cmd) |=> $stable(prescale_q) && $stable(irq_en_q) && $stable(compare_q)
                                  && $stable(reload_q) && $stable(load_val_q) && $stable(enable_q) && $stable(oneshot_q));
  c_unmapped_wr_ante: cover property (we && (addr[1:0] != 2'b00 || addr > 6'h20));
  a_ro_count:   assert property ((we && addr == 6'h14 && !counting) |=> $stable(count_q));
  c_ro_count_ante: cover property (we && addr == 6'h14 && !counting);
  a_rdata_sel:  assert property ((re && addr == 6'h14) |-> rdata == 32'(count_q));
  c_rdata_sel_ante: cover property (re && addr == 6'h14);
  a_rd_old:     assert property ((re && we && addr == 6'h08) |-> rdata == 32'(reload_q));
  c_rd_old_ante: cover property (re && we && addr == 6'h08);
endmodule
