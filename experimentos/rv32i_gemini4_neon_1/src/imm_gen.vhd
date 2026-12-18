library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity imm_gen is
    port(
        instr   : in  std_logic_vector(31 downto 0);
        imm_sel : in  std_logic_vector(2 downto 0);
        imm     : out std_logic_vector(31 downto 0)
    );
end entity imm_gen;

architecture rtl of imm_gen is
    constant IMM_SEL_I : std_logic_vector(2 downto 0) := "000";
    constant IMM_SEL_S : std_logic_vector(2 downto 0) := "001";
    constant IMM_SEL_B : std_logic_vector(2 downto 0) := "010";
    constant IMM_SEL_U : std_logic_vector(2 downto 0) := "011";
    constant IMM_SEL_J : std_logic_vector(2 downto 0) := "100";
begin
    -- Combinational immediate extraction and sign extension
    comb_proc : process(instr, imm_sel)
        variable raw_i : std_logic_vector(11 downto 0);
        variable raw_s : std_logic_vector(11 downto 0);
        variable raw_b : std_logic_vector(12 downto 0);
        variable raw_j : std_logic_vector(20 downto 0);
    begin
        imm <= (others => '0');

        raw_i := instr(31 downto 20);
        raw_s := instr(31 downto 25) & instr(11 downto 7);
        raw_b := instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
        raw_j := instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';

        case imm_sel is
            when IMM_SEL_I =>
                imm <= std_logic_vector(resize(signed(raw_i), 32));

            when IMM_SEL_S =>
                imm <= std_logic_vector(resize(signed(raw_s), 32));

            when IMM_SEL_B =>
                imm <= std_logic_vector(resize(signed(raw_b), 32));

            when IMM_SEL_U =>
                imm <= instr(31 downto 12) & x"000";

            when IMM_SEL_J =>
                imm <= std_logic_vector(resize(signed(raw_j), 32));

            when others =>
                imm <= (others => '0');
        end case;
    end process comb_proc;
end architecture rtl;
