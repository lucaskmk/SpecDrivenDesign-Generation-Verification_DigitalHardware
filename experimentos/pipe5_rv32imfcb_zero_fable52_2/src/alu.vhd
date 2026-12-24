library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        instr : in std_logic_vector(31 downto 0);
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end alu;

architecture rtl of alu is
begin

    process(instr, a, b)
        variable opcode : std_logic_vector(6 downto 0);
        variable funct3 : std_logic_vector(2 downto 0);
        variable funct7 : std_logic_vector(6 downto 0);
        variable sh : std_logic_vector(4 downto 0);
        variable ua : unsigned(31 downto 0);
        variable ub : unsigned(31 downto 0);
        variable sa : signed(31 downto 0);
        variable sb : signed(31 downto 0);
        variable sum : unsigned(31 downto 0);
        variable amt : integer range 0 to 31;
        variable onehot : unsigned(31 downto 0);
        variable res : unsigned(31 downto 0);
        variable ma : signed(32 downto 0);
        variable mb : signed(32 downto 0);
        variable prod : signed(65 downto 0);
        variable cnt : integer range 0 to 32;
        variable found : boolean;
        variable lt_s : boolean;
        variable lt_u : boolean;
    begin
        opcode := instr(6 downto 0);
        funct3 := instr(14 downto 12);
        funct7 := instr(31 downto 25);
        sh := instr(24 downto 20);
        ua := unsigned(a);
        ub := unsigned(b);
        sa := signed(a);
        sb := signed(b);
        sum := ua + ub;
        res := sum;
        lt_s := sa < sb;
        lt_u := ua < ub;

        -- Shift / rotate / bit-index amount
        if opcode = "0010011" then
            amt := to_integer(unsigned(sh));
        else
            amt := to_integer(ub(4 downto 0));
        end if;
        onehot := shift_left(to_unsigned(1, 32), amt);

        -- Multiplier operand extension (33 x 33 signed)
        if funct3 = "001" or funct3 = "010" then
            ma := resize(sa, 33);
        else
            ma := signed(resize(ua, 33));
        end if;
        if funct3 = "001" then
            mb := resize(sb, 33);
        else
            mb := signed(resize(ub, 33));
        end if;
        prod := ma * mb;

        if opcode = "0110111" then
            -- LUI
            res := ub;

        elsif opcode = "0110011" then
            case funct7 is
                when "0000000" =>
                    case funct3 is
                        when "000" => res := sum;
                        when "001" => res := shift_left(ua, amt);
                        when "010" =>
                            if lt_s then
                                res := to_unsigned(1, 32);
                            else
                                res := to_unsigned(0, 32);
                            end if;
                        when "011" =>
                            if lt_u then
                                res := to_unsigned(1, 32);
                            else
                                res := to_unsigned(0, 32);
                            end if;
                        when "100" => res := ua xor ub;
                        when "101" => res := shift_right(ua, amt);
                        when "110" => res := ua or ub;
                        when others => res := ua and ub;
                    end case;

                when "0100000" =>
                    case funct3 is
                        when "000" => res := ua - ub;
                        when "100" => res := not (ua xor ub);
                        when "101" => res := unsigned(shift_right(sa, amt));
                        when "110" => res := ua or (not ub);
                        when "111" => res := ua and (not ub);
                        when others => res := sum;
                    end case;

                when "0000001" =>
                    case funct3 is
                        when "000" => res := unsigned(prod(31 downto 0));
                        when "001" | "010" | "011" => res := unsigned(prod(63 downto 32));
                        when others => res := sum;
                    end case;

                when "0010000" =>
                    case funct3 is
                        when "010" => res := shift_left(ua, 1) + ub;
                        when "100" => res := shift_left(ua, 2) + ub;
                        when "110" => res := shift_left(ua, 3) + ub;
                        when others => res := sum;
                    end case;

                when "0000101" =>
                    case funct3 is
                        when "100" =>
                            if lt_s then res := ua; else res := ub; end if;
                        when "101" =>
                            if lt_u then res := ua; else res := ub; end if;
                        when "110" =>
                            if lt_s then res := ub; else res := ua; end if;
                        when "111" =>
                            if lt_u then res := ub; else res := ua; end if;
                        when others => res := sum;
                    end case;

                when "0000100" =>
                    if funct3 = "100" then
                        res := resize(ua(15 downto 0), 32);
                    end if;

                when "0110000" =>
                    if funct3 = "001" then
                        res := rotate_left(ua, amt);
                    elsif funct3 = "101" then
                        res := rotate_right(ua, amt);
                    end if;

                when "0100100" =>
                    if funct3 = "001" then
                        res := ua and (not onehot);
                    elsif funct3 = "101" then
                        res := shift_right(ua, amt) and to_unsigned(1, 32);
                    end if;

                when "0110100" =>
                    if funct3 = "001" then
                        res := ua xor onehot;
                    end if;

                when "0010100" =>
                    if funct3 = "001" then
                        res := ua or onehot;
                    end if;

                when "0000111" =>
                    if funct3 = "101" then
                        if ub = 0 then
                            res := to_unsigned(0, 32);
                        else
                            res := ua;
                        end if;
                    elsif funct3 = "111" then
                        if ub /= 0 then
                            res := to_unsigned(0, 32);
                        else
                            res := ua;
                        end if;
                    end if;

                when others =>
                    res := sum;
            end case;

        elsif opcode = "0010011" then
            case funct3 is
                when "000" => res := sum;
                when "010" =>
                    if lt_s then
                        res := to_unsigned(1, 32);
                    else
                        res := to_unsigned(0, 32);
                    end if;
                when "011" =>
                    if lt_u then
                        res := to_unsigned(1, 32);
                    else
                        res := to_unsigned(0, 32);
                    end if;
                when "100" => res := ua xor ub;
                when "110" => res := ua or ub;
                when "111" => res := ua and ub;

                when "001" =>
                    case funct7 is
                        when "0000000" => res := shift_left(ua, amt);
                        when "0110000" =>
                            case sh is
                                when "00000" =>
                                    -- CLZ
                                    cnt := 32;
                                    found := false;
                                    for i in 31 downto 0 loop
                                        if (not found) and ua(i) = '1' then
                                            cnt := 31 - i;
                                            found := true;
                                        end if;
                                    end loop;
                                    res := to_unsigned(cnt, 32);
                                when "00001" =>
                                    -- CTZ
                                    cnt := 32;
                                    found := false;
                                    for i in 0 to 31 loop
                                        if (not found) and ua(i) = '1' then
                                            cnt := i;
                                            found := true;
                                        end if;
                                    end loop;
                                    res := to_unsigned(cnt, 32);
                                when "00010" =>
                                    -- CPOP
                                    cnt := 0;
                                    for i in 0 to 31 loop
                                        if ua(i) = '1' then
                                            cnt := cnt + 1;
                                        end if;
                                    end loop;
                                    res := to_unsigned(cnt, 32);
                                when "00100" =>
                                    res := unsigned(resize(signed(a(7 downto 0)), 32));
                                when "00101" =>
                                    res := unsigned(resize(signed(a(15 downto 0)), 32));
                                when others =>
                                    res := sum;
                            end case;
                        when "0100100" => res := ua and (not onehot);
                        when "0110100" => res := ua xor onehot;
                        when "0010100" => res := ua or onehot;
                        when others => res := sum;
                    end case;

                when others =>
                    -- funct3 = "101"
                    case funct7 is
                        when "0000000" => res := shift_right(ua, amt);
                        when "0100000" => res := unsigned(shift_right(sa, amt));
                        when "0110000" => res := rotate_right(ua, amt);
                        when "0100100" => res := shift_right(ua, amt) and to_unsigned(1, 32);
                        when "0010100" =>
                            if sh = "00111" then
                                -- ORC.B
                                for i in 0 to 3 loop
                                    if ua(8 * i + 7 downto 8 * i) /= 0 then
                                        res(8 * i + 7 downto 8 * i) := x"FF";
                                    else
                                        res(8 * i + 7 downto 8 * i) := x"00";
                                    end if;
                                end loop;
                            end if;
                        when "0110100" =>
                            if sh = "11000" then
                                -- REV8
                                res := ua(7 downto 0) & ua(15 downto 8) &
                                       ua(23 downto 16) & ua(31 downto 24);
                            end if;
                        when others => res := sum;
                    end case;
            end case;
        end if;

        result <= std_logic_vector(res);
    end process;

end rtl;
