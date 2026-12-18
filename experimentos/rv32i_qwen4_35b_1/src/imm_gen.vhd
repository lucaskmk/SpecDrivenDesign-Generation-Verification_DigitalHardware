-- src/imm_gen.vhd
-- Purely combinational immediate generator for RV32I.
-- Decodes the raw instruction word into the five sign-extended 32-bit
-- immediates I, S, B, U and J using the exact bit map of the ISA reference.
-- Sign extension is always performed with resize(signed(...), 32); no sign
-- bit is ever replicated by hand. The U immediate is not sign extended.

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

    process (instr)
        -- Source vectors assembled exactly per the normative bit map.
        variable src_i : std_logic_vector(11 downto 0);
        variable src_s : std_logic_vector(11 downto 0);
        variable src_b : std_logic_vector(12 downto 0);
        variable src_j : std_logic_vector(20 downto 0);
    begin
        -- O1: I-type source = instr(31:20)
        src_i := instr(31 downto 20);

        -- O2: S-type source = instr(31:25) & instr(11:7)
        src_s := instr(31 downto 25) & instr(11 downto 7);

        -- O3: B-type source = instr(31) & instr(7) & instr(30:25) &
        --     instr(11:8) & '0'   (implicit zero LSB)
        src_b := instr(31) & instr(7) & instr(30 downto 25) &
                 instr(11 downto 8) & '0';

        -- O5: J-type source = instr(31) & instr(19:12) & instr(20) &
        --     instr(30:21) & '0'   (implicit zero LSB)
        src_j := instr(31) & instr(19 downto 12) & instr(20) &
                 instr(30 downto 21) & '0';

        -- Sign-extended outputs (sign bit is instr(31) in every case).
        imm_i <= std_logic_vector(resize(signed(src_i), 32));
        imm_s <= std_logic_vector(resize(signed(src_s), 32));
        imm_b <= std_logic_vector(resize(signed(src_b), 32));
        imm_j <= std_logic_vector(resize(signed(src_j), 32));

        -- O4: U-type immediate, already 32 bits wide, never sign extended.
        imm_u <= instr(31 downto 12) & "000000000000";
    end process;

end architecture rtl;
