library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity ex_mem_reg is
    port(
        clk           : in  std_logic;
        rst           : in  std_logic;
        bubble        : in  std_logic;
        valid_in      : in  std_logic;
        rd_addr_in    : in  std_logic_vector(4 downto 0);
        result_in     : in  std_logic_vector(31 downto 0);
        reg_write_in  : in  std_logic;
        is_load_in    : in  std_logic;
        mem_write_in  : in  std_logic;
        mem_width_in  : in  std_logic_vector(1 downto 0);
        mem_addr_in   : in  std_logic_vector(31 downto 0);
        store_data_in : in  std_logic_vector(31 downto 0);
        valid_out     : out std_logic;
        rd_addr_out   : out std_logic_vector(4 downto 0);
        result_out    : out std_logic_vector(31 downto 0);
        reg_write_out : out std_logic;
        is_load_out   : out std_logic;
        mem_write_out : out std_logic;
        mem_width_out : out std_logic_vector(1 downto 0);
        mem_addr_out  : out std_logic_vector(31 downto 0);
        store_data_out: out std_logic_vector(31 downto 0)
    );
end entity ex_mem_reg;

architecture rtl of ex_mem_reg is
begin
    process(clk, rst)
    begin
        if rst = '1' then
            valid_out      <= '0';
            rd_addr_out    <= (others => '0');
            result_out     <= (others => '0');
            reg_write_out  <= '0';
            is_load_out    <= '0';
            mem_write_out  <= '0';
            mem_width_out  <= (others => '0');
            mem_addr_out   <= (others => '0');
            store_data_out <= (others => '0');
        elsif rising_edge(clk) then
            if bubble = '1' or valid_in = '0' then
                valid_out      <= '0';
                rd_addr_out    <= (others => '0');
                result_out     <= (others => '0');
                reg_write_out  <= '0';
                is_load_out    <= '0';
                mem_write_out  <= '0';
                mem_width_out  <= (others => '0');
                mem_addr_out   <= (others => '0');
                store_data_out <= (others => '0');
            else
                valid_out      <= '1';
                rd_addr_out    <= rd_addr_in;
                result_out     <= result_in;
                reg_write_out  <= reg_write_in;
                is_load_out    <= is_load_in;
                mem_write_out  <= mem_write_in;
                mem_width_out  <= mem_width_in;
                mem_addr_out   <= mem_addr_in;
                store_data_out <= store_data_in;
            end if;
        end if;
    end process;
end architecture rtl;
