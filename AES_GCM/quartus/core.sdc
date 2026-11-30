create_clock -name clk -period 20.000 [get_ports clk]
derive_clock_uncertainty
# Core-only build: virtual interface pins; no board pinout or HPS wrapper.
set_false_path -from [get_ports rst]
set_input_delay -clock clk 2.0 [remove_from_collection [all_inputs] [get_ports {clk rst}]]
set_output_delay -clock clk 2.0 [all_outputs]
