library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity ctrl is
    port(
        instr : in std_logic_vector(31 downto 0);
        rs1_data : in std_logic_vector(31 downto 0);
        rs2_data : in std_logic_vector(31 downto 0);
        reg_write : out std_logic;
        wb_sel : out std_logic_vector(1 downto 0);
        alu_src : out std_logic;
        imm_sel : out std_logic_vector(2 downto 0);
        pc_src : out std_logic_vector(1 downto 0);
        branch_taken : out std_logic;
        mem_write : out std_logic;
        mem_width : out std_logic_vector(1 downto 0);
        load_sel : out std_logic_vector(2 downto 0)
    );
end ctrl;

architecture rtl of ctrl is
    constant OP_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OP_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OP_OPIMM  : std_logic_vector(6 downto 0) := "0010011";
    constant OP_OP     : std_logic_vector(6 downto 0) := "0110011";
    constant OP_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OP_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OP_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OP_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OP_BRANCH : std_logic_vector(6 downto 0) := "1100011";
begin

    process(instr, rs1_data, rs2_data)
        variable opcode    : std_logic_vector(6 downto 0);
        variable funct3    : std_logic_vector(2 downto 0);
        variable funct7    : std_logic_vector(6 downto 0);
        variable rs2_field : std_logic_vector(4 downto 0);
        variable ok        : std_logic;
        variable taken     : std_logic;
    begin
        opcode    := instr(6 downto 0);
        funct3    := instr(14 downto 12);
        funct7    := instr(31 downto 25);
        rs2_field := instr(24 downto 20);

        -- INERT defaults: no register write, no memory write, sequential PC,
        -- ALU result write-back, register second operand, I immediate form.
        reg_write    <= '0';
        wb_sel       <= "00";
        alu_src      <= '0';
        imm_sel      <= "000";
        pc_src       <= "00";
        branch_taken <= '0';
        mem_write    <= '0';
        mem_width    <= "00";
        load_sel     <= "000";
        ok           := '0';
        taken        := '0';

        case opcode is

            when OP_LOAD =>
                case funct3 is
                    when "000" =>                -- LB
                        ok        := '1';
                        mem_width <= "00";
                        load_sel  <= "000";
                    when "001" =>                -- LH
                        ok        := '1';
                        mem_width <= "01";
                        load_sel  <= "001";
                    when "010" =>                -- LW
                        ok        := '1';
                        mem_width <= "10";
                        load_sel  <= "010";
                    when "100" =>                -- LBU
                        ok        := '1';
                        mem_width <= "00";
                        load_sel  <= "011";
                    when "101" =>                -- LHU
                        ok        := '1';
                        mem_width <= "01";
                        load_sel  <= "100";
                    when others =>               -- 011, 110, 111 -> INERT
                        ok := '0';
                end case;
                if ok = '1' then
                    reg_write <= '1';
                    wb_sel    <= "10";
                    alu_src   <= '1';
                    imm_sel   <= "000";
                end if;

            when OP_STORE =>
                case funct3 is
                    when "000" =>                -- SB
                        ok        := '1';
                        mem_width <= "00";
                    when "001" =>                -- SH
                        ok        := '1';
                        mem_width <= "01";
                    when "010" =>                -- SW
                        ok        := '1';
                        mem_width <= "10";
                    when others =>               -- 011..111 -> INERT
                        ok := '0';
                end case;
                if ok = '1' then
                    mem_write <= '1';
                    alu_src   <= '1';
                    imm_sel   <= "001";
                end if;

            when OP_BRANCH =>
                -- Canonical RISC-V branch encoding:
                --   000 = BEQ, 001 = BNE, 100 = BLT, 101 = BGE,
                --   110 = BLTU, 111 = BGEU.  funct3 = 010 and 011 are
                --   reserved and must decode as INERT.
                case funct3 is
                    when "000" | "001" | "100" | "101" | "110" | "111" =>
                        ok := '1';
                    when others =>               -- 010, 011 reserved -> INERT
                        ok := '0';
                end case;
                if ok = '1' then
                    imm_sel <= "010";
                    case funct3 is
                        when "000" =>            -- BEQ
                            if rs1_data = rs2_data then
                                taken := '1';
                            else
                                taken := '0';
                            end if;
                        when "001" =>            -- BNE
                            if rs1_data /= rs2_data then
                                taken := '1';
                            else
                                taken := '0';
                            end if;
                        when "100" =>            -- BLT (signed)
                            if signed(rs1_data) < signed(rs2_data) then
                                taken := '1';
                            else
                                taken := '0';
                            end if;
                        when "101" =>            -- BGE (signed)
                            if signed(rs1_data) >= signed(rs2_data) then
                                taken := '1';
                            else
                                taken := '0';
                            end if;
                        when "110" =>            -- BLTU (unsigned)
                            if unsigned(rs1_data) < unsigned(rs2_data) then
                                taken := '1';
                            else
                                taken := '0';
                            end if;
                        when others =>           -- BGEU (unsigned)
                            if unsigned(rs1_data) >= unsigned(rs2_data) then
                                taken := '1';
                            else
                                taken := '0';
                            end if;
                    end case;
                    branch_taken <= taken;
                    if taken = '1' then
                        pc_src <= "01";
                    else
                        pc_src <= "00";
                    end if;
                end if;

            when OP_OPIMM =>
                case funct3 is
                    when "000" =>                -- ADDI
                        ok := '1';
                    when "001" =>
                        case funct7 is
                            when "0000000" =>    -- SLLI
                                ok := '1';
                            when "0010100" =>    -- BSETI
                                ok := '1';
                            when "0100100" =>    -- BCLRI
                                ok := '1';
                            when "0110000" =>    -- Zbb unary group
                                case rs2_field is
                                    when "00000" => ok := '1';  -- CLZ
                                    when "00001" => ok := '1';  -- CTZ
                                    when "00010" => ok := '1';  -- CPOP
                                    when "00100" => ok := '1';  -- SEXT.B
                                    when "00101" => ok := '1';  -- SEXT.H
                                    when others  => ok := '0';
                                end case;
                            when "0110100" =>    -- BINVI
                                ok := '1';
                            when others =>       -- INERT
                                ok := '0';
                        end case;
                    when "010" =>                -- SLTI
                        ok := '1';
                    when "011" =>                -- SLTIU
                        ok := '1';
                    when "100" =>                -- XORI
                        ok := '1';
                    when "101" =>
                        case funct7 is
                            when "0000000" =>    -- SRLI
                                ok := '1';
                            when "0100000" =>    -- SRAI
                                ok := '1';
                            when "0100100" =>    -- BEXTI
                                ok := '1';
                            when "0110000" =>    -- RORI
                                ok := '1';
                            when "0010100" =>    -- ORC.B
                                if rs2_field = "00111" then
                                    ok := '1';
                                else
                                    ok := '0';
                                end if;
                            when "0110100" =>    -- REV8
                                if rs2_field = "11000" then
                                    ok := '1';
                                else
                                    ok := '0';
                                end if;
                            when others =>       -- INERT
                                ok := '0';
                        end case;
                    when "110" =>                -- ORI
                        ok := '1';
                    when "111" =>                -- ANDI
                        ok := '1';
                    when others =>
                        ok := '0';
                end case;
                if ok = '1' then
                    reg_write <= '1';
                    wb_sel    <= "00";
                    alu_src   <= '1';
                    imm_sel   <= "000";
                end if;

            when OP_OP =>
                case funct7 is
                    when "0000000" =>            -- RV32I OP
                        case funct3 is
                            when "000" => ok := '1';  -- ADD
                            when "001" => ok := '1';  -- SLL
                            when "010" => ok := '1';  -- SLT
                            when "011" => ok := '1';  -- SLTU
                            when "100" => ok := '1';  -- XOR
                            when "101" => ok := '1';  -- SRL
                            when "110" => ok := '1';  -- OR
                            when "111" => ok := '1';  -- AND
                            when others => ok := '0';
                        end case;
                    when "0100000" =>            -- SUB / XNOR / SRA / ORN / ANDN
                        case funct3 is
                            when "000" => ok := '1';  -- SUB
                            when "100" => ok := '1';  -- XNOR
                            when "101" => ok := '1';  -- SRA
                            when "110" => ok := '1';  -- ORN
                            when "111" => ok := '1';  -- ANDN
                            when others => ok := '0';
                        end case;
                    when "0000001" =>            -- RV32M
                        case funct3 is
                            when "000" => ok := '1';  -- MUL
                            when "001" => ok := '1';  -- MULH
                            when "010" => ok := '1';  -- MULHSU
                            when "011" => ok := '1';  -- MULHU
                            when "100" => ok := '1';  -- DIV
                            when "101" => ok := '1';  -- DIVU
                            when "110" => ok := '1';  -- REM
                            when "111" => ok := '1';  -- REMU
                            when others => ok := '0';
                        end case;
                    when "0000100" =>            -- ZEXT.H
                        if funct3 = "100" and rs2_field = "00000" then
                            ok := '1';
                        else
                            ok := '0';
                        end if;
                    when "0000101" =>            -- MIN / MINU / MAX / MAXU
                        case funct3 is
                            when "100" => ok := '1';  -- MIN
                            when "101" => ok := '1';  -- MINU
                            when "110" => ok := '1';  -- MAX
                            when "111" => ok := '1';  -- MAXU
                            when others => ok := '0';
                        end case;
                    when "0000111" =>            -- Zicond
                        case funct3 is
                            when "101" => ok := '1';  -- CZERO.EQZ
                            when "111" => ok := '1';  -- CZERO.NEZ
                            when others => ok := '0';
                        end case;
                    when "0010000" =>            -- Zba SH1ADD/SH2ADD/SH3ADD
                        case funct3 is
                            when "010" => ok := '1';  -- SH1ADD
                            when "100" => ok := '1';  -- SH2ADD
                            when "110" => ok := '1';  -- SH3ADD
                            when others => ok := '0';
                        end case;
                    when "0010100" =>            -- BSET
                        if funct3 = "001" then
                            ok := '1';
                        else
                            ok := '0';
                        end if;
                    when "0100100" =>            -- BCLR / BEXT
                        case funct3 is
                            when "001" => ok := '1';  -- BCLR
                            when "101" => ok := '1';  -- BEXT
                            when others => ok := '0';
                        end case;
                    when "0110000" =>            -- ROL / ROR
                        case funct3 is
                            when "001" => ok := '1';  -- ROL
                            when "101" => ok := '1';  -- ROR
                            when others => ok := '0';
                        end case;
                    when "0110100" =>            -- BINV
                        if funct3 = "001" then
                            ok := '1';
                        else
                            ok := '0';
                        end if;
                    when others =>               -- INERT
                        ok := '0';
                end case;
                if ok = '1' then
                    reg_write <= '1';
                    wb_sel    <= "00";
                    alu_src   <= '0';
                    imm_sel   <= "000";
                end if;

            when OP_LUI =>
                reg_write <= '1';
                wb_sel    <= "00";
                alu_src   <= '1';
                imm_sel   <= "011";

            when OP_AUIPC =>
                reg_write <= '1';
                wb_sel    <= "00";
                alu_src   <= '1';
                imm_sel   <= "011";

            when OP_JAL =>
                reg_write <= '1';
                wb_sel    <= "01";
                alu_src   <= '0';
                imm_sel   <= "100";
                pc_src    <= "10";

            when OP_JALR =>
                reg_write <= '1';
                wb_sel    <= "01";
                alu_src   <= '1';
                imm_sel   <= "000";
                pc_src    <= "11";

            when others =>
                ok := '0';
        end case;
    end process;

end rtl;
