-- In-System Sources and Probes (ISSP) wrapper for remote JTAG control & telemetry.
-- Source(0): jtag_rst (active high, initial value '0')
-- Source(1): rom_wr_dummy (always '0', prevents ROM_I pruning)
-- Probe(127:0): status_word & tohost & last_pc & hw_cycles_lo
library ieee;
use ieee.std_logic_1164.all;

library altera_mf;
use altera_mf.altera_mf_components.all;

entity issp_ctrl is
    port (
        probe  : in  std_logic_vector(127 downto 0);
        source : out std_logic_vector(3 downto 0)
    );
end entity issp_ctrl;

architecture rtl of issp_ctrl is
begin
    u_issp : altsource_probe
        generic map (
            enable_metastability    => "NO",
            instance_id             => "CTRL",
            probe_width             => 128,
            sld_auto_instance_index => "YES",
            sld_instance_index      => 0,
            source_initial_value    => "0",
            source_width            => 4
        )
        port map (
            probe  => probe,
            source => source
        );
end architecture rtl;
