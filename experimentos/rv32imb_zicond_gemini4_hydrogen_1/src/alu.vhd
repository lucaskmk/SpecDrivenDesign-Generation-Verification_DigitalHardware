library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        alu_op : in  std_logic_vector(5 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end alu;

architecture rtl of alu is
    constant OP_ADD       : std_logic_vector(5 downto 0) := "000000";
    constant OP_SUB       : std_logic_vector(5 downto 0) := "000001";
    constant OP_SLL       : std_logic_vector(5 downto 0) := "000010";
    constant OP_SLT       : std_logic_vector(5 downto 0) := "000011";
    constant OP_SLTU      : std_logic_vector(5 downto 0) := "000100";
    constant OP_XOR       : std_logic_vector(5 downto 0) := "000101";
    constant OP_SRL       : std_logic_vector(5 downto 0) := "000110";
    constant OP_SRA       : std_logic_vector(5 downto 0) := "000111";
    constant OP_OR        : std_logic_vector(5 downto 0) := "001000";
    constant OP_AND       : std_logic_vector(5 downto 0) := "001001";
    constant OP_PASS_B    : std_logic_vector(5 downto 0) := "001010";
    constant OP_MUL       : std_logic_vector(5 downto 0) := "001011";
    constant OP_MULH      : std_logic_vector(5 downto 0) := "001100";
    constant OP_MULHSU    : std_logic_vector(5 downto 0) := "001101";
    constant OP_MULHU     : std_logic_vector(5 downto 0) := "001110";
    constant OP_DIV       : std_logic_vector(5 downto 0) := "001111";
    constant OP_DIVU      : std_logic_vector(5 downto 0) := "010000";
    constant OP_REM       : std_logic_vector(5 downto 0) := "010001";
    constant OP_REMU      : std_logic_vector(5 downto 0) := "010010";
    constant OP_SH1ADD    : std_logic_vector(5 downto 0) := "010011";
    constant OP_SH2ADD    : std_logic_vector(5 downto 0) := "010100";
    constant OP_SH3ADD    : std_logic_vector(5 downto 0) := "010101";
    constant OP_ANDN      : std_logic_vector(5 downto 0) := "010110";
    constant OP_ORN       : std_logic_vector(5 downto 0) := "010111";
    constant OP_XNOR      : std_logic_vector(5 downto 0) := "011000";
    constant OP_MIN       : std_logic_vector(5 downto 0) := "011001";
    constant OP_MINU      : std_logic_vector(5 downto 0) := "011010";
    constant OP_MAX       : std_logic_vector(5 downto 0) := "011011";
    constant OP_MAXU      : std_logic_vector(5 downto 0) := "011100";
    constant OP_ZEXT_H    : std_logic_vector(5 downto 0) := "011101";
    constant OP_ROL       : std_logic_vector(5 downto 0) := "011110";
    constant OP_ROR       : std_logic_vector(5 downto 0) := "011111";
    constant OP_CLZ       : std_logic_vector(5 downto 0) := "100000";
    constant OP_CTZ       : std_logic_vector(5 downto 0) := "100001";
    constant OP_CPOP      : std_logic_vector(5 downto 0) := "100010";
    constant OP_SEXT_B    : std_logic_vector(5 downto 0) := "100011";
    constant OP_SEXT_H    : std_logic_vector(5 downto 0) := "100100";
    constant OP_ORC_B     : std_logic_vector(5 downto 0) := "100101";
    constant OP_REV8      : std_logic_vector(5 downto 0) := "100110";
    constant OP_BCLR      : std_logic_vector(5 downto 0) := "100111";
    constant OP_BEXT      : std_logic_vector(5 downto 0) := "101000";
    constant OP_BINV      : std_logic_vector(5 downto 0) := "101001";
    constant OP_BSET      : std_logic_vector(5 downto 0) := "101010";
    constant OP_CZERO_EQZ : std_logic_vector(5 downto 0) := "101011";
    constant OP_CZERO_NEZ : std_logic_vector(5 downto 0) := "101100";
begin
    process(a, b, alu_op)
        variable v_shamt  : integer range 0 to 31;
        variable v_cnt    : integer range 0 to 32;
        variable v_res    : std_logic_vector(31 downto 0);
        variable v_mul_ss : signed(63 downto 0);
        variable v_mul_su : signed(65 downto 0);
        variable v_mul_uu : unsigned(63 downto 0);
    begin
        v_res    := (others => '0');
        v_shamt  := to_integer(unsigned(b(4 downto 0)));
        v_cnt    := 0;
        v_mul_ss := signed(a) * signed(b);
        v_mul_su := resize(signed(a), 33) * signed(resize(unsigned(b), 33));
        v_mul_uu := unsigned(a) * unsigned(b);

        case alu_op is
            when OP_ADD =>
                v_res := std_logic_vector(unsigned(a) + unsigned(b));

            when OP_SUB =>
                v_res := std_logic_vector(unsigned(a) - unsigned(b));

            when OP_SLL =>
                v_res := std_logic_vector(shift_left(unsigned(a), v_shamt));

            when OP_SLT =>
                if signed(a) < signed(b) then
                    v_res := x"00000001";
                else
                    v_res := x"00000000";
                end if;

            when OP_SLTU =>
                if unsigned(a) < unsigned(b) then
                    v_res := x"00000001";
                else
                    v_res := x"00000000";
                end if;

            when OP_XOR =>
                v_res := a xor b;

            when OP_SRL =>
                v_res := std_logic_vector(shift_right(unsigned(a), v_shamt));

            when OP_SRA =>
                v_res := std_logic_vector(shift_right(signed(a), v_shamt));

            when OP_OR =>
                v_res := a or b;

            when OP_AND =>
                v_res := a and b;

            when OP_PASS_B =>
                v_res := b;

            when OP_MUL =>
                v_res := std_logic_vector(v_mul_ss(31 downto 0));

            when OP_MULH =>
                v_res := std_logic_vector(v_mul_ss(63 downto 32));

            when OP_MULHSU =>
                v_res := std_logic_vector(v_mul_su(63 downto 32));

            when OP_MULHU =>
                v_res := std_logic_vector(v_mul_uu(63 downto 32));

            when OP_DIV =>
                if b = x"00000000" then
                    v_res := x"FFFFFFFF";
                elsif (a = x"80000000") and (b = x"FFFFFFFF") then
                    v_res := x"80000000";
                else
                    v_res := std_logic_vector(signed(a) / signed(b));
                end if;

            when OP_DIVU =>
                if b = x"00000000" then
                    v_res := x"FFFFFFFF";
                else
                    v_res := std_logic_vector(unsigned(a) / unsigned(b));
                end if;

            when OP_REM =>
                if b = x"00000000" then
                    v_res := a;
                elsif (a = x"80000000") and (b = x"FFFFFFFF") then
                    v_res := x"00000000";
                else
                    v_res := std_logic_vector(signed(a) rem signed(b));
                end if;

            when OP_REMU =>
                if b = x"00000000" then
                    v_res := a;
                else
                    v_res := std_logic_vector(unsigned(a) rem unsigned(b));
                end if;

            when OP_SH1ADD =>
                v_res := std_logic_vector(shift_left(unsigned(a), 1) + unsigned(b));

            when OP_SH2ADD =>
                v_res := std_logic_vector(shift_left(unsigned(a), 2) + unsigned(b));

            when OP_SH3ADD =>
                v_res := std_logic_vector(shift_left(unsigned(a), 3) + unsigned(b));

            when OP_ANDN =>
                v_res := a and (not b);

            when OP_ORN =>
                v_res := a or (not b);

            when OP_XNOR =>
                v_res := not (a xor b);

            when OP_MIN =>
                if signed(a) < signed(b) then
                    v_res := a;
                else
                    v_res := b;
                end if;

            when OP_MINU =>
                if unsigned(a) < unsigned(b) then
                    v_res := a;
                else
                    v_res := b;
                end if;

            when OP_MAX =>
                if signed(a) > signed(b) then
                    v_res := a;
                else
                    v_res := b;
                end if;

            when OP_MAXU =>
                if unsigned(a) > unsigned(b) then
                    v_res := a;
                else
                    v_res := b;
                end if;

            when OP_ZEXT_H =>
                v_res := std_logic_vector(resize(unsigned(a(15 downto 0)), 32));

            when OP_ROL =>
                v_res := std_logic_vector(rotate_left(unsigned(a), v_shamt));

            when OP_ROR =>
                v_res := std_logic_vector(rotate_right(unsigned(a), v_shamt));

            when OP_CLZ =>
                v_cnt := 32;
                for i in 31 downto 0 loop
                    if a(i) = '1' then
                        v_cnt := 31 - i;
                        exit;
                    end if;
                end loop;
                v_res := std_logic_vector(to_unsigned(v_cnt, 32));

            when OP_CTZ =>
                v_cnt := 32;
                for i in 0 to 31 loop
                    if a(i) = '1' then
                        v_cnt := i;
                        exit;
                    end if;
                end loop;
                v_res := std_logic_vector(to_unsigned(v_cnt, 32));

            when OP_CPOP =>
                v_cnt := 0;
                for i in 0 to 31 loop
                    if a(i) = '1' then
                        v_cnt := v_cnt + 1;
                    end if;
                end loop;
                v_res := std_logic_vector(to_unsigned(v_cnt, 32));

            when OP_SEXT_B =>
                v_res := std_logic_vector(resize(signed(a(7 downto 0)), 32));

            when OP_SEXT_H =>
                v_res := std_logic_vector(resize(signed(a(15 downto 0)), 32));

            when OP_ORC_B =>
                for i in 0 to 3 loop
                    if a(8 * i + 7 downto 8 * i) /= x"00" then
                        v_res(8 * i + 7 downto 8 * i) := x"FF";
                    else
                        v_res(8 * i + 7 downto 8 * i) := x"00";
                    end if;
                end loop;

            when OP_REV8 =>
                v_res := a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);

            when OP_BCLR =>
                v_res := a;
                v_res(v_shamt) := '0';

            when OP_BEXT =>
                v_res := (others => '0');
                v_res(0) := a(v_shamt);

            when OP_BINV =>
                v_res := a;
                v_res(v_shamt) := not a(v_shamt);

            when OP_BSET =>
                v_res := a;
                v_res(v_shamt) := '1';

            when OP_CZERO_EQZ =>
                if b = x"00000000" then
                    v_res := x"00000000";
                else
                    v_res := a;
                end if;

            when OP_CZERO_NEZ =>
                if b /= x"00000000" then
                    v_res := x"00000000";
                else
                    v_res := a;
                end if;

            when others =>
                v_res := x"00000000";
        end case;

        result <= v_res;
    end process;
end rtl;
