# Provisional block-level timing constraints for the WIDTH=32 SKY130A run.
# 100 ns clock and 5 ns external IO budgets are explicit assumptions, not system sign-off.
create_clock -name core_clk -period 100.000 [get_ports clk]
set_clock_uncertainty 1.000 [get_clocks core_clk]
set_clock_transition 0.100 [get_clocks core_clk]

set_input_delay 5.000 -clock core_clk [get_ports {rst_n we re addr[*] wdata[*]}]
set_input_transition 0.100 [get_ports {rst_n we re addr[*] wdata[*]}]

set_output_delay 5.000 -clock core_clk [get_ports {rdata[*] overflow_event compare_event irq}]
set_load 0.005 [get_ports {rdata[*] overflow_event compare_event irq}]

# Limit fanout so heavily loaded select and enable nets get buffered.
set_max_fanout 8 [current_design]
