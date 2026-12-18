library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity id_ex_reg is
    port(
        clk           : in  std_logic;
        rst           : in  std_logic;
        hold          : in  std_logic;
        bubble        : in  std_logic;
        pc_in         : in  std_logic_vector(31 downto 0);
        instr_in      : in  std_logic_vector(31 downto 0);
        raw_instr_in  : in  std_logic_vector(31 downto 0);
        compressed_in : in  std_logic;
        rs1_data_in   : in  std_logic_vector(31 downto 0);
        rs2_data_in   : in  std_logic_vector(31 downto 0);
        fs1_data_in   : in  std_logic_vector(31 downto 0);
        fs2_data_in   : in  std_logic_vector(31 downto 0);
        fs3_data_in   : in  std_logic_vector(31 downto 0);
        valid_in      : in  std_logic;
        pc_out        : out std_logic_vector(31 downto 0);
        instr_out     : out std_logic_vector(31 downto 0);
        raw_instr_out : out std_logic_vector(31 downto 0);
        compressed_out: out std_logic;
        rs1_data_out  : out std_logic_vector(31 downto 0);
        rs2_data_out  : out std_logic_vector(31 downto 0);
        fs1_data_out  : out std_logic_vector(31 downto 0);
        fs2_data_out  : out std_logic_vector(31 downto 0);
        fs3_data_out  : out std_logic_vector(31 downto 0);
        valid_out     : out std_logic
    );
end entity id_ex_reg;

architecture rtl of id_ex_reg is
    signal pc_reg           : std_logic_vector(31 downto 0);
    signal instr_reg        : std_logic_vector(31 downto 0);
    signal raw_instr_reg    : std_logic_vector(31 downto 0);
    signal compressed_reg   : std_logic;
    signal rs1_data_reg     : std_logic_vector(31 downto 0);
    signal rs2_data_reg     : std_logic_vector(31 downto 0);
    signal fs1_data_reg     : std_logic_vector(31 downto 0);
    signal fs2_data_reg     : std_logic_vector(31 downto 0);
    signal fs3_data_reg     : std_logic_vector(31 downto 0);
    signal valid_reg        : std_logic;
begin
    pc_out            <= pc_reg;
    instr_out         <= instr_reg;
    raw_instr_out     <= raw_instr_reg;
    compressed_out    <= compressed_reg;
    rs1_data_out      <= rs1_data_reg;
    rs2_data_out      <= rs2_data_reg;
    fs1_data_out      <= fs1_data_reg;
    fs2_data_out      <= fs2_data_reg;
    fs3_data_out      <= fs3_data_reg;
    valid_out         <= valid_reg;

    process(clk, rst)
    begin
        if rst = '1' then
            pc_reg         <= (others => '0');
            instr_reg      <= (others => '0');
            raw_instr_reg  <= (others => '0');
            compressed_reg <= '0';
            rs1_data_reg   <= (others => '0');
            rs2_data_reg   <= (others => '0');
            fs1_data_reg   <= (others => '0');
            fs2_data_reg   <= (others => '0');
            fs3_data_reg   <= (others => '0');
            valid_reg      <= '0';
        elsif rising_edge(clk) then
            if hold = '1' then
                null;
            elsif bubble = '1' then
                pc_reg         <= (others => '0');
                instr_reg      <= (others => '0');
                raw_instr_reg  <= (others => '0');
                compressed_reg <= '0';
                rs1_data_reg   <= (others => '0');
                rs2_data_reg   <= (others => '0');
                fs1_data_reg   <= (others => '0');
                fs2_data_reg   <= (others => '0');
                fs3_data_reg   <= (others => '0');
                valid_reg      <= '0';
            else
                pc_reg         <= pc_in;
                instr_reg      <= instr_in;
                raw_instr_reg  <= raw_instr_in;
                compressed_reg <= compressed_in;
                rs1_data_reg   <= rs1_data_in;
                rs2_data_reg   <= rs2_data_in;
                fs1_data_reg   <= fs1_data_in;
                fs2_data_reg   <= fs2_data_in;
                fs3_data_reg   <= fs3_data_in;
                valid_reg      <= valid_in;
            end if;
        end if;
    end process;
end architecture rtl;
