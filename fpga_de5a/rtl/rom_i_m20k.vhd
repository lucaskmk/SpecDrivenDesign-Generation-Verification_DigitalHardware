-- Instruction ROM (64 KB, 16384 x 32-bit, Arria 10 M20K True Dual-Port)
-- Port A reads word(k), Port B reads word(k+1) to support RV32C/Zca/Zcf
-- 16-bit and unaligned 32-bit instruction fetches natively.
-- Initialized from "program_rom.mif" and updatable via `quartus_cdb --update_mif`.
library ieee;
use ieee.std_logic_1164.all;

library altera_mf;
use altera_mf.altera_mf_components.all;

entity rom_i_m20k is
    generic (
        INIT_FILE : string := "program_rom.mif"
    );
    port (
        clk      : in  std_logic;
        addr_a   : in  std_logic_vector(13 downto 0);
        addr_b   : in  std_logic_vector(13 downto 0);
        wr_dummy : in  std_logic; -- tied to ISSP source(1)='0' to prevent synthesis pruning
        q_a      : out std_logic_vector(31 downto 0);
        q_b      : out std_logic_vector(31 downto 0)
    );
end entity rom_i_m20k;

architecture rtl of rom_i_m20k is
    constant ZERO32 : std_logic_vector(31 downto 0) := (others => '0');
begin
    u_rom : altsyncram
        generic map (
            address_reg_b                      => "CLOCK0",
            clock_enable_input_a               => "BYPASS",
            clock_enable_input_b               => "BYPASS",
            clock_enable_output_a              => "BYPASS",
            clock_enable_output_b              => "BYPASS",
            indata_reg_b                       => "CLOCK0",
            init_file                          => INIT_FILE,
            intended_device_family             => "Arria 10",
            lpm_type                           => "altsyncram",
            numwords_a                         => 16384,
            numwords_b                         => 16384,
            operation_mode                     => "BIDIR_DUAL_PORT",
            outdata_aclr_a                     => "NONE",
            outdata_aclr_b                     => "NONE",
            outdata_reg_a                      => "UNREGISTERED",
            outdata_reg_b                      => "UNREGISTERED",
            power_up_uninitialized             => "FALSE",
            ram_block_type                     => "M20K",
            read_during_write_mode_mixed_ports => "DONT_CARE",
            read_during_write_mode_port_a      => "NEW_DATA_NO_NBE_READ",
            read_during_write_mode_port_b      => "NEW_DATA_NO_NBE_READ",
            widthad_a                          => 14,
            widthad_b                          => 14,
            width_a                            => 32,
            width_b                            => 32,
            width_byteena_a                    => 1,
            width_byteena_b                    => 1,
            wrcontrol_wraddress_reg_b          => "CLOCK0"
        )
        port map (
            address_a => addr_a,
            address_b => addr_b,
            clock0    => clk,
            data_a    => ZERO32,
            data_b    => ZERO32,
            wren_a    => wr_dummy,
            wren_b    => '0',
            q_a       => q_a,
            q_b       => q_b
        );
end architecture rtl;
