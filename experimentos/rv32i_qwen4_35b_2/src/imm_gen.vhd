library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Pure combinational immediate extractor for RV32I.
-- Builds the five immediate forms (I, S, B, U, J) from the 32-bit instruction
-- word and exposes the shift amount shamt = instr(24 downto 20).
-- No clock, no reset, no state: every output is a total function of instr.
entity imm_gen is
    port(
        instr : in std_logic_vector(31 downto 0);
        imm_i : out std_logic_vector(31 downto 0);
        imm_s : out std_logic_vector(31 downto 0);
        imm_b : out std_logic_vector(31 downto 0);
        imm_u : out std_logic_vector(31 downto 0);
        imm_j : out std_logic_vector(31 downto 0);
        shamt : out std_logic_vector(4 downto 0)
    );
end imm_gen;

architecture rtl of imm_gen is

    -- Assembled source fields (before sign extension).
    signal field_i : signed(11 downto 0);   -- instr(31 downto 20)
    signal field_s : signed(11 downto 0);   -- instr(31 downto 25) & instr(11 downto 7)
    signal field_b : signed(12 downto 0);   -- instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0'
    signal field_j : signed(20 downto 0);   -- instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0'

begin

    -- I-type field: instr(31 downto 20), sign-extended to 32 bits.
    field_i <= signed(instr(31 downto 20));
    imm_i   <= std_logic_vector(resize(field_i, 32));

    -- S-type field: {instr(31 downto 25), instr(11 downto 7)}, sign-extended.
    field_s <= signed(instr(31 downto 25) & instr(11 downto 7));
    imm_s   <= std_logic_vector(resize(field_s, 32));

    -- B-type field: {instr(31), instr(7), instr(30 downto 25), instr(11 downto 8), '0'},
    -- sign-extended. Bit 0 is forced to '0' by construction.
    field_b <= signed(instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0');
    imm_b   <= std_logic_vector(resize(field_b, 32));

    -- U-type: instr(31 downto 12) verbatim, low twelve bits forced to zero.
    -- No sign extension is applied to this form.
    imm_u   <= instr(31 downto 12) & "000000000000";

    -- J-type field: {instr(31), instr(19 downto 12), instr(20), instr(30 downto 21), '0'},
    -- sign-extended. Bit 0 is forced to '0' by construction.
    field_j <= signed(instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0');
    imm_j   <= std_logic_vector(resize(field_j, 32));

    -- Shift amount: unsigned five-bit slice, never sign-extended.
    shamt   <= instr(24 downto 20);

end rtl;
