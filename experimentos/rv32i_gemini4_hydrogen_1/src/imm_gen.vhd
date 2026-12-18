library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity imm_gen is
    port(
        instr : in  std_logic_vector(31 downto 0);
        imm_i : out std_logic_vector(31 downto 0);
        imm_s : out std_logic_vector(31 downto 0);
        imm_b : out std_logic_vector(31 downto 0);
        imm_u : out std_logic_vector(31 downto 0);
        imm_j : out std_logic_vector(31 downto 0)
    );
end imm_gen;

architecture rtl of imm_gen is
    signal raw_s : std_logic_vector(11 downto 0);
    signal raw_b : std_logic_vector(12 downto 0);
    signal raw_j : std_logic_vector(20 downto 0);
begin
    -- Assemble bit slices for split-field immediate formats
    raw_s <= instr(31 downto 25) & instr(11 downto 7);
    raw_b <= instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
    raw_j <= instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';

    -- Sign-extend I, S, B, and J immediates; zero-pad lower 12 bits for U immediate
    imm_i <= std_logic_vector(resize(signed(instr(31 downto 20)), 32));
    imm_s <= std_logic_vector(resize(signed(raw_s), 32));
    imm_b <= std_logic_vector(resize(signed(raw_b), 32));
    imm_u <= instr(31 downto 12) & "000000000000";
    imm_j <= std_logic_vector(resize(signed(raw_j), 32));
end rtl;
