library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        pc     : in  std_logic_vector(31 downto 0);
        opcode : in  std_logic_vector(6 downto 0);
        funct3 : in  std_logic_vector(2 downto 0);
        funct7 : in  std_logic_vector(6 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end entity alu;

architecture rtl of alu is

    constant OP_IMM : std_logic_vector(6 downto 0) := "0010011";  -- 0x13
    constant OP     : std_logic_vector(6 downto 0) := "0110011";  -- 0x33
    constant LUI    : std_logic_vector(6 downto 0) := "0110111";  -- 0x37
    constant AUIPC  : std_logic_vector(6 downto 0) := "0010111";  -- 0x17

    -- funct7 encodings (always 7 bits, matching the port subtype)
    constant F7_ZERO : std_logic_vector(6 downto 0) := "0000000";  -- 0x00
    constant F7_M    : std_logic_vector(6 downto 0) := "0000001";  -- 0x01
    constant F7_ZEXT : std_logic_vector(6 downto 0) := "0000100";  -- 0x04
    constant F7_MINM : std_logic_vector(6 downto 0) := "0000101";  -- 0x05
    constant F7_ZCON : std_logic_vector(6 downto 0) := "0000111";  -- 0x07
    constant F7_SH   : std_logic_vector(6 downto 0) := "0010000";  -- 0x10
    constant F7_BSET : std_logic_vector(6 downto 0) := "0010100";  -- 0x14
    constant F7_BCLR : std_logic_vector(6 downto 0) := "0100100";  -- 0x24
    constant F7_SUB  : std_logic_vector(6 downto 0) := "0100000";  -- 0x20
    constant F7_ROL  : std_logic_vector(6 downto 0) := "0110000";  -- 0x30
    constant F7_BINV : std_logic_vector(6 downto 0) := "0110100";  -- 0x34

    signal m_result : std_logic_vector(31 downto 0);

begin

    u_alu_m : entity work.alu_m
        port map(
            a      => a,
            b      => b,
            funct3 => funct3,
            result => m_result
        );

    process(a, b, pc, opcode, funct3, funct7)
        variable shamt  : integer range 0 to 31;
        variable onehot : std_logic_vector(31 downto 0);
        variable cnt    : integer range 0 to 32;
        variable orc    : std_logic_vector(31 downto 0);
    begin
        result <= (others => '0');
        shamt  := to_integer(unsigned(b(4 downto 0)));
        onehot := (others => '0');
        onehot(shamt) := '1';

        if opcode = OP and funct7 = F7_M then
            -- RV32M: MUL/MULH/MULHSU/MULHU/DIV/DIVU/REM/REMU
            result <= m_result;

        elsif opcode = OP_IMM then
            case funct3 is
                when "000" =>  -- ADDI
                    result <= std_logic_vector(unsigned(a) + unsigned(b));

                when "001" =>
                    if funct7 = F7_ZERO then  -- SLLI
                        result <= std_logic_vector(shift_left(unsigned(a), shamt));
                    elsif funct7 = F7_ROL then  -- CLZ/CTZ/CPOP/SEXT.B/SEXT.H
                        case b(4 downto 0) is
                            when "00000" =>  -- CLZ
                                cnt := 0;
                                for i in 31 downto 0 loop
                                    if a(i) = '0' then
                                        cnt := cnt + 1;
                                    else
                                        exit;
                                    end if;
                                end loop;
                                result <= std_logic_vector(to_unsigned(cnt, 32));
                            when "00001" =>  -- CTZ
                                cnt := 0;
                                for i in 0 to 31 loop
                                    if a(i) = '0' then
                                        cnt := cnt + 1;
                                    else
                                        exit;
                                    end if;
                                end loop;
                                result <= std_logic_vector(to_unsigned(cnt, 32));
                            when "00010" =>  -- CPOP
                                cnt := 0;
                                for i in 0 to 31 loop
                                    if a(i) = '1' then
                                        cnt := cnt + 1;
                                    end if;
                                end loop;
                                result <= std_logic_vector(to_unsigned(cnt, 32));
                            when "00100" =>  -- SEXT.B
                                result <= std_logic_vector(resize(signed(a(7 downto 0)), 32));
                            when "00101" =>  -- SEXT.H
                                result <= std_logic_vector(resize(signed(a(15 downto 0)), 32));
                            when others =>
                                result <= (others => '0');
                        end case;
                    elsif funct7 = F7_BSET then  -- BSETI
                        result <= std_logic_vector(unsigned(a) or unsigned(onehot));
                    elsif funct7 = F7_BCLR then  -- BCLRI
                        result <= std_logic_vector(unsigned(a) and not unsigned(onehot));
                    elsif funct7 = F7_BINV then  -- BINVI
                        result <= std_logic_vector(unsigned(a) xor unsigned(onehot));
                    else
                        result <= (others => '0');
                    end if;

                when "010" =>  -- SLTI
                    if signed(a) < signed(b) then
                        result <= x"00000001";
                    else
                        result <= x"00000000";
                    end if;

                when "011" =>  -- SLTIU
                    if unsigned(a) < unsigned(b) then
                        result <= x"00000001";
                    else
                        result <= x"00000000";
                    end if;

                when "100" =>  -- XORI
                    result <= std_logic_vector(unsigned(a) xor unsigned(b));

                when "101" =>
                    if funct7 = F7_ZERO then  -- SRLI
                        result <= std_logic_vector(shift_right(unsigned(a), shamt));
                    elsif funct7 = F7_BSET then  -- ORC.B
                        orc := (others => '0');
                        if a(7 downto 0) /= x"00" then
                            orc(7 downto 0) := x"FF";
                        end if;
                        if a(15 downto 8) /= x"00" then
                            orc(15 downto 8) := x"FF";
                        end if;
                        if a(23 downto 16) /= x"00" then
                            orc(23 downto 16) := x"FF";
                        end if;
                        if a(31 downto 24) /= x"00" then
                            orc(31 downto 24) := x"FF";
                        end if;
                        result <= orc;
                    elsif funct7 = F7_BCLR then  -- BEXTI
                        if a(shamt) = '1' then
                            result <= x"00000001";
                        else
                            result <= x"00000000";
                        end if;
                    elsif funct7 = F7_ROL then  -- RORI
                        result <= std_logic_vector(rotate_right(unsigned(a), shamt));
                    elsif funct7 = F7_BINV then  -- REV8
                        result <= a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
                    elsif funct7 = F7_SUB then  -- SRAI
                        result <= std_logic_vector(shift_right(signed(a), shamt));
                    else
                        result <= (others => '0');
                    end if;

                when "110" =>  -- ORI
                    result <= std_logic_vector(unsigned(a) or unsigned(b));

                when "111" =>  -- ANDI
                    result <= std_logic_vector(unsigned(a) and unsigned(b));

                when others =>
                    result <= (others => '0');
            end case;

        elsif opcode = OP then
            case funct3 is
                when "000" =>
                    if funct7 = F7_ZERO then  -- ADD
                        result <= std_logic_vector(unsigned(a) + unsigned(b));
                    elsif funct7 = F7_SUB then  -- SUB
                        result <= std_logic_vector(unsigned(a) - unsigned(b));
                    else
                        result <= (others => '0');
                    end if;

                when "001" =>
                    if funct7 = F7_ZERO then  -- SLL
                        result <= std_logic_vector(shift_left(unsigned(a), shamt));
                    elsif funct7 = F7_BSET then  -- BSET
                        result <= std_logic_vector(unsigned(a) or unsigned(onehot));
                    elsif funct7 = F7_BCLR then  -- BCLR
                        result <= std_logic_vector(unsigned(a) and not unsigned(onehot));
                    elsif funct7 = F7_ROL then  -- ROL
                        result <= std_logic_vector(rotate_left(unsigned(a), shamt));
                    elsif funct7 = F7_BINV then  -- BINV
                        result <= std_logic_vector(unsigned(a) xor unsigned(onehot));
                    else
                        result <= (others => '0');
                    end if;

                when "010" =>
                    if funct7 = F7_ZERO then  -- SLT
                        if signed(a) < signed(b) then
                            result <= x"00000001";
                        else
                            result <= x"00000000";
                        end if;
                    elsif funct7 = F7_SH then  -- SH1ADD
                        result <= std_logic_vector(unsigned(shift_left(unsigned(a), 1)) + unsigned(b));
                    else
                        result <= (others => '0');
                    end if;

                when "011" =>
                    if funct7 = F7_ZERO then  -- SLTU
                        if unsigned(a) < unsigned(b) then
                            result <= x"00000001";
                        else
                            result <= x"00000000";
                        end if;
                    else
                        result <= (others => '0');
                    end if;

                when "100" =>
                    if funct7 = F7_ZERO then  -- XOR
                        result <= std_logic_vector(unsigned(a) xor unsigned(b));
                    elsif funct7 = F7_ZEXT then  -- ZEXT.H
                        result <= std_logic_vector(resize(unsigned(a(15 downto 0)), 32));
                    elsif funct7 = F7_MINM then  -- MIN
                        if signed(a) < signed(b) then
                            result <= a;
                        else
                            result <= b;
                        end if;
                    elsif funct7 = F7_SH then  -- SH2ADD
                        result <= std_logic_vector(unsigned(shift_left(unsigned(a), 2)) + unsigned(b));
                    elsif funct7 = F7_SUB then  -- XNOR
                        result <= std_logic_vector(not (unsigned(a) xor unsigned(b)));
                    else
                        result <= (others => '0');
                    end if;

                when "101" =>
                    if funct7 = F7_ZERO then  -- SRL
                        result <= std_logic_vector(shift_right(unsigned(a), shamt));
                    elsif funct7 = F7_MINM then  -- MINU
                        if unsigned(a) < unsigned(b) then
                            result <= a;
                        else
                            result <= b;
                        end if;
                    elsif funct7 = F7_ZCON then  -- CZERO.EQZ
                        if b = x"00000000" then
                            result <= x"00000000";
                        else
                            result <= a;
                        end if;
                    elsif funct7 = F7_BCLR then  -- BEXT
                        if a(shamt) = '1' then
                            result <= x"00000001";
                        else
                            result <= x"00000000";
                        end if;
                    elsif funct7 = F7_ROL then  -- ROR
                        result <= std_logic_vector(rotate_right(unsigned(a), shamt));
                    elsif funct7 = F7_SUB then  -- SRA
                        result <= std_logic_vector(shift_right(signed(a), shamt));
                    else
                        result <= (others => '0');
                    end if;

                when "110" =>
                    if funct7 = F7_ZERO then  -- OR
                        result <= std_logic_vector(unsigned(a) or unsigned(b));
                    elsif funct7 = F7_MINM then  -- MAX
                        if signed(a) > signed(b) then
                            result <= a;
                        else
                            result <= b;
                        end if;
                    elsif funct7 = F7_SH then  -- SH3ADD
                        result <= std_logic_vector(unsigned(shift_left(unsigned(a), 3)) + unsigned(b));
                    elsif funct7 = F7_SUB then  -- ORN
                        result <= std_logic_vector(unsigned(a) or not unsigned(b));
                    else
                        result <= (others => '0');
                    end if;

                when "111" =>
                    if funct7 = F7_ZERO then  -- AND
                        result <= std_logic_vector(unsigned(a) and unsigned(b));
                    elsif funct7 = F7_MINM then  -- MAXU
                        if unsigned(a) > unsigned(b) then
                            result <= a;
                        else
                            result <= b;
                        end if;
                    elsif funct7 = F7_ZCON then  -- CZERO.NEZ
                        if b /= x"00000000" then
                            result <= x"00000000";
                        else
                            result <= a;
                        end if;
                    elsif funct7 = F7_SUB then  -- ANDN
                        result <= std_logic_vector(unsigned(a) and not unsigned(b));
                    else
                        result <= (others => '0');
                    end if;

                when others =>
                    result <= (others => '0');
            end case;

        elsif opcode = LUI then
            result <= b;

        elsif opcode = AUIPC then
            result <= std_logic_vector(unsigned(pc) + unsigned(b));

        else
            result <= (others => '0');
        end if;
    end process;

end architecture rtl;
