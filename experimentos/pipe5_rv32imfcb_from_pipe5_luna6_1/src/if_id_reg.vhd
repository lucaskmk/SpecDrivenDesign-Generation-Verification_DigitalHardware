library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity if_id_reg is
    port(
        clk          : in  std_logic;
        rst          : in  std_logic;
        enable       : in  std_logic;
        flush        : in  std_logic;
        pc_in        : in  std_logic_vector(31 downto 0);
        instr_in     : in  std_logic_vector(31 downto 0);
        raw_instr_in : in  std_logic_vector(31 downto 0);
        compressed_in: in  std_logic;
        pc_out       : out std_logic_vector(31 downto 0);
        instr_out    : out std_logic_vector(31 downto 0);
        raw_instr_out: out std_logic_vector(31 downto 0);
        compressed_out : out std_logic;
        valid_out    : out std_logic
    );
end entity if_id_reg;

architecture rtl of if_id_reg is
    signal pc_reg         : std_logic_vector(31 downto 0);
    signal instr_reg      : std_logic_vector(31 downto 0);
    signal raw_instr_reg  : std_logic_vector(31 downto 0);
    signal compressed_reg : std_logic;
    signal valid_reg      : std_logic;
begin
    pc_out         <= pc_reg;
    instr_out      <= instr_reg;
    raw_instr_out  <= raw_instr_reg;
    compressed_out <= compressed_reg;
    valid_out      <= valid_reg;

    process(clk, rst)
    begin
        if rst = '1' then
            pc_reg         <= (others => '0');
            instr_reg      <= x"00000013";
            raw_instr_reg  <= (others => '0');
            compressed_reg <= '0';
            valid_reg      <= '0';
        elsif rising_edge(clk) then
            if flush = '1' then
                pc_reg         <= (others => '0');
                instr_reg      <= x"00000013";
                raw_instr_reg  <= (others => '0');
                compressed_reg <= '0';
                valid_reg      <= '0';
            elsif enable = '1' then
                pc_reg         <= pc_in;
                instr_reg      <= instr_in;
                raw_instr_reg  <= raw_instr_in;
                compressed_reg <= compressed_in;
                valid_reg      <= '1';
            end if;
        end if;
    end process;
end architecture rtl;
