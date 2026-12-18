library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_reg_file is
    port(
        clk          : in  std_logic;
        rst          : in  std_logic;
        fs1_addr     : in  std_logic_vector(4 downto 0);
        fs2_addr     : in  std_logic_vector(4 downto 0);
        fs3_addr     : in  std_logic_vector(4 downto 0);
        fd_addr      : in  std_logic_vector(4 downto 0);
        fd_data      : in  std_logic_vector(31 downto 0);
        fp_reg_write : in  std_logic;
        fs1_data     : out std_logic_vector(31 downto 0);
        fs2_data     : out std_logic_vector(31 downto 0);
        fs3_data     : out std_logic_vector(31 downto 0)
    );
end fp_reg_file;

architecture rtl of fp_reg_file is
    type fp_reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : fp_reg_array_t := (others => (others => '0'));
begin
    -- Synchronous write with asynchronous active-high reset; f0 is writable
    process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if fp_reg_write = '1' then
                regs(to_integer(unsigned(fd_addr))) <= fd_data;
            end if;
        end if;
    end process;

    -- Combinational triple read ports with write-to-read bypass and reset priority
    process(rst, fs1_addr, fs2_addr, fs3_addr, fd_addr, fd_data, fp_reg_write, regs)
    begin
        if rst = '1' then
            fs1_data <= (others => '0');
            fs2_data <= (others => '0');
            fs3_data <= (others => '0');
        else
            if fp_reg_write = '1' and fs1_addr = fd_addr then
                fs1_data <= fd_data;
            else
                fs1_data <= regs(to_integer(unsigned(fs1_addr)));
            end if;

            if fp_reg_write = '1' and fs2_addr = fd_addr then
                fs2_data <= fd_data;
            else
                fs2_data <= regs(to_integer(unsigned(fs2_addr)));
            end if;

            if fp_reg_write = '1' and fs3_addr = fd_addr then
                fs3_data <= fd_data;
            else
                fs3_data <= regs(to_integer(unsigned(fs3_addr)));
            end if;
        end if;
    end process;
end rtl;
