library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity imm_gen is
    port(
        instr : in std_logic_vector(31 downto 0);
        imm : out std_logic_vector(31 downto 0)
    );
end imm_gen;

architecture rtl of imm_gen is
begin
    process(instr)
        variable opcode : std_logic_vector(6 downto 0);
        variable i_field : std_logic_vector(11 downto 0);
        variable s_field : std_logic_vector(11 downto 0);
        variable b_field : std_logic_vector(12 downto 0);
        variable j_field : std_logic_vector(20 downto 0);
        variable u_field : std_logic_vector(31 downto 0);
    begin
        opcode := instr(6 downto 0);

        i_field := instr(31 downto 20);
        s_field := instr(31 downto 25) & instr(11 downto 7);
        b_field := instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
        j_field := instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';
        u_field := instr(31 downto 12) & x"000";

        imm <= (others => '0');

        case opcode is
            when "0000011" | "0010011" | "1100111" =>
                imm <= std_logic_vector(resize(signed(i_field), 32));
            when "0100011" =>
                imm <= std_logic_vector(resize(signed(s_field), 32));
            when "1100011" =>
                imm <= std_logic_vector(resize(signed(b_field), 32));
            when "0110111" | "0010111" =>
                imm <= u_field;
            when "1101111" =>
                imm <= std_logic_vector(resize(signed(j_field), 32));
            when others =>
                imm <= (others => '0');
        end case;
    end process;
end rtl;
