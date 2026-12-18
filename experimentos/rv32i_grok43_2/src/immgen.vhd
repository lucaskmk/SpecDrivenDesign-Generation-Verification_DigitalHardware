library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity immgen is
    port(
        instr : in std_logic_vector(31 downto 0);
        imm_type : in std_logic_vector(2 downto 0);
        imm : out std_logic_vector(31 downto 0)
    );
end immgen;

architecture rtl of immgen is
begin
    process(instr, imm_type)
        variable imm_i : std_logic_vector(31 downto 0);
        variable imm_s : std_logic_vector(31 downto 0);
        variable imm_b : std_logic_vector(31 downto 0);
        variable imm_u : std_logic_vector(31 downto 0);
        variable imm_j : std_logic_vector(31 downto 0);
    begin
        imm_i := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(instr(31 downto 25) & instr(11 downto 7)), 32));
        imm_b := std_logic_vector(resize(signed(instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0'), 32));
        imm_u := instr(31 downto 12) & x"000";
        imm_j := std_logic_vector(resize(signed(instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0'), 32));

        case imm_type is
            when "000" => imm <= imm_i;
            when "001" => imm <= imm_s;
            when "010" => imm <= imm_b;
            when "011" => imm <= imm_u;
            when "100" => imm <= imm_j;
            when others => imm <= (others => '0');
        end case;
    end process;
end rtl;
