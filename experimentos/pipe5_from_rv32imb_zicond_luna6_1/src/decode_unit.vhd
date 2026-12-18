library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decode_unit is
    port(
        instr    : in  std_logic_vector(31 downto 0);
        valid    : in  std_logic;
        rs1_addr : out std_logic_vector(4 downto 0);
        rs2_addr : out std_logic_vector(4 downto 0);
        rd_addr  : out std_logic_vector(4 downto 0);
        imm_i    : out std_logic_vector(31 downto 0);
        imm_s    : out std_logic_vector(31 downto 0);
        uses_rs1 : out std_logic;
        uses_rs2 : out std_logic;
        is_load  : out std_logic
    );
end entity decode_unit;

architecture rtl of decode_unit is
begin
    process(all)
        variable recognized : boolean;
        variable source1    : std_logic;
        variable source2    : std_logic;
        variable load_flag  : std_logic;
    begin
        rs1_addr <= (others => '0');
        rs2_addr <= (others => '0');
        rd_addr  <= (others => '0');
        imm_i    <= (others => '0');
        imm_s    <= (others => '0');
        uses_rs1 <= '0';
        uses_rs2 <= '0';
        is_load  <= '0';

        if valid = '1' then
            rs1_addr <= instr(19 downto 15);
            rs2_addr <= instr(24 downto 20);
            rd_addr  <= instr(11 downto 7);
            imm_i    <= std_logic_vector(resize(signed(instr(31 downto 20)), 32));
            imm_s    <= std_logic_vector(
                resize(signed(instr(31 downto 25) & instr(11 downto 7)), 32)
            );

            recognized := false;
            source1 := '0';
            source2 := '0';
            load_flag := '0';

            case instr(6 downto 0) is
                when "0000011" =>  -- Loads
                    case instr(14 downto 12) is
                        when "000" | "001" | "010" | "100" | "101" =>
                            recognized := true;
                            source1 := '1';
                            load_flag := '1';
                        when others =>
                            null;
                    end case;

                when "0100011" =>  -- Stores
                    case instr(14 downto 12) is
                        when "000" | "001" | "010" =>
                            recognized := true;
                            source1 := '1';
                            source2 := '1';
                        when others =>
                            null;
                    end case;

                when "1100011" =>  -- Conditional branches
                    case instr(14 downto 12) is
                        when "000" | "001" | "100" | "101" | "110" | "111" =>
                            recognized := true;
                            source1 := '1';
                            source2 := '1';
                        when others =>
                            null;
                    end case;

                when "1100111" =>  -- JALR
                    if instr(14 downto 12) = "000" then
                        recognized := true;
                        source1 := '1';
                    end if;

                when "0010011" =>  -- OP-IMM
                    case instr(14 downto 12) is
                        when "000" | "010" | "011" | "100" | "110" | "111" =>
                            recognized := true;
                            source1 := '1';

                        when "001" =>
                            if instr(31 downto 25) = "0000000" then
                                recognized := true;  -- SLLI
                            elsif instr(31 downto 25) = "0110000" then
                                case instr(24 downto 20) is
                                    when "00000" | "00001" | "00010" |
                                         "00100" | "00101" =>
                                        recognized := true;  -- CLZ, CTZ, CPOP, SEXT.B/H
                                    when others =>
                                        null;
                                end case;
                            elsif instr(31 downto 25) = "0100100" or
                                  instr(31 downto 25) = "0110100" or
                                  instr(31 downto 25) = "0010100" then
                                recognized := true;  -- BCLRI, BINVI, BSETI
                            end if;

                            if recognized then
                                source1 := '1';
                            end if;

                        when "101" =>
                            if instr(31 downto 25) = "0000000" or
                               instr(31 downto 25) = "0100000" or
                               instr(31 downto 25) = "0110000" then
                                recognized := true;  -- SRLI, SRAI, RORI
                            elsif instr(31 downto 25) = "0010100" and
                                  instr(24 downto 20) = "00111" then
                                recognized := true;  -- ORC.B
                            elsif instr(31 downto 25) = "0110100" and
                                  instr(24 downto 20) = "11000" then
                                recognized := true;  -- REV8
                            elsif instr(31 downto 25) = "0100100" then
                                recognized := true;  -- BEXTI
                            end if;

                            if recognized then
                                source1 := '1';
                            end if;

                        when others =>
                            null;
                    end case;

                when "0110011" =>  -- OP, M, Zba, Zbb, Zbs, and Zicond
                    case instr(31 downto 25) is
                        when "0000000" =>
                            recognized := true;  -- Base OP
                        when "0100000" =>
                            if instr(14 downto 12) = "000" or
                               instr(14 downto 12) = "101" or
                               instr(14 downto 12) = "100" or
                               instr(14 downto 12) = "110" or
                               instr(14 downto 12) = "111" then
                                recognized := true;  -- SUB, SRA, XNOR, ORN, ANDN
                            end if;
                        when "0000001" =>
                            recognized := true;  -- M extension
                        when "0010000" =>
                            if instr(14 downto 12) = "010" or
                               instr(14 downto 12) = "100" or
                               instr(14 downto 12) = "110" then
                                recognized := true;  -- SH1ADD, SH2ADD, SH3ADD
                            end if;
                        when "0000101" =>
                            if instr(14 downto 12) = "100" or
                               instr(14 downto 12) = "101" or
                               instr(14 downto 12) = "110" or
                               instr(14 downto 12) = "111" then
                                recognized := true;  -- MIN, MINU, MAX, MAXU
                            end if;
                        when "0000100" =>
                            if instr(14 downto 12) = "100" and
                               instr(24 downto 20) = "00000" then
                                recognized := true;  -- ZEXT.H
                            end if;
                        when "0110000" =>
                            if instr(14 downto 12) = "001" or
                               instr(14 downto 12) = "101" then
                                recognized := true;  -- ROL, ROR
                            end if;
                        when "0100100" =>
                            if instr(14 downto 12) = "001" or
                               instr(14 downto 12) = "101" then
                                recognized := true;  -- BCLR, BEXT
                            end if;
                        when "0110100" =>
                            if instr(14 downto 12) = "001" then
                                recognized := true;  -- BINV
                            end if;
                        when "0010100" =>
                            if instr(14 downto 12) = "001" then
                                recognized := true;  -- BSET
                            end if;
                        when "0000111" =>
                            if instr(14 downto 12) = "101" or
                               instr(14 downto 12) = "111" then
                                recognized := true;  -- CZERO.EQZ, CZERO.NEZ
                            end if;
                        when others =>
                            null;
                    end case;

                    if recognized then
                        source1 := '1';
                        source2 := '1';
                    end if;

                when others =>
                    null;
            end case;

            if recognized then
                uses_rs1 <= source1;
                uses_rs2 <= source2;
                is_load  <= load_flag;
            end if;
        end if;
    end process;
end architecture rtl;
