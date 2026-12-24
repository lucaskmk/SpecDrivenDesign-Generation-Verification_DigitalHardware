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
    signal pc   : std_logic_vector(31 downto 0);
    signal regs : reg_array_t;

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
    signal pc_plus4   : std_logic_vector(31 downto 0);
    signal alu_b      : std_logic_vector(31 downto 0);
    signal alu_result : std_logic_vector(31 downto 0);
    signal mem_addr   : std_logic_vector(31 downto 0);
    signal load_byte  : std_logic_vector(7 downto 0);
    signal load_half  : std_logic_vector(15 downto 0);
    signal load_value : std_logic_vector(31 downto 0);
    signal branch_taken : std_logic;
    signal next_pc    : std_logic_vector(31 downto 0);
    signal wb_data    : std_logic_vector(31 downto 0);
    signal wb_enable  : std_logic;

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

    -- ALU second operand
    alu_b <= rs2_val when opcode = OPC_OP else imm_i;

    -- ALU
    alu_proc : process(all)
        variable a_u   : unsigned(31 downto 0);
        variable b_u   : unsigned(31 downto 0);
        variable shamt : natural range 0 to 31;
    begin
        a_u   := unsigned(rs1_val);
        b_u   := unsigned(alu_b);
        shamt := to_integer(b_u(4 downto 0));
        alu_result <= (others => '0');
        case funct3 is
            when "000" =>
                if opcode = OPC_OP and instr_data(30) = '1' then
                    alu_result <= std_logic_vector(a_u - b_u);
                else
                    alu_result <= std_logic_vector(a_u + b_u);
                end if;
            when "001" =>
                alu_result <= std_logic_vector(shift_left(a_u, shamt));
            when "010" =>
                if signed(rs1_val) < signed(alu_b) then
                    alu_result <= x"00000001";
                end if;
            when "011" =>
                if a_u < b_u then
                    alu_result <= x"00000001";
                end if;
            when "100" =>
                alu_result <= rs1_val xor alu_b;
            when "101" =>
                if instr_data(30) = '1' then
                    alu_result <= std_logic_vector(shift_right(signed(rs1_val), shamt));
                else
                    alu_result <= std_logic_vector(shift_right(a_u, shamt));
                end if;
            when "110" =>
                alu_result <= rs1_val or alu_b;
            when others =>
                alu_result <= rs1_val and alu_b;
        end case;
    end process alu_proc;

    -- Data memory interface
    mem_addr <= std_logic_vector(unsigned(rs1_val) + unsigned(imm_s)) when opcode = OPC_STORE
                else std_logic_vector(unsigned(rs1_val) + unsigned(imm_i));

    data_addr       <= mem_addr;
    data_write      <= '1' when opcode = OPC_STORE else '0';
    data_width      <= funct3(1 downto 0);
    data_write_data <= rs2_val;

    -- Load data selection
    with mem_addr(1 downto 0) select load_byte <=
        data_read_data(7 downto 0)   when "00",
        data_read_data(15 downto 8)  when "01",
        data_read_data(23 downto 16) when "10",
        data_read_data(31 downto 24) when others;

    load_half <= data_read_data(31 downto 16) when mem_addr(1) = '1'
                 else data_read_data(15 downto 0);

    load_proc : process(all)
    begin
        load_value <= data_read_data;
        case funct3 is
            when "000" =>
                load_value <= std_logic_vector(resize(signed(load_byte), 32));
            when "001" =>
                load_value <= std_logic_vector(resize(signed(load_half), 32));
            when "100" =>
                load_value <= std_logic_vector(resize(unsigned(load_byte), 32));
            when "101" =>
                load_value <= std_logic_vector(resize(unsigned(load_half), 32));
            when others =>
                load_value <= data_read_data;
        end case;
    end process load_proc;

    -- Branch condition
    branch_proc : process(all)
    begin
        branch_taken <= '0';
        if opcode = OPC_BRANCH then
            case funct3 is
                when "000" =>
                    if rs1_val = rs2_val then
                        branch_taken <= '1';
                    end if;
                when "001" =>
                    if rs1_val /= rs2_val then
                        branch_taken <= '1';
                    end if;
                when "100" =>
                    if signed(rs1_val) < signed(rs2_val) then
                        branch_taken <= '1';
                    end if;
                when "101" =>
                    if signed(rs1_val) >= signed(rs2_val) then
                        branch_taken <= '1';
                    end if;
                when "110" =>
                    if unsigned(rs1_val) < unsigned(rs2_val) then
                        branch_taken <= '1';
                    end if;
                when "111" =>
                    if unsigned(rs1_val) >= unsigned(rs2_val) then
                        branch_taken <= '1';
                    end if;
                when others =>
                    branch_taken <= '0';
            end case;
        end if;
    end process branch_proc;

    -- Next PC: JAL/JALR, taken branch, pc + 4
    next_pc_proc : process(all)
        variable jalr_target : unsigned(31 downto 0);
    begin
        jalr_target := unsigned(rs1_val) + unsigned(imm_i);
        if opcode = OPC_JAL then
            next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_j));
        elsif opcode = OPC_JALR then
            next_pc <= std_logic_vector(jalr_target and x"FFFFFFFE");
        elsif branch_taken = '1' then
            next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
        else
            next_pc <= pc_plus4;
        end if;
    end process next_pc_proc;

    -- Write-back selection
    wb_proc : process(all)
    begin
        wb_data   <= (others => '0');
        wb_enable <= '0';
        case opcode is
            when OPC_LUI =>
                wb_data   <= imm_u;
                wb_enable <= '1';
            when OPC_AUIPC =>
                wb_data   <= std_logic_vector(unsigned(pc) + unsigned(imm_u));
                wb_enable <= '1';
            when OPC_JAL | OPC_JALR =>
                wb_data   <= pc_plus4;
                wb_enable <= '1';
            when OPC_LOAD =>
                wb_data   <= load_value;
                wb_enable <= '1';
            when OPC_OPIMM | OPC_OP =>
                wb_data   <= alu_result;
                wb_enable <= '1';
            when others =>
                wb_data   <= (others => '0');
                wb_enable <= '0';
        end case;
    end process wb_proc;

    -- State update with asynchronous active-high reset
    state_proc : process(clk, rst)
    begin
        if rst = '1' then
            pc   <= (others => '0');
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            pc <= next_pc;
            if wb_enable = '1' and rd /= "00000" then
                regs(to_integer(unsigned(rd))) <= wb_data;
            end if;
        end if;
    end process state_proc;

end rtl;
