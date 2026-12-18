library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity mem_wb_reg is
    port(
        clk               : in  std_logic;
        rst               : in  std_logic;
        valid_in          : in  std_logic;
        rd_addr_in        : in  std_logic_vector(4 downto 0);
        reg_write_in      : in  std_logic;
        fp_write_in       : in  std_logic;
        write_data_in     : in  std_logic_vector(31 downto 0);
        fp_flags_in       : in  std_logic_vector(4 downto 0);
        fp_flags_valid_in : in  std_logic;
        valid_out         : out std_logic;
        rd_addr_out       : out std_logic_vector(4 downto 0);
        reg_write_out     : out std_logic;
        fp_write_out      : out std_logic;
        write_data_out    : out std_logic_vector(31 downto 0);
        fp_flags_out      : out std_logic_vector(4 downto 0);
        fp_flags_valid_out: out std_logic
    );
end entity mem_wb_reg;

architecture rtl of mem_wb_reg is
    signal valid_reg          : std_logic := '0';
    signal rd_addr_reg        : std_logic_vector(4 downto 0) := (others => '0');
    signal reg_write_reg      : std_logic := '0';
    signal fp_write_reg       : std_logic := '0';
    signal write_data_reg     : std_logic_vector(31 downto 0) := (others => '0');
    signal fp_flags_reg       : std_logic_vector(4 downto 0) := (others => '0');
    signal fp_flags_valid_reg : std_logic := '0';
begin
    process(clk, rst)
    begin
        if rst = '1' then
            valid_reg           <= '0';
            rd_addr_reg         <= (others => '0');
            reg_write_reg       <= '0';
            fp_write_reg        <= '0';
            write_data_reg      <= (others => '0');
            fp_flags_reg        <= (others => '0');
            fp_flags_valid_reg  <= '0';
        elsif rising_edge(clk) then
            valid_reg           <= valid_in;
            rd_addr_reg         <= rd_addr_in;
            reg_write_reg       <= reg_write_in and valid_in;
            fp_write_reg        <= fp_write_in and valid_in;
            write_data_reg      <= write_data_in;
            fp_flags_reg        <= fp_flags_in;
            fp_flags_valid_reg  <= fp_flags_valid_in and valid_in;
        end if;
    end process;

    valid_out          <= valid_reg;
    rd_addr_out        <= rd_addr_reg;
    reg_write_out      <= reg_write_reg;
    fp_write_out       <= fp_write_reg;
    write_data_out     <= write_data_reg;
    fp_flags_out       <= fp_flags_reg;
    fp_flags_valid_out <= fp_flags_valid_reg;
end architecture rtl;
