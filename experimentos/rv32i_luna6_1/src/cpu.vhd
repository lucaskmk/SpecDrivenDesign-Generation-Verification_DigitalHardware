library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu is
    port(
        clk             : in  std_logic;
        rst             : in  std_logic;
        instr_addr      : out std_logic_vector(31 downto 0);
        instr_data      : in  std_logic_vector(31 downto 0);
        data_addr       : out std_logic_vector(31 downto 0);
        data_write      : out std_logic;
        data_width      : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data  : in  std_logic_vector(31 downto 0)
    );
end cpu;

architecture structural of cpu is
    signal pc                : std_logic_vector(31 downto 0);
    signal next_pc           : std_logic_vector(31 downto 0);
    signal pc_plus4          : std_logic_vector(31 downto 0);
    signal branch_target     : std_logic_vector(31 downto 0);
    signal jalr_target       : std_logic_vector(31 downto 0);

    signal reg_write_sig     : std_logic;
    signal mem_write_sig     : std_logic;
    signal alu_a_pc_sig      : std_logic;
    signal alu_b_imm_sig     : std_logic;
    signal alu_op_sig        : std_logic_vector(3 downto 0);
    signal wb_sel_sig        : std_logic_vector(1 downto 0);
    signal branch_sig        : std_logic;
    signal jump_sig          : std_logic;
    signal jalr_sig          : std_logic;
    signal data_width_sig    : std_logic_vector(1 downto 0);
    signal load_unsigned_sig : std_logic;

    signal imm_i             : std_logic_vector(31 downto 0);
    signal imm_s             : std_logic_vector(31 downto 0);
    signal imm_b             : std_logic_vector(31 downto 0);
    signal imm_u             : std_logic_vector(31 downto 0);
    signal imm_j             : std_logic_vector(31 downto 0);

    signal rs1_data          : std_logic_vector(31 downto 0);
    signal rs2_data          : std_logic_vector(31 downto 0);
    signal rd_data           : std_logic_vector(31 downto 0);

    signal alu_operand_a     : std_logic_vector(31 downto 0);
    signal alu_operand_b     : std_logic_vector(31 downto 0);
    signal alu_result        : std_logic_vector(31 downto 0);
    signal alu_equal         : std_logic;
    signal alu_signed_less   : std_logic;
    signal alu_unsigned_less : std_logic;

    signal branch_taken      : std_logic;
    signal load_value        : std_logic_vector(31 downto 0);
begin
    instr_addr      <= pc;
    data_addr       <= alu_result;
    data_write      <= mem_write_sig;
    data_width      <= data_width_sig;
    data_write_data <= rs2_data;

    pc_plus4      <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
    branch_target <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
    jalr_target   <= alu_result(31 downto 1) & '0';

    u_rv32i_decode : entity work.rv32i_decode
        port map (
            instr         => instr_data,
            reg_write     => reg_write_sig,
            mem_write     => mem_write_sig,
            alu_a_pc      => alu_a_pc_sig,
            alu_b_imm     => alu_b_imm_sig,
            alu_op        => alu_op_sig,
            wb_sel        => wb_sel_sig,
            branch        => branch_sig,
            jump          => jump_sig,
            jalr          => jalr_sig,
            data_width    => data_width_sig,
            load_unsigned => load_unsigned_sig
        );

    u_rv32i_immediate : entity work.rv32i_immediate
        port map (
            instr => instr_data,
            imm_i => imm_i,
            imm_s => imm_s,
            imm_b => imm_b,
            imm_u => imm_u,
            imm_j => imm_j
        );

    u_register_file : entity work.register_file
        port map (
            clk      => clk,
            rst      => rst,
            rs1_addr => instr_data(19 downto 15),
            rs2_addr => instr_data(24 downto 20),
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            rd_addr  => instr_data(11 downto 7),
            rd_data  => rd_data,
            rd_write => reg_write_sig
        );

    process(all)
    begin
        if alu_a_pc_sig = '1' then
            alu_operand_a <= pc;
        else
            alu_operand_a <= rs1_data;
        end if;

        alu_operand_b <= rs2_data;
        if alu_b_imm_sig = '1' then
            case instr_data(6 downto 0) is
                when "0100011" =>
                    alu_operand_b <= imm_s;
                when "0010111" =>
                    alu_operand_b <= imm_u;
                when "1101111" =>
                    alu_operand_b <= imm_j;
                when others =>
                    alu_operand_b <= imm_i;
            end case;
        end if;
    end process;

    u_rv32i_alu : entity work.rv32i_alu
        port map (
            operand_a     => alu_operand_a,
            operand_b     => alu_operand_b,
            alu_op        => alu_op_sig,
            result        => alu_result,
            equal         => alu_equal,
            signed_less   => alu_signed_less,
            unsigned_less => alu_unsigned_less
        );

    process(all)
    begin
        branch_taken <= '0';

        if branch_sig = '1' then
            case instr_data(14 downto 12) is
                when "000" =>
                    branch_taken <= alu_equal;
                when "001" =>
                    branch_taken <= not alu_equal;
                when "100" =>
                    branch_taken <= alu_signed_less;
                when "101" =>
                    branch_taken <= not alu_signed_less;
                when "110" =>
                    branch_taken <= alu_unsigned_less;
                when "111" =>
                    branch_taken <= not alu_unsigned_less;
                when others =>
                    branch_taken <= '0';
            end case;
        end if;
    end process;

    process(all)
    begin
        next_pc <= pc_plus4;

        if jump_sig = '1' then
            if jalr_sig = '1' then
                next_pc <= jalr_target;
            else
                next_pc <= alu_result;
            end if;
        elsif branch_taken = '1' then
            next_pc <= branch_target;
        end if;
    end process;

    process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= next_pc;
        end if;
    end process;

    process(all)
        variable selected_byte : std_logic_vector(7 downto 0);
        variable selected_half : std_logic_vector(15 downto 0);
    begin
        load_value    <= data_read_data;
        selected_byte := (others => '0');
        selected_half := (others => '0');

        case alu_result(1 downto 0) is
            when "00" =>
                selected_byte := data_read_data(7 downto 0);
            when "01" =>
                selected_byte := data_read_data(15 downto 8);
            when "10" =>
                selected_byte := data_read_data(23 downto 16);
            when others =>
                selected_byte := data_read_data(31 downto 24);
        end case;

        if alu_result(1) = '1' then
            selected_half := data_read_data(31 downto 16);
        else
            selected_half := data_read_data(15 downto 0);
        end if;

        case data_width_sig is
            when "00" =>
                if load_unsigned_sig = '1' then
                    load_value <= std_logic_vector(resize(unsigned(selected_byte), 32));
                else
                    load_value <= std_logic_vector(resize(signed(selected_byte), 32));
                end if;
            when "01" =>
                if load_unsigned_sig = '1' then
                    load_value <= std_logic_vector(resize(unsigned(selected_half), 32));
                else
                    load_value <= std_logic_vector(resize(signed(selected_half), 32));
                end if;
            when others =>
                load_value <= data_read_data;
        end case;
    end process;

    process(all)
    begin
        case wb_sel_sig is
            when "00" =>
                rd_data <= alu_result;
            when "01" =>
                rd_data <= load_value;
            when "10" =>
                rd_data <= pc_plus4;
            when others =>
                rd_data <= imm_u;
        end case;
    end process;
end structural;
