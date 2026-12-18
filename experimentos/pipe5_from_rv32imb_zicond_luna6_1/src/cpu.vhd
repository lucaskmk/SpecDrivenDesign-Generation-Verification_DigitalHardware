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
    signal pc                  : std_logic_vector(31 downto 0);
    signal pc_sequential       : std_logic_vector(31 downto 0);
    signal pc_next             : std_logic_vector(31 downto 0);
    signal pc_hold             : std_logic;

    signal if_id_hold          : std_logic;
    signal if_id_flush         : std_logic;
    signal id_ex_hold          : std_logic;
    signal id_ex_bubble        : std_logic;
    signal ex_mem_bubble       : std_logic;

    signal if_id_pc            : std_logic_vector(31 downto 0);
    signal if_id_instr         : std_logic_vector(31 downto 0);
    signal if_id_valid         : std_logic;

    signal id_rs1_addr         : std_logic_vector(4 downto 0);
    signal id_rs2_addr         : std_logic_vector(4 downto 0);
    signal id_rd_addr          : std_logic_vector(4 downto 0);
    signal id_imm_i            : std_logic_vector(31 downto 0);
    signal id_imm_s            : std_logic_vector(31 downto 0);
    signal id_uses_rs1         : std_logic;
    signal id_uses_rs2         : std_logic;
    signal id_is_load          : std_logic;
    signal load_use_hazard     : std_logic;

    signal rf_rs1_data         : std_logic_vector(31 downto 0);
    signal rf_rs2_data         : std_logic_vector(31 downto 0);
    signal rf_rd_write         : std_logic;

    signal id_ex_pc            : std_logic_vector(31 downto 0);
    signal id_ex_instr         : std_logic_vector(31 downto 0);
    signal id_ex_rs1_data      : std_logic_vector(31 downto 0);
    signal id_ex_rs2_data      : std_logic_vector(31 downto 0);
    signal id_ex_valid         : std_logic;

    signal ex_rs1_data         : std_logic_vector(31 downto 0);
    signal ex_rs2_data         : std_logic_vector(31 downto 0);
    signal ex_rd_addr          : std_logic_vector(4 downto 0);
    signal ex_result           : std_logic_vector(31 downto 0);
    signal ex_reg_write        : std_logic;
    signal ex_is_load          : std_logic;
    signal ex_mem_write        : std_logic;
    signal ex_stage_mem_width  : std_logic_vector(1 downto 0);
    signal ex_stage_mem_addr   : std_logic_vector(31 downto 0);
    signal ex_store_data       : std_logic_vector(31 downto 0);
    signal ex_store_data_pipe  : std_logic_vector(31 downto 0);
    signal ex_div_request      : std_logic;
    signal ex_div_signed       : std_logic;
    signal ex_div_remainder    : std_logic;
    signal ex_div_dividend     : std_logic_vector(31 downto 0);
    signal ex_div_divisor      : std_logic_vector(31 downto 0);
    signal ex_redirect         : std_logic;
    signal ex_redirect_target  : std_logic_vector(31 downto 0);

    signal divider_start       : std_logic;
    signal divider_busy        : std_logic;
    signal divider_done        : std_logic;
    signal divider_result      : std_logic_vector(31 downto 0);
    signal div_started         : std_logic;
    signal div_pending         : std_logic;

    signal ex_mem_valid        : std_logic;
    signal ex_mem_rd           : std_logic_vector(4 downto 0);
    signal ex_mem_result       : std_logic_vector(31 downto 0);
    signal ex_mem_reg_write    : std_logic;
    signal ex_mem_is_load      : std_logic;
    signal ex_mem_mem_write    : std_logic;
    signal ex_mem_width        : std_logic_vector(1 downto 0);
    signal ex_mem_addr         : std_logic_vector(31 downto 0);
    signal ex_mem_store_data   : std_logic_vector(31 downto 0);

    signal mem_funct3          : std_logic_vector(2 downto 0);
    signal mem_data_addr       : std_logic_vector(31 downto 0);
    signal mem_data_write      : std_logic;
    signal mem_data_width      : std_logic_vector(1 downto 0);
    signal mem_data_write_data : std_logic_vector(31 downto 0);
    signal mem_load_result     : std_logic_vector(31 downto 0);

    signal mem_wb_valid        : std_logic;
    signal mem_wb_rd           : std_logic_vector(4 downto 0);
    signal mem_wb_reg_write    : std_logic;
    signal mem_wb_data         : std_logic_vector(31 downto 0);
begin
    instr_addr <= pc;
    pc_sequential <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));

    process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            if pc_hold = '0' then
                pc <= pc_next;
            end if;
        end if;
    end process;

    process(if_id_valid, id_ex_valid, id_ex_instr,
            id_uses_rs1, id_uses_rs2, if_id_instr)
        variable id_ex_load_valid : std_logic;
    begin
        id_ex_load_valid := '0';

        if id_ex_valid = '1' and id_ex_instr(6 downto 0) = "0000011" then
            case id_ex_instr(14 downto 12) is
                when "000" | "001" | "010" | "100" | "101" =>
                    id_ex_load_valid := '1';
                when others =>
                    id_ex_load_valid := '0';
            end case;
        end if;

        load_use_hazard <= '0';
        if if_id_valid = '1' and id_ex_load_valid = '1' and
           id_ex_instr(11 downto 7) /= "00000" then
            if (id_uses_rs1 = '1' and
                id_ex_instr(11 downto 7) = if_id_instr(19 downto 15)) or
               (id_uses_rs2 = '1' and
                id_ex_instr(11 downto 7) = if_id_instr(24 downto 20)) then
                load_use_hazard <= '1';
            end if;
        end if;
    end process;

    divider_start <= '1' when rst = '0' and id_ex_valid = '1' and
                              ex_div_request = '1' and
                              divider_busy = '0' and
                              divider_done = '0' and
                              div_started = '0'
                     else '0';

    div_pending <= '1' when id_ex_valid = '1' and
                            ex_div_request = '1' and
                            divider_done = '0'
                   else '0';

    process(clk, rst)
    begin
        if rst = '1' then
            div_started <= '0';
        elsif rising_edge(clk) then
            if divider_start = '1' then
                div_started <= '1';
            elsif id_ex_valid = '0' or ex_div_request = '0' or
                  divider_done = '1' then
                div_started <= '0';
            end if;
        end if;
    end process;

    process(ex_is_load, ex_store_data, id_ex_instr)
        variable adjusted_data : std_logic_vector(31 downto 0);
    begin
        adjusted_data := ex_store_data;
        if ex_is_load = '1' then
            adjusted_data := (others => '0');
            adjusted_data(2 downto 0) := id_ex_instr(14 downto 12);
        end if;
        ex_store_data_pipe <= adjusted_data;
    end process;

    process(ex_mem_valid, ex_mem_is_load, ex_mem_mem_write,
            ex_mem_width, ex_mem_store_data)
    begin
        mem_funct3 <= "111";
        if ex_mem_valid = '1' then
            if ex_mem_is_load = '1' then
                mem_funct3 <= ex_mem_store_data(2 downto 0);
            elsif ex_mem_mem_write = '1' then
                case ex_mem_width is
                    when "00"   => mem_funct3 <= "000";
                    when "01"   => mem_funct3 <= "001";
                    when "10"   => mem_funct3 <= "010";
                    when others => mem_funct3 <= "111";
                end case;
            end if;
        end if;
    end process;

    data_addr <= mem_data_addr;
    data_width <= mem_data_width;
    data_write_data <= mem_data_write_data;
    data_write <= mem_data_write when rst = '0' else '0';

    u_register_file : entity work.register_file
        port map (
            clk               => clk,
            rst               => rst,
            rs1_addr          => id_rs1_addr,
            rs2_addr          => id_rs2_addr,
            rs1_data          => rf_rs1_data,
            rs2_data          => rf_rs2_data,
            rd_addr           => mem_wb_rd,
            rd_data           => mem_wb_data,
            rd_write          => rf_rd_write,
            wb_forward_enable => mem_wb_valid and mem_wb_reg_write,
            wb_forward_addr   => mem_wb_rd,
            wb_forward_data   => mem_wb_data
        );

    rf_rd_write <= mem_wb_valid and mem_wb_reg_write;

    u_decode_unit : entity work.decode_unit
        port map (
            instr    => if_id_instr,
            valid    => if_id_valid,
            rs1_addr => id_rs1_addr,
            rs2_addr => id_rs2_addr,
            rd_addr  => id_rd_addr,
            imm_i    => id_imm_i,
            imm_s    => id_imm_s,
            uses_rs1 => id_uses_rs1,
            uses_rs2 => id_uses_rs2,
            is_load  => id_is_load
        );

    u_if_id_reg : entity work.if_id_reg
        port map (
            clk       => clk,
            rst       => rst,
            enable    => not if_id_hold,
            flush     => if_id_flush,
            pc_in     => pc,
            instr_in  => instr_data,
            pc_out    => if_id_pc,
            instr_out => if_id_instr,
            valid_out => if_id_valid
        );

    u_id_ex_reg : entity work.id_ex_reg
        port map (
            clk          => clk,
            rst          => rst,
            hold         => id_ex_hold,
            bubble       => id_ex_bubble,
            pc_in        => if_id_pc,
            instr_in     => if_id_instr,
            rs1_data_in  => rf_rs1_data,
            rs2_data_in  => rf_rs2_data,
            valid_in     => if_id_valid,
            pc_out       => id_ex_pc,
            instr_out    => id_ex_instr,
            rs1_data_out => id_ex_rs1_data,
            rs2_data_out => id_ex_rs2_data,
            valid_out    => id_ex_valid
        );

    u_forwarding_unit : entity work.forwarding_unit
        port map (
            rs1_addr         => id_ex_instr(19 downto 15),
            rs2_addr         => id_ex_instr(24 downto 20),
            rs1_data_in      => id_ex_rs1_data,
            rs2_data_in      => id_ex_rs2_data,
            ex_mem_reg_write => ex_mem_reg_write and ex_mem_valid,
            ex_mem_is_load   => ex_mem_is_load and ex_mem_valid,
            ex_mem_rd        => ex_mem_rd,
            ex_mem_result    => ex_mem_result,
            mem_wb_reg_write => mem_wb_reg_write and mem_wb_valid,
            mem_wb_rd        => mem_wb_rd,
            mem_wb_data      => mem_wb_data,
            rs1_data_out     => ex_rs1_data,
            rs2_data_out     => ex_rs2_data
        );

    u_iterative_divider : entity work.iterative_divider
        port map (
            clk            => clk,
            rst            => rst,
            start          => divider_start,
            signed_mode    => ex_div_signed,
            remainder_mode => ex_div_remainder,
            dividend       => ex_div_dividend,
            divisor        => ex_div_divisor,
            busy           => divider_busy,
            done           => divider_done,
            result         => divider_result
        );

    u_execute_unit : entity work.execute_unit
        port map (
            instr            => id_ex_instr,
            pc               => id_ex_pc,
            valid            => id_ex_valid,
            rs1_data         => ex_rs1_data,
            rs2_data         => ex_rs2_data,
            div_result       => divider_result,
            rd_addr          => ex_rd_addr,
            result           => ex_result,
            reg_write        => ex_reg_write,
            is_load          => ex_is_load,
            mem_write        => ex_mem_write,
            mem_width        => ex_stage_mem_width,
            mem_addr         => ex_stage_mem_addr,
            store_data       => ex_store_data,
            div_request      => ex_div_request,
            div_signed       => ex_div_signed,
            div_remainder    => ex_div_remainder,
            div_dividend     => ex_div_dividend,
            div_divisor      => ex_div_divisor,
            redirect         => ex_redirect,
            redirect_target  => ex_redirect_target
        );

    u_ex_mem_reg : entity work.ex_mem_reg
        port map (
            clk             => clk,
            rst             => rst,
            bubble          => ex_mem_bubble,
            valid_in        => id_ex_valid,
            rd_addr_in      => ex_rd_addr,
            result_in       => ex_result,
            reg_write_in    => ex_reg_write,
            is_load_in      => ex_is_load,
            mem_write_in    => ex_mem_write,
            mem_width_in    => ex_stage_mem_width,
            mem_addr_in     => ex_stage_mem_addr,
            store_data_in   => ex_store_data_pipe,
            valid_out       => ex_mem_valid,
            rd_addr_out     => ex_mem_rd,
            result_out      => ex_mem_result,
            reg_write_out   => ex_mem_reg_write,
            is_load_out     => ex_mem_is_load,
            mem_write_out   => ex_mem_mem_write,
            mem_width_out   => ex_mem_width,
            mem_addr_out    => ex_mem_addr,
            store_data_out  => ex_mem_store_data
        );

    u_memory_stage : entity work.memory_stage
        port map (
            valid           => ex_mem_valid,
            is_load         => ex_mem_is_load,
            mem_write_in    => ex_mem_mem_write,
            mem_width_in    => ex_mem_width,
            mem_addr_in     => ex_mem_addr,
            store_data_in   => ex_mem_store_data,
            alu_result_in   => ex_mem_result,
            instr_funct3    => mem_funct3,
            data_read_data  => data_read_data,
            data_addr       => mem_data_addr,
            data_write      => mem_data_write,
            data_width      => mem_data_width,
            data_write_data => mem_data_write_data,
            load_result     => mem_load_result
        );

    u_mem_wb_reg : entity work.mem_wb_reg
        port map (
            clk             => clk,
            rst             => rst,
            valid_in        => ex_mem_valid,
            rd_addr_in      => ex_mem_rd,
            reg_write_in    => ex_mem_reg_write,
            write_data_in   => mem_load_result,
            valid_out       => mem_wb_valid,
            rd_addr_out     => mem_wb_rd,
            reg_write_out   => mem_wb_reg_write,
            write_data_out  => mem_wb_data
        );

    u_hazard_control : entity work.hazard_control
        port map (
            load_use_hazard => load_use_hazard,
            div_pending     => div_pending,
            redirect        => ex_redirect,
            pc_sequential   => pc_sequential,
            redirect_target => ex_redirect_target,
            pc_hold         => pc_hold,
            pc_next         => pc_next,
            if_id_hold      => if_id_hold,
            if_id_flush     => if_id_flush,
            id_ex_hold      => id_ex_hold,
            id_ex_bubble    => id_ex_bubble,
            ex_mem_bubble   => ex_mem_bubble
        );
end structural;
