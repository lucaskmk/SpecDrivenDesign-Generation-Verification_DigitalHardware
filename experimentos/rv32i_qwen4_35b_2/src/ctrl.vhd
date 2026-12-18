library ieee;
use ieee.std_logic_1164.all;

entity ctrl is
    port(
        instr        : in  std_logic_vector(31 downto 0);
        cmp_lt_s     : in  std_logic;
        cmp_lt_u     : in  std_logic;
        alu_sel      : out std_logic_vector(3 downto 0);
        reg_write    : out std_logic;
        wb_sel       : out std_logic_vector(1 downto 0);
        branch_taken : out std_logic;
        jal          : out std_logic;
        jalr         : out std_logic;
        data_write   : out std_logic;
        data_width   : out std_logic_vector(1 downto 0);
        load_sel     : out std_logic_vector(2 downto 0)
    );
end ctrl;

architecture rtl of ctrl is

    -- RV32I opcodes
    constant OPC_LUI     : std_logic_vector(6 downto 0) := "0110111";
    constant OPC_AUIPC   : std_logic_vector(6 downto 0) := "0010111";
    constant OPC_JAL     : std_logic_vector(6 downto 0) := "1101111";
    constant OPC_JALR    : std_logic_vector(6 downto 0) := "1100111";
    constant OPC_BRANCH  : std_logic_vector(6 downto 0) := "1100011";
    constant OPC_LOAD    : std_logic_vector(6 downto 0) := "0000011";
    constant OPC_STORE   : std_logic_vector(6 downto 0) := "0100011";
    constant OPC_OPIMM   : std_logic_vector(6 downto 0) := "0010011";
    constant OPC_OP      : std_logic_vector(6 downto 0) := "0110011";

    -- alu_sel encoding
    constant ALU_ADD   : std_logic_vector(3 downto 0) := "0000";
    constant ALU_SLL   : std_logic_vector(3 downto 0) := "0001";
    constant ALU_SLT   : std_logic_vector(3 downto 0) := "0010";
    constant ALU_SLTU  : std_logic_vector(3 downto 0) := "0011";
    constant ALU_XOR   : std_logic_vector(3 downto 0) := "0100";
    constant ALU_SRL   : std_logic_vector(3 downto 0) := "0101";
    constant ALU_OR    : std_logic_vector(3 downto 0) := "0110";
    constant ALU_AND   : std_logic_vector(3 downto 0) := "0111";
    constant ALU_SUB   : std_logic_vector(3 downto 0) := "1000";
    constant ALU_SRA   : std_logic_vector(3 downto 0) := "1001";
    constant ALU_PASSB : std_logic_vector(3 downto 0) := "1010";

    -- wb_sel encoding
    constant WB_ALU  : std_logic_vector(1 downto 0) := "00";
    constant WB_PC4  : std_logic_vector(1 downto 0) := "01";
    constant WB_LOAD : std_logic_vector(1 downto 0) := "10";

    -- data_width encoding
    constant W_BYTE : std_logic_vector(1 downto 0) := "00";
    constant W_HALF : std_logic_vector(1 downto 0) := "01";
    constant W_WORD : std_logic_vector(1 downto 0) := "10";

    -- load_sel encoding
    constant LD_IDLE : std_logic_vector(2 downto 0) := "111";
    constant LD_LB   : std_logic_vector(2 downto 0) := "000";
    constant LD_LBU  : std_logic_vector(2 downto 0) := "001";
    constant LD_LH   : std_logic_vector(2 downto 0) := "010";
    constant LD_LHU  : std_logic_vector(2 downto 0) := "011";
    constant LD_LW   : std_logic_vector(2 downto 0) := "100";

begin

    process(all)
        variable opcode : std_logic_vector(6 downto 0);
        variable funct3 : std_logic_vector(2 downto 0);
        variable funct7 : std_logic_vector(6 downto 0);
        variable f7_zero : std_logic;
        variable f7_sub  : std_logic;
    begin
        -- Safe defaults: no register write, no store, no control transfer,
        -- ALU performs ADD, next PC stays pc + 4.
        alu_sel      <= ALU_ADD;
        reg_write    <= '0';
        wb_sel       <= WB_ALU;
        branch_taken <= '0';
        jal          <= '0';
        jalr         <= '0';
        data_write   <= '0';
        data_width   <= W_BYTE;
        load_sel     <= LD_IDLE;

        opcode := instr(6 downto 0);
        funct3 := instr(14 downto 12);
        funct7 := instr(31 downto 25);

        -- funct7 == "0000000": every one of the seven bits must be checked,
        -- otherwise "0100000" (SUB/SRA/SRAI) would alias onto "0000000".
        f7_zero := '1';
        for i in funct7'range loop
            if funct7(i) /= '0' then
                f7_zero := '0';
            end if;
        end loop;

        -- funct7 == "0100000"
        f7_sub := '1';
        for i in funct7'range loop
            if i = 5 then
                if funct7(i) /= '1' then
                    f7_sub := '0';
                end if;
            else
                if funct7(i) /= '0' then
                    f7_sub := '0';
                end if;
            end if;
        end loop;

        case opcode is

            when OPC_LUI =>
                alu_sel   <= ALU_PASSB;
                reg_write <= '1';
                wb_sel    <= WB_ALU;

            when OPC_AUIPC =>
                alu_sel   <= ALU_ADD;
                reg_write <= '1';
                wb_sel    <= WB_ALU;

            when OPC_JAL =>
                alu_sel   <= ALU_ADD;
                reg_write <= '1';
                wb_sel    <= WB_PC4;
                jal       <= '1';

            when OPC_JALR =>
                if funct3 = "000" then
                    alu_sel   <= ALU_ADD;
                    reg_write <= '1';
                    wb_sel    <= WB_PC4;
                    jalr      <= '1';
                end if;

            when OPC_BRANCH =>
                case funct3 is
                    when "000" =>            -- BEQ: cmp_lt_s carries equality
                        if cmp_lt_s = '1' then
                            branch_taken <= '1';
                        end if;
                    when "001" =>            -- BNE
                        if cmp_lt_s = '0' then
                            branch_taken <= '1';
                        end if;
                    when "100" =>            -- BLT
                        if cmp_lt_s = '1' then
                            branch_taken <= '1';
                        end if;
                    when "101" =>            -- BGE
                        if cmp_lt_s = '0' then
                            branch_taken <= '1';
                        end if;
                    when "110" =>            -- BLTU
                        if cmp_lt_u = '1' then
                            branch_taken <= '1';
                        end if;
                    when "111" =>            -- BGEU
                        if cmp_lt_u = '0' then
                            branch_taken <= '1';
                        end if;
                    when others =>           -- reserved: no effect
                        null;
                end case;

            when OPC_LOAD =>
                case funct3 is
                    when "000" =>            -- LB
                        alu_sel      <= ALU_ADD;
                        reg_write    <= '1';
                        wb_sel       <= WB_LOAD;
                        data_width   <= W_BYTE;
                        load_sel     <= LD_LB;
                    when "001" =>            -- LH
                        alu_sel      <= ALU_ADD;
                        reg_write    <= '1';
                        wb_sel       <= WB_LOAD;
                        data_width   <= W_HALF;
                        load_sel     <= LD_LH;
                    when "010" =>            -- LW
                        alu_sel      <= ALU_ADD;
                        reg_write    <= '1';
                        wb_sel       <= WB_LOAD;
                        data_width   <= W_WORD;
                        load_sel     <= LD_LW;
                    when "100" =>            -- LBU
                        alu_sel      <= ALU_ADD;
                        reg_write    <= '1';
                        wb_sel       <= WB_LOAD;
                        data_width   <= W_BYTE;
                        load_sel     <= LD_LBU;
                    when "101" =>            -- LHU (a defined load)
                        alu_sel      <= ALU_ADD;
                        reg_write    <= '1';
                        wb_sel       <= WB_LOAD;
                        data_width   <= W_HALF;
                        load_sel     <= LD_LHU;
                    when others =>           -- reserved loads: no effect
                        null;
                end case;

            when OPC_STORE =>
                case funct3 is
                    when "000" =>            -- SB
                        data_write <= '1';
                        data_width <= W_BYTE;
                    when "001" =>            -- SH
                        data_write <= '1';
                        data_width <= W_HALF;
                    when "010" =>            -- SW
                        data_write <= '1';
                        data_width <= W_WORD;
                    when others =>           -- reserved stores: no effect
                        null;
                end case;

            when OPC_OPIMM =>
                case funct3 is
                    when "000" =>            -- ADDI
                        alu_sel   <= ALU_ADD;
                        reg_write <= '1';
                    when "001" =>            -- SLLI
                        if f7_zero = '1' then
                            alu_sel   <= ALU_SLL;
                            reg_write <= '1';
                        end if;
                    when "010" =>            -- SLTI
                        alu_sel   <= ALU_SLT;
                        reg_write <= '1';
                    when "011" =>            -- SLTIU
                        alu_sel   <= ALU_SLTU;
                        reg_write <= '1';
                    when "100" =>            -- XORI
                        alu_sel   <= ALU_XOR;
                        reg_write <= '1';
                    when "101" =>            -- SRLI / SRAI
                        if f7_zero = '1' then
                            alu_sel   <= ALU_SRL;
                            reg_write <= '1';
                        elsif f7_sub = '1' then
                            alu_sel   <= ALU_SRA;
                            reg_write <= '1';
                        end if;
                    when "110" =>            -- ORI
                        alu_sel   <= ALU_OR;
                        reg_write <= '1';
                    when "111" =>            -- ANDI
                        alu_sel   <= ALU_AND;
                        reg_write <= '1';
                    when others =>           -- reserved: no effect
                        null;
                end case;

            when OPC_OP =>
                case funct3 is
                    when "000" =>            -- ADD / SUB
                        if f7_zero = '1' then
                            alu_sel   <= ALU_ADD;
                            reg_write <= '1';
                        elsif f7_sub = '1' then
                            alu_sel   <= ALU_SUB;
                            reg_write <= '1';
                        end if;
                    when "001" =>            -- SLL
                        if f7_zero = '1' then
                            alu_sel   <= ALU_SLL;
                            reg_write <= '1';
                        end if;
                    when "010" =>            -- SLT
                        if f7_zero = '1' then
                            alu_sel   <= ALU_SLT;
                            reg_write <= '1';
                        end if;
                    when "011" =>            -- SLTU
                        if f7_zero = '1' then
                            alu_sel   <= ALU_SLTU;
                            reg_write <= '1';
                        end if;
                    when "100" =>            -- XOR
                        if f7_zero = '1' then
                            alu_sel   <= ALU_XOR;
                            reg_write <= '1';
                        end if;
                    when "101" =>            -- SRL / SRA
                        if f7_zero = '1' then
                            alu_sel   <= ALU_SRL;
                            reg_write <= '1';
                        elsif f7_sub = '1' then
                            alu_sel   <= ALU_SRA;
                            reg_write <= '1';
                        end if;
                    when "110" =>            -- OR
                        if f7_zero = '1' then
                            alu_sel   <= ALU_OR;
                            reg_write <= '1';
                        end if;
                    when "111" =>            -- AND
                        if f7_zero = '1' then
                            alu_sel   <= ALU_AND;
                            reg_write <= '1';
                        end if;
                    when others =>
                        null;
                end case;

            when others =>
                -- FENCE, SYSTEM, AMO and all undefined opcodes: no effect
                null;

        end case;
    end process;

end rtl;
