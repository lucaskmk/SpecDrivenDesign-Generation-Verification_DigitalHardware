library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity pc_unit is
    port(
        clk : in std_logic;
        rst : in std_logic;
        is_jal : in std_logic;
        is_jalr : in std_logic;
        branch_taken : in std_logic;
        imm : in std_logic_vector(31 downto 0);
        jalr_sum : in std_logic_vector(31 downto 0);
        pc : out std_logic_vector(31 downto 0);
        pc_plus4 : out std_logic_vector(31 downto 0);
        pc_target : out std_logic_vector(31 downto 0)
    );
end pc_unit;

architecture rtl of pc_unit is
    signal pc_reg : unsigned(31 downto 0) := (others => '0');
    signal next_pc : unsigned(31 downto 0);
    signal plus4 : unsigned(31 downto 0);
    signal target : unsigned(31 downto 0);
begin

    -- Combinational address calculations, modulo 2^32
    plus4 <= pc_reg + to_unsigned(4, 32);
    target <= pc_reg + unsigned(imm);

    -- Next PC selection: JALR, then JAL, then taken branch, then sequential
    next_pc_select : process(all)
    begin
        next_pc <= plus4;
        if is_jalr = '1' then
            next_pc <= unsigned(jalr_sum(31 downto 1) & '0');
        elsif is_jal = '1' then
            next_pc <= target;
        elsif branch_taken = '1' then
            next_pc <= target;
        end if;
    end process next_pc_select;

    -- PC register with asynchronous active-high reset
    pc_register : process(clk, rst)
    begin
        if rst = '1' then
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            pc_reg <= next_pc;
        end if;
    end process pc_register;

    pc <= std_logic_vector(pc_reg);
    pc_plus4 <= std_logic_vector(plus4);
    pc_target <= std_logic_vector(target);

end architecture rtl;
