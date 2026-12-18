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

architecture behavioral of imm_gen is
begin
    -- I-type: sign-extend instr(31 downto 20) to 32 bits.
    imm_i <= std_logic_vector(resize(signed(instr(31 downto 20)), 32));

    -- S-type: sign-extend instr(31 downto 25) & instr(11 downto 7) to 32 bits.
    imm_s <= std_logic_vector(resize(signed(instr(31 downto 25) & instr(11 downto 7)), 32));

    -- B-type: sign-extend the 13-bit field to 32 bits.
    -- Field layout: instr(31) | instr(7) | instr(30 downto 25) | instr(11 downto 8) | '0'
    -- The implicit LSB is '0' and is never overwritten by sign extension.
    imm_b <= std_logic_vector(resize(signed(
                 instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0'
             ), 32));

    -- U-type: no sign extension; high 20 bits pass through, low 12 bits forced to '0'.
    imm_u <= instr(31 downto 12) & "000000000000";

    -- J-type: sign-extend the 21-bit field to 32 bits.
    -- Field layout: instr(31) | instr(19 downto 12) | instr(20) | instr(30 downto 21) | '0'
    -- The implicit LSB is '0' and is never overwritten by sign extension.
    imm_j <= std_logic_vector(resize(signed(
                 instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0'
             ), 32));
end behavioral;
