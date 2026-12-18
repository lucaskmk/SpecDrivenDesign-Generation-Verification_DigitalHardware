-- ---------------------------------------------------------------------------
-- regfile : architectural register file for the RV32IMB_Zicond single-cycle CPU
--
-- 32 x 32-bit registers x0..x31.
--   * Two asynchronous read ports (rs1_addr, rs2_addr).
--   * One synchronous write port (rd_addr, rd_write, rd_data) committed on the
--     rising edge of clk.
--   * x0 is hardwired to zero: writes to address "00000" are discarded and any
--     read of address "00000" returns x"00000000" in every operating mode.
--   * rst is active high and asynchronous: while rst = '1' the whole file is
--     held at zero and both read ports are forced to zero combinationally, so
--     no clock edge is required to observe the reset state. Writes presented
--     during reset are ineffective and do not persist after rst deasserts.
--   * No read-during-write bypass: a read evaluated before the committing edge
--     returns the pre-write value.
-- ---------------------------------------------------------------------------

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity regfile is
    port(
        clk       : in  std_logic;
        rst       : in  std_logic;
        rs1_addr  : in  std_logic_vector(4 downto 0);
        rs2_addr  : in  std_logic_vector(4 downto 0);
        rd_addr   : in  std_logic_vector(4 downto 0);
        rd_write  : in  std_logic;
        rd_data   : in  std_logic_vector(31 downto 0);
        rs1_data  : out std_logic_vector(31 downto 0);
        rs2_data  : out std_logic_vector(31 downto 0)
    );
end regfile;

architecture rtl of regfile is

    -- 32 architectural registers, x0 .. x31
    type reg_array is array (0 to 31) of std_logic_vector(31 downto 0);

    signal regs : reg_array := (others => (others => '0'));

begin

    -- Asynchronous read ports.
    -- Address "00000" (x0) always reads as zero, and reset forces both ports
    -- to zero combinationally, independent of clk and of the address inputs.
    rs1_data <= (others => '0') when (rst = '1' or rs1_addr = "00000")
                else regs(to_integer(unsigned(rs1_addr)));

    rs2_data <= (others => '0') when (rst = '1' or rs2_addr = "00000")
                else regs(to_integer(unsigned(rs2_addr)));

    -- Storage: asynchronous clear on rst, synchronous single-port write on the
    -- rising edge of clk. A write commits only when rd_write = '1' and the
    -- target register is not x0. rd_data is transferred verbatim (no masking
    -- or extension). to_integer() maps an unresolved address to index 0, which
    -- is then rejected, so a floating rd_addr can never corrupt x0.
    process(clk, rst)
        variable wr_idx : integer range 0 to 31;
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if rd_write = '1' then
                wr_idx := to_integer(unsigned(rd_addr));
                if wr_idx /= 0 then
                    regs(wr_idx) <= rd_data;
                end if;
            end if;
        end if;
    end process;

end architecture rtl;
