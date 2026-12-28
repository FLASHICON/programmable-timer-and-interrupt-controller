// Timing-aware SDF experiment. Icarus support is intentionally qualified
// by the companion workflow; this is not a substitute for a CVC timing run.
\`timescale 1ns/1ps
module tb_gate_sdf_top;
  logic clk = 1'b0;
  always #5 clk = ~clk;
  logic rst_n, we, re;
  logic [5:0] addr;
  logic [31:0] wdata;
  wire [31:0] rdata;
  wire overflow_event, compare_event, irq;
\`ifdef USE_POWER_PINS
  supply1 VPWR;
  supply0 VGND;
\`endif
  programmable_timer dut (
    .clk(clk), .rst_n(rst_n), .we(we), .re(re), .addr(addr), .wdata(wdata),
\`ifdef USE_POWER_PINS
    .VPWR(VPWR), .VGND(VGND),
\`endif
    .rdata(rdata), .overflow_event(overflow_event),
    .compare_event(compare_event), .irq(irq)
  );

  string prefix, stim_name, exp_name, sdf_name, sdf_log;
  integer sf, ef, n;
  int width = 32;
  logic [43:0] sw;
  logic [31:0] e_rdata, e_reg [9];
  logic [3:0] e_flags;
  int unsigned errors = 0, checks = 0, cycles = 0;

  task automatic mismatch(input string signal_name, input logic [31:0] got, input logic [31:0] expected);
    errors++;
    if (errors <= 20)
      $display("SDF_MISMATCH cycle=%0d signal=%s got=%h expected=%h", cycles, signal_name, got, expected);
  endtask

  initial begin
    rst_n = 1'b1; we = 1'b0; re = 1'b0; addr = '0; wdata = '0;
    if (!$value$plusargs("TRACE=%s", prefix)) $fatal(1, "TRACE plusarg is required");
    if (!$value$plusargs("SDF=%s", sdf_name)) $fatal(1, "SDF plusarg is required");
    if (!$value$plusargs("SDF_LOG=%s", sdf_log)) $fatal(1, "SDF_LOG plusarg is required");
    void'($value$plusargs("WIDTH=%d", width));
    $sdf_annotate(sdf_name, dut, , sdf_log, "MAXIMUM");
    stim_name = $sformatf("%s_w%0d.stim", prefix, width);
    exp_name  = $sformatf("%s_w%0d.exp", prefix, width);
    sf = $fopen(stim_name, "r");
    ef = $fopen(exp_name, "r");
    if (sf == 0 || ef == 0) $fatal(1, "Cannot open trace files");

    #1 rst_n = 1'b0;
    #3 rst_n = 1'b1;
    while (!$feof(sf)) begin
      n = $fscanf(sf, "%h\n", sw);
      if (n != 1) begin
        if (!$feof(sf)) $fatal(1, "Malformed stimulus trace at cycle %0d", cycles);
      end else begin
        n = $fscanf(ef, "%h %h %h %h %h %h %h %h %h %h %h\n",
          e_rdata, e_reg[0], e_reg[1], e_reg[2], e_reg[3], e_reg[4],
          e_reg[5], e_reg[6], e_reg[7], e_reg[8], e_flags);
        if (n != 11) $fatal(1, "Expected trace format/length mismatch at cycle %0d", cycles);
        @(negedge clk);
        rst_n = ~sw[40]; we = sw[39]; re = sw[38]; addr = sw[37:32]; wdata = sw[31:0];
        #4;
        checks++;
        if (rdata !== e_rdata) mismatch("rdata", rdata, e_rdata);
        @(posedge clk); #2;
        checks += 3;
        if (overflow_event !== e_flags[2]) mismatch("overflow_event", {31'd0, overflow_event}, {31'd0, e_flags[2]});
        if (compare_event !== e_flags[1]) mismatch("compare_event", {31'd0, compare_event}, {31'd0, e_flags[1]});
        if (irq !== e_flags[0]) mismatch("irq", {31'd0, irq}, {31'd0, e_flags[0]});
        cycles++;
      end
    end
    $fclose(sf); $fclose(ef);
    $display("SDF_RESULT %s cycles=%0d checks=%0d errors=%0d", errors == 0 ? "PASS" : "FAIL", cycles, checks, errors);
    if (errors != 0) $fatal(1, "SDF gate-level trace comparison failed");
    $finish;
  end
endmodule
