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
    signal raw_i : std_logic_vector(11 downto 0);
    signal raw_s : std_logic_vector(11 downto 0);
    signal raw_b : std_logic_vector(12 downto 0);
    signal raw_j : std_logic_vector(20 downto 0);
begin

    -- Raw immediate fields assembled from the RV32I bit mapping
    raw_i <= instr(31 downto 20);
    raw_s <= instr(31 downto 25) & instr(11 downto 7);
    -- B: imm[12] imm[11] imm[10:5] imm[4:1] imm[0]=0
    raw_b <= instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
    -- J: imm[20] imm[19:12] imm[11] imm[10:1] imm[0]=0
    raw_j <= instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';

    -- I-immediate: sign-extended from bit 11
    imm_i <= std_logic_vector(resize(signed(raw_i), 32));

    -- S-immediate: sign-extended from bit 11
    imm_s <= std_logic_vector(resize(signed(raw_s), 32));

    -- B-immediate: sign-extended from bit 12, bit 0 forced to zero
    imm_b <= std_logic_vector(resize(signed(raw_b), 32));

    -- U-immediate: upper 20 bits, low 12 bits zero
    imm_u <= instr(31 downto 12) & x"000";

    -- J-immediate: sign-extended from bit 20, bit 0 forced to zero
    imm_j <= std_logic_vector(resize(signed(raw_j), 32));

end architecture rtl;
