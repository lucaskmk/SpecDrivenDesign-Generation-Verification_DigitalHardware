library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Single-cycle RV32I CPU (monocycle).
-- Instruction fetch is combinational from instr_data at pc.
-- Data reads are combinational from data_read_data at data_addr.
-- Register writes and PC updates are committed on the rising edge of clk.
-- rst is asynchronous, active high: PC and all registers are cleared.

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

    type reg_file_t is array (0 to 31) of std_logic_vector(31 downto 0);

    -- Major opcodes (instr[6:0])
    constant C_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant C_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant C_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant C_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant C_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant C_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant C_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant C_OPIMM  : std_logic_vector(6 downto 0) := "0010011";
    constant C_OP     : std_logic_vector(6 downto 0) := "0110011";

    signal regs      : reg_file_t;
    signal pc        : std_logic_vector(31 downto 0);
    signal next_pc   : std_logic_vector(31 downto 0);

    signal rs1_idx   : std_logic_vector(4 downto 0);
    signal rs2_idx   : std_logic_vector(4 downto 0);
    signal rd_idx    : std_logic_vector(4 downto 0);
    signal rs1_val   : std_logic_vector(31 downto 0);
    signal rs2_val   : std_logic_vector(31 downto 0);

    signal imm_i     : std_logic_vector(31 downto 0);
    signal imm_s     : std_logic_vector(31 downto 0);
    signal imm_b     : std_logic_vector(31 downto 0);
    signal imm_u     : std_logic_vector(31 downto 0);
    signal imm_j     : std_logic_vector(31 downto 0);

    signal eff_addr  : std_logic_vector(31 downto 0);

    signal rf_we      : std_logic;
    signal rf_wr_data : std_logic_vector(31 downto 0);

begin

    -- Fetch interface
    instr_addr <= pc;

    -- Register field extraction and reads (x0 always reads as zero)
    rs1_idx <= instr_data(19 downto 15);
    rs2_idx <= instr_data(24 downto 20);
    rd_idx  <= instr_data(11 downto 7);

    rs1_val <= (others => '0') when rs1_idx = "00000"
               else regs(to_integer(unsigned(rs1_idx)));
    rs2_val <= (others => '0') when rs2_idx = "00000"
               else regs(to_integer(unsigned(rs2_idx)));

    -- Immediate generation
    imm_i <= std_logic_vector(resize(signed(instr_data(31 downto 20)), 32));

    imm_s <= std_logic_vector(resize(
                 signed(instr_data(31 downto 25) & instr_data(11 downto 7)), 32));

    imm_b <= std_logic_vector(resize(
                 signed(instr_data(31) & instr_data(7) & instr_data(30 downto 25)
                        & instr_data(11 downto 8) & '0'), 32));

    imm_u <= instr_data(31 downto 12) & x"000";

    imm_j <= std_logic_vector(resize(
                 signed(instr_data(31) & instr_data(19 downto 12) & instr_data(20)
                        & instr_data(30 downto 21) & '0'), 32));

    -- Effective data address (bytes, not masked)
    eff_addr <= std_logic_vector(unsigned(rs1_val) + unsigned(imm_s))
                when instr_data(6 downto 0) = C_STORE
                else std_logic_vector(unsigned(rs1_val) + unsigned(imm_i));

    -- Data memory interface
    data_addr       <= eff_addr;
    data_write      <= '1' when instr_data(6 downto 0) = C_STORE else '0';
    data_width      <= instr_data(13 downto 12);
    data_write_data <= rs2_val;

    -- Combinational datapath: ALU, branch unit, load alignment,
    -- write-back selection and next-PC selection.
    comb : process(all)
        variable opcode : std_logic_vector(6 downto 0);
        variable funct3 : std_logic_vector(2 downto 0);
        variable a      : std_logic_vector(31 downto 0);
        variable b      : std_logic_vector(31 downto 0);
        variable ua     : unsigned(31 downto 0);
        variable ub     : unsigned(31 downto 0);
        variable sa     : signed(31 downto 0);
        variable sb     : signed(31 downto 0);
        variable sh     : natural range 0 to 31;
        variable alu    : std_logic_vector(31 downto 0);
        variable taken  : boolean;
        variable byte_v : std_logic_vector(7 downto 0);
        variable half_v : std_logic_vector(15 downto 0);
        variable ld     : std_logic_vector(31 downto 0);
        variable wb     : std_logic_vector(31 downto 0);
        variable we     : std_logic;
        variable pc4    : std_logic_vector(31 downto 0);
        variable npc    : std_logic_vector(31 downto 0);
        variable tmp    : std_logic_vector(31 downto 0);
    begin
        -- Defaults (avoid latches and undriven values)
        opcode := instr_data(6 downto 0);
        funct3 := instr_data(14 downto 12);
        a      := rs1_val;
        b      := rs2_val;
        ua     := unsigned(a);
        ub     := unsigned(b);
        sa     := signed(a);
        sb     := signed(b);
        sh     := 0;
        alu    := (others => '0');
        taken  := false;
        byte_v := (others => '0');
        half_v := (others => '0');
        ld     := (others => '0');
        wb     := (others => '0');
        we     := '0';
        tmp    := (others => '0');

        pc4 := std_logic_vector(unsigned(pc) + 4);
        npc := pc4;

        -- Operand B and shift amount selection
        if opcode = C_OPIMM then
            b  := imm_i;
            sh := to_integer(unsigned(instr_data(24 downto 20)));
        else
            b  := rs2_val;
            sh := to_integer(unsigned(rs2_val(4 downto 0)));
        end if;
        ua := unsigned(a);
        ub := unsigned(b);
        sa := signed(a);
        sb := signed(b);

        -- ALU (used by OP and OP-IMM)
        case funct3 is
            when "000" =>
                if opcode = C_OP and instr_data(30) = '1' then
                    alu := std_logic_vector(ua - ub);      -- SUB
                else
                    alu := std_logic_vector(ua + ub);      -- ADD / ADDI
                end if;
            when "001" =>
                alu := std_logic_vector(shift_left(ua, sh)); -- SLL / SLLI
            when "010" =>
                alu := (others => '0');                     -- SLT / SLTI
                if sa < sb then
                    alu(0) := '1';
                end if;
            when "011" =>
                alu := (others => '0');                     -- SLTU / SLTIU
                if ua < ub then
                    alu(0) := '1';
                end if;
            when "100" =>
                alu := a xor b;                             -- XOR / XORI
            when "101" =>
                if instr_data(30) = '1' then
                    alu := std_logic_vector(shift_right(sa, sh)); -- SRA / SRAI
                else
                    alu := std_logic_vector(shift_right(ua, sh)); -- SRL / SRLI
                end if;
            when "110" =>
                alu := a or b;                              -- OR / ORI
            when others =>
                alu := a and b;                             -- AND / ANDI
        end case;

        -- Branch condition
        if opcode = C_BRANCH then
            case funct3 is
                when "000" => taken := (a = b);             -- BEQ
                when "001" => taken := (a /= b);            -- BNE
                when "100" => taken := (sa < sb);           -- BLT
                when "101" => taken := (sa >= sb);          -- BGE
                when "110" => taken := (ua < ub);           -- BLTU
                when "111" => taken := (ua >= ub);          -- BGEU
                when others => taken := false;
            end case;
        end if;

        -- Load data selection and extension
        case eff_addr(1 downto 0) is
            when "00"   => byte_v := data_read_data(7 downto 0);
            when "01"   => byte_v := data_read_data(15 downto 8);
            when "10"   => byte_v := data_read_data(23 downto 16);
            when others => byte_v := data_read_data(31 downto 24);
        end case;

        if eff_addr(1) = '0' then
            half_v := data_read_data(15 downto 0);
        else
            half_v := data_read_data(31 downto 16);
        end if;

        case funct3 is
            when "000" => ld := std_logic_vector(resize(signed(byte_v), 32));   -- LB
            when "001" => ld := std_logic_vector(resize(signed(half_v), 32));   -- LH
            when "010" => ld := data_read_data;                                 -- LW
            when "100" => ld := std_logic_vector(resize(unsigned(byte_v), 32)); -- LBU
            when "101" => ld := std_logic_vector(resize(unsigned(half_v), 32)); -- LHU
            when others => ld := (others => '0');
        end case;

        -- Write-back selection
        if opcode = C_LUI then
            wb := imm_u;
            we := '1';
        elsif opcode = C_AUIPC then
            wb := std_logic_vector(unsigned(pc) + unsigned(imm_u));
            we := '1';
        elsif opcode = C_JAL or opcode = C_JALR then
            wb := pc4;
            we := '1';
        elsif opcode = C_LOAD then
            wb := ld;
            we := '1';
        elsif opcode = C_OP or opcode = C_OPIMM then
            wb := alu;
            we := '1';
        end if;

        -- Next PC selection: JAL/JALR, taken branch, pc + 4
        if opcode = C_JAL then
            npc := std_logic_vector(unsigned(pc) + unsigned(imm_j));
        elsif opcode = C_JALR then
            tmp := std_logic_vector(unsigned(a) + unsigned(imm_i));
            npc := tmp(31 downto 1) & '0';
        elsif opcode = C_BRANCH and taken then
            npc := std_logic_vector(unsigned(pc) + unsigned(imm_b));
        end if;

        -- Drive internal combinational results
        next_pc    <= npc;
        rf_we      <= we and to_std_logic(rd_idx /= "00000");
        rf_wr_data <= wb;
    end process comb;

    -- Program counter register (async reset to zero)
    pc_proc : process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= next_pc;
        end if;
    end process pc_proc;

    -- Register file (async reset to zero, synchronous write, x0 never written)
    regfile_proc : process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if rf_we = '1' then
                regs(to_integer(unsigned(rd_idx))) <= rf_wr_data;
            end if;
        end if;
    end process regfile_proc;

end architecture rtl;
