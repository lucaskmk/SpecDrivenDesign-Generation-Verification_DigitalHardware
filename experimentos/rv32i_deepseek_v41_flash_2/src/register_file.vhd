library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity register_file is
    port(
        clk : in std_logic;
        rst : in std_logic;
        rs1_addr : in std_logic_vector(4 downto 0);
        rs2_addr : in std_logic_vector(4 downto 0);
        rd_addr : in std_logic_vector(4 downto 0);
        rd_data : in std_logic_vector(31 downto 0);
        we : in std_logic;
        rs1_data : out std_logic_vector(31 downto 0);
        rs2_data : out std_logic_vector(31 downto 0)
    );
end register_file;

architecture rtl of register_file is

    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t := (others => (others => '0'));

begin

    -- Write port: synchronous write, asynchronous active-high reset.
    -- Reset clears all 32 registers immediately and suppresses any write.
    process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if we = '1' and rd_addr /= "00000" then
                regs(to_integer(unsigned(rd_addr))) <= rd_data;
            end if;
        end if;
    end process;

    -- Read ports: purely combinational, x0 hardwired to zero,
    -- asynchronous reset forces both read outputs to zero.
    process(all)
    begin
        if rst = '1' then
            rs1_data <= (others => '0');
            rs2_data <= (others => '0');
        else
            if rs1_addr = "00000" then
                rs1_data <= (others => '0');
            else
                rs1_data <= regs(to_integer(unsigned(rs1_addr)));
            end if;

            if rs2_addr = "00000" then
                rs2_data <= (others => '0');
            else
                rs2_data <= regs(to_integer(unsigned(rs2_addr)));
            end if;
        end if;
    end process;

end rtl;
