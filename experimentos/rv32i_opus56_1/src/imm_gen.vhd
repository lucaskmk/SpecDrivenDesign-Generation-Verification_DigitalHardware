library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity imm_gen is
    port(
        instr : in std_logic_vector(31 downto 0);
        imm_sel : in std_logic_vector(2 downto 0);
        imm : out std_logic_vector(31 downto 0)
    );
end imm_gen;

architecture rtl of imm_gen is
    -- Raw immediate fields before sign extension
    signal raw_i : std_logic_vector(11 downto 0);
    signal raw_s : std_logic_vector(11 downto 0);
    signal raw_b : std_logic_vector(12 downto 0);
    signal raw_j : std_logic_vector(20 downto 0);
begin
    raw_i <= instr(31 downto 20);
    raw_s <= instr(31 downto 25) & instr(11 downto 7);
    raw_b <= instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
    raw_j <= instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';

    -- Format selection; reserved selectors produce zero
    process(all)
    begin
        imm <= (others => '0');
        case imm_sel is
            when "000" =>
                imm <= std_logic_vector(resize(signed(raw_i), 32));
            when "001" =>
                imm <= std_logic_vector(resize(signed(raw_s), 32));
            when "010" =>
                imm <= std_logic_vector(resize(signed(raw_b), 32));
            when "011" =>
                imm <= instr(31 downto 12) & x"000";
            when "100" =>
                imm <= std_logic_vector(resize(signed(raw_j), 32));
            when others =>
                imm <= (others => '0');
        end case;
    end process;
end rtl;
