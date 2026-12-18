library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity execute_control is
    port(
        valid           : in  std_logic;
        instr           : in  std_logic_vector(31 downto 0);
        pc              : in  std_logic_vector(31 downto 0);
        immediate       : in  std_logic_vector(31 downto 0);
        operand1        : in  std_logic_vector(31 downto 0);
        operand2        : in  std_logic_vector(31 downto 0);
        result          : out std_logic_vector(31 downto 0);
        redirect        : out std_logic;
        redirect_target : out std_logic_vector(31 downto 0)
    );
end entity execute_control;

architecture rtl of execute_control is
begin
    process(all)
        variable taken  : boolean;
        variable target : std_logic_vector(31 downto 0);
    begin
        result          <= (others => '0');
        redirect        <= '0';
        redirect_target <= (others => '0');
        taken           := false;
        target          := (others => '0');

        if valid = '1' then
            case instr(6 downto 0) is
                when "0110111" => -- LUI
                    result <= immediate;

                when "0010111" => -- AUIPC
                    result <= std_logic_vector(unsigned(pc) + unsigned(immediate));

                when "1101111" => -- JAL
                    result <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
                    redirect <= '1';
                    redirect_target <= std_logic_vector(unsigned(pc) + unsigned(immediate));

                when "1100111" => -- JALR
                    if instr(14 downto 12) = "000" then
                        result <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
                        target := std_logic_vector(unsigned(operand1) + unsigned(immediate));
                        target(0) := '0';
                        redirect <= '1';
                        redirect_target <= target;
                    end if;

                when "0000011" | "0100011" => -- Load or store
                    result <= std_logic_vector(unsigned(operand1) + unsigned(immediate));

                when "1100011" => -- Branch
                    case instr(14 downto 12) is
                        when "000" =>
                            taken := operand1 = operand2;
                        when "001" =>
                            taken := operand1 /= operand2;
                        when "100" =>
                            taken := signed(operand1) < signed(operand2);
                        when "101" =>
                            taken := signed(operand1) >= signed(operand2);
                        when "110" =>
                            taken := unsigned(operand1) < unsigned(operand2);
                        when "111" =>
                            taken := unsigned(operand1) >= unsigned(operand2);
                        when others =>
                            null;
                    end case;

                    if taken then
                        redirect <= '1';
                        redirect_target <= std_logic_vector(unsigned(pc) + unsigned(immediate));
                    end if;

                when others =>
                    null;
            end case;
        end if;
    end process;
end architecture rtl;
