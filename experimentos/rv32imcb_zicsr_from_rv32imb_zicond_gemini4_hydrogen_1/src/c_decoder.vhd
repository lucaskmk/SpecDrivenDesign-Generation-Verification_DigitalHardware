library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity c_decoder is
    port(
        instr_raw     : in  std_logic_vector(31 downto 0);
        instr_32      : out std_logic_vector(31 downto 0);
        is_compressed : out std_logic;
        c_illegal     : out std_logic
    );
end c_decoder;

architecture behavioral of c_decoder is
begin
    process(instr_raw)
        variable ci          : std_logic_vector(15 downto 0);
        variable op          : std_logic_vector(1 downto 0);
        variable funct3      : std_logic_vector(2 downto 0);
        variable rd_p        : std_logic_vector(4 downto 0);
        variable rs1_p       : std_logic_vector(4 downto 0);
        variable rs2_p       : std_logic_vector(4 downto 0);
        variable rd_q1_p     : std_logic_vector(4 downto 0);
        variable imm_i12     : std_logic_vector(11 downto 0);
        variable imm_16sp_12 : std_logic_vector(11 downto 0);
        variable imm_lui_20  : std_logic_vector(19 downto 0);
        variable j_imm21     : std_logic_vector(20 downto 0);
        variable b_imm13     : std_logic_vector(12 downto 0);
    begin
        ci     := instr_raw(15 downto 0);
        op     := ci(1 downto 0);
        funct3 := ci(15 downto 13);

        rd_p    := "01" & ci(4 downto 2);
        rs1_p   := "01" & ci(9 downto 7);
        rs2_p   := "01" & ci(4 downto 2);
        rd_q1_p := "01" & ci(9 downto 7);

        imm_i12     := std_logic_vector(resize(signed(ci(12) & ci(6 downto 2)), 12));
        imm_16sp_12 := std_logic_vector(resize(signed(ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000"), 12));
        imm_lui_20  := std_logic_vector(resize(signed(ci(12) & ci(6 downto 2)), 20));
        j_imm21     := std_logic_vector(resize(signed(ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11) & ci(5 downto 3) & '0'), 21));
        b_imm13     := std_logic_vector(resize(signed(ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0'), 13));

        -- Safe defaults for compressed illegal instructions
        instr_32      <= (others => '0');
        is_compressed <= '1';
        c_illegal     <= '1';

        if op = "11" then
            -- Standard 32-bit instruction pass-through
            instr_32      <= instr_raw;
            is_compressed <= '0';
            c_illegal     <= '0';
        elsif op = "00" then
            -- Quadrant 0
            case funct3 is
                when "000" =>
                    -- C.ADDI4SPN
                    if ci(12 downto 5) /= "00000000" then
                        c_illegal <= '0';
                        instr_32  <= "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00" & "00010" & "000" & rd_p & "0010011";
                    end if;
                when "010" =>
                    -- C.LW
                    c_illegal <= '0';
                    instr_32  <= "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00" & rs1_p & "010" & rd_p & "0000011";
                when "110" =>
                    -- C.SW
                    c_illegal <= '0';
                    instr_32  <= "00000" & ci(5) & ci(12) & rs2_p & rs1_p & "010" & ci(11 downto 10) & ci(6) & "00" & "0100011";
                when others =>
                    null;
            end case;
        elsif op = "01" then
            -- Quadrant 1
            case funct3 is
                when "000" =>
                    -- C.NOP / C.ADDI (including HINTs)
                    c_illegal <= '0';
                    instr_32  <= imm_i12 & ci(11 downto 7) & "000" & ci(11 downto 7) & "0010011";
                when "001" =>
                    -- C.JAL
                    c_illegal <= '0';
                    instr_32  <= j_imm21(20) & j_imm21(10 downto 1) & j_imm21(11) & j_imm21(19 downto 12) & "00001" & "1101111";
                when "010" =>
                    -- C.LI (including rd = x0 HINT)
                    c_illegal <= '0';
                    instr_32  <= imm_i12 & "00000" & "000" & ci(11 downto 7) & "0010011";
                when "011" =>
                    if ci(12) = '1' or ci(6 downto 2) /= "00000" then
                        c_illegal <= '0';
                        if ci(11 downto 7) = "00010" then
                            -- C.ADDI16SP
                            instr_32 <= imm_16sp_12 & "00010" & "000" & "00010" & "0010011";
                        else
                            -- C.LUI (including rd = x0 HINT)
                            instr_32 <= imm_lui_20 & ci(11 downto 7) & "0110111";
                        end if;
                    end if;
                when "100" =>
                    case ci(11 downto 10) is
                        when "00" =>
                            -- C.SRLI (including shamt = 0 HINT)
                            if ci(12) = '0' then
                                c_illegal <= '0';
                                instr_32  <= "0000000" & ci(6 downto 2) & rd_q1_p & "101" & rd_q1_p & "0010011";
                            end if;
                        when "01" =>
                            -- C.SRAI (including shamt = 0 HINT)
                            if ci(12) = '0' then
                                c_illegal <= '0';
                                instr_32  <= "0100000" & ci(6 downto 2) & rd_q1_p & "101" & rd_q1_p & "0010011";
                            end if;
                        when "10" =>
                            -- C.ANDI
                            c_illegal <= '0';
                            instr_32  <= imm_i12 & rd_q1_p & "111" & rd_q1_p & "0010011";
                        when "11" =>
                            if ci(12) = '0' then
                                c_illegal <= '0';
                                case ci(6 downto 5) is
                                    when "00" =>
                                        -- C.SUB
                                        instr_32 <= "0100000" & rs2_p & rd_q1_p & "000" & rd_q1_p & "0110011";
                                    when "01" =>
                                        -- C.XOR
                                        instr_32 <= "0000000" & rs2_p & rd_q1_p & "100" & rd_q1_p & "0110011";
                                    when "10" =>
                                        -- C.OR
                                        instr_32 <= "0000000" & rs2_p & rd_q1_p & "110" & rd_q1_p & "0110011";
                                    when "11" =>
                                        -- C.AND
                                        instr_32 <= "0000000" & rs2_p & rd_q1_p & "111" & rd_q1_p & "0110011";
                                    when others =>
                                        c_illegal <= '1';
                                        instr_32  <= (others => '0');
                                end case;
                            end if;
                        when others =>
                            null;
                    end case;
                when "101" =>
                    -- C.J
                    c_illegal <= '0';
                    instr_32  <= j_imm21(20) & j_imm21(10 downto 1) & j_imm21(11) & j_imm21(19 downto 12) & "00000" & "1101111";
                when "110" =>
                    -- C.BEQZ
                    c_illegal <= '0';
                    instr_32  <= b_imm13(12) & b_imm13(10 downto 5) & "00000" & rs1_p & "000" & b_imm13(4 downto 1) & b_imm13(11) & "1100011";
                when "111" =>
                    -- C.BNEZ
                    c_illegal <= '0';
                    instr_32  <= b_imm13(12) & b_imm13(10 downto 5) & "00000" & rs1_p & "001" & b_imm13(4 downto 1) & b_imm13(11) & "1100011";
                when others =>
                    null;
            end case;
        elsif op = "10" then
            -- Quadrant 2
            case funct3 is
                when "000" =>
                    -- C.SLLI (including rd = x0 and shamt = 0 HINTs)
                    if ci(12) = '0' then
                        c_illegal <= '0';
                        instr_32  <= "0000000" & ci(6 downto 2) & ci(11 downto 7) & "001" & ci(11 downto 7) & "0010011";
                    end if;
                when "010" =>
                    -- C.LWSP
                    if ci(11 downto 7) /= "00000" then
                        c_illegal <= '0';
                        instr_32  <= "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00" & "00010" & "010" & ci(11 downto 7) & "0000011";
                    end if;
                when "100" =>
                    if ci(12) = '0' then
                        if ci(6 downto 2) = "00000" then
                            if ci(11 downto 7) /= "00000" then
                                -- C.JR
                                c_illegal <= '0';
                                instr_32  <= x"000" & ci(11 downto 7) & "000" & "00000" & "1100111";
                            end if;
                        else
                            -- C.MV (including rd = x0 HINT)
                            c_illegal <= '0';
                            instr_32  <= "0000000" & ci(6 downto 2) & "00000" & "000" & ci(11 downto 7) & "0110011";
                        end if;
                    else
                        if ci(6 downto 2) = "00000" then
                            if ci(11 downto 7) = "00000" then
                                -- C.EBREAK
                                c_illegal <= '0';
                                instr_32  <= x"00100073";
                            else
                                -- C.JALR
                                c_illegal <= '0';
                                instr_32  <= x"000" & ci(11 downto 7) & "000" & "00001" & "1100111";
                            end if;
                        else
                            -- C.ADD (including rd = x0 HINT)
                            c_illegal <= '0';
                            instr_32  <= "0000000" & ci(6 downto 2) & ci(11 downto 7) & "000" & ci(11 downto 7) & "0110011";
                        end if;
                    end if;
                when "110" =>
                    -- C.SWSP
                    c_illegal <= '0';
                    instr_32  <= "0000" & ci(8 downto 7) & ci(12) & ci(6 downto 2) & "00010" & "010" & ci(11 downto 9) & "00" & "0100011";
                when others =>
                    null;
            end case;
        end if;
    end process;
end behavioral;
