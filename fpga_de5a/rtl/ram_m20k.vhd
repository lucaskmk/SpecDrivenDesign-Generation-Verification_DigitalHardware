-- Data RAM (64 KB, 16384 x 32-bit, Arria 10 M20K Single-Port with Byte Enables)
-- ENABLE_RUNTIME_MOD=YES (INSTANCE_NAME=RAM0) allows reading back CoreMark CRCs
-- and mailbox words directly over JTAG via `quartus_stp`.
library ieee;
use ieee.std_logic_1164.all;

library altera_mf;
use altera_mf.altera_mf_components.all;

entity ram_m20k is
    port (
        clk     : in  std_logic;
        addr    : in  std_logic_vector(13 downto 0);
        byteena : in  std_logic_vector(3 downto 0);
        wren    : in  std_logic;
        data    : in  std_logic_vector(31 downto 0);
        q       : out std_logic_vector(31 downto 0)
    );
end entity ram_m20k;

architecture rtl of ram_m20k is
begin
    u_ram : altsyncram
        generic map (
            byte_size                     => 8,
            clock_enable_input_a          => "BYPASS",
            clock_enable_output_a         => "BYPASS",
            intended_device_family        => "Arria 10",
            lpm_hint                      => "ENABLE_RUNTIME_MOD=YES,INSTANCE_NAME=RAM0",
            lpm_type                      => "altsyncram",
            numwords_a                    => 16384,
            operation_mode                => "SINGLE_PORT",
            outdata_aclr_a                => "NONE",
            outdata_reg_a                 => "UNREGISTERED",
            power_up_uninitialized        => "FALSE",
            ram_block_type                => "M20K",
            read_during_write_mode_port_a => "NEW_DATA_NO_NBE_READ",
            widthad_a                     => 14,
            width_a                       => 32,
            width_byteena_a               => 4
        )
        port map (
            address_a => addr,
            byteena_a => byteena,
            clock0    => clk,
            data_a    => data,
            wren_a    => wren,
            q_a       => q
        );
end architecture rtl;
