library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_alu is
    port(
        alu_op : in std_logic_vector(5 downto 0);
        op_a : in std_logic_vector(31 downto 0);
        op_b : in std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end int_alu;

architecture rtl of int_alu is

    constant ZERO32 : std_logic_vector(31 downto 0) := (others => '0');
    constant ONE32  : std_logic_vector(31 downto 0) := x"00000001";

    -- Leading zero count, 32 for a zero input
    function count_lz(v : std_logic_vector(31 downto 0)) return std_logic_vector is
        variable n : integer range 0 to 32;
    begin
        n := 32;
        -- The last match is the highest set bit
        for i in 0 to 31 loop
            if v(i) = '1' then
                n := 31 - i;
            end if;
        end loop;
        return std_logic_vector(to_unsigned(n, 32));
    end function;

    -- Trailing zero count, 32 for a zero input
    function count_tz(v : std_logic_vector(31 downto 0)) return std_logic_vector is
        variable n : integer range 0 to 32;
    begin
        n := 32;
        -- The last match is the lowest set bit
        for i in 31 downto 0 loop
            if v(i) = '1' then
                n := i;
            end if;
        end loop;
        return std_logic_vector(to_unsigned(n, 32));
    end function;

    -- Population count
    function count_ones(v : std_logic_vector(31 downto 0)) return std_logic_vector is
        variable n : unsigned(5 downto 0);
    begin
        n := (others => '0');
        for i in 0 to 31 loop
            if v(i) = '1' then
                n := n + 1;
            end if;
        end loop;
        return std_logic_vector(resize(n, 32));
    end function;

    -- Each non-zero byte becomes 0xFF
    function or_combine(v : std_logic_vector(31 downto 0)) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r := (others => '0');
        for i in 0 to 3 loop
            if v(8 * i + 7 downto 8 * i) /= x"00" then
                r(8 * i + 7 downto 8 * i) := x"FF";
            end if;
        end loop;
        return r;
    end function;

begin

    process(alu_op, op_a, op_b)
        variable ua   : unsigned(31 downto 0);
        variable ub   : unsigned(31 downto 0);
        variable sa   : signed(31 downto 0);
        variable sb   : signed(31 downto 0);
        variable sh   : integer range 0 to 31;
        variable mask : std_logic_vector(31 downto 0);
        variable res  : std_logic_vector(31 downto 0);
    begin
        ua   := unsigned(op_a);
        ub   := unsigned(op_b);
        sa   := signed(op_a);
        sb   := signed(op_b);
        sh   := to_integer(unsigned(op_b(4 downto 0)));
        mask := std_logic_vector(shift_left(unsigned(ONE32), sh));
        res  := ZERO32;

        case alu_op is
            when "000000" => -- ADD
                res := std_logic_vector(ua + ub);
            when "000001" => -- SUB
                res := std_logic_vector(ua - ub);
            when "000010" => -- SLL
                res := std_logic_vector(shift_left(ua, sh));
            when "000011" => -- SLT
                if sa < sb then
                    res := ONE32;
                end if;
            when "000100" => -- SLTU
                if ua < ub then
                    res := ONE32;
                end if;
            when "000101" => -- XOR
                res := op_a xor op_b;
            when "000110" => -- SRL
                res := std_logic_vector(shift_right(ua, sh));
            when "000111" => -- SRA
                res := std_logic_vector(shift_right(sa, sh));
            when "001000" => -- OR
                res := op_a or op_b;
            when "001001" => -- AND
                res := op_a and op_b;
            when "001010" => -- PASS_B
                res := op_b;
            when "001011" => -- SH1ADD
                res := std_logic_vector(shift_left(ua, 1) + ub);
            when "001100" => -- SH2ADD
                res := std_logic_vector(shift_left(ua, 2) + ub);
            when "001101" => -- SH3ADD
                res := std_logic_vector(shift_left(ua, 3) + ub);
            when "001110" => -- ANDN
                res := op_a and (not op_b);
            when "001111" => -- ORN
                res := op_a or (not op_b);
            when "010000" => -- XNOR
                res := not (op_a xor op_b);
            when "010001" => -- MIN
                if sa < sb then
                    res := op_a;
                else
                    res := op_b;
                end if;
            when "010010" => -- MINU
                if ua < ub then
                    res := op_a;
                else
                    res := op_b;
                end if;
            when "010011" => -- MAX
                if sa < sb then
                    res := op_b;
                else
                    res := op_a;
                end if;
            when "010100" => -- MAXU
                if ua < ub then
                    res := op_b;
                else
                    res := op_a;
                end if;
            when "010101" => -- ZEXT_H
                res := std_logic_vector(resize(unsigned(op_a(15 downto 0)), 32));
            when "010110" => -- ROL
                res := std_logic_vector(rotate_left(ua, sh));
            when "010111" => -- ROR
                res := std_logic_vector(rotate_right(ua, sh));
            when "011000" => -- CLZ
                res := count_lz(op_a);
            when "011001" => -- CTZ
                res := count_tz(op_a);
            when "011010" => -- CPOP
                res := count_ones(op_a);
            when "011011" => -- SEXT_B
                res := std_logic_vector(resize(signed(op_a(7 downto 0)), 32));
            when "011100" => -- SEXT_H
                res := std_logic_vector(resize(signed(op_a(15 downto 0)), 32));
            when "011101" => -- ORC_B
                res := or_combine(op_a);
            when "011110" => -- REV8
                res := op_a(7 downto 0) & op_a(15 downto 8)
                       & op_a(23 downto 16) & op_a(31 downto 24);
            when "011111" => -- BCLR
                res := op_a and (not mask);
            when "100000" => -- BEXT
                if (op_a and mask) /= ZERO32 then
                    res := ONE32;
                end if;
            when "100001" => -- BINV
                res := op_a xor mask;
            when "100010" => -- BSET
                res := op_a or mask;
            when "100011" => -- CZERO_EQZ
                if op_b /= ZERO32 then
                    res := op_a;
                end if;
            when "100100" => -- CZERO_NEZ
                if op_b = ZERO32 then
                    res := op_a;
                end if;
            when others => -- Reserved codes
                res := ZERO32;
        end case;

        result <= res;
    end process;

end rtl;
