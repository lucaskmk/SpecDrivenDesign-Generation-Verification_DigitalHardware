library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Single-cycle RV32I CPU (no M extension, no CSR, no FENCE/ECALL/EBREAK semantics).
-- Instruction fetch: combinational read of instr_data at instr_addr (= PC).
-- Data memory: combinational reads, registered-edge writes driven on data_write.
-- Asynchronous active-high reset: PC = 0 and all registers read as zero.

entity cpu is
    port(
        clk : in std_logic;
        rst : in std_logic;
        instr_addr : out std_logic_vector(31 downto 0);
        instr_data : in std_logic_vector(31 downto 0);
        data_addr : out std_logic_vector(31 downto 0);
        data_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data : in std_logic_vector(31 downto 0)
    );
end cpu;

architecture rtl of cpu is

    -- Major opcodes (instr[6:0])
    constant OP_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OP_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OP_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OP_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OP_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OP_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OP_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OP_IMM    : std_logic_vector(6 downto 0) := "0010011";
    constant OP_REG    : std_logic_vector(6 downto 0) := "0110011";
    constant OP_FENCE  : std_logic_vector(6 downto 0) := "0001111";

    type reg_file_t is array (0 to 31) of std_logic_vector(31 downto 0);

    signal regs    : reg_file_t;
    signal pc_reg  : std_logic_vector(31 downto 0);
    signal pc_eff  : std_logic_vector(31 downto 0);
    signal next_pc : std_logic_vector(31 downto 0);
    signal wb_we  : std_logic;
    signal wb_rd  : std_logic_vector(4 downto 0);
    signal wb_val : std_logic_vector(31 downto 0);

begin

    -- PC presented to the instruction memory; forced to zero during reset.
    pc_eff     <= (others => '0') when rst = '1' else pc_reg;
    instr_addr <= pc_eff;

    -- Sequential state: PC and register file, asynchronous reset.
    seq : process (clk, rst)
    begin
        if rst = '1' then
            for i in 0 to 31 loop
                regs(i) <= (others => '0');
            end loop;
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            if wb_we = '1' and wb_rd /= "00000" then
                regs(to_integer(unsigned(wb_rd))) <= wb_val;
            end if;
            pc_reg <= next_pc;
        end if;
    end process seq;

    -- Combinational decode, execute, memory-access formatting and next-PC logic.
    comb : process (all)
        variable instr    : std_logic_vector(31 downto 0);
        variable opcode   : std_logic_vector(6 downto 0);
        variable funct3   : std_logic_vector(2 downto 0);
        variable rs1_i    : natural;
        variable rs2_i    : natural;
        variable rs1_v    : std_logic_vector(31 downto 0);
        variable rs2_v    : std_logic_vector(31 downto 0);
        variable imm_i    : std_logic_vector(31 downto 0);
        variable imm_s    : std_logic_vector(31 downto 0);
        variable imm_b    : std_logic_vector(31 downto 0);
        variable imm_u    : std_logic_vector(31 downto 0);
        variable imm_j    : std_logic_vector(31 downto 0);
        variable pc_v     : std_logic_vector(31 downto 0);
        variable pc4      : std_logic_vector(31 downto 0);
        variable npc      : std_logic_vector(31 downto 0);
        variable opb      : std_logic_vector(31 downto 0);
        variable alu      : std_logic_vector(31 downto 0);
        variable alu_en   : boolean;
        variable is_sub   : boolean;
        variable shamt    : natural range 0 to 31;
        variable addr     : std_logic_vector(31 downto 0);
        variable sum      : std_logic_vector(31 downto 0);
        variable off      : natural range 0 to 3;
        variable byte_v   : std_logic_vector(7 downto 0);
        variable half_v   : std_logic_vector(15 downto 0);
        variable word_v   : std_logic_vector(31 downto 0);
        variable taken    : boolean;
        variable lt_s     : boolean;
        variable lt_u     : boolean;
        variable wen      : std_logic;
        variable wval     : std_logic_vector(31 downto 0);
        variable dw_we    : std_logic;
        variable dw_width : std_logic_vector(1 downto 0);
        variable dw_data  : std_logic_vector(31 downto 0);
        variable dw_addr  : std_logic_vector(31 downto 0);
    begin
        -- Field extraction
        instr  := instr_data;
        opcode := instr(6 downto 0);
        funct3 := instr(14 downto 12);
        rs1_i  := to_integer(unsigned(instr(19 downto 15)));
        rs2_i  := to_integer(unsigned(instr(24 downto 20)));
        pc_v   := pc_eff;

        -- Register reads (asynchronous); zero during reset.
        if (rst = '0') and (rs1_i <= 31) then
            rs1_v := regs(rs1_i);
        else
            rs1_v := (others => '0');
        end if;

        if (rst = '0') and (rs2_i <= 31) then
            rs2_v := regs(rs2_i);
        else
            rs2_v := (others => '0');
        end if;

        -- Immediates
        imm_i := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(instr(31 downto 25) & instr(11 downto 7)), 32));
        imm_b := std_logic_vector(resize(signed(instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0'), 32));
        imm_u := instr(31 downto 12) & x"000";
        imm_j := std_logic_vector(resize(signed(instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0'), 32));

        -- Defaults
        pc4       := std_logic_vector(unsigned(pc_v) + 4);
        npc       := pc4;
        wen       := '0';
        wval      := (others => '0');
        alu       := (others => '0');
        alu_en    := false;
        is_sub    := false;
        opb       := (others => '0');
        shamt     := 0;
        taken     := false;
        lt_s      := false;
        lt_u      := false;
        addr      := std_logic_vector(unsigned(rs1_v) + unsigned(imm_i));
        sum       := (others => '0');
        off       := 0;
        byte_v    := (others => '0');
        half_v    := (others => '0');
        word_v    := (others => '0');
        dw_we     := '0';
        dw_width  := "10";
        dw_data   := rs2_v;
        dw_addr   := addr;

        case opcode is

            when OP_LUI =>
                wen  := '1';
                wval := imm_u;

            when OP_AUIPC =>
                wen  := '1';
                wval := std_logic_vector(unsigned(pc_v) + unsigned(imm_u));

            when OP_JAL =>
                wen  := '1';
                wval := pc4;
                npc  := std_logic_vector(unsigned(pc_v) + unsigned(imm_j));

            when OP_JALR =>
                wen  := '1';
                wval := pc4;
                sum  := std_logic_vector(unsigned(rs1_v) + unsigned(imm_i));
                npc  := sum(31 downto 1) & '0';

            when OP_BRANCH =>
                lt_s := (signed(rs1_v) < signed(rs2_v));
                lt_u := (unsigned(rs1_v) < unsigned(rs2_v));
                case funct3 is
                    when "000"  => taken := (rs1_v = rs2_v);   -- BEQ
                    when "001"  => taken := (rs1_v /= rs2_v);  -- BNE
                    when "100"  => taken := lt_s;              -- BLT
                    when "101"  => taken := not lt_s;          -- BGE
                    when "110"  => taken := lt_u;              -- BLTU
                    when "111"  => taken := not lt_u;          -- BGEU
                    when others => taken := false;
                end case;
                if taken then
                    npc := std_logic_vector(unsigned(pc_v) + unsigned(imm_b));
                end if;

            when OP_LOAD =>
                wen      := '1';
                dw_we    := '0';
                dw_width := funct3(1 downto 0);
                off      := to_integer(unsigned(addr(1 downto 0)));
                word_v   := data_read_data;

                case off is
                    when 0      => byte_v := word_v(7 downto 0);
                    when 1      => byte_v := word_v(15 downto 8);
                    when 2      => byte_v := word_v(23 downto 16);
                    when others => byte_v := word_v(31 downto 24);
                end case;

                if addr(1) = '0' then
                    half_v := word_v(15 downto 0);
                else
                    half_v := word_v(31 downto 16);
                end if;

                case funct3 is
                    when "000"  => wval := std_logic_vector(resize(signed(byte_v), 32));   -- LB
                    when "001"  => wval := std_logic_vector(resize(signed(half_v), 32));   -- LH
                    when "010"  => wval := word_v;                                         -- LW
                    when "100"  => wval := std_logic_vector(resize(unsigned(byte_v), 32)); -- LBU
                    when "101"  => wval := std_logic_vector(resize(unsigned(half_v), 32)); -- LHU
                    when others => wval := word_v;
                end case;

            when OP_STORE =>
                addr     := std_logic_vector(unsigned(rs1_v) + unsigned(imm_s));
                dw_we    := '1';
                dw_width := funct3(1 downto 0);  -- 00=SB, 01=SH, 10=SW
                dw_data  := rs2_v;
                dw_addr  := addr;

            when OP_IMM =>
                alu_en := true;
                opb    := imm_i;

            when OP_REG =>
                alu_en := true;
                opb    := rs2_v;

            when OP_FENCE =>
                null;  -- treated as NOP

            when others =>
                null;

        end case;

        -- Integer ALU for OP and OP-IMM
        if alu_en then
            wen   := '1';
            shamt := to_integer(unsigned(opb(4 downto 0)));
            is_sub := (opcode = OP_REG) and (funct3 = "000") and (instr(30) = '1');

            case funct3 is
                when "000" =>  -- ADD / ADDI / SUB
                    if is_sub then
                        alu := std_logic_vector(unsigned(rs1_v) - unsigned(opb));
                    else
                        alu := std_logic_vector(unsigned(rs1_v) + unsigned(opb));
                    end if;

                when "001" =>  -- SLL / SLLI
                    alu := std_logic_vector(shift_left(unsigned(rs1_v), shamt));

                when "010" =>  -- SLT / SLTI
                    alu := (others => '0');
                    if signed(rs1_v) < signed(opb) then
                        alu(0) := '1';
                    end if;

                when "011" =>  -- SLTU / SLTIU
                    alu := (others => '0');
                    if unsigned(rs1_v) < unsigned(opb) then
                        alu(0) := '1';
                    end if;

                when "100" =>  -- XOR / XORI
                    alu := rs1_v xor opb;

                when "101" =>  -- SRL / SRLI / SRA / SRAI
                    if instr(30) = '1' then
                        alu := std_logic_vector(shift_right(signed(rs1_v), shamt));
                    else
                        alu := std_logic_vector(shift_right(unsigned(rs1_v), shamt));
                    end if;

                when "110" =>  -- OR / ORI
                    alu := rs1_v or opb;

                when others => -- "111": AND / ANDI
                    alu := rs1_v and opb;
            end case;

            wval := alu;
        end if;

        -- Drive internal write-back and next-PC signals
        wb_we   <= wen;
        wb_rd   <= instr(11 downto 7);
        wb_val  <= wval;
        next_pc <= npc;

        -- Drive data memory interface
        data_addr       <= dw_addr;
        data_write      <= dw_we;
        data_width      <= dw_width;
        data_write_data <= dw_data;

    end process comb;

end rtl;
