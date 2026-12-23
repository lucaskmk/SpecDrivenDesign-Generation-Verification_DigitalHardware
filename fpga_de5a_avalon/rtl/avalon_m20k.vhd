-- On-chip M20K memory wrappers for DE5a-Net Avalon-MM SoC.
-- Shares "program_rom.mif" for ROM_I / ROM_D (updatable via `quartus_cdb --update_mif`)
-- and exposes RAM0 with ENABLE_RUNTIME_MOD=YES for JTAG mailbox verification.
library ieee;
use ieee.std_logic_1164.all;

library altera_mf;
use altera_mf.altera_mf_components.all;

entity avalon_rom_d is
    generic (
        INIT_FILE : string := "program_rom.mif"
    );
    port (
        clk  : in  std_logic;
        addr : in  std_logic_vector(13 downto 0);
        q    : out std_logic_vector(31 downto 0)
    );
end entity avalon_rom_d;

architecture rtl of avalon_rom_d is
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

library ieee;
use ieee.std_logic_1164.all;

library altera_mf;
use altera_mf.altera_mf_components.all;

entity avalon_rom_i is
    generic (
        INIT_FILE : string := "program_rom.mif"
    );
    port (
        clk      : in  std_logic;
        addr     : in  std_logic_vector(13 downto 0);
        wr_dummy : in  std_logic;
        q        : out std_logic_vector(31 downto 0)
    );
end entity avalon_rom_i;

architecture rtl of avalon_rom_i is
    constant ZERO32 : std_logic_vector(31 downto 0) := (others => '0');
begin
    u_rom : altsyncram
        generic map (
            clock_enable_input_a          => "BYPASS",
            clock_enable_output_a         => "BYPASS",
            init_file                     => INIT_FILE,
            intended_device_family        => "Arria 10",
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
            width_byteena_a               => 1
        )
        port map (
            address_a => addr,
            clock0    => clk,
            data_a    => ZERO32,
            wren_a    => wr_dummy,
            q_a       => q
        );
end architecture rtl;

library ieee;
use ieee.std_logic_1164.all;

library altera_mf;
use altera_mf.altera_mf_components.all;

entity avalon_ram is
    port (
        clk     : in  std_logic;
        addr    : in  std_logic_vector(13 downto 0);
        byteena : in  std_logic_vector(3 downto 0);
        wren    : in  std_logic;
        data    : in  std_logic_vector(31 downto 0);
        q       : out std_logic_vector(31 downto 0)
    );
end entity avalon_ram;

architecture rtl of avalon_ram is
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
