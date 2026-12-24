library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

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

    -- Architectural state
    signal regs    : reg_file_t := (others => (others => '0'));
    signal pc_reg  : std_logic_vector(31 downto 0) := (others => '0');

    -- Combinational results from the datapath
    signal next_pc : std_logic_vector(31 downto 0) := (others => '0');
    signal wb_we   : std_logic := '0';
    signal wb_idx  : std_logic_vector(4 downto 0) := (others => '0');
    signal wb_data : std_logic_vector(31 downto 0) := (others => '0');

    -- Opcodes (instr[6:0])
    constant OP_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OP_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OP_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OP_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OP_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OP_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OP_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OP_IMM    : std_logic_vector(6 downto 0) := "0010011";
    constant OP_R      : std_logic_vector(6 downto 0) := "0110011";

begin

    -- The PC is always presented on the instruction address port
    instr_addr <= pc_reg;

    ----------------------------------------------------------------------------
    -- Combinational datapath: decode, execute, memory interface, next PC
    ----------------------------------------------------------------------------
    comb : process(all)
        variable ins      : std_logic_vector(31 downto 0);
        variable opc      : std_logic_vector(6 downto 0);
        variable f3       : std_logic_vector(2 downto 0);
        variable f7       : std_logic_vector(6 downto 0);
        variable rd_i     : std_logic_vector(4 downto 0);
        variable rs1_i    : std_logic_vector(4 downto 0);
        variable rs2_i    : std_logic_vector(4 downto 0);
        variable a        : std_logic_vector(31 downto 0);
        variable b        : std_logic_vector(31 downto 0);
        variable imm_i    : std_logic_vector(31 downto 0);
        variable imm_s    : std_logic_vector(31 downto 0);
        variable imm_b    : std_logic_vector(31 downto 0);
        variable imm_u    : std_logic_vector(31 downto 0);
        variable imm_j    : std_logic_vector(31 downto 0);
        variable bo       : std_logic_vector(31 downto 0);
        variable shamt    : std_logic_vector(4 downto 0);
        variable alu      : std_logic_vector(31 downto 0);
        variable ea_off   : std_logic_vector(31 downto 0);
        variable ea       : std_logic_vector(31 downto 0);
        variable off      : std_logic_vector(1 downto 0);
        variable byte8    : std_logic_vector(7 downto 0);
        variable half16   : std_logic_vector(15 downto 0);
        variable rdata    : std_logic_vector(31 downto 0);
        variable res      : std_logic_vector(31 downto 0);
        variable npc      : std_logic_vector(31 downto 0);
        variable pc_p4    : std_logic_vector(31 downto 0);
        variable pc_u     : unsigned(31 downto 0);
        variable taken    : boolean;
        variable is_wb    : boolean;
        variable mem_st   : std_logic;
    begin
        -- Instruction fields
        ins   := instr_data;
        opc   := ins(6 downto 0);
        f3    := ins(14 downto 12);
        f7    := ins(31 downto 25);
        rd_i  := ins(11 downto 7);
        rs1_i := ins(19 downto 15);
        rs2_i := ins(24 downto 20);

        -- Register reads (x0 and reset read as zero)
        if rst = '1' or rs1_i = "00000" then
            a := (others => '0');
        else
            a := regs(to_integer(unsigned(rs1_i)));
        end if;

        if rst = '1' or rs2_i = "00000" then
            b := (others => '0');
        else
            b := regs(to_integer(unsigned(rs2_i)));
        end if;

        -- Immediates (sign-extended as per RV32I)
        imm_i := std_logic_vector(resize(signed(ins(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(ins(31 downto 25) & ins(11 downto 7)), 32));
        imm_b := std_logic_vector(resize(signed(ins(31) & ins(7) & ins(30 downto 25) & ins(11 downto 8) & '0'), 32));
        imm_u := ins(31 downto 12) & "000000000000";
        imm_j := std_logic_vector(resize(signed(ins(31) & ins(19 downto 12) & ins(20) & ins(30 downto 21) & '0'), 32));

        pc_u  := unsigned(pc_reg);
        pc_p4 := std_logic_vector(pc_u + 4);

        -- ALU operand B and shift amount
        if opc = OP_R then
            bo    := b;
            shamt := b(4 downto 0);
        else
            bo    := imm_i;
            shamt := ins(24 downto 20);
        end if;

        -- ALU
        alu := (others => '0');
        case f3 is
            when "000" =>
                if opc = OP_R and f7(5) = '1' then
                    alu := std_logic_vector(unsigned(a) - unsigned(bo));
                else
                    alu := std_logic_vector(unsigned(a) + unsigned(bo));
                end if;
            when "001" =>
                alu := std_logic_vector(shift_left(unsigned(a), to_integer(unsigned(shamt))));
            when "010" =>
                if signed(a) < signed(bo) then
                    alu(0) := '1';
                end if;
            when "011" =>
                if unsigned(a) < unsigned(bo) then
                    alu(0) := '1';
                end if;
            when "100" =>
                alu := a xor bo;
            when "101" =>
                if f7(5) = '1' then
                    alu := std_logic_vector(shift_right(signed(a), to_integer(unsigned(shamt))));
                else
                    alu := std_logic_vector(shift_right(unsigned(a), to_integer(unsigned(shamt))));
                end if;
            when "110" =>
                alu := a or bo;
            when others =>
                alu := a and bo;
        end case;

        -- Branch condition (uses rs1 and rs2 directly)
        taken := false;
        if opc = OP_BRANCH then
            case f3 is
                when "000" => taken := (a = b);
                when "001" => taken := (a /= b);
                when "100" => taken := (signed(a) < signed(b));
                when "101" => taken := (signed(a) >= signed(b));
                when "110" => taken := (unsigned(a) < unsigned(b));
                when "111" => taken := (unsigned(a) >= unsigned(b));
                when others => taken := false;
            end case;
        end if;

        -- Effective address (rs1 + I for loads, rs1 + S for stores)
        if opc = OP_STORE then
            ea_off := imm_s;
        else
            ea_off := imm_i;
        end if;
        ea := std_logic_vector(unsigned(a) + unsigned(ea_off));

        -- Memory interface
        if opc = OP_STORE then
            mem_st := '1';
        else
            mem_st := '0';
        end if;

        -- Load data selection (little-endian lanes)
        off := ea(1 downto 0);
        case off is
            when "00"   => byte8 := data_read_data(7 downto 0);
            when "01"   => byte8 := data_read_data(15 downto 8);
            when "10"   => byte8 := data_read_data(23 downto 16);
            when others => byte8 := data_read_data(31 downto 24);
        end case;

        if ea(1) = '0' then
            half16 := data_read_data(15 downto 0);
        else
            half16 := data_read_data(31 downto 16);
        end if;

        case f3 is
            when "000" =>
                rdata := std_logic_vector(resize(signed(byte8), 32));
            when "001" =>
                rdata := std_logic_vector(resize(signed(half16), 32));
            when "100" =>
                rdata := std_logic_vector(resize(unsigned(byte8), 32));
            when "101" =>
                rdata := std_logic_vector(resize(unsigned(half16), 32));
            when others =>
                rdata := data_read_data;
        end case;

        -- Write-back value
        if opc = OP_LUI then
            res := imm_u;
        elsif opc = OP_AUIPC then
            res := std_logic_vector(pc_u + unsigned(imm_u));
        elsif opc = OP_JAL or opc = OP_JALR then
            res := pc_p4;
        elsif opc = OP_LOAD then
            res := rdata;
        elsif opc = OP_R or opc = OP_IMM then
            res := alu;
        else
            res := (others => '0');
        end if;

        -- Register write enable (x0 is never written)
        is_wb := (opc = OP_LUI or opc = OP_AUIPC or opc = OP_JAL or opc = OP_JALR or
                  opc = OP_LOAD or opc = OP_R or opc = OP_IMM) and (rd_i /= "00000");

        -- Next PC priority: JAL/JALR, taken branch, PC + 4
        if opc = OP_JAL then
            npc := std_logic_vector(pc_u + unsigned(imm_j));
        elsif opc = OP_JALR then
            npc := std_logic_vector(unsigned(a) + unsigned(imm_i));
            npc(0) := '0';
        elsif opc = OP_BRANCH and taken then
            npc := std_logic_vector(pc_u + unsigned(imm_b));
        else
            npc := pc_p4;
        end if;

        -- Drive outputs (every path assigns every signal)
        next_pc         <= npc;
        wb_idx          <= rd_i;
        wb_data         <= res;
        if is_wb then
            wb_we <= '1';
        else
            wb_we <= '0';
        end if;

        data_addr       <= ea;
        data_write_data <= b;
        data_width      <= f3(1 downto 0);
        if mem_st = '1' then
            data_write <= '1';
        else
            data_write <= '0';
        end if;
    end process comb;

    ----------------------------------------------------------------------------
    -- Sequential state: PC and register file, asynchronous reset
    ----------------------------------------------------------------------------
    seq : process(clk, rst)
    begin
        if rst = '1' then
            regs   <= (others => (others => '0'));
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            pc_reg <= next_pc;
            if wb_we = '1' and wb_idx /= "00000" then
                regs(to_integer(unsigned(wb_idx))) <= wb_data;
            end if;
        end if;
    end process seq;

end rtl;
