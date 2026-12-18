library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        opcode : in std_logic_vector(6 downto 0);
        funct3 : in std_logic_vector(2 downto 0);
        funct7 : in std_logic_vector(6 downto 0);
        operand_a : in std_logic_vector(31 downto 0);
        operand_b : in std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0);
        branch_taken : out std_logic
    );
end alu;

architecture rtl of alu is
    constant OPCODE_OP     : std_logic_vector(6 downto 0) := "0110011";
    constant OPCODE_OP_IMM : std_logic_vector(6 downto 0) := "0010011";
    constant OPCODE_BRANCH : std_logic_vector(6 downto 0) := "1100011";

    constant FUNCT7_ZERO : std_logic_vector(6 downto 0) := "0000000";
    constant FUNCT7_ALT  : std_logic_vector(6 downto 0) := "0100000";
begin
    process(all)
        variable res       : std_logic_vector(31 downto 0);
        variable taken     : std_logic;
        variable shift_amt : integer range 0 to 31;
    begin
        res   := (others => '0');
        taken := '0';
        shift_amt := to_integer(unsigned(operand_b(4 downto 0)));

        case opcode is
            when OPCODE_OP =>
                case funct3 is
                    when "000" =>
                        if funct7 = FUNCT7_ZERO then
                            res := std_logic_vector(unsigned(operand_a) + unsigned(operand_b));
                        elsif funct7 = FUNCT7_ALT then
                            res := std_logic_vector(unsigned(operand_a) - unsigned(operand_b));
                        end if;
                    when "001" =>
                        if funct7 = FUNCT7_ZERO then
                            res := std_logic_vector(shift_left(unsigned(operand_a), shift_amt));
                        end if;
                    when "010" =>
                        if funct7 = FUNCT7_ZERO then
                            if signed(operand_a) < signed(operand_b) then
                                res := x"00000001";
                            end if;
                        end if;
                    when "011" =>
                        if funct7 = FUNCT7_ZERO then
                            if unsigned(operand_a) < unsigned(operand_b) then
                                res := x"00000001";
                            end if;
                        end if;
                    when "100" =>
                        if funct7 = FUNCT7_ZERO then
                            res := operand_a xor operand_b;
                        end if;
                    when "101" =>
                        if funct7 = FUNCT7_ZERO then
                            res := std_logic_vector(shift_right(unsigned(operand_a), shift_amt));
                        elsif funct7 = FUNCT7_ALT then
                            res := std_logic_vector(shift_right(signed(operand_a), shift_amt));
                        end if;
                    when "110" =>
                        if funct7 = FUNCT7_ZERO then
                            res := operand_a or operand_b;
                        end if;
                    when "111" =>
                        if funct7 = FUNCT7_ZERO then
                            res := operand_a and operand_b;
                        end if;
                    when others =>
                        null;
                end case;

            when OPCODE_OP_IMM =>
                case funct3 is
                    when "000" =>
                        res := std_logic_vector(unsigned(operand_a) + unsigned(operand_b));
                    when "001" =>
                        if funct7 = FUNCT7_ZERO then
                            res := std_logic_vector(shift_left(unsigned(operand_a), shift_amt));
                        end if;
                    when "010" =>
                        if signed(operand_a) < signed(operand_b) then
                            res := x"00000001";
                        end if;
                    when "011" =>
                        if unsigned(operand_a) < unsigned(operand_b) then
                            res := x"00000001";
                        end if;
                    when "100" =>
                        res := operand_a xor operand_b;
                    when "101" =>
                        if funct7 = FUNCT7_ZERO then
                            res := std_logic_vector(shift_right(unsigned(operand_a), shift_amt));
                        elsif funct7 = FUNCT7_ALT then
                            res := std_logic_vector(shift_right(signed(operand_a), shift_amt));
                        end if;
                    when "110" =>
                        res := operand_a or operand_b;
                    when "111" =>
                        res := operand_a and operand_b;
                    when others =>
                        null;
                end case;

            when OPCODE_BRANCH =>
                case funct3 is
                    when "000" =>
                        if operand_a = operand_b then
                            taken := '1';
                        end if;
                    when "001" =>
                        if operand_a /= operand_b then
                            taken := '1';
                        end if;
                    when "100" =>
                        if signed(operand_a) < signed(operand_b) then
                            taken := '1';
                        end if;
                    when "101" =>
                        if signed(operand_a) >= signed(operand_b) then
                            taken := '1';
                        end if;
                    when "110" =>
                        if unsigned(operand_a) < unsigned(operand_b) then
                            taken := '1';
                        end if;
                    when "111" =>
                        if unsigned(operand_a) >= unsigned(operand_b) then
                            taken := '1';
                        end if;
                    when others =>
                        null;
                end case;

            when others =>
                null;
        end case;

        result       <= res;
        branch_taken <= taken;
    end process;
end rtl;
