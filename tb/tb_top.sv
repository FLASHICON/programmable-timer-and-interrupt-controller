// Trace-compare testbench.  Stimulus and expected values come from files written by scripts/gen_trace.py (Python reference model).
// Every cycle it compares: rdata, all nine register read values (before and after the edge), both event pulses, irq and IRQ_ID.
// Timing per cycle (period 10): negedge = drive inputs; +4 = pre-edge check; posedge+1 = post-edge check.
module trace_runner #(parameter int W = 8) (output logic done, output int unsigned errors, output int unsigned checks, output int unsigned cycles);
  logic clk = 1'b0;
  always #5 clk = ~clk;
  logic rst_n, we, re;
  logic [5:0] addr;
  logic [31:0] wdata;
  wire [31:0] rdata;
  wire ovf, cmpe, irq;

  programmable_timer #(.WIDTH(W)) dut (.clk(clk), .rst_n(rst_n), .we(we), .re(re), .addr(addr), .wdata(wdata),
                                        .rdata(rdata), .overflow_event(ovf), .compare_event(cmpe), .irq(irq));

  localparam int NR = 9;
  string prefix, sname, ename;
  integer sf, ef, n;
  logic [43:0] sw;
  logic [31:0] e_rdata, e_reg [NR];
  logic [3:0]  e_flags;
  logic [31:0] prev [NR];
  logic prev_rst;
  logic [31:0] expect_pre [NR];

  task automatic bad(input string what, input int idx, input logic [31:0] got, input logic [31:0] exp);
    errors++;
    if (errors <= 10) $display("MISMATCH W=%0d cycle=%0d %s[%0d] got=%h expected=%h", W, cycles, what, idx, got, exp);
  endtask

  initial begin
    done = 0; errors = 0; checks = 0; cycles = 0;
    rst_n = 1'b1; we = 0; re = 0; addr = 0; wdata = 0;
    if (!$value$plusargs("TRACE=%s", prefix)) prefix = "";
    sname = $sformatf("%s_w%0d.stim", prefix, W);
    ename = $sformatf("%s_w%0d.exp",  prefix, W);
    sf = $fopen(sname, "r");
    ef = $fopen(ename, "r");
    if (prefix == "" || sf == 0 || ef == 0) begin
      done = 1;                                         // nothing to do for this width in this run
    end else begin
      for (int i = 0; i < NR; i++) prev[i] = 32'd0;
      #1 rst_n = 1'b0;                                  // creates a real negedge so the asynchronous reset is exercised at time 0
      #1 rst_n = 1'b1;
      while (!$feof(sf)) begin
        n = $fscanf(sf, "%h\n", sw);
        if (n != 1) break;
        n = $fscanf(ef, "%h %h %h %h %h %h %h %h %h %h %h\n", e_rdata, e_reg[0], e_reg[1], e_reg[2], e_reg[3], e_reg[4],
                    e_reg[5], e_reg[6], e_reg[7], e_reg[8], e_flags);
        if (n != 11) begin $display("ERROR: expected-file format/length mismatch at cycle %0d", cycles); errors++; break; end
        @(negedge clk);
        rst_n = ~sw[40]; we = sw[39]; re = sw[38]; addr = sw[37:32]; wdata = sw[31:0];
        #4;                                             // just before the rising edge
        for (int i = 0; i < NR; i++) begin
          expect_pre[i] = sw[40] ? 32'd0 : prev[i];     // asynchronous reset: registers are already zero
          checks++;
          if (dut.rd_all[i*32 +: 32] !== expect_pre[i]) bad("pre_reg", i, dut.rd_all[i*32 +: 32], expect_pre[i]);
        end
        checks++;
        if (rdata !== e_rdata) bad("rdata", 0, rdata, e_rdata);
        @(posedge clk); #1;                             // just after the rising edge
        for (int i = 0; i < NR; i++) begin
          checks++;
          if (dut.rd_all[i*32 +: 32] !== e_reg[i]) bad("post_reg", i, dut.rd_all[i*32 +: 32], e_reg[i]);
          prev[i] = e_reg[i];
        end
        checks += 4;
        if (ovf  !== e_flags[2]) bad("overflow_event", 0, {31'd0, ovf},  {31'd0, e_flags[2]});
        if (cmpe !== e_flags[1]) bad("compare_event",  0, {31'd0, cmpe}, {31'd0, e_flags[1]});
        if (irq  !== e_flags[0]) bad("irq",            0, {31'd0, irq},  {31'd0, e_flags[0]});
        if (dut.irq_id !== e_reg[8][1:0]) bad("irq_id", 0, {30'd0, dut.irq_id}, e_reg[8]);
        cycles++;
      end
      $fclose(sf); $fclose(ef);
      done = 1;
    end
  end
endmodule

module tb_top;
  logic [3:0] d;
  int unsigned e [4], c [4], y [4];
  trace_runner #(.W(1))  r1  (.done(d[0]), .errors(e[0]), .checks(c[0]), .cycles(y[0]));
  trace_runner #(.W(3))  r3  (.done(d[1]), .errors(e[1]), .checks(c[1]), .cycles(y[1]));
  trace_runner #(.W(8))  r8  (.done(d[2]), .errors(e[2]), .checks(c[2]), .cycles(y[2]));
  trace_runner #(.W(32)) r32 (.done(d[3]), .errors(e[3]), .checks(c[3]), .cycles(y[3]));
  string tag;
  initial begin
    if ($test$plusargs("WAVE")) begin
      $dumpfile("build/p2_wave.vcd");
      $dumpvars(0, tb_top);
    end
    if (!$value$plusargs("TAG=%s", tag)) tag = "run";
    wait (d == 4'hF);
    #1;
    foreach (e[i]) begin
      automatic int w = (i == 0) ? 1 : (i == 1) ? 3 : (i == 2) ? 8 : 32;
      if (y[i] != 0) $display("RESULT %s_w%0d %s cycles=%0d checks=%0d errors=%0d", tag, w, (e[i] == 0) ? "PASS" : "FAIL", y[i], c[i], e[i]);
    end
    $display("RESULT %s_total %s cycles=%0d checks=%0d errors=%0d", tag, (e[0]+e[1]+e[2]+e[3] == 0) ? "PASS" : "FAIL",
             y[0]+y[1]+y[2]+y[3], c[0]+c[1]+c[2]+c[3], e[0]+e[1]+e[2]+e[3]);
    $finish;
  end
endmodule
