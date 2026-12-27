bind programmable_timer timer_sva #(.WIDTH(WIDTH)) u_sva (
  .clk(clk), .rst_n(rst_n), .we(we), .re(re), .addr(addr), .wdata(wdata), .rdata(rdata),
  .overflow_event(overflow_event), .compare_event(compare_event), .irq(irq),
  .enable_q(enable_q), .run_q(run_q), .oneshot_q(oneshot_q),
  .load_val_q(load_val_q), .reload_q(reload_q), .compare_q(compare_q), .count_q(count_q),
  .prescale_q(prescale_q), .pre_cnt_q(pre_cnt_q), .irq_en_q(irq_en_q), .pending_q(pending_q), .irq_id(irq_id),
  .tick(tick), .ovf_ev(ovf_ev), .cmp_ev(cmp_ev), .load_cmd(load_cmd), .counting(counting));
bind programmable_timer timer_cov #(.WIDTH(WIDTH)) u_cov (
  .clk(clk), .rst_n(rst_n), .we(we), .re(re), .addr(addr), .wdata(wdata),
  .overflow_event(overflow_event), .compare_event(compare_event), .irq(irq),
  .enable_q(enable_q), .run_q(run_q), .oneshot_q(oneshot_q), .prescale_q(prescale_q),
  .irq_en_q(irq_en_q), .pending_q(pending_q), .irq_id(irq_id),
  .tick(tick), .ovf_ev(ovf_ev), .cmp_ev(cmp_ev), .load_cmd(load_cmd), .counting(counting));
