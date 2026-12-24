library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Immediate generator for the RV32I single-cycle CPU.
-- Purely combinational: no clock, no reset, no state.
-- imm_sel encoding (contract):
--   "000" I-type, "001" S-type, "010" B-type, "011" U-type, "100" J-type
--   "101", "110", "111" reserved: imm = 0.

entity imm_gen is
    port(
        instr : in std_logic_vector(31 downto 0);
        imm_sel : in std_logic_vector(2 downto 0);
        imm : out std_logic_vector(31 downto 0)
    );
end imm_gen;

architecture rtl of imm_gen is

    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);

    -- Raw field vectors (kept as named intermediates for clarity)
    signal field_i : std_logic_vector(11 downto 0);
    signal field_s : std_logic_vector(11 downto 0);
    signal field_b : std_logic_vector(12 downto 0);
    signal field_j : std_logic_vector(20 downto 0);

begin

    -- Raw fields
    field_i <= instr(31 downto 20);
    field_s <= instr(31 downto 25) & instr(11 downto 7);
    -- B: imm[12] imm[11] imm[10:5] imm[4:1] imm[0]=0
    field_b <= instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
    -- J: imm[20] imm[19:12] imm[11] imm[10:1] imm[0]=0
    field_j <= instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';

    -- Sign-extended immediates
    imm_i <= std_logic_vector(resize(signed(field_i), 32));
    imm_s <= std_logic_vector(resize(signed(field_s), 32));
    imm_b <= std_logic_vector(resize(signed(field_b), 32));
    imm_u <= instr(31 downto 12) & x"000";
    imm_j <= std_logic_vector(resize(signed(field_j), 32));

    -- Selector routing; reserved codes yield zero
    process(imm_sel, imm_i, imm_s, imm_b, imm_u, imm_j)
    begin
        case imm_sel is
            when "000" =>
                imm <= imm_i;
            when "001" =>
                imm <= imm_s;
            when "010" =>
                imm <= imm_b;
            when "011" =>
                imm <= imm_u;
            when "100" =>
                imm <= imm_j;
            when others =>
                imm <= (others => '0');
        end case;
    end process;

end rtl;
