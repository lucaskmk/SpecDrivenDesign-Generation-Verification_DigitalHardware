library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fetch_unit is
    port(
        clk : in std_logic;
        rst : in std_logic;
        stall : in std_logic;
        redirect : in std_logic;
        redirect_pc : in std_logic_vector(31 downto 0);
        instr_data : in std_logic_vector(31 downto 0);
        instr_addr : out std_logic_vector(31 downto 0);
        id_valid : out std_logic;
        id_pc : out std_logic_vector(31 downto 0);
        id_raw : out std_logic_vector(31 downto 0)
    );
end fetch_unit;

architecture rtl of fetch_unit is
    signal pc_reg : std_logic_vector(31 downto 0) := (others => '0');
    signal valid_reg : std_logic := '0';
    signal id_pc_reg : std_logic_vector(31 downto 0) := (others => '0');
    signal id_raw_reg : std_logic_vector(31 downto 0) := (others => '0');
    signal next_seq_pc : std_logic_vector(31 downto 0);
begin

    -- Sequential next PC: +4 for 32-bit instructions, +2 for compressed ones
    next_seq_pc <= std_logic_vector(unsigned(pc_reg) + 4) when instr_data(1 downto 0) = "11"
                   else std_logic_vector(unsigned(pc_reg) + 2);

    -- PC and IF/ID register; redirect has priority over stall
    process(clk, rst)
    begin
        if rst = '1' then
            pc_reg <= (others => '0');
            valid_reg <= '0';
            id_pc_reg <= (others => '0');
            id_raw_reg <= (others => '0');
        elsif rising_edge(clk) then
            if redirect = '1' then
                pc_reg <= redirect_pc(31 downto 1) & '0';
                valid_reg <= '0';
            elsif stall = '0' then
                pc_reg <= next_seq_pc;
                valid_reg <= '1';
                id_pc_reg <= pc_reg;
                id_raw_reg <= instr_data;
            end if;
        end if;
    end process;

    instr_addr <= pc_reg;
    id_valid <= valid_reg;
    id_pc <= id_pc_reg;
    id_raw <= id_raw_reg;

end rtl;
