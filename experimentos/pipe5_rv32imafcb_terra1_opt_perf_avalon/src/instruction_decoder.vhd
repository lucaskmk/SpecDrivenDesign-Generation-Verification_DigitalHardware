library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity instruction_decoder is
    port(
        valid         : in  std_logic;
        instr         : in  std_logic_vector(31 downto 0);
        rs1_index     : out std_logic_vector(4 downto 0);
        rs2_index     : out std_logic_vector(4 downto 0);
        rs3_index     : out std_logic_vector(4 downto 0);
        rd_index      : out std_logic_vector(4 downto 0);
        src1_kind     : out std_logic_vector(1 downto 0);
        src2_kind     : out std_logic_vector(1 downto 0);
        src3_kind     : out std_logic_vector(1 downto 0);
        dst_kind      : out std_logic_vector(1 downto 0);
        immediate     : out std_logic_vector(31 downto 0);
        operation     : out std_logic_vector(7 downto 0);
        mem_read      : out std_logic;
        mem_write     : out std_logic;
        mem_width     : out std_logic_vector(1 downto 0);
        load_unsigned : out std_logic;
        uses_rm       : out std_logic;
        serializing   : out std_logic;
        illegal       : out std_logic
    );
end entity instruction_decoder;

architecture rtl of instruction_decoder is
    constant KIND_NONE : std_logic_vector(1 downto 0) := "00";
    constant KIND_X    : std_logic_vector(1 downto 0) := "01";
    constant KIND_F    : std_logic_vector(1 downto 0) := "10";
begin
    rs1_index <= instr(19 downto 15);
    rs2_index <= instr(24 downto 20);
    rs3_index <= instr(31 downto 27);
    rd_index  <= instr(11 downto 7);

    decode : process(all)
        variable opcode, f3, f7, rs2, csr_addr : natural;
        variable op : natural range 0 to 255;
        variable s1, s2, s3, dst : std_logic_vector(1 downto 0);
        variable imm : std_logic_vector(31 downto 0);
        variable imm_s : std_logic_vector(11 downto 0);
        variable imm_b : std_logic_vector(12 downto 0);
        variable imm_j : std_logic_vector(20 downto 0);
        variable width_v : std_logic_vector(1 downto 0);
        variable read_v, write_v, unsigned_v : std_logic;
        variable rm_v, serial_v : std_logic;
        variable csr_supported, csr_write : boolean;
    begin
        op := 0;
        s1 := KIND_NONE;
        s2 := KIND_NONE;
        s3 := KIND_NONE;
        dst := KIND_NONE;
        imm := (others => '0');
        width_v := "00";
        read_v := '0';
        write_v := '0';
        unsigned_v := '0';
        rm_v := '0';
        serial_v := '0';

        imm_s := instr(31 downto 25) & instr(11 downto 7);
        imm_b := instr(31) & instr(7) & instr(30 downto 25) &
                 instr(11 downto 8) & '0';
        imm_j := instr(31) & instr(19 downto 12) & instr(20) &
                 instr(30 downto 21) & '0';

        if valid = '1' then
            opcode := to_integer(unsigned(instr(6 downto 0)));
            f3 := to_integer(unsigned(instr(14 downto 12)));
            f7 := to_integer(unsigned(instr(31 downto 25)));
            rs2 := to_integer(unsigned(instr(24 downto 20)));
            csr_addr := to_integer(unsigned(instr(31 downto 20)));

            case opcode is
                when 16#37# =>
                    op := 16#02#;
                    dst := KIND_X;
                    imm := instr(31 downto 12) & x"000";

                when 16#17# =>
                    op := 16#03#;
                    dst := KIND_X;
                    imm := instr(31 downto 12) & x"000";

                when 16#6F# =>
                    op := 16#04#;
                    dst := KIND_X;
                    imm := std_logic_vector(resize(signed(imm_j), 32));

                when 16#67# =>
                    if f3 = 0 then
                        op := 16#05#;
                        s1 := KIND_X;
                        dst := KIND_X;
                        imm := std_logic_vector(
                            resize(signed(instr(31 downto 20)), 32)
                        );
                    end if;

                when 16#63# =>
                    case f3 is
                        when 0 => op := 16#06#;
                        when 1 => op := 16#07#;
                        when 4 => op := 16#08#;
                        when 5 => op := 16#09#;
                        when 6 => op := 16#0A#;
                        when 7 => op := 16#0B#;
                        when others => null;
                    end case;
                    s1 := KIND_X;
                    s2 := KIND_X;
                    imm := std_logic_vector(resize(signed(imm_b), 32));

                when 16#03# =>
                    case f3 is
                        when 0 =>
                            op := 16#0C#;
                            width_v := "00";
                        when 1 =>
                            op := 16#0D#;
                            width_v := "01";
                        when 2 =>
                            op := 16#0E#;
                            width_v := "10";
                        when 4 =>
                            op := 16#0F#;
                            width_v := "00";
                            unsigned_v := '1';
                        when 5 =>
                            op := 16#10#;
                            width_v := "01";
                            unsigned_v := '1';
                        when others => null;
                    end case;
                    s1 := KIND_X;
                    dst := KIND_X;
                    read_v := '1';
                    imm := std_logic_vector(
                        resize(signed(instr(31 downto 20)), 32)
                    );

                when 16#23# =>
                    case f3 is
                        when 0 =>
                            op := 16#11#;
                            width_v := "00";
                        when 1 =>
                            op := 16#12#;
                            width_v := "01";
                        when 2 =>
                            op := 16#13#;
                            width_v := "10";
                        when others => null;
                    end case;
                    s1 := KIND_X;
                    s2 := KIND_X;
                    write_v := '1';
                    imm := std_logic_vector(resize(signed(imm_s), 32));

                when 16#2F# =>
                    if f3 = 2 then
                        s1 := KIND_X;
                        dst := KIND_X;
                        width_v := "10";
                        serial_v := '1';
                        case to_integer(unsigned(instr(31 downto 27))) is
                            when 16#02# =>
                                if rs2 = 0 then
                                    op := 16#B0#; -- LR.W
                                end if;
                            when 16#03# => op := 16#B1#; s2 := KIND_X; -- SC.W
                            when 16#01# => op := 16#B2#; s2 := KIND_X; -- AMOSWAP.W
                            when 16#00# => op := 16#B3#; s2 := KIND_X; -- AMOADD.W
                            when 16#04# => op := 16#B4#; s2 := KIND_X; -- AMOXOR.W
                            when 16#0C# => op := 16#B5#; s2 := KIND_X; -- AMOAND.W
                            when 16#08# => op := 16#B6#; s2 := KIND_X; -- AMOOR.W
                            when 16#10# => op := 16#B7#; s2 := KIND_X; -- AMOMIN.W
                            when 16#14# => op := 16#B8#; s2 := KIND_X; -- AMOMAX.W
                            when 16#18# => op := 16#B9#; s2 := KIND_X; -- AMOMINU.W
                            when 16#1C# => op := 16#BA#; s2 := KIND_X; -- AMOMAXU.W
                            when others => null;
                        end case;
                    end if;

                when 16#0F# =>
                    if f3 = 0 then
                        op := 16#01#;
                    elsif f3 = 1 then
                        op := 16#A9#;
                        serial_v := '1';
                    end if;

                when 16#33# =>
                    s1 := KIND_X;
                    s2 := KIND_X;
                    dst := KIND_X;
                    case f7 is
                        when 16#00# =>
                            op := 16#20# + f3;
                        when 16#20# =>
                            case f3 is
                                when 0 => op := 16#28#;
                                when 4 => op := 16#29#;
                                when 5 => op := 16#2A#;
                                when 6 => op := 16#2B#;
                                when 7 => op := 16#2C#;
                                when others => null;
                            end case;
                        when 16#01# =>
                            op := 16#2D# + f3;
                        when 16#10# =>
                            case f3 is
                                when 2 => op := 16#35#;
                                when 4 => op := 16#36#;
                                when 6 => op := 16#37#;
                                when others => null;
                            end case;
                        when 16#05# =>
                            case f3 is
                                when 4 => op := 16#38#;
                                when 5 => op := 16#39#;
                                when 6 => op := 16#3A#;
                                when 7 => op := 16#3B#;
                                when others => null;
                            end case;
                        when 16#04# =>
                            if f3 = 4 and rs2 = 0 then
                                op := 16#3C#;
                                s2 := KIND_NONE;
                            end if;
                        when 16#30# =>
                            if f3 = 1 then
                                op := 16#3D#;
                            elsif f3 = 5 then
                                op := 16#3E#;
                            end if;
                        when 16#24# =>
                            if f3 = 1 then
                                op := 16#3F#;
                            elsif f3 = 5 then
                                op := 16#40#;
                            end if;
                        when 16#34# =>
                            if f3 = 1 then
                                op := 16#41#;
                            end if;
                        when 16#14# =>
                            if f3 = 1 then
                                op := 16#42#;
                            end if;
                        when 16#07# =>
                            if f3 = 5 then
                                op := 16#43#;
                            elsif f3 = 7 then
                                op := 16#44#;
                            end if;
                        when others => null;
                    end case;

                when 16#13# =>
                    s1 := KIND_X;
                    dst := KIND_X;
                    imm := std_logic_vector(
                        resize(signed(instr(31 downto 20)), 32)
                    );
                    case f3 is
                        when 0 => op := 16#50#;
                        when 2 => op := 16#51#;
                        when 3 => op := 16#52#;
                        when 4 => op := 16#53#;
                        when 6 => op := 16#54#;
                        when 7 => op := 16#55#;
                        when 1 =>
                            case f7 is
                                when 16#00# => op := 16#56#;
                                when 16#30# =>
                                    case rs2 is
                                        when 0 => op := 16#59#;
                                        when 1 => op := 16#5A#;
                                        when 2 => op := 16#5B#;
                                        when 4 => op := 16#5C#;
                                        when 5 => op := 16#5D#;
                                        when others => null;
                                    end case;
                                when 16#24# => op := 16#61#;
                                when 16#34# => op := 16#63#;
                                when 16#14# => op := 16#64#;
                                when others => null;
                            end case;
                        when 5 =>
                            case f7 is
                                when 16#00# => op := 16#57#;
                                when 16#20# => op := 16#58#;
                                when 16#30# => op := 16#5E#;
                                when 16#14# =>
                                    if rs2 = 7 then
                                        op := 16#5F#;
                                    end if;
                                when 16#34# =>
                                    if rs2 = 24 then
                                        op := 16#60#;
                                    end if;
                                when 16#24# => op := 16#62#;
                                when others => null;
                            end case;
                        when others => null;
                    end case;

                when 16#07# =>
                    if f3 = 2 then
                        op := 16#70#;
                        s1 := KIND_X;
                        dst := KIND_F;
                        read_v := '1';
                        width_v := "10";
                        imm := std_logic_vector(
                            resize(signed(instr(31 downto 20)), 32)
                        );
                    end if;

                when 16#27# =>
                    if f3 = 2 then
                        op := 16#71#;
                        s1 := KIND_X;
                        s2 := KIND_F;
                        write_v := '1';
                        width_v := "10";
                        imm := std_logic_vector(resize(signed(imm_s), 32));
                    end if;

                when 16#43# | 16#47# | 16#4B# | 16#4F# =>
                    if instr(26 downto 25) = "00" then
                        case opcode is
                            when 16#43# => op := 16#72#;
                            when 16#47# => op := 16#73#;
                            when 16#4B# => op := 16#74#;
                            when 16#4F# => op := 16#75#;
                            when others => null;
                        end case;
                        s1 := KIND_F;
                        s2 := KIND_F;
                        s3 := KIND_F;
                        dst := KIND_F;
                        rm_v := '1';
                    end if;

                when 16#53# =>
                    case f7 is
                        when 16#00# | 16#04# | 16#08# | 16#0C# =>
                            case f7 is
                                when 16#00# => op := 16#76#;
                                when 16#04# => op := 16#77#;
                                when 16#08# => op := 16#78#;
                                when 16#0C# => op := 16#79#;
                                when others => null;
                            end case;
                            s1 := KIND_F;
                            s2 := KIND_F;
                            dst := KIND_F;
                            rm_v := '1';

                        when 16#2C# =>
                            if rs2 = 0 then
                                op := 16#7A#;
                                s1 := KIND_F;
                                dst := KIND_F;
                                rm_v := '1';
                            end if;

                        when 16#10# =>
                            case f3 is
                                when 0 => op := 16#7B#;
                                when 1 => op := 16#7C#;
                                when 2 => op := 16#7D#;
                                when others => null;
                            end case;
                            s1 := KIND_F;
                            s2 := KIND_F;
                            dst := KIND_F;

                        when 16#14# =>
                            if f3 = 0 then
                                op := 16#7E#;
                            elsif f3 = 1 then
                                op := 16#7F#;
                            end if;
                            s1 := KIND_F;
                            s2 := KIND_F;
                            dst := KIND_F;

                        when 16#50# =>
                            case f3 is
                                when 2 => op := 16#80#;
                                when 1 => op := 16#81#;
                                when 0 => op := 16#82#;
                                when others => null;
                            end case;
                            s1 := KIND_F;
                            s2 := KIND_F;
                            dst := KIND_X;

                        when 16#60# =>
                            if rs2 = 0 then
                                op := 16#83#;
                            elsif rs2 = 1 then
                                op := 16#84#;
                            end if;
                            s1 := KIND_F;
                            dst := KIND_X;
                            rm_v := '1';

                        when 16#68# =>
                            if rs2 = 0 then
                                op := 16#85#;
                            elsif rs2 = 1 then
                                op := 16#86#;
                            end if;
                            s1 := KIND_X;
                            dst := KIND_F;
                            rm_v := '1';

                        when 16#70# =>
                            if rs2 = 0 then
                                if f3 = 0 then
                                    op := 16#87#;
                                elsif f3 = 1 then
                                    op := 16#88#;
                                end if;
                                s1 := KIND_F;
                                dst := KIND_X;
                            end if;

                        when 16#78# =>
                            if rs2 = 0 and f3 = 0 then
                                op := 16#89#;
                                s1 := KIND_X;
                                dst := KIND_F;
                            end if;

                        when others => null;
                    end case;

                when 16#73# =>
                    if f3 = 0 then
                        case instr is
                            when x"00000073" => op := 16#A6#;
                            when x"00100073" => op := 16#A7#;
                            when x"30200073" => op := 16#A8#;
                            when x"10500073" => op := 16#01#; serial_v := '0'; -- WFI as NOP
                            when others => null;
                        end case;
                        serial_v := '1';
                    else
                        csr_supported := false;
                        case csr_addr is
                            when 16#001# | 16#002# | 16#003# |
                                 16#300# | 16#301# | 16#302# | 16#303# |
                                 16#304# | 16#305# | 16#306# | 16#30A# |
                                 16#310# | 16#320# |
                                 16#340# | 16#341# | 16#342# | 16#343# | 16#344# |
                                 16#3A0# to 16#3A3# | 16#3B0# to 16#3BF# |
                                 16#7A0# | 16#7A1# |
                                 16#B00# | 16#B80# | 16#B02# | 16#B82# |
                                 16#C00# | 16#C80# | 16#C02# | 16#C82# |
                                 16#F11# to 16#F15# =>
                                csr_supported := true;
                            when others => null;
                        end case;

                        csr_write := false;
                        case f3 is
                            when 1 =>
                                op := 16#A0#;
                                csr_write := true;
                            when 2 =>
                                op := 16#A1#;
                                csr_write := instr(19 downto 15) /= "00000";
                            when 3 =>
                                op := 16#A2#;
                                csr_write := instr(19 downto 15) /= "00000";
                            when 5 =>
                                op := 16#A3#;
                                csr_write := true;
                            when 6 =>
                                op := 16#A4#;
                                csr_write := instr(19 downto 15) /= "00000";
                            when 7 =>
                                op := 16#A5#;
                                csr_write := instr(19 downto 15) /= "00000";
                            when others => null;
                        end case;

                        if not csr_supported or
                           (csr_write and instr(31 downto 30) = "11" and
                            (csr_addr < 16#F11# or csr_addr > 16#F15#)) then
                            op := 0;
                        end if;

                        if f3 = 1 or f3 = 2 or f3 = 3 then
                            s1 := KIND_X;
                        elsif f3 = 5 or f3 = 6 or f3 = 7 then
                            imm := std_logic_vector(
                                resize(unsigned(instr(19 downto 15)), 32)
                            );
                        end if;
                        dst := KIND_X;
                        serial_v := '1';
                    end if;

                when others => null;
            end case;

            if rm_v = '1' and (f3 = 5 or f3 = 6) then
                op := 0;
            end if;
        end if;

        src1_kind     <= KIND_NONE;
        src2_kind     <= KIND_NONE;
        src3_kind     <= KIND_NONE;
        dst_kind      <= KIND_NONE;
        immediate     <= (others => '0');
        operation     <= x"00";
        mem_read      <= '0';
        mem_write     <= '0';
        mem_width     <= "00";
        load_unsigned <= '0';
        uses_rm       <= '0';
        serializing   <= '0';
        illegal       <= '0';

        if valid = '1' then
            if op = 0 then
                illegal <= '1';
            else
                src1_kind     <= s1;
                src2_kind     <= s2;
                src3_kind     <= s3;
                dst_kind      <= dst;
                immediate     <= imm;
                operation     <= std_logic_vector(to_unsigned(op, 8));
                mem_read      <= read_v;
                mem_write     <= write_v;
                mem_width     <= width_v;
                load_unsigned <= unsigned_v;
                uses_rm       <= rm_v;
                serializing   <= serial_v;
            end if;
        end if;
    end process decode;
end architecture rtl;
