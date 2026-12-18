-- Data-side ROM (64 KB, 16384 x 32-bit, Arria 10 M20K Single-Port ROM)
-- Serves .rodata reads and .data LMA copy during crt0_fpga.S boot.
-- Shares the exact same "program_rom.mif" as ROM_I so `quartus_cdb --update_mif`
-- updates both instruction and constant data in a single command.
library ieee;
use ieee.std_logic_1164.all;

library altera_mf;
use altera_mf.altera_mf_components.all;

entity rom_d_m20k is
    generic (
        INIT_FILE : string := "program_rom.mif"
    );
    port (
        clk  : in  std_logic;
        addr : in  std_logic_vector(13 downto 0);
        q    : out std_logic_vector(31 downto 0)
    );
end entity rom_d_m20k;

architecture rtl of rom_d_m20k is
begin
    u_rom : altsyncram
        generic map (
            clock_enable_input_a   => "BYPASS",
            clock_enable_output_a  => "BYPASS",
            init_file              => INIT_FILE,
            intended_device_family => "Arria 10",
            lpm_hint               => "ENABLE_RUNTIME_MOD=YES,INSTANCE_NAME=ROMD",
            lpm_type               => "altsyncram",
            numwords_a             => 16384,
            operation_mode         => "ROM",
            outdata_aclr_a         => "NONE",
            outdata_reg_a          => "UNREGISTERED",
            ram_block_type         => "M20K",
            widthad_a              => 14,
            width_a                => 32,
            width_byteena_a        => 1
        )
        port map (
            address_a => addr,
            clock0    => clk,
            q_a       => q
        );
end architecture rtl;
