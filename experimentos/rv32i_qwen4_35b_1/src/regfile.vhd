library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity regfile is
    port(
        clk : in std_logic;
        rst : in std_logic;
        rs1_addr : in std_logic_vector(4 downto 0);
        rs2_addr : in std_logic_vector(4 downto 0);
        rs1_data : out std_logic_vector(31 downto 0);
        rs2_data : out std_logic_vector(31 downto 0);
        rd_addr : in std_logic_vector(4 downto 0);
        rd_data : in std_logic_vector(31 downto 0);
        rd_write : in std_logic
    );
end regfile;

architecture rtl of regfile is

    -- 32 architectural registers of 32 bits each (x0 .. x31).
    type reg_array is array (0 to 31) of std_logic_vector(31 downto 0);

    -- Storage elements. They are physically cleared by the asynchronous reset,
    -- so the all-zero state observed while rst='1' is stored, not masked.
    signal regs : reg_array := (others => (others => '0'));

begin

    ---------------------------------------------------------------------------
    -- Write path
    --   * Synchronous, single-phase: commits only on a rising edge of clk.
    --   * Suppressed while rst='1' (the edge is discarded entirely).
    --   * rd_write is a level enable sampled at the edge, not a pulse: N
    --     consecutive edges with rd_write='1' commit N writes, each one using
    --     the rd_data value present at that specific edge.
    --   * The write target is decoded from rd_addr *inside* the edge-sensitive
    --     process, with a local variable. No intermediate signal is used, so
    --     the target can never lag the address by a delta cycle: the register
    --     written is always the one selected by rd_addr at the committing edge.
    --   * Writes whose rd_addr is 00000 are ignored: x0 has no writable
    --     storage and is hardwired to zero.
    ---------------------------------------------------------------------------
    process(clk, rst)
        variable target : integer range 0 to 31;
    begin
        if rst = '1' then
            -- Asynchronous, destructive clear of the storage array itself.
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            target := to_integer(unsigned(rd_addr));
            if rd_write = '1' and target /= 0 then
                regs(target) <= rd_data;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- Read ports
    --   * Two independent, asynchronous, zero-latency ports; no priority and
    --     no arbitration between them.
    --   * Address 00000 always returns 0x00000000.
    --   * No forward path from rd_data to any read output (no bypass): the
    --     pre-edge value is what the ports expose until the edge commits.
    ---------------------------------------------------------------------------
    rs1_data <= (others => '0') when rs1_addr = "00000"
                else regs(to_integer(unsigned(rs1_addr)));

    rs2_data <= (others => '0') when rs2_addr = "00000"
                else regs(to_integer(unsigned(rs2_addr)));

end rtl;
