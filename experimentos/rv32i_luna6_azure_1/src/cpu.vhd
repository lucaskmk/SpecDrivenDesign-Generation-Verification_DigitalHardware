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
    signal pc : std_logic_vector(31 downto 0);
    signal pc_plus_4 : std_logic_vector(31 downto 0);
    signal pc_target : std_logic_vector(31 downto 0);
    signal jalr_sum : std_logic_vector(31 downto 0);
    signal jalr_target : std_logic_vector(31 downto 0);
    signal next_pc : std_logic_vector(31 downto 0);

    signal imm : std_logic_vector(31 downto 0);
    signal alu_op : std_logic_vector(3 downto 0);
    signal alu_src_imm : std_logic;
    signal alu_src_pc : std_logic;
    signal reg_write : std_logic;
    signal wb_sel : std_logic_vector(1 downto 0);
    signal load_en : std_logic;
    signal store_en : std_logic;
    signal mem_funct3 : std_logic_vector(2 downto 0);
    signal branch_en : std_logic;
    signal branch_funct3 : std_logic_vector(2 downto 0);
    signal jal : std_logic;
    signal jalr : std_logic;

    signal rs1_data : std_logic_vector(31 downto 0);
    signal rs2_data : std_logic_vector(31 downto 0);
    signal alu_a : std_logic_vector(31 downto 0);
    signal alu_b : std_logic_vector(31 downto 0);
    signal alu_result : std_logic_vector(31 downto 0);
    signal branch_taken : std_logic;

    signal load_value : std_logic_vector(31 downto 0);
    signal writeback_data : std_logic_vector(31 downto 0);
begin
    instr_addr <= pc;
    pc_plus_4 <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
    pc_target <= std_logic_vector(unsigned(pc) + unsigned(imm));
    jalr_sum <= std_logic_vector(unsigned(rs1_data) + unsigned(imm));
    jalr_target <= jalr_sum(31 downto 1) & '0';

    u_rv32_decode : entity work.rv32_decode
        port map (
            instr => instr_data,
            imm => imm,
            alu_op => alu_op,
            alu_src_imm => alu_src_imm,
            alu_src_pc => alu_src_pc,
            reg_write => reg_write,
            wb_sel => wb_sel,
            load_en => load_en,
            store_en => store_en,
            mem_funct3 => mem_funct3,
            branch_en => branch_en,
            branch_funct3 => branch_funct3,
            jal => jal,
            jalr => jalr
        );

    u_rv32_regfile : entity work.rv32_regfile
        port map (
            clk => clk,
            rst => rst,
            rs1_addr => instr_data(19 downto 15),
            rs2_addr => instr_data(24 downto 20),
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            rd_we => reg_write and not rst,
            rd_addr => instr_data(11 downto 7),
            rd_data => writeback_data
        );

    alu_a <= pc when alu_src_pc = '1' else rs1_data;
    alu_b <= imm when alu_src_imm = '1' else rs2_data;

    u_rv32_alu : entity work.rv32_alu
        port map (
            a => alu_a,
            b => alu_b,
            alu_op => alu_op,
            result => alu_result,
            branch_en => branch_en,
            branch_funct3 => branch_funct3,
            branch_taken => branch_taken
        );

    data_addr <= alu_result;
    data_write_data <= rs2_data;

    process(all)
        variable selected_byte : std_logic_vector(7 downto 0);
        variable selected_half : std_logic_vector(15 downto 0);
    begin
        load_value <= data_read_data;

        selected_byte := data_read_data(7 downto 0);
        case alu_result(1 downto 0) is
            when "00" => selected_byte := data_read_data(7 downto 0);
            when "01" => selected_byte := data_read_data(15 downto 8);
            when "10" => selected_byte := data_read_data(23 downto 16);
            when "11" => selected_byte := data_read_data(31 downto 24);
            when others => selected_byte := data_read_data(7 downto 0);
        end case;

        if load_en = '1' then
            case mem_funct3 is
                when "000" =>
                    load_value <= std_logic_vector(resize(signed(selected_byte), 32));
                when "100" =>
                    load_value <= std_logic_vector(resize(unsigned(selected_byte), 32));
                when "001" =>
                    if alu_result(1) = '1' then
                        selected_half := data_read_data(31 downto 16);
                    else
                        selected_half := data_read_data(15 downto 0);
                    end if;
                    load_value <= std_logic_vector(resize(signed(selected_half), 32));
                when "101" =>
                    if alu_result(1) = '1' then
                        selected_half := data_read_data(31 downto 16);
                    else
                        selected_half := data_read_data(15 downto 0);
                    end if;
                    load_value <= std_logic_vector(resize(unsigned(selected_half), 32));
                when "010" =>
                    load_value <= data_read_data;
                when others =>
                    load_value <= data_read_data;
            end case;
        end if;
    end process;

    process(all)
    begin
        data_width <= "10";
        if load_en = '1' or store_en = '1' then
            case mem_funct3 is
                when "000" | "100" =>
                    data_width <= "00";
                when "001" | "101" =>
                    data_width <= "01";
                when "010" =>
                    data_width <= "10";
                when others =>
                    data_width <= "10";
            end case;
        end if;

        data_write <= '0';
        if rst = '0' and store_en = '1' then
            data_write <= '1';
        end if;
    end process;

    process(all)
    begin
        writeback_data <= alu_result;
        case wb_sel is
            when "00" =>
                writeback_data <= alu_result;
            when "01" =>
                writeback_data <= load_value;
            when "10" =>
                writeback_data <= pc_plus_4;
            when others =>
                writeback_data <= (others => '0');
        end case;
    end process;

    process(all)
    begin
        next_pc <= pc_plus_4;
        if jal = '1' then
            next_pc <= pc_target;
        elsif jalr = '1' then
            next_pc <= jalr_target;
        elsif branch_en = '1' and branch_taken = '1' then
            next_pc <= pc_target;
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
end rtl;
