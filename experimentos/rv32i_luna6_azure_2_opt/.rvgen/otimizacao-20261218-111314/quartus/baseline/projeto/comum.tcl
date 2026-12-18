set_global_assignment -name FAMILY "Cyclone V"
set_global_assignment -name DEVICE 5CEBA4F23C7
set_global_assignment -name TOP_LEVEL_ENTITY cpu
set_global_assignment -name PROJECT_OUTPUT_DIRECTORY output_files
set_global_assignment -name MIN_CORE_JUNCTION_TEMP 0
set_global_assignment -name MAX_CORE_JUNCTION_TEMP 85
set_global_assignment -name VHDL_INPUT_VERSION VHDL_2008
set_global_assignment -name VHDL_SHOW_LMF_MAPPING_MESSAGES OFF
set_global_assignment -name NUM_PARALLEL_PROCESSORS 4
set_global_assignment -name VHDL_FILE src/alu_branch_unit.vhd
set_global_assignment -name VHDL_FILE src/cpu.vhd
set_global_assignment -name VHDL_FILE src/immediate_generator.vhd
set_global_assignment -name VHDL_FILE src/register_file.vhd
set_global_assignment -name SDC_FILE rv32i_luna6_azure_2_opt.sdc
