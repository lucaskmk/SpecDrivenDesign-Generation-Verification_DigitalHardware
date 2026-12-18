library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity pc_unit is
    port(
        clk : in std_logic;
        rst : in std_logic;
        imm : in std_logic_vector(31 downto 0);
        is_jal : in std_logic;
        is_jalr : in std_logic;
        branch_taken : in std_logic;
        jalr_target : in std_logic_vector(31 downto 0);
        pc : out std_logic_vector(31 downto 0);
        pc_plus4 : out std_logic_vector(31 downto 0)
    );
end pc_unit;

architecture rtl of pc_unit is
    signal pc_reg : unsigned(31 downto 0) := (others => '0');
    signal plus4 : unsigned(31 downto 0);
    signal next_pc : unsigned(31 downto 0);
begin
    plus4 <= pc_reg + to_unsigned(4, 32);

    process(pc_reg, plus4, imm, is_jal, is_jalr, branch_taken, jalr_target)
    begin
        if is_jalr = '1' then
            next_pc <= unsigned(jalr_target);
        elsif is_jal = '1' then
            next_pc <= pc_reg + unsigned(imm);
        elsif branch_taken = '1' then
            next_pc <= pc_reg + unsigned(imm);
        else
            next_pc <= plus4;
        end if;
    end process;

    process(clk, rst)
    begin
        if rst = '1' then
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            pc_reg <= next_pc;
        end if;
    end process;

    pc <= std_logic_vector(pc_reg);
    pc_plus4 <= std_logic_vector(plus4);
end rtl;
