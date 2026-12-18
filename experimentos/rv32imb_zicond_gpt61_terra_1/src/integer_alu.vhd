library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity integer_alu is
    port(
        instr    : in  std_logic_vector(31 downto 0);
        rs1_data : in  std_logic_vector(31 downto 0);
        rs2_data : in  std_logic_vector(31 downto 0);
        result   : out std_logic_vector(31 downto 0)
    );
end entity integer_alu;

architecture rtl of integer_alu is
begin
    process(all)
        variable r          : std_logic_vector(31 downto 0);
        variable imm        : std_logic_vector(31 downto 0);
        variable f3         : std_logic_vector(2 downto 0);
        variable f7         : std_logic_vector(6 downto 0);
        variable selector   : std_logic_vector(4 downto 0);
        variable index_reg  : natural range 0 to 31;
        variable index_imm  : natural range 0 to 31;
        variable count      : natural range 0 to 32;
        variable product_u  : unsigned(63 downto 0);
        variable product_s  : signed(63 downto 0);
        variable product_su : signed(65 downto 0);
    begin
        r := (others => '0');
        imm := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        f3 := instr(14 downto 12);
        f7 := instr(31 downto 25);
        selector := instr(24 downto 20);
        index_reg := to_integer(unsigned(rs2_data(4 downto 0)));
        index_imm := to_integer(unsigned(selector));
        count := 0;
        product_u := (others => '0');
        product_s := (others => '0');
        product_su := (others => '0');

        case instr(6 downto 0) is
            when "0110011" =>
                case f7 is
                    when "0000000" =>
                        case f3 is
                            when "000" =>
                                r := std_logic_vector(unsigned(rs1_data) + unsigned(rs2_data));
                            when "001" =>
                                r := std_logic_vector(shift_left(unsigned(rs1_data), index_reg));
                            when "010" =>
                                if signed(rs1_data) < signed(rs2_data) then
                                    r(0) := '1';
                                end if;
                            when "011" =>
                                if unsigned(rs1_data) < unsigned(rs2_data) then
                                    r(0) := '1';
                                end if;
                            when "100" =>
                                r := rs1_data xor rs2_data;
                            when "101" =>
                                r := std_logic_vector(shift_right(unsigned(rs1_data), index_reg));
                            when "110" =>
                                r := rs1_data or rs2_data;
                            when "111" =>
                                r := rs1_data and rs2_data;
                            when others =>
                                null;
                        end case;

                    when "0100000" =>
                        case f3 is
                            when "000" =>
                                r := std_logic_vector(unsigned(rs1_data) - unsigned(rs2_data));
                            when "100" =>
                                r := not (rs1_data xor rs2_data);
                            when "101" =>
                                r := std_logic_vector(shift_right(signed(rs1_data), index_reg));
                            when "110" =>
                                r := rs1_data or (not rs2_data);
                            when "111" =>
                                r := rs1_data and (not rs2_data);
                            when others =>
                                null;
                        end case;

                    when "0000001" =>
                        case f3 is
                            when "000" =>
                                product_u := unsigned(rs1_data) * unsigned(rs2_data);
                                r := std_logic_vector(product_u(31 downto 0));
                            when "001" =>
                                product_s := signed(rs1_data) * signed(rs2_data);
                                r := std_logic_vector(product_s(63 downto 32));
                            when "010" =>
                                product_su := resize(signed(rs1_data), 33) *
                                              signed('0' & rs2_data);
                                r := std_logic_vector(product_su(63 downto 32));
                            when "011" =>
                                product_u := unsigned(rs1_data) * unsigned(rs2_data);
                                r := std_logic_vector(product_u(63 downto 32));
                            when "100" =>
                                if rs2_data = x"00000000" then
                                    r := x"FFFFFFFF";
                                elsif rs1_data = x"80000000" and rs2_data = x"FFFFFFFF" then
                                    r := x"80000000";
                                else
                                    r := std_logic_vector(signed(rs1_data) / signed(rs2_data));
                                end if;
                            when "101" =>
                                if rs2_data = x"00000000" then
                                    r := x"FFFFFFFF";
                                else
                                    r := std_logic_vector(unsigned(rs1_data) / unsigned(rs2_data));
                                end if;
                            when "110" =>
                                if rs2_data = x"00000000" then
                                    r := rs1_data;
                                elsif rs1_data = x"80000000" and rs2_data = x"FFFFFFFF" then
                                    r := x"00000000";
                                else
                                    r := std_logic_vector(signed(rs1_data) rem signed(rs2_data));
                                end if;
                            when "111" =>
                                if rs2_data = x"00000000" then
                                    r := rs1_data;
                                else
                                    r := std_logic_vector(unsigned(rs1_data) rem unsigned(rs2_data));
                                end if;
                            when others =>
                                null;
                        end case;

                    when "0010000" =>
                        case f3 is
                            when "010" =>
                                r := std_logic_vector(shift_left(unsigned(rs1_data), 1) +
                                                      unsigned(rs2_data));
                            when "100" =>
                                r := std_logic_vector(shift_left(unsigned(rs1_data), 2) +
                                                      unsigned(rs2_data));
                            when "110" =>
                                r := std_logic_vector(shift_left(unsigned(rs1_data), 3) +
                                                      unsigned(rs2_data));
                            when others =>
                                null;
                        end case;

                    when "0000101" =>
                        case f3 is
                            when "100" =>
                                if signed(rs1_data) < signed(rs2_data) then
                                    r := rs1_data;
                                else
                                    r := rs2_data;
                                end if;
                            when "101" =>
                                if unsigned(rs1_data) < unsigned(rs2_data) then
                                    r := rs1_data;
                                else
                                    r := rs2_data;
                                end if;
                            when "110" =>
                                if signed(rs1_data) > signed(rs2_data) then
                                    r := rs1_data;
                                else
                                    r := rs2_data;
                                end if;
                            when "111" =>
                                if unsigned(rs1_data) > unsigned(rs2_data) then
                                    r := rs1_data;
                                else
                                    r := rs2_data;
                                end if;
                            when others =>
                                null;
                        end case;

                    when "0000100" =>
                        if f3 = "100" and selector = "00000" then
                            r := std_logic_vector(resize(unsigned(rs1_data(15 downto 0)), 32));
                        end if;

                    when "0110000" =>
                        case f3 is
                            when "001" =>
                                r := std_logic_vector(rotate_left(unsigned(rs1_data), index_reg));
                            when "101" =>
                                r := std_logic_vector(rotate_right(unsigned(rs1_data), index_reg));
                            when others =>
                                null;
                        end case;

                    when "0100100" =>
                        case f3 is
                            when "001" =>
                                r := rs1_data;
                                r(index_reg) := '0';
                            when "101" =>
                                r(0) := rs1_data(index_reg);
                            when others =>
                                null;
                        end case;

                    when "0110100" =>
                        if f3 = "001" then
                            r := rs1_data;
                            r(index_reg) := not rs1_data(index_reg);
                        end if;

                    when "0010100" =>
                        if f3 = "001" then
                            r := rs1_data;
                            r(index_reg) := '1';
                        end if;

                    when "0000111" =>
                        case f3 is
                            when "101" =>
                                if rs2_data /= x"00000000" then
                                    r := rs1_data;
                                end if;
                            when "111" =>
                                if rs2_data = x"00000000" then
                                    r := rs1_data;
                                end if;
                            when others =>
                                null;
                        end case;

                    when others =>
                        null;
                end case;

            when "0010011" =>
                case f3 is
                    when "000" =>
                        r := std_logic_vector(unsigned(rs1_data) + unsigned(imm));
                    when "010" =>
                        if signed(rs1_data) < signed(imm) then
                            r(0) := '1';
                        end if;
                    when "011" =>
                        if unsigned(rs1_data) < unsigned(imm) then
                            r(0) := '1';
                        end if;
                    when "100" =>
                        r := rs1_data xor imm;
                    when "110" =>
                        r := rs1_data or imm;
                    when "111" =>
                        r := rs1_data and imm;

                    when "001" =>
                        case f7 is
                            when "0000000" =>
                                r := std_logic_vector(shift_left(unsigned(rs1_data), index_imm));
                            when "0110000" =>
                                case selector is
                                    when "00000" =>
                                        count := 0;
                                        for i in 31 downto 0 loop
                                            exit when rs1_data(i) = '1';
                                            count := count + 1;
                                        end loop;
                                        r := std_logic_vector(to_unsigned(count, 32));
                                    when "00001" =>
                                        count := 0;
                                        for i in 0 to 31 loop
                                            exit when rs1_data(i) = '1';
                                            count := count + 1;
                                        end loop;
                                        r := std_logic_vector(to_unsigned(count, 32));
                                    when "00010" =>
                                        count := 0;
                                        for i in 0 to 31 loop
                                            if rs1_data(i) = '1' then
                                                count := count + 1;
                                            end if;
                                        end loop;
                                        r := std_logic_vector(to_unsigned(count, 32));
                                    when "00100" =>
                                        r := std_logic_vector(resize(signed(rs1_data(7 downto 0)), 32));
                                    when "00101" =>
                                        r := std_logic_vector(resize(signed(rs1_data(15 downto 0)), 32));
                                    when others =>
                                        null;
                                end case;
                            when "0100100" =>
                                r := rs1_data;
                                r(index_imm) := '0';
                            when "0110100" =>
                                r := rs1_data;
                                r(index_imm) := not rs1_data(index_imm);
                            when "0010100" =>
                                r := rs1_data;
                                r(index_imm) := '1';
                            when others =>
                                null;
                        end case;

                    when "101" =>
                        case f7 is
                            when "0000000" =>
                                r := std_logic_vector(shift_right(unsigned(rs1_data), index_imm));
                            when "0100000" =>
                                r := std_logic_vector(shift_right(signed(rs1_data), index_imm));
                            when "0110000" =>
                                r := std_logic_vector(rotate_right(unsigned(rs1_data), index_imm));
                            when "0100100" =>
                                r(0) := rs1_data(index_imm);
                            when "0010100" =>
                                if selector = "00111" then
                                    for i in 0 to 3 loop
                                        if rs1_data(8 * i + 7 downto 8 * i) /= x"00" then
                                            r(8 * i + 7 downto 8 * i) := x"FF";
                                        end if;
                                    end loop;
                                end if;
                            when "0110100" =>
                                if selector = "11000" then
                                    for i in 0 to 3 loop
                                        r(8 * i + 7 downto 8 * i) :=
                                            rs1_data(8 * (3 - i) + 7 downto 8 * (3 - i));
                                    end loop;
                                end if;
                            when others =>
                                null;
                        end case;

                    when others =>
                        null;
                end case;

            when others =>
                null;
        end case;

        result <= r;
    end process;
end architecture rtl;
