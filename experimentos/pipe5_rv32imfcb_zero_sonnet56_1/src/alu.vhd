library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        op : in std_logic_vector(5 downto 0);
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end alu;

-- Operation codes follow the normative ALU contract: PASSB = 10, SH1ADD..SH3ADD
-- = 11..13, ..., CZEQZ = 35, CZNEZ = 36. The architecture summary for the decoder
-- lists a different numbering (PASSB = 36); the decoder must use these codes.
architecture rtl of alu is
begin

    process(all)
        variable ua    : unsigned(31 downto 0);
        variable ub    : unsigned(31 downto 0);
        variable n     : natural range 0 to 31;
        variable mask  : unsigned(31 downto 0);
        variable res   : unsigned(31 downto 0);
        variable clz   : natural range 0 to 32;
        variable ctz   : natural range 0 to 32;
        variable cpop  : natural range 0 to 32;
    begin
        ua := unsigned(a);
        ub := unsigned(b);
        n := to_integer(unsigned(b(4 downto 0)));
        mask := shift_left(to_unsigned(1, 32), n);
        res := (others => '0');

        -- Leading zeros: the highest set bit is assigned last.
        clz := 32;
        for i in 0 to 31 loop
            if a(i) = '1' then
                clz := 31 - i;
            end if;
        end loop;

        -- Trailing zeros: the lowest set bit is assigned last.
        ctz := 32;
        for i in 31 downto 0 loop
            if a(i) = '1' then
                ctz := i;
            end if;
        end loop;

        cpop := 0;
        for i in 0 to 31 loop
            if a(i) = '1' then
                cpop := cpop + 1;
            end if;
        end loop;

        case to_integer(unsigned(op)) is
            -- RV32I and pass-through
            when 0 =>
                res := ua + ub;
            when 1 =>
                res := ua - ub;
            when 2 =>
                res := shift_left(ua, n);
            when 3 =>
                if signed(a) < signed(b) then
                    res(0) := '1';
                end if;
            when 4 =>
                if ua < ub then
                    res(0) := '1';
                end if;
            when 5 =>
                res := ua xor ub;
            when 6 =>
                res := shift_right(ua, n);
            when 7 =>
                res := unsigned(shift_right(signed(a), n));
            when 8 =>
                res := ua or ub;
            when 9 =>
                res := ua and ub;
            when 10 =>
                res := ub;

            -- Zba
            when 11 =>
                res := shift_left(ua, 1) + ub;
            when 12 =>
                res := shift_left(ua, 2) + ub;
            when 13 =>
                res := shift_left(ua, 3) + ub;

            -- Zbb
            when 14 =>
                res := ua and (not ub);
            when 15 =>
                res := ua or (not ub);
            when 16 =>
                res := not (ua xor ub);
            when 17 =>
                if signed(a) < signed(b) then
                    res := ua;
                else
                    res := ub;
                end if;
            when 18 =>
                if ua < ub then
                    res := ua;
                else
                    res := ub;
                end if;
            when 19 =>
                if signed(a) > signed(b) then
                    res := ua;
                else
                    res := ub;
                end if;
            when 20 =>
                if ua > ub then
                    res := ua;
                else
                    res := ub;
                end if;
            when 21 =>
                res := resize(ua(15 downto 0), 32);
            when 22 =>
                res := rotate_left(ua, n);
            when 23 =>
                res := rotate_right(ua, n);
            when 24 =>
                res := to_unsigned(clz, 32);
            when 25 =>
                res := to_unsigned(ctz, 32);
            when 26 =>
                res := to_unsigned(cpop, 32);
            when 27 =>
                res := unsigned(resize(signed(a(7 downto 0)), 32));
            when 28 =>
                res := unsigned(resize(signed(a(15 downto 0)), 32));
            when 29 =>
                for i in 0 to 3 loop
                    if a(8 * i + 7 downto 8 * i) /= x"00" then
                        res(8 * i + 7 downto 8 * i) := x"FF";
                    end if;
                end loop;
            when 30 =>
                res := unsigned(a(7 downto 0)) & unsigned(a(15 downto 8))
                       & unsigned(a(23 downto 16)) & unsigned(a(31 downto 24));

            -- Zbs
            when 31 =>
                res := ua and (not mask);
            when 32 =>
                res(0) := a(n);
            when 33 =>
                res := ua xor mask;
            when 34 =>
                res := ua or mask;

            -- Zicond
            when 35 =>
                if b /= x"00000000" then
                    res := ua;
                end if;
            when 36 =>
                if b = x"00000000" then
                    res := ua;
                end if;

            -- Reserved codes return zero
            when others =>
                res := (others => '0');
        end case;

        result <= std_logic_vector(res);
    end process;

end rtl;
