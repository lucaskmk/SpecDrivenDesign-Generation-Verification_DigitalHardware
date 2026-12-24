library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity regfile is
    port(
        clk : in std_logic;
        rst : in std_logic;
        we : in std_logic;
        rs1_addr : in std_logic_vector(4 downto 0);
        rs2_addr : in std_logic_vector(4 downto 0);
        rd_addr : in std_logic_vector(4 downto 0);
        rd_data : in std_logic_vector(31 downto 0);
        rs1_data : out std_logic_vector(31 downto 0);
        rs2_data : out std_logic_vector(31 downto 0)
    );
end regfile;

architecture rtl of regfile is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t := (others => (others => '0'));
begin

    -- Synchronous write with asynchronous active-high reset.
    write_proc : process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if we = '1' and (not is_x(rd_addr)) and rd_addr /= "00000" then
                regs(to_integer(unsigned(rd_addr))) <= rd_data;
            end if;
        end if;
    end process write_proc;

    -- Asynchronous read port 1 (no write-first bypass, x0 reads zero).
    read1_proc : process(rst, rs1_addr, regs)
    begin
        rs1_data <= (others => '0');
        if rst = '0' and (not is_x(rs1_addr)) and rs1_addr /= "00000" then
            rs1_data <= regs(to_integer(unsigned(rs1_addr)));
        end if;
    end process read1_proc;

    -- Asynchronous read port 2 (no write-first bypass, x0 reads zero).
    read2_proc : process(rst, rs2_addr, regs)
    begin
        rs2_data <= (others => '0');
        if rst = '0' and (not is_x(rs2_addr)) and rs2_addr /= "00000" then
            rs2_data <= regs(to_integer(unsigned(rs2_addr)));
        end if;
    end process read2_proc;

end architecture rtl;
