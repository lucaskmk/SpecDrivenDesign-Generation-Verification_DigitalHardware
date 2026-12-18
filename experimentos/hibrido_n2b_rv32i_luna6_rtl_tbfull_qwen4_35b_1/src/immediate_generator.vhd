library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity immediate_generator is
    port(
        instr : in std_logic_vector(31 downto 0);
        imm_i : out std_logic_vector(31 downto 0);
        imm_s : out std_logic_vector(31 downto 0);
        imm_b : out std_logic_vector(31 downto 0);
        imm_u : out std_logic_vector(31 downto 0);
        imm_j : out std_logic_vector(31 downto 0)
    );
end immediate_generator;

architecture rtl of immediate_generator is
    signal imm_i_ext : signed(31 downto 0);
    signal imm_s_ext : signed(31 downto 0);
    signal imm_b_ext : signed(31 downto 0);
    signal imm_j_ext : signed(31 downto 0);
begin
    -- I-type: imm[11:0] = instr[31:20], upper bits are sign copies
    imm_i_ext <= resize(signed(instr(31 downto 20)), 32);
    imm_i     <= std_logic_vector(imm_i_ext);

    -- S-type: imm[4:0] = instr[11:7], imm[11:5] = instr[31:25], sign extension
    imm_s_ext <= resize(signed(instr(31 downto 25) & instr(11 downto 7)), 32);
    imm_s     <= std_logic_vector(imm_s_ext);

    -- B-type: imm[0] = 0, imm[4:1] = instr[11:8], imm[10:5] = instr[30:25],
    --         imm[11] = instr[7], imm[12] = instr[31], sign extension
    imm_b_ext <= resize(signed(instr(31) & instr(7) & instr(30 downto 25) &
                               instr(11 downto 8) & '0'), 32);
    imm_b     <= std_logic_vector(imm_b_ext);

    -- U-type: imm[31:12] = instr[31:12], imm[11:0] = 0 (no sign extension)
    imm_u     <= instr(31 downto 12) & (11 downto 0 => '0');

    -- J-type: imm[0] = 0, imm[10:1] = instr[30:21], imm[11] = instr[20],
    --         imm[19:12] = instr[19:12], imm[20] = instr[31], sign extension
    imm_j_ext <= resize(signed(instr(31) & instr(19 downto 12) & instr(20) &
                               instr(30 downto 21) & '0'), 32);
    imm_j     <= std_logic_vector(imm_j_ext);
end rtl;
