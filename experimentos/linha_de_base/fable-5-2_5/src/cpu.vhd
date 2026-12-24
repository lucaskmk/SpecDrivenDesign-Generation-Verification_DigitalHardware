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

    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);

    constant OPC_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OPC_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OPC_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OPC_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OPC_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OPC_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OPC_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OPC_OPIMM  : std_logic_vector(6 downto 0) := "0010011";
    constant OPC_OP     : std_logic_vector(6 downto 0) := "0110011";

    -- Architectural state
    signal regs : reg_array_t := (others => (others => '0'));
    signal pc   : std_logic_vector(31 downto 0) := (others => '0');

    -- Instruction fields
    signal opcode : std_logic_vector(6 downto 0);
    signal funct3 : std_logic_vector(2 downto 0);
    signal rd     : std_logic_vector(4 downto 0);
    signal rs1    : std_logic_vector(4 downto 0);
    signal rs2    : std_logic_vector(4 downto 0);

    -- Raw immediate fields
    signal imm_s_raw : std_logic_vector(11 downto 0);
    signal imm_b_raw : std_logic_vector(12 downto 0);
    signal imm_j_raw : std_logic_vector(20 downto 0);

    -- Extended immediates
    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);

    -- Register read values
    signal rs1_val : std_logic_vector(31 downto 0);
    signal rs2_val : std_logic_vector(31 downto 0);

    -- Datapath
    signal alu_b       : std_logic_vector(31 downto 0);
    signal alu_result  : std_logic_vector(31 downto 0);
    signal mem_addr    : std_logic_vector(31 downto 0);
    signal load_value  : std_logic_vector(31 downto 0);
    signal branch_take : std_logic;
    signal pc_plus4    : std_logic_vector(31 downto 0);
    signal next_pc     : std_logic_vector(31 downto 0);
    signal wb_data     : std_logic_vector(31 downto 0);
    signal wb_enable   : std_logic;

begin

    instr_addr <= pc;

    -- Field extraction
    opcode <= instr_data(6 downto 0);
    rd     <= instr_data(11 downto 7);
    funct3 <= instr_data(14 downto 12);
    rs1    <= instr_data(19 downto 15);
    rs2    <= instr_data(24 downto 20);

    -- Immediate generation
    imm_s_raw <= instr_data(31 downto 25) & instr_data(11 downto 7);
    imm_b_raw <= instr_data(31) & instr_data(7) & instr_data(30 downto 25)
                 & instr_data(11 downto 8) & '0';
    imm_j_raw <= instr_data(31) & instr_data(19 downto 12) & instr_data(20)
                 & instr_data(30 downto 21) & '0';

    imm_i <= std_logic_vector(resize(signed(instr_data(31 downto 20)), 32));
    imm_s <= std_logic_vector(resize(signed(imm_s_raw), 32));
    imm_b <= std_logic_vector(resize(signed(imm_b_raw), 32));
    imm_u <= instr_data(31 downto 12) & x"000";
    imm_j <= std_logic_vector(resize(signed(imm_j_raw), 32));

    -- Register file read (x0 is never written, so it always reads zero)
    rs1_val <= regs(to_integer(unsigned(rs1)));
    rs2_val <= regs(to_integer(unsigned(rs2)));

    pc_plus4 <= std_logic_vector(unsigned(pc) + 4);

    -- ALU operand B selection
    alu_b <= rs2_val when opcode = OPC_OP else imm_i;

    -- ALU for OP and OP-IMM
    alu_proc : process(all)
        variable a_v     : unsigned(31 downto 0);
        variable b_v     : unsigned(31 downto 0);
        variable shamt_v : integer range 0 to 31;
        variable res_v   : unsigned(31 downto 0);
    begin
        a_v     := unsigned(rs1_val);
        b_v     := unsigned(alu_b);
        shamt_v := to_integer(b_v(4 downto 0));
        res_v   := (others => '0');

        case funct3 is
            when "000" =>
                if opcode = OPC_OP and instr_data(30) = '1' then
                    res_v := a_v - b_v;
                else
                    res_v := a_v + b_v;
                end if;
            when "001" =>
                res_v := shift_left(a_v, shamt_v);
            when "010" =>
                if signed(a_v) < signed(b_v) then
                    res_v := to_unsigned(1, 32);
                end if;
            when "011" =>
                if a_v < b_v then
                    res_v := to_unsigned(1, 32);
                end if;
            when "100" =>
                res_v := a_v xor b_v;
            when "101" =>
                if instr_data(30) = '1' then
                    res_v := unsigned(shift_right(signed(a_v), shamt_v));
                else
                    res_v := shift_right(a_v, shamt_v);
                end if;
            when "110" =>
                res_v := a_v or b_v;
            when "111" =>
                res_v := a_v and b_v;
            when others =>
                res_v := (others => '0');
        end case;

        alu_result <= std_logic_vector(res_v);
    end process alu_proc;

    -- Branch comparison
    branch_proc : process(all)
    begin
        branch_take <= '0';
        if opcode = OPC_BRANCH then
            case funct3 is
                when "000" =>
                    if rs1_val = rs2_val then
                        branch_take <= '1';
                    end if;
                when "001" =>
                    if rs1_val /= rs2_val then
                        branch_take <= '1';
                    end if;
                when "100" =>
                    if signed(rs1_val) < signed(rs2_val) then
                        branch_take <= '1';
                    end if;
                when "101" =>
                    if signed(rs1_val) >= signed(rs2_val) then
                        branch_take <= '1';
                    end if;
                when "110" =>
                    if unsigned(rs1_val) < unsigned(rs2_val) then
                        branch_take <= '1';
                    end if;
                when "111" =>
                    if unsigned(rs1_val) >= unsigned(rs2_val) then
                        branch_take <= '1';
                    end if;
                when others =>
                    branch_take <= '0';
            end case;
        end if;
    end process branch_proc;

    -- Next PC selection: JAL/JALR, taken branch, pc + 4
    next_pc_proc : process(all)
        variable target_v : unsigned(31 downto 0);
    begin
        target_v := unsigned(pc_plus4);
        if opcode = OPC_JAL then
            target_v := unsigned(pc) + unsigned(imm_j);
        elsif opcode = OPC_JALR then
            target_v := unsigned(rs1_val) + unsigned(imm_i);
            target_v(0) := '0';
        elsif branch_take = '1' then
            target_v := unsigned(pc) + unsigned(imm_b);
        end if;
        next_pc <= std_logic_vector(target_v);
    end process next_pc_proc;

    -- Data memory interface
    mem_addr <= std_logic_vector(unsigned(rs1_val) + unsigned(imm_s)) when opcode = OPC_STORE
                else std_logic_vector(unsigned(rs1_val) + unsigned(imm_i));

    data_addr       <= mem_addr;
    data_write      <= '1' when (opcode = OPC_STORE and rst = '0') else '0';
    data_width      <= funct3(1 downto 0) when (opcode = OPC_STORE or opcode = OPC_LOAD) else "10";
    data_write_data <= rs2_val;

    -- Load data selection and extension
    load_proc : process(all)
        variable byte_v : std_logic_vector(7 downto 0);
        variable half_v : std_logic_vector(15 downto 0);
    begin
        case mem_addr(1 downto 0) is
            when "00"   => byte_v := data_read_data(7 downto 0);
            when "01"   => byte_v := data_read_data(15 downto 8);
            when "10"   => byte_v := data_read_data(23 downto 16);
            when others => byte_v := data_read_data(31 downto 24);
        end case;

        if mem_addr(1) = '1' then
            half_v := data_read_data(31 downto 16);
        else
            half_v := data_read_data(15 downto 0);
        end if;

        case funct3 is
            when "000" =>
                load_value <= std_logic_vector(resize(signed(byte_v), 32));
            when "001" =>
                load_value <= std_logic_vector(resize(signed(half_v), 32));
            when "100" =>
                load_value <= std_logic_vector(resize(unsigned(byte_v), 32));
            when "101" =>
                load_value <= std_logic_vector(resize(unsigned(half_v), 32));
            when others =>
                load_value <= data_read_data;
        end case;
    end process load_proc;

    -- Write-back selection
    wb_proc : process(all)
    begin
        wb_data   <= alu_result;
        wb_enable <= '0';

        if opcode = OPC_LUI then
            wb_data   <= imm_u;
            wb_enable <= '1';
        elsif opcode = OPC_AUIPC then
            wb_data   <= std_logic_vector(unsigned(pc) + unsigned(imm_u));
            wb_enable <= '1';
        elsif opcode = OPC_JAL or opcode = OPC_JALR then
            wb_data   <= pc_plus4;
            wb_enable <= '1';
        elsif opcode = OPC_LOAD then
            wb_data   <= load_value;
            wb_enable <= '1';
        elsif opcode = OPC_OPIMM or opcode = OPC_OP then
            wb_data   <= alu_result;
            wb_enable <= '1';
        end if;

        if rd = "00000" then
            wb_enable <= '0';
        end if;
    end process wb_proc;

    -- State update: asynchronous active-high reset
    state_proc : process(clk, rst)
    begin
        if rst = '1' then
            pc   <= (others => '0');
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            pc <= next_pc;
            if wb_enable = '1' then
                regs(to_integer(unsigned(rd))) <= wb_data;
            end if;
        end if;
    end process state_proc;

end rtl;
