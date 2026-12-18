library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rv32i_alu is
    port(
        operand_a    : in  std_logic_vector(31 downto 0);
        operand_b    : in  std_logic_vector(31 downto 0);
        alu_op       : in  std_logic_vector(3 downto 0);
        result       : out std_logic_vector(31 downto 0);
        equal        : out std_logic;
        signed_less  : out std_logic;
        unsigned_less: out std_logic
    );
end rv32i_alu;

architecture rtl of rv32i_alu is
begin
    process(operand_a, operand_b, alu_op)
        variable result_v : std_logic_vector(31 downto 0);
        variable shift_v  : natural range 0 to 31;
    begin
        result_v := (others => '0');
        shift_v := to_integer(unsigned(operand_b(4 downto 0)));

        if operand_a = operand_b then
            equal <= '1';
        else
            equal <= '0';
        end if;

        if signed(operand_a) < signed(operand_b) then
            signed_less <= '1';
        else
            signed_less <= '0';
        end if;

        if unsigned(operand_a) < unsigned(operand_b) then
            unsigned_less <= '1';
        else
            unsigned_less <= '0';
        end if;

        case alu_op is
            when "0000" =>
                result_v := std_logic_vector(unsigned(operand_a) + unsigned(operand_b));
            when "0001" =>
                result_v := std_logic_vector(unsigned(operand_a) - unsigned(operand_b));
            when "0010" =>
                result_v := std_logic_vector(shift_left(unsigned(operand_a), shift_v));
            when "0011" =>
                if signed(operand_a) < signed(operand_b) then
                    result_v := x"00000001";
                end if;
            when "0100" =>
                if unsigned(operand_a) < unsigned(operand_b) then
                    result_v := x"00000001";
                end if;
            when "0101" =>
                result_v := operand_a xor operand_b;
            when "0110" =>
                result_v := std_logic_vector(shift_right(unsigned(operand_a), shift_v));
            when "0111" =>
                result_v := std_logic_vector(shift_right(signed(operand_a), shift_v));
            when "1000" =>
                result_v := operand_a or operand_b;
            when "1001" =>
                result_v := operand_a and operand_b;
            when others =>
                result_v := (others => '0');
        end case;

        result <= result_v;
    end process;
end rtl;
