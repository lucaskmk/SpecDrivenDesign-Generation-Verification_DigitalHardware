library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rv32_alu is
    port(
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        alu_op : in std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0);
        branch_en : in std_logic;
        branch_funct3 : in std_logic_vector(2 downto 0);
        branch_taken : out std_logic
    );
end rv32_alu;

architecture rtl of rv32_alu is
begin
    process(all)
        variable result_value : std_logic_vector(31 downto 0);
        variable branch_value : std_logic;
        variable shift_amount : natural range 0 to 31;
    begin
        result_value := (others => '0');
        branch_value := '0';
        shift_amount := to_integer(unsigned(b(4 downto 0)));

        case alu_op is
            when "0000" =>
                result_value := std_logic_vector(unsigned(a) + unsigned(b));
            when "0001" =>
                result_value := std_logic_vector(unsigned(a) - unsigned(b));
            when "0010" =>
                result_value := std_logic_vector(shift_left(unsigned(a), shift_amount));
            when "0011" =>
                if signed(a) < signed(b) then
                    result_value := x"00000001";
                end if;
            when "0100" =>
                if unsigned(a) < unsigned(b) then
                    result_value := x"00000001";
                end if;
            when "0101" =>
                result_value := a xor b;
            when "0110" =>
                result_value := std_logic_vector(shift_right(unsigned(a), shift_amount));
            when "0111" =>
                result_value := std_logic_vector(shift_right(signed(a), shift_amount));
            when "1000" =>
                result_value := a or b;
            when "1001" =>
                result_value := a and b;
            when others =>
                null;
        end case;

        if branch_en = '1' then
            case branch_funct3 is
                when "000" =>
                    if a = b then
                        branch_value := '1';
                    end if;
                when "001" =>
                    if a /= b then
                        branch_value := '1';
                    end if;
                when "100" =>
                    if signed(a) < signed(b) then
                        branch_value := '1';
                    end if;
                when "101" =>
                    if signed(a) >= signed(b) then
                        branch_value := '1';
                    end if;
                when "110" =>
                    if unsigned(a) < unsigned(b) then
                        branch_value := '1';
                    end if;
                when "111" =>
                    if unsigned(a) >= unsigned(b) then
                        branch_value := '1';
                    end if;
                when others =>
                    null;
            end case;
        end if;

        result <= result_value;
        branch_taken <= branch_value;
    end process;
end rtl;
