library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Extract and sign-extend all RV32I immediate formats (I, S, B, U, J)
-- from the current instruction word. Purely combinational.
entity immediate_generator is
    port(
        instr : in  std_logic_vector(31 downto 0);
        imm_i : out std_logic_vector(31 downto 0);
        imm_s : out std_logic_vector(31 downto 0);
        imm_b : out std_logic_vector(31 downto 0);
        imm_u : out std_logic_vector(31 downto 0);
        imm_j : out std_logic_vector(31 downto 0)
    );
end immediate_generator;

architecture rtl of immediate_generator is
begin

    -- I-type: imm(11:0) = instr(31:20), sign-extended from instr(31)
    imm_i <= std_logic_vector(resize(signed(instr(31 downto 20)), 32));

    -- S-type: imm(11:5) = instr(31:25), imm(4:0) = instr(11:7)
    -- sign-extended from instr(31)
    imm_s <= std_logic_vector(
                 resize(signed(instr(31 downto 25) & instr(11 downto 7)), 32));

    -- B-type: imm(12) = instr(31), imm(11) = instr(7),
    -- imm(10:5) = instr(30:25), imm(4:1) = instr(11:8), imm(0) = 0
    -- sign-extended from instr(31)
    imm_b <= std_logic_vector(
                 resize(signed(instr(31) & instr(7) & instr(30 downto 25) &
                               instr(11 downto 8) & '0'), 32));

    -- U-type: imm(31:12) = instr(31:12), imm(11:0) = 0
    -- NOT sign-extended
    imm_u <= instr(31 downto 12) & x"000";

    -- J-type: imm(20) = instr(31), imm(19:12) = instr(19:12),
    -- imm(11) = instr(20), imm(10:1) = instr(30:21), imm(0) = 0
    -- sign-extended from instr(31)
    imm_j <= std_logic_vector(
                 resize(signed(instr(31) & instr(19 downto 12) & instr(20) &
                               instr(30 downto 21) & '0'), 32));

end rtl;
