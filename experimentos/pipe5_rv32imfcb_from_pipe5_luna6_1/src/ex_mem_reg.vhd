library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity ex_mem_reg is
    port(
        clk                  : in  std_logic;
        rst                  : in  std_logic;
        bubble               : in  std_logic;
        valid_in             : in  std_logic;
        rd_addr_in           : in  std_logic_vector(4 downto 0);
        result_in            : in  std_logic_vector(31 downto 0);
        reg_write_in         : in  std_logic;
        fp_write_in          : in  std_logic;
        is_load_in           : in  std_logic;
        is_fp_load_in        : in  std_logic;
        mem_write_in         : in  std_logic;
        mem_width_in         : in  std_logic_vector(1 downto 0);
        funct3_in            : in  std_logic_vector(2 downto 0);
        mem_addr_in          : in  std_logic_vector(31 downto 0);
        store_data_in        : in  std_logic_vector(31 downto 0);
        fp_flags_in          : in  std_logic_vector(4 downto 0);
        fp_flags_valid_in    : in  std_logic;
        valid_out            : out std_logic;
        rd_addr_out          : out std_logic_vector(4 downto 0);
        result_out           : out std_logic_vector(31 downto 0);
        reg_write_out        : out std_logic;
        fp_write_out         : out std_logic;
        is_load_out          : out std_logic;
        is_fp_load_out       : out std_logic;
        mem_write_out        : out std_logic;
        mem_width_out        : out std_logic_vector(1 downto 0);
        funct3_out           : out std_logic_vector(2 downto 0);
        mem_addr_out         : out std_logic_vector(31 downto 0);
        store_data_out       : out std_logic_vector(31 downto 0);
        fp_flags_out         : out std_logic_vector(4 downto 0);
        fp_flags_valid_out   : out std_logic
    );
end entity ex_mem_reg;

architecture rtl of ex_mem_reg is
    signal valid_reg          : std_logic;
    signal rd_addr_reg        : std_logic_vector(4 downto 0);
    signal result_reg         : std_logic_vector(31 downto 0);
    signal reg_write_reg      : std_logic;
    signal fp_write_reg       : std_logic;
    signal is_load_reg        : std_logic;
    signal is_fp_load_reg     : std_logic;
    signal mem_write_reg      : std_logic;
    signal mem_width_reg      : std_logic_vector(1 downto 0);
    signal funct3_reg         : std_logic_vector(2 downto 0);
    signal mem_addr_reg       : std_logic_vector(31 downto 0);
    signal store_data_reg     : std_logic_vector(31 downto 0);
    signal fp_flags_reg       : std_logic_vector(4 downto 0);
    signal fp_flags_valid_reg : std_logic;
begin
    valid_out          <= valid_reg;
    rd_addr_out        <= rd_addr_reg;
    result_out         <= result_reg;
    reg_write_out      <= reg_write_reg;
    fp_write_out       <= fp_write_reg;
    is_load_out        <= is_load_reg;
    is_fp_load_out     <= is_fp_load_reg;
    mem_write_out      <= mem_write_reg;
    mem_width_out      <= mem_width_reg;
    funct3_out         <= funct3_reg;
    mem_addr_out       <= mem_addr_reg;
    store_data_out     <= store_data_reg;
    fp_flags_out       <= fp_flags_reg;
    fp_flags_valid_out <= fp_flags_valid_reg;

    process(clk, rst)
    begin
        if rst = '1' then
            valid_reg          <= '0';
            rd_addr_reg        <= (others => '0');
            result_reg         <= (others => '0');
            reg_write_reg      <= '0';
            fp_write_reg       <= '0';
            is_load_reg        <= '0';
            is_fp_load_reg     <= '0';
            mem_write_reg      <= '0';
            mem_width_reg      <= (others => '0');
            funct3_reg         <= (others => '0');
            mem_addr_reg       <= (others => '0');
            store_data_reg     <= (others => '0');
            fp_flags_reg       <= (others => '0');
            fp_flags_valid_reg <= '0';
        elsif rising_edge(clk) then
            if bubble = '0' and valid_in = '1' then
                valid_reg          <= '1';
                rd_addr_reg        <= rd_addr_in;
                result_reg         <= result_in;
                reg_write_reg      <= reg_write_in;
                fp_write_reg       <= fp_write_in;
                is_load_reg        <= is_load_in;
                is_fp_load_reg     <= is_fp_load_in;
                mem_write_reg      <= mem_write_in;
                mem_width_reg      <= mem_width_in;
                funct3_reg         <= funct3_in;
                mem_addr_reg       <= mem_addr_in;
                store_data_reg     <= store_data_in;
                fp_flags_reg       <= fp_flags_in;
                fp_flags_valid_reg <= fp_flags_valid_in;
            else
                valid_reg          <= '0';
                rd_addr_reg        <= (others => '0');
                result_reg         <= (others => '0');
                reg_write_reg      <= '0';
                fp_write_reg       <= '0';
                is_load_reg        <= '0';
                is_fp_load_reg     <= '0';
                mem_write_reg      <= '0';
                mem_width_reg      <= (others => '0');
                funct3_reg         <= (others => '0');
                mem_addr_reg       <= (others => '0');
                store_data_reg     <= (others => '0');
                fp_flags_reg       <= (others => '0');
                fp_flags_valid_reg <= '0';
            end if;
        end if;
    end process;
end architecture rtl;
