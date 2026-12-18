library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity immgen is
    port(
        instr    : in  std_logic_vector(31 downto 0);
        imm_type : in  std_logic_vector(2 downto 0);
        imm      : out std_logic_vector(31 downto 0)
    );
end immgen;

architecture rtl of immgen is
begin
    process(all)
    begin
        case imm_type is
            when "000" => -- I
                imm <= std_logic_vector(resize(signed(instr(31 downto 20)), 32));
            when "001" => -- S
                imm <= std_logic_vector(resize(signed(instr(31 downto 25) & instr(11 downto 7)), 32));
            when "010" => -- B
                imm <= std_logic_vector(resize(signed(instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0'), 32));
            when "011" => -- U
                imm <= instr(31 downto 12) & x"000";
            when "100" => -- J
                imm <= std_logic_vector(resize(signed(instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0'), 32));
            when others =>
                imm <= (others => '0');
        end case;
    end process;
end rtl;
