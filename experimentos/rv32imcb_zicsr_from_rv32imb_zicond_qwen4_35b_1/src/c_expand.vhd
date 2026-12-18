-- src/c_expand.vhd
-- Pure combinational RV32C decompressor and compressed-encoding classifier.
-- The raw 32-bit fetch word is classified by instr_fetch(1:0); when the
-- instruction is 16 bits long the canonical 32-bit RV32I instruction is
-- rebuilt, or the encoding is flagged as reserved (benign NOP emitted).

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity c_expand is
    port(
        instr_fetch : in  std_logic_vector(31 downto 0);
        instr32     : out std_logic_vector(31 downto 0);
        is_compr    : out std_logic;
        illegal     : out std_logic
    );
end entity c_expand;

architecture rtl of c_expand is
begin

    process(instr_fetch)
        variable ci   : std_logic_vector(15 downto 0);
        variable f3   : std_logic_vector(2 downto 0);
        variable quad : std_logic_vector(1 downto 0);
        variable rd5  : std_logic_vector(4 downto 0);  -- ci(11:7), 5-bit field
        variable rp   : std_logic_vector(4 downto 0);  -- "01" & ci(4:2)
        variable rs1p : std_logic_vector(4 downto 0);  -- "01" & ci(9:7)
        variable rs25 : std_logic_vector(4 downto 0);  -- ci(6:2), 5-bit field
        variable ext  : std_logic;                     -- ci(12), sign bit
        variable res  : std_logic_vector(31 downto 0);
        variable ill  : std_logic;
    begin
        -- Defaults: 32-bit pass-through, no trap.
        is_compr <= '0';
        illegal   <= '0';
        instr32   <= instr_fetch;

        ci   := instr_fetch(15 downto 0);
        f3   := ci(15 downto 13);
        quad := ci(1 downto 0);
        rd5  := ci(11 downto 7);
        rp   := "01" & ci(4 downto 2);
        rs1p := "01" & ci(9 downto 7);
        rs25 := ci(6 downto 2);
        ext  := ci(12);

        if instr_fetch(1 downto 0) /= "11" then
            is_compr <= '1';
            res := x"00000013";
            ill := '1';

            case quad is
                -------------------------------------------------
                -- Quadrant 0: ci(1:0) = "00"
                -------------------------------------------------
                when "00" =>
                    case f3 is
                        when "000" =>
                            -- C.ADDI4SPN: addi rd', x2, nzuimm
                            if ci(12 downto 5) = "00000000" then
                                res := x"00000013";
                                ill := '1';
                            else
                                res := "00" & ci(10 downto 7) & ci(12 downto 11)
                                       & ci(5) & ci(6) & "00"
                                       & "00010" & "000" & rp & "0010011";
                                ill := '0';
                            end if;
                        when "010" =>
                            -- C.LW: lw rd', uimm(rs1')
                            res := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00"
                                   & rs1p & "010" & rp & "0000011";
                            ill := '0';
                        when "110" =>
                            -- C.SW: sw rs2', uimm(rs1')
                            res := '0' & "0000" & ci(5) & ci(12)
                                   & rp & rs1p & "010"
                                   & ci(11) & ci(10) & ci(6) & "00" & "0100011";
                            ill := '0';
                        when others =>
                            -- Reserved funct3 in quadrant 0.
                            res := x"00000013";
                            ill := '1';
                    end case;

                -------------------------------------------------
                -- Quadrant 1: ci(1:0) = "01"
                -------------------------------------------------
                when "01" =>
                    case f3 is
                        when "000" =>
                            -- C.ADDI / C.NOP: addi rd, rd, imm6
                            -- OP-IMM layout: imm[11:0] | rs1 | funct3 | rd | opcode
                            -- imm[11:5] = ci(12) repeated 7 times, imm[4:0] = ci(6:2)
                            res := ext & ext & ext & ext & ext & ext & ext
                                   & rs25 & rd5 & "000" & rd5 & "0010011";
                            ill := '0';
                        when "001" =>
                            -- C.JAL: jal x1, jimm12
                            res := ext
                                   & ci(8) & ci(10) & ci(9) & ci(6) & ci(7)
                                   & ci(2) & ci(11) & ci(5) & ci(4) & ci(3)
                                   & ext
                                   & ext & ext & ext & ext & ext & ext & ext & ext
                                   & "00001" & "1101111";
                            ill := '0';
                        when "010" =>
                            -- C.LI: addi rd, x0, imm6
                            res := ext & ext & ext & ext & ext & ext & ext
                                   & rs25 & "00000" & "000" & rd5 & "0010011";
                            ill := '0';
                        when "011" =>
                            if rd5 = "00010" then
                                if ext = '1' or ci(6 downto 2) /= "00000" then
                                    -- C.ADDI16SP: addi x2, x2, imm10
                                    -- imm = ext,ext,ext,ci(4),ci(3),ci(5),ci(2),ci(6),"0000"
                                    res := ext & ext & ext
                                           & ci(4) & ci(3) & ci(5) & ci(2)
                                           & ci(6) & "0000"
                                           & "00010" & "000" & "00010" & "0010011";
                                    ill := '0';
                                else
                                    -- C.ADDI16SP with imm = 0: reserved.
                                    res := x"00000013";
                                    ill := '1';
                                end if;
                            else
                                -- C.LUI: lui rd, uimm17 (rd = x0 is a HINT).
                                -- bits 31:17 = ci(12) repeated 15 times,
                                -- bits 16:12 = ci(6:2), bits 11:7 = rd.
                                res := ext & ext & ext & ext & ext & ext & ext & ext
                                       & ext & ext & ext & ext & ext & ext & ext
                                       & ci(6 downto 2) & rd5 & "0110111";
                                ill := '0';
                            end if;
                        when "100" =>
                            case ci(11 downto 10) is
                                when "00" =>
                                    if ext = '0' then
                                        -- C.SRLI
                                        res := "0000000" & rs25 & rs1p & "101"
                                               & rs1p & "0010011";
                                        ill := '0';
                                    else
                                        res := x"00000013";
                                        ill := '1';
                                    end if;
                                when "01" =>
                                    if ext = '0' then
                                        -- C.SRAI
                                        res := "0100000" & rs25 & rs1p & "101"
                                               & rs1p & "0010011";
                                        ill := '0';
                                    else
                                        res := x"00000013";
                                        ill := '1';
                                    end if;
                                when "10" =>
                                    -- C.ANDI (legal for any ci(12))
                                    res := ext & ext & ext & ext & ext & ext & ext
                                           & rs25 & rs1p & "111" & rs1p & "0010011";
                                    ill := '0';
                                when others =>
                                    if ext = '0' then
                                        ill := '0';
                                        case ci(6 downto 5) is
                                            when "00" =>
                                                -- C.SUB
                                                res := "0100000" & rp & rs1p & "000"
                                                       & rs1p & "0110011";
                                            when "01" =>
                                                -- C.XOR
                                                res := "0000000" & rp & rs1p & "100"
                                                       & rs1p & "0110011";
                                            when "10" =>
                                                -- C.OR
                                                res := "0000000" & rp & rs1p & "110"
                                                       & rs1p & "0110011";
                                            when others =>
                                                -- C.AND
                                                res := "0000000" & rp & rs1p & "111"
                                                       & rs1p & "0110011";
                                        end case;
                                    else
                                        res := x"00000013";
                                        ill := '1';
                                    end if;
                            end case;
                        when "101" =>
                            -- C.J: jal x0, jimm12
                            res := ext
                                   & ci(8) & ci(10) & ci(9) & ci(6) & ci(7)
                                   & ci(2) & ci(11) & ci(5) & ci(4) & ci(3)
                                   & ext
                                   & ext & ext & ext & ext & ext & ext & ext & ext
                                   & "00000" & "1101111";
                            ill := '0';
                        when "110" =>
                            -- C.BEQZ: beq rs1', x0, bimm9
                            res := ext & ext & ext & ext
                                   & ci(6) & ci(5) & ci(2)
                                   & "00000" & rs1p & "000"
                                   & ci(11) & ci(10) & ci(4) & ci(3) & ext
                                   & "1100011";
                            ill := '0';
                        when "111" =>
                            -- C.BNEZ: bne rs1', x0, bimm9
                            res := ext & ext & ext & ext
                                   & ci(6) & ci(5) & ci(2)
                                   & "00000" & rs1p & "001"
                                   & ci(11) & ci(10) & ci(4) & ci(3) & ext
                                   & "1100011";
                            ill := '0';
                        when others =>
                            res := x"00000013";
                            ill := '1';
                    end case;

                -------------------------------------------------
                -- Quadrant 2: ci(1:0) = "10"
                -------------------------------------------------
                when "10" =>
                    case f3 is
                        when "000" =>
                            if ext = '0' then
                                -- C.SLLI: slli rd, rd, shamt (rd = x0 is a HINT)
                                res := "0000000" & rs25 & rd5 & "001"
                                       & rd5 & "0010011";
                                ill := '0';
                            else
                                res := x"00000013";
                                ill := '1';
                            end if;
                        when "010" =>
                            if rd5 /= "00000" then
                                -- C.LWSP: lw rd, uimm8(x2)
                                res := "0000" & ci(3) & ci(2) & ext
                                       & ci(6) & ci(5) & ci(4) & "00"
                                       & "00010" & "010" & rd5 & "0000011";
                                ill := '0';
                            else
                                res := x"00000013";
                                ill := '1';
                            end if;
                        when "100" =>
                            if ext = '0' then
                                if rd5 /= "00000" then
                                    if ci(6 downto 2) /= "00000" then
                                        -- C.MV: add rd, x0, rs2
                                        res := "0000000" & rs25 & "00000" & "000"
                                               & rd5 & "0110011";
                                        ill := '0';
                                    else
                                        -- C.JR: jalr x0, 0(rs1)
                                        res := "000000000000" & rd5 & "000"
                                               & "00000" & "1100111";
                                        ill := '0';
                                    end if;
                                else
                                    if ci(6 downto 2) /= "00000" then
                                        -- HINT: add x0, x0, rs2
                                        res := "0000000" & rs25 & "00000" & "000"
                                               & "00000" & "0110011";
                                        ill := '0';
                                    else
                                        res := x"00000013";
                                        ill := '1';
                                    end if;
                                end if;
                            else
                                if rd5 /= "00000" then
                                    if ci(6 downto 2) /= "00000" then
                                        -- C.ADD: add rd, rd, rs2
                                        res := "0000000" & rs25 & rd5 & "000"
                                               & rd5 & "0110011";
                                        ill := '0';
                                    else
                                        -- C.JALR: jalr x1, 0(rs1)
                                        res := "000000000000" & rd5 & "000"
                                               & "00001" & "1100111";
                                        ill := '0';
                                    end if;
                                else
                                    if ci(6 downto 2) = "00000" then
                                        -- C.EBREAK
                                        res := x"00100073";
                                        ill := '0';
                                    else
                                        -- HINT: add x0, x0, rs2
                                        res := "0000000" & rs25 & "00000" & "000"
                                               & "00000" & "0110011";
                                        ill := '0';
                                    end if;
                                end if;
                            end if;
                        when "110" =>
                            -- C.SWSP: sw rs2, uimm8(x2)
                            res := '0' & "000" & ci(8) & ci(7) & ext
                                   & rs25 & "00010" & "010"
                                   & ci(11) & ci(10) & ci(9) & "00" & "0100011";
                            ill := '0';
                        when others =>
                            -- Reserved funct3 in quadrant 2.
                            res := x"00000013";
                            ill := '1';
                    end case;

                when others =>
                    -- Unreachable: ci(1:0) = "11" takes the 32-bit path.
                    res := x"00000013";
                    ill := '1';
            end case;

            instr32 <= res;
            illegal <= ill;
        end if;
    end process;

end architecture rtl;
