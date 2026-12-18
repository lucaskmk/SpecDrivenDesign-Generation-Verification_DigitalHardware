library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity imm_gen is
    port(
        instr : in std_logic_vector(31 downto 0);
        imm_i : out std_logic_vector(31 downto 0);
        imm_s : out std_logic_vector(31 downto 0);
        imm_b : out std_logic_vector(31 downto 0);
        imm_u : out std_logic_vector(31 downto 0);
        imm_j : out std_logic_vector(31 downto 0)
    );
end imm_gen;

architecture rtl of imm_gen is
begin
    -- I-type: 12-bit signed immediate from instr(31 downto 20)
    imm_i <= std_logic_vector(resize(signed(instr(31 downto 20)), 32));

    -- S-type: 12-bit signed immediate from instr(31 downto 25) & instr(11 downto 7)
    imm_s <= std_logic_vector(resize(signed(std_logic_vector'(
        instr(31 downto 25) & instr(11 downto 7)
    )), 32));

    -- B-type: 13-bit signed even immediate
    imm_b <= std_logic_vector(resize(signed(std_logic_vector'(
        instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0'
    )), 32));

    -- U-type: 20-bit upper immediate shifted left by 12
    imm_u <= instr(31 downto 12) & x"000";

    -- J-type: 21-bit signed even immediate
    imm_j <= std_logic_vector(resize(signed(std_logic_vector'(
        instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0'
    )), 32));
end rtl;
