package require -exact qsys 16.1

create_system jtag_uart_sys
set_project_property DEVICE_FAMILY {Arria 10}
set_project_property DEVICE {10AX115N2F45E1SG}

add_instance clk_0 clock_source
set_instance_parameter_value clk_0 clockFrequency {50000000.0}
set_instance_parameter_value clk_0 clockFrequencyKnown {true}
set_instance_parameter_value clk_0 resetSynchronousEdges {DEASSERT}

add_instance jtag_uart_0 altera_avalon_jtag_uart
set_instance_parameter_value jtag_uart_0 allowMultipleConnections {false}
set_instance_parameter_value jtag_uart_0 hubInstanceID {0}
set_instance_parameter_value jtag_uart_0 readBufferDepth {64}
set_instance_parameter_value jtag_uart_0 readIRQThreshold {8}
set_instance_parameter_value jtag_uart_0 useRegistersForReadBuffer {false}
set_instance_parameter_value jtag_uart_0 useRegistersForWriteBuffer {false}
set_instance_parameter_value jtag_uart_0 writeBufferDepth {64}
set_instance_parameter_value jtag_uart_0 writeIRQThreshold {8}

add_connection clk_0.clk jtag_uart_0.clk
add_connection clk_0.clk_reset jtag_uart_0.reset

add_interface clk clock sink
set_interface_property clk EXPORT_OF clk_0.clk_in
add_interface reset reset sink
set_interface_property reset EXPORT_OF clk_0.clk_in_reset
add_interface uart avalon slave
set_interface_property uart EXPORT_OF jtag_uart_0.avalon_jtag_slave
add_interface irq interrupt sender
set_interface_property irq EXPORT_OF jtag_uart_0.irq

save_system jtag_uart_sys.qsys
