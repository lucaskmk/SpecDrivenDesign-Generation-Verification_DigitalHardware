create_clock -name clk_50 -period 20.000 [get_ports {CLK_50_B3D}]
create_generated_clock -name clk_cpu -source [get_ports {CLK_50_B3D}] -divide_by 8 [get_registers {clk_cpu}]
derive_clock_uncertainty

set_false_path -from [get_ports {CPU_RESET_n}]
set_false_path -to [get_ports {LED[*] LED_BRACKET[*] HEX0_D[*] HEX0_DP HEX1_D[*] HEX1_DP}]
