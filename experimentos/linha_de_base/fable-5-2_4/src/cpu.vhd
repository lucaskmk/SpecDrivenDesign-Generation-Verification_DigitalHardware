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

    signal pc      : std_logic_vector(31 downto 0) := (others => '0');
    signal regs    : reg_array_t := (others => (others => '0'));

    signal next_pc : std_logic_vector(31 downto 0);
    signal reg_we  : std_logic;
    signal reg_wd  : std_logic_vector(31 downto 0);
    signal rd_idx  : std_logic_vector(4 downto 0);

    signal rs1_val : std_logic_vector(31 downto 0);
    signal rs2_val : std_logic_vector(31 downto 0);

begin

    instr_addr <= pc;

    -- Asynchronous register file read (x0 is never written, so it stays zero)
    rs1_val <= regs(to_integer(unsigned(instr_data(19 downto 15))));
    rs2_val <= regs(to_integer(unsigned(instr_data(24 downto 20))));

    rd_idx <= instr_data(11 downto 7);

    -- State update: PC and register file, asynchronous active-high reset
    state_proc : process(clk, rst)
    begin
        if rst = '1' then
            pc   <= (others => '0');
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            pc <= next_pc;
            if reg_we = '1' and rd_idx /= "00000" then
                regs(to_integer(unsigned(rd_idx))) <= reg_wd;
            end if;
        end if;
    end process;

    -- Combinational decode, execute, memory access and next-PC logic
    comb_proc : process(all)
        variable opcode   : std_logic_vector(6 downto 0);
        variable funct3   : std_logic_vector(2 downto 0);
        variable imm_i    : std_logic_vector(31 downto 0);
        variable imm_s    : std_logic_vector(31 downto 0);
        variable imm_b    : std_logic_vector(31 downto 0);
        variable imm_u    : std_logic_vector(31 downto 0);
        variable imm_j    : std_logic_vector(31 downto 0);
        variable b_slv    : std_logic_vector(12 downto 0);
        variable j_slv    : std_logic_vector(20 downto 0);
        variable pc_plus4 : std_logic_vector(31 downto 0);
        variable op_b     : std_logic_vector(31 downto 0);
        variable shamt    : integer range 0 to 31;
        variable alu_res  : std_logic_vector(31 downto 0);
        variable addr     : std_logic_vector(31 downto 0);
        variable load_val : std_logic_vector(31 downto 0);
        variable byte_v   : std_logic_vector(7 downto 0);
        variable half_v   : std_logic_vector(15 downto 0);
        variable take     : std_logic;
        variable jalr_t   : std_logic_vector(31 downto 0);
    begin
        opcode := instr_data(6 downto 0);
        funct3 := instr_data(14 downto 12);

        -- Immediates
        imm_i := std_logic_vector(resize(signed(instr_data(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(std_logic_vector'(instr_data(31 downto 25) & instr_data(11 downto 7))), 32));
        b_slv := instr_data(31) & instr_data(7) & instr_data(30 downto 25) & instr_data(11 downto 8) & '0';
        imm_b := std_logic_vector(resize(signed(b_slv), 32));
        imm_u := instr_data(31 downto 12) & x"000";
        j_slv := instr_data(31) & instr_data(19 downto 12) & instr_data(20) & instr_data(30 downto 21) & '0';
        imm_j := std_logic_vector(resize(signed(j_slv), 32));

        pc_plus4 := std_logic_vector(unsigned(pc) + 4);

        -- ALU (shared by OP and OP-IMM)
        if opcode = OPC_OP then
            op_b := rs2_val;
        else
            op_b := imm_i;
        end if;
        shamt := to_integer(unsigned(op_b(4 downto 0)));

        alu_res := (others => '0');
        case funct3 is
            when "000" =>
                if opcode = OPC_OP and instr_data(30) = '1' then
                    alu_res := std_logic_vector(unsigned(rs1_val) - unsigned(op_b));
                else
                    alu_res := std_logic_vector(unsigned(rs1_val) + unsigned(op_b));
                end if;
            when "001" =>
                alu_res := std_logic_vector(shift_left(unsigned(rs1_val), shamt));
            when "010" =>
                if signed(rs1_val) < signed(op_b) then
                    alu_res := x"00000001";
                end if;
            when "011" =>
                if unsigned(rs1_val) < unsigned(op_b) then
                    alu_res := x"00000001";
                end if;
            when "100" =>
                alu_res := rs1_val xor op_b;
            when "101" =>
                if instr_data(30) = '1' then
                    alu_res := std_logic_vector(shift_right(signed(rs1_val), shamt));
                else
                    alu_res := std_logic_vector(shift_right(unsigned(rs1_val), shamt));
                end if;
            when "110" =>
                alu_res := rs1_val or op_b;
            when "111" =>
                alu_res := rs1_val and op_b;
            when others =>
                alu_res := (others => '0');
        end case;

        -- Effective data address
        if opcode = OPC_STORE then
            addr := std_logic_vector(unsigned(rs1_val) + unsigned(imm_s));
        else
            addr := std_logic_vector(unsigned(rs1_val) + unsigned(imm_i));
        end if;

        -- Load data selection and extension
        case addr(1 downto 0) is
            when "00"   => byte_v := data_read_data(7 downto 0);
            when "01"   => byte_v := data_read_data(15 downto 8);
            when "10"   => byte_v := data_read_data(23 downto 16);
            when others => byte_v := data_read_data(31 downto 24);
        end case;
        if addr(1) = '1' then
            half_v := data_read_data(31 downto 16);
        else
            half_v := data_read_data(15 downto 0);
        end if;

        case funct3 is
            when "000"  => load_val := std_logic_vector(resize(signed(byte_v), 32));
            when "001"  => load_val := std_logic_vector(resize(signed(half_v), 32));
            when "100"  => load_val := std_logic_vector(resize(unsigned(byte_v), 32));
            when "101"  => load_val := std_logic_vector(resize(unsigned(half_v), 32));
            when others => load_val := data_read_data;
        end case;

        -- Branch condition
        take := '0';
        case funct3 is
            when "000" =>
                if rs1_val = rs2_val then take := '1'; end if;
            when "001" =>
                if rs1_val /= rs2_val then take := '1'; end if;
            when "100" =>
                if signed(rs1_val) < signed(rs2_val) then take := '1'; end if;
            when "101" =>
                if signed(rs1_val) >= signed(rs2_val) then take := '1'; end if;
            when "110" =>
                if unsigned(rs1_val) < unsigned(rs2_val) then take := '1'; end if;
            when "111" =>
                if unsigned(rs1_val) >= unsigned(rs2_val) then take := '1'; end if;
            when others =>
                take := '0';
        end case;

        jalr_t := std_logic_vector(unsigned(rs1_val) + unsigned(imm_i));
        jalr_t(0) := '0';

        -- Defaults
        next_pc         <= pc_plus4;
        reg_we          <= '0';
        reg_wd          <= (others => '0');
        data_addr       <= addr;
        data_write      <= '0';
        data_width      <= "10";
        data_write_data <= rs2_val;

        case opcode is
            when OPC_LUI =>
                reg_we <= '1';
                reg_wd <= imm_u;
            when OPC_AUIPC =>
                reg_we <= '1';
                reg_wd <= std_logic_vector(unsigned(pc) + unsigned(imm_u));
            when OPC_JAL =>
                reg_we  <= '1';
                reg_wd  <= pc_plus4;
                next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_j));
            when OPC_JALR =>
                reg_we  <= '1';
                reg_wd  <= pc_plus4;
                next_pc <= jalr_t;
            when OPC_BRANCH =>
                if take = '1' then
                    next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
                end if;
            when OPC_LOAD =>
                reg_we     <= '1';
                reg_wd     <= load_val;
                data_width <= funct3(1 downto 0);
            when OPC_STORE =>
                data_width <= funct3(1 downto 0);
                if rst = '0' then
                    data_write <= '1';
                end if;
            when OPC_OPIMM | OPC_OP =>
                reg_we <= '1';
                reg_wd <= alu_res;
            when others =>
                null;
        end case;
    end process;

end rtl;
