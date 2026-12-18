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
    signal pc                       : std_logic_vector(31 downto 0);
    signal pc_sequential            : std_logic_vector(31 downto 0);
    signal pc_next                  : std_logic_vector(31 downto 0);
    signal pc_hold                  : std_logic;

    signal if_id_hold               : std_logic;
    signal if_id_flush              : std_logic;
    signal id_ex_hold               : std_logic;
    signal id_ex_bubble             : std_logic;
    signal ex_mem_bubble            : std_logic;
    signal ex_mem_bubble_final      : std_logic;

    signal fetch_instr              : std_logic_vector(31 downto 0);
    signal fetch_raw_instr          : std_logic_vector(31 downto 0);
    signal fetch_compressed         : std_logic;
    signal fetch_illegal            : std_logic;

    signal if_id_pc                 : std_logic_vector(31 downto 0);
    signal if_id_instr              : std_logic_vector(31 downto 0);
    signal if_id_raw_instr          : std_logic_vector(31 downto 0);
    signal if_id_compressed         : std_logic;
    signal if_id_valid              : std_logic;

    signal id_rs1_addr              : std_logic_vector(4 downto 0);
    signal id_rs2_addr              : std_logic_vector(4 downto 0);
    signal id_rs3_addr              : std_logic_vector(4 downto 0);
    signal id_rd_addr               : std_logic_vector(4 downto 0);
    signal id_imm_i                 : std_logic_vector(31 downto 0);
    signal id_imm_s                 : std_logic_vector(31 downto 0);
    signal id_uses_x_rs1            : std_logic;
    signal id_uses_x_rs2            : std_logic;
    signal id_uses_f_rs1            : std_logic;
    signal id_uses_f_rs2            : std_logic;
    signal id_uses_f_rs3            : std_logic;
    signal id_uses_rs1              : std_logic;
    signal id_uses_rs2              : std_logic;
    signal id_writes_fp             : std_logic;
    signal id_is_load               : std_logic;
    signal id_is_fp_load            : std_logic;
    signal id_is_csr                : std_logic;
    signal id_is_fp                 : std_logic;
    signal id_recognized            : std_logic;
    signal load_use_hazard          : std_logic;
    signal csr_serialize            : std_logic;

    signal rf_rs1_data              : std_logic_vector(31 downto 0);
    signal rf_rs2_data              : std_logic_vector(31 downto 0);
    signal rf_rd_write              : std_logic;

    signal fp_rf_fs1_data           : std_logic_vector(31 downto 0);
    signal fp_rf_fs2_data           : std_logic_vector(31 downto 0);
    signal fp_rf_fs3_data           : std_logic_vector(31 downto 0);

    signal id_ex_pc                 : std_logic_vector(31 downto 0);
    signal id_ex_instr              : std_logic_vector(31 downto 0);
    signal id_ex_raw_instr          : std_logic_vector(31 downto 0);
    signal id_ex_compressed         : std_logic;
    signal id_ex_rs1_data           : std_logic_vector(31 downto 0);
    signal id_ex_rs2_data           : std_logic_vector(31 downto 0);
    signal id_ex_fs1_data           : std_logic_vector(31 downto 0);
    signal id_ex_fs2_data           : std_logic_vector(31 downto 0);
    signal id_ex_fs3_data           : std_logic_vector(31 downto 0);
    signal id_ex_valid              : std_logic;
    signal id_ex_rd_addr            : std_logic_vector(4 downto 0);

    signal ex_rs1_data              : std_logic_vector(31 downto 0);
    signal ex_rs2_data              : std_logic_vector(31 downto 0);
    signal ex_fs1_data              : std_logic_vector(31 downto 0);
    signal ex_fs2_data              : std_logic_vector(31 downto 0);
    signal ex_fs3_data              : std_logic_vector(31 downto 0);

    signal ex_rd_addr               : std_logic_vector(4 downto 0);
    signal ex_result                : std_logic_vector(31 downto 0);
    signal ex_reg_write             : std_logic;
    signal ex_unit_rd_addr          : std_logic_vector(4 downto 0);
    signal ex_unit_result           : std_logic_vector(31 downto 0);
    signal ex_unit_reg_write        : std_logic;
    signal ex_unit_is_load          : std_logic;
    signal ex_unit_mem_write        : std_logic;
    signal ex_unit_mem_width        : std_logic_vector(1 downto 0);
    signal ex_unit_mem_addr         : std_logic_vector(31 downto 0);
    signal ex_is_load               : std_logic;
    signal ex_mem_write             : std_logic;
    signal ex_stage_mem_width       : std_logic_vector(1 downto 0);
    signal ex_stage_mem_addr        : std_logic_vector(31 downto 0);
    signal ex_store_data            : std_logic_vector(31 downto 0);
    signal ex_store_data_pipe       : std_logic_vector(31 downto 0);
    signal ex_div_request           : std_logic;
    signal ex_div_signed            : std_logic;
    signal ex_div_remainder         : std_logic;
    signal ex_div_dividend          : std_logic_vector(31 downto 0);
    signal ex_div_divisor           : std_logic_vector(31 downto 0);
    signal ex_redirect              : std_logic;
    signal ex_redirect_target       : std_logic_vector(31 downto 0);
    signal ex_execute_illegal       : std_logic;
    signal ex_misaligned            : std_logic;
    signal ex_fault_addr            : std_logic_vector(31 downto 0);

    signal divider_start            : std_logic;
    signal divider_busy             : std_logic;
    signal divider_done             : std_logic;
    signal divider_result           : std_logic_vector(31 downto 0);
    signal div_started              : std_logic;
    signal div_pending              : std_logic;

    signal fp_is_load               : std_logic;
    signal fp_is_store              : std_logic;
    signal fp_is_arithmetic         : std_logic;
    signal fp_div_request           : std_logic;
    signal fp_div_start             : std_logic;
    signal fp_div_busy              : std_logic;
    signal fp_div_done              : std_logic;
    signal fp_div_started           : std_logic;
    signal fp_pending               : std_logic;
    signal fp_div_result            : std_logic_vector(31 downto 0);
    signal fp_div_flags             : std_logic_vector(4 downto 0);
    signal fp_effective_rm          : std_logic_vector(2 downto 0);
    signal fp_sqrt_mode             : std_logic;
    signal fp_execute_result        : std_logic_vector(31 downto 0);
    signal fp_execute_writes_fp     : std_logic;
    signal fp_execute_writes_x      : std_logic;
    signal fp_execute_rd            : std_logic_vector(4 downto 0);
    signal fp_execute_flags         : std_logic_vector(4 downto 0);
    signal fp_execute_flags_valid   : std_logic;
    signal fp_execute_illegal       : std_logic;
    signal fp_flags_for_commit      : std_logic_vector(4 downto 0);
    signal fp_flags_valid_commit    : std_logic;
    signal fp_access_illegal        : std_logic;
    signal ex_fp_write              : std_logic;
    signal ex_fp_load               : std_logic;

    signal ex_mem_valid             : std_logic;
    signal ex_mem_rd                : std_logic_vector(4 downto 0);
    signal ex_mem_result            : std_logic_vector(31 downto 0);
    signal ex_mem_reg_write         : std_logic;
    signal ex_mem_fp_write          : std_logic;
    signal ex_mem_is_load           : std_logic;
    signal ex_mem_is_fp_load        : std_logic;
    signal ex_mem_mem_write         : std_logic;
    signal ex_mem_width             : std_logic_vector(1 downto 0);
    signal ex_mem_funct3            : std_logic_vector(2 downto 0);
    signal ex_mem_addr              : std_logic_vector(31 downto 0);
    signal ex_mem_store_data        : std_logic_vector(31 downto 0);
    signal ex_mem_fp_flags          : std_logic_vector(4 downto 0);
    signal ex_mem_fp_flags_valid    : std_logic;

    signal mem_funct3               : std_logic_vector(2 downto 0);
    signal mem_data_addr            : std_logic_vector(31 downto 0);
    signal mem_data_write           : std_logic;
    signal mem_data_width           : std_logic_vector(1 downto 0);
    signal mem_data_write_data      : std_logic_vector(31 downto 0);
    signal mem_load_result          : std_logic_vector(31 downto 0);

    signal mem_wb_valid             : std_logic;
    signal mem_wb_rd                : std_logic_vector(4 downto 0);
    signal mem_wb_reg_write         : std_logic;
    signal mem_wb_fp_write          : std_logic;
    signal mem_wb_data              : std_logic_vector(31 downto 0);
    signal mem_wb_fp_flags          : std_logic_vector(4 downto 0);
    signal mem_wb_fp_flags_valid    : std_logic;

    signal csr_read_data            : std_logic_vector(31 downto 0);
    signal csr_result_write         : std_logic;
    signal csr_result               : std_logic_vector(31 downto 0);
    signal csr_illegal              : std_logic;
    signal csr_trap_valid           : std_logic;
    signal csr_trap_cause           : std_logic_vector(31 downto 0);
    signal csr_trap_tval            : std_logic_vector(31 downto 0);
    signal csr_trap_target          : std_logic_vector(31 downto 0);
    signal csr_mret                 : std_logic;
    signal csr_mret_target          : std_logic_vector(31 downto 0);
    signal csr_fs_enabled           : std_logic;
    signal csr_frm                  : std_logic_vector(2 downto 0);
    signal csr_mepc                 : std_logic_vector(31 downto 0);
    signal csr_commit               : std_logic;
    signal ex_commit                : std_logic;
    signal csr_external_exception   : std_logic;
    signal csr_external_cause       : std_logic_vector(31 downto 0);
    signal csr_external_tval        : std_logic_vector(31 downto 0);
    signal csr_fp_state_dirty       : std_logic;
    signal ex_trap                  : std_logic;
    signal ex_redirect_to_hazard    : std_logic;
    signal redirect_target_to_hazard: std_logic_vector(31 downto 0);
begin
    instr_addr <= pc;
    id_ex_rd_addr <= id_ex_instr(11 downto 7);

    pc_sequential <= std_logic_vector(unsigned(pc) + to_unsigned(2, 32))
                     when fetch_compressed = '1' else
                     std_logic_vector(unsigned(pc) + to_unsigned(4, 32));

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

    u_compressed_decompressor : entity work.compressed_decompressor
        port map(
            instr_data      => instr_data,
            instr_canonical => fetch_instr,
            instr_raw       => fetch_raw_instr,
            is_compressed   => fetch_compressed,
            illegal         => fetch_illegal
        );

    u_decode_unit : entity work.decode_unit
        port map(
            instr      => if_id_instr,
            valid      => if_id_valid,
            rs1_addr   => id_rs1_addr,
            rs2_addr   => id_rs2_addr,
            rs3_addr   => id_rs3_addr,
            rd_addr    => id_rd_addr,
            imm_i      => id_imm_i,
            imm_s      => id_imm_s,
            uses_x_rs1 => id_uses_x_rs1,
            uses_x_rs2 => id_uses_x_rs2,
            uses_f_rs1 => id_uses_f_rs1,
            uses_f_rs2 => id_uses_f_rs2,
            uses_f_rs3 => id_uses_f_rs3,
            writes_fp  => id_writes_fp,
            is_load    => id_is_load,
            is_fp_load => id_is_fp_load,
            is_csr     => id_is_csr,
            is_fp      => id_is_fp,
            recognized => id_recognized
        );

    id_uses_rs1 <= id_uses_x_rs1 or id_uses_f_rs1;
    id_uses_rs2 <= id_uses_x_rs2 or id_uses_f_rs2;

    process(if_id_valid, id_uses_rs1, id_uses_rs2, id_uses_f_rs1,
            id_uses_f_rs2, id_uses_f_rs3, id_ex_valid, id_ex_instr,
            id_ex_rd_addr, if_id_instr)
        variable load_valid    : std_logic;
        variable fp_load_value : std_logic;
        variable hazard_value  : std_logic;
    begin
        load_valid := '0';
        fp_load_value := '0';
        hazard_value := '0';

        if id_ex_valid = '1' then
            if id_ex_instr(6 downto 0) = "0000011" then
                case id_ex_instr(14 downto 12) is
                    when "000" | "001" | "010" | "100" | "101" =>
                        load_valid := '1';
                    when others =>
                        load_valid := '0';
                end case;
            elsif id_ex_instr(6 downto 0) = "0000111" and
                  id_ex_instr(14 downto 12) = "010" then
                fp_load_value := '1';
            end if;
        end if;

        if if_id_valid = '1' then
            if load_valid = '1' and id_ex_rd_addr /= "00000" then
                if (id_uses_rs1 = '1' and
                    id_ex_rd_addr = if_id_instr(19 downto 15)) or
                   (id_uses_rs2 = '1' and
                    id_ex_rd_addr = if_id_instr(24 downto 20)) then
                    hazard_value := '1';
                end if;
            end if;

            if fp_load_value = '1' then
                if (id_uses_f_rs1 = '1' and
                    id_ex_rd_addr = if_id_instr(19 downto 15)) or
                   (id_uses_f_rs2 = '1' and
                    id_ex_rd_addr = if_id_instr(24 downto 20)) or
                   (id_uses_f_rs3 = '1' and
                    id_ex_rd_addr = if_id_instr(31 downto 27)) then
                    hazard_value := '1';
                end if;
            end if;
        end if;

        load_use_hazard <= hazard_value;
    end process;

    csr_serialize <= '1' when if_id_valid = '1' and id_is_csr = '1' and
                              (id_ex_valid = '1' or ex_mem_valid = '1')
                     else '0';

    u_register_file : entity work.register_file
        port map(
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

    u_fp_register_file : entity work.fp_register_file
        port map(
            clk               => clk,
            rst               => rst,
            fs1_addr          => id_rs1_addr,
            fs2_addr          => id_rs2_addr,
            fs3_addr          => if_id_instr(31 downto 27),
            fs1_data          => fp_rf_fs1_data,
            fs2_data          => fp_rf_fs2_data,
            fs3_data          => fp_rf_fs3_data,
            fd_addr           => mem_wb_rd,
            fd_data           => mem_wb_data,
            fd_write          => mem_wb_valid and mem_wb_fp_write,
            wb_forward_enable => mem_wb_valid and mem_wb_fp_write,
            wb_forward_addr   => mem_wb_rd,
            wb_forward_data   => mem_wb_data
        );

    u_if_id_reg : entity work.if_id_reg
        port map(
            clk            => clk,
            rst            => rst,
            enable         => not if_id_hold,
            flush          => if_id_flush,
            pc_in          => pc,
            instr_in       => fetch_instr,
            raw_instr_in   => fetch_raw_instr,
            compressed_in  => fetch_compressed,
            pc_out         => if_id_pc,
            instr_out      => if_id_instr,
            raw_instr_out  => if_id_raw_instr,
            compressed_out => if_id_compressed,
            valid_out      => if_id_valid
        );

    u_id_ex_reg : entity work.id_ex_reg
        port map(
            clk            => clk,
            rst            => rst,
            hold           => id_ex_hold,
            bubble         => id_ex_bubble,
            pc_in          => if_id_pc,
            instr_in       => if_id_instr,
            raw_instr_in   => if_id_raw_instr,
            compressed_in  => if_id_compressed,
            rs1_data_in    => rf_rs1_data,
            rs2_data_in    => rf_rs2_data,
            fs1_data_in    => fp_rf_fs1_data,
            fs2_data_in    => fp_rf_fs2_data,
            fs3_data_in    => fp_rf_fs3_data,
            valid_in       => if_id_valid,
            pc_out         => id_ex_pc,
            instr_out      => id_ex_instr,
            raw_instr_out  => id_ex_raw_instr,
            compressed_out => id_ex_compressed,
            rs1_data_out   => id_ex_rs1_data,
            rs2_data_out   => id_ex_rs2_data,
            fs1_data_out   => id_ex_fs1_data,
            fs2_data_out   => id_ex_fs2_data,
            fs3_data_out   => id_ex_fs3_data,
            valid_out      => id_ex_valid
        );

    u_forwarding_unit : entity work.forwarding_unit
        port map(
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

    u_fp_forwarding_unit : entity work.fp_forwarding_unit
        port map(
            fs1_addr          => id_ex_instr(19 downto 15),
            fs2_addr          => id_ex_instr(24 downto 20),
            fs3_addr          => id_ex_instr(31 downto 27),
            fs1_data_in       => id_ex_fs1_data,
            fs2_data_in       => id_ex_fs2_data,
            fs3_data_in       => id_ex_fs3_data,
            ex_mem_fp_write   => ex_mem_fp_write and ex_mem_valid,
            ex_mem_fp_load    => ex_mem_is_fp_load and ex_mem_valid,
            ex_mem_fd         => ex_mem_rd,
            ex_mem_fp_result  => ex_mem_result,
            mem_wb_fp_write   => mem_wb_fp_write and mem_wb_valid,
            mem_wb_fd         => mem_wb_rd,
            mem_wb_fp_data    => mem_wb_data,
            fs1_data_out      => ex_fs1_data,
            fs2_data_out      => ex_fs2_data,
            fs3_data_out      => ex_fs3_data
        );

    u_iterative_divider : entity work.iterative_divider
        port map(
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
        port map(
            instr           => id_ex_instr,
            pc              => id_ex_pc,
            compressed      => id_ex_compressed,
            valid           => id_ex_valid,
            rs1_data        => ex_rs1_data,
            rs2_data        => ex_rs2_data,
            div_result      => divider_result,
            rd_addr         => ex_unit_rd_addr,
            result          => ex_unit_result,
            reg_write       => ex_unit_reg_write,
            is_load         => ex_unit_is_load,
            mem_write       => ex_unit_mem_write,
            mem_width       => ex_unit_mem_width,
            mem_addr        => ex_unit_mem_addr,
            store_data      => ex_store_data,
            div_request     => ex_div_request,
            div_signed      => ex_div_signed,
            div_remainder   => ex_div_remainder,
            div_dividend    => ex_div_dividend,
            div_divisor     => ex_div_divisor,
            redirect        => ex_redirect,
            redirect_target => ex_redirect_target,
            illegal         => ex_execute_illegal,
            misaligned      => ex_misaligned,
            fault_addr      => ex_fault_addr
        );

    ex_is_load <= ex_unit_is_load or fp_is_load;
    ex_mem_write <= ex_unit_mem_write or fp_is_store;

    process(id_ex_instr, ex_unit_mem_width, ex_unit_mem_addr,
            ex_rs1_data, id_ex_valid, fp_is_load, fp_is_store)
        variable offset_value : std_logic_vector(31 downto 0);
    begin
        ex_stage_mem_width <= ex_unit_mem_width;
        ex_stage_mem_addr <= ex_unit_mem_addr;

        if id_ex_valid = '1' and fp_is_load = '1' then
            offset_value := std_logic_vector(
                resize(signed(id_ex_instr(31 downto 20)), 32));
            ex_stage_mem_addr <= std_logic_vector(unsigned(ex_rs1_data) +
                                                  unsigned(offset_value));
            ex_stage_mem_width <= "10";
        elsif id_ex_valid = '1' and fp_is_store = '1' then
            offset_value := std_logic_vector(
                resize(signed(id_ex_instr(31 downto 25) &
                              id_ex_instr(11 downto 7)), 32));
            ex_stage_mem_addr <= std_logic_vector(unsigned(ex_rs1_data) +
                                                  unsigned(offset_value));
            ex_stage_mem_width <= "10";
        end if;
    end process;

    divider_start <= '1' when rst = '0' and id_ex_valid = '1' and
                              ex_div_request = '1' and divider_busy = '0' and
                              divider_done = '0' and div_started = '0'
                     else '0';

    div_pending <= '1' when id_ex_valid = '1' and ex_div_request = '1' and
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

    fp_is_load <= '1' when id_ex_instr(6 downto 0) = "0000111" and
                           id_ex_instr(14 downto 12) = "010" else '0';
    fp_is_store <= '1' when id_ex_instr(6 downto 0) = "0100111" and
                            id_ex_instr(14 downto 12) = "010" else '0';
    fp_is_arithmetic <= '1' when
        id_ex_instr(6 downto 0) = "1010011" or
        id_ex_instr(6 downto 0) = "1000011" or
        id_ex_instr(6 downto 0) = "1000111" or
        id_ex_instr(6 downto 0) = "1001011" or
        id_ex_instr(6 downto 0) = "1001111"
        else '0';

    fp_effective_rm <= csr_frm when id_ex_instr(14 downto 12) = "111"
                       else id_ex_instr(14 downto 12);
    fp_sqrt_mode <= '1' when id_ex_instr(31 downto 25) = "0101100"
                    else '0';

    u_fp_execute_unit : entity work.fp_execute_unit
        port map(
            instr       => id_ex_instr,
            valid       => id_ex_valid and fp_is_arithmetic,
            fs_enabled  => csr_fs_enabled,
            frm         => csr_frm,
            fs1_data    => ex_fs1_data,
            fs2_data    => ex_fs2_data,
            fs3_data    => ex_fs3_data,
            x_rs1_data  => ex_rs1_data,
            result      => fp_execute_result,
            writes_fp   => fp_execute_writes_fp,
            writes_x    => fp_execute_writes_x,
            rd_addr     => fp_execute_rd,
            flags       => fp_execute_flags,
            flags_valid => fp_execute_flags_valid,
            illegal     => fp_execute_illegal
        );

    fp_div_request <= '1' when id_ex_valid = '1' and
                               fp_is_arithmetic = '1' and
                               id_ex_instr(6 downto 0) = "1010011" and
                               (id_ex_instr(31 downto 25) = "0001100" or
                                id_ex_instr(31 downto 25) = "0101100")
                      else '0';

    fp_div_start <= '1' when rst = '0' and fp_div_request = '1' and
                             fp_div_busy = '0' and fp_div_done = '0' and
                             fp_div_started = '0'
                    else '0';

    fp_pending <= '1' when fp_div_request = '1' and fp_div_done = '0'
                  else '0';

    process(clk, rst)
    begin
        if rst = '1' then
            fp_div_started <= '0';
        elsif rising_edge(clk) then
            if fp_div_start = '1' then
                fp_div_started <= '1';
            elsif id_ex_valid = '0' or fp_div_request = '0' or
                  fp_div_done = '1' then
                fp_div_started <= '0';
            end if;
        end if;
    end process;

    u_fp_div_sqrt_unit : entity work.fp_div_sqrt_unit
        port map(
            clk       => clk,
            rst       => rst,
            start     => fp_div_start,
            sqrt_mode => fp_sqrt_mode,
            rm        => fp_effective_rm,
            operand_a => ex_fs1_data,
            operand_b => ex_fs2_data,
            busy      => fp_div_busy,
            done      => fp_div_done,
            result    => fp_div_result,
            flags     => fp_div_flags
        );

    fp_access_illegal <= '1' when id_ex_valid = '1' and
        ((fp_is_arithmetic = '1' and csr_fs_enabled = '0') or
         ((fp_is_load = '1' or fp_is_store = '1') and
          csr_fs_enabled = '0'))
        else '0';

    process(fp_execute_result, fp_div_result, fp_div_flags,
            fp_execute_flags, fp_execute_flags_valid, fp_div_request,
            fp_div_done)
    begin
        fp_flags_for_commit <= fp_execute_flags;
        fp_flags_valid_commit <= fp_execute_flags_valid;
        if fp_div_request = '1' then
            fp_flags_for_commit <= fp_div_flags;
            fp_flags_valid_commit <= fp_div_done;
        end if;
    end process;

    process(ex_is_load, ex_store_data, id_ex_instr, fp_is_store,
            ex_fs2_data)
        variable adjusted_data : std_logic_vector(31 downto 0);
    begin
        adjusted_data := ex_store_data;
        if ex_is_load = '1' then
            adjusted_data := (others => '0');
            adjusted_data(2 downto 0) := id_ex_instr(14 downto 12);
        end if;
        if fp_is_store = '1' then
            adjusted_data := ex_fs2_data;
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

    process(id_ex_valid, fp_is_load, fp_is_arithmetic,
            fp_execute_result, fp_div_result, fp_execute_writes_x,
            fp_execute_rd, ex_unit_rd_addr, ex_unit_result, ex_unit_reg_write,
            fp_div_request, csr_read_data, id_ex_instr)
        variable selected_result : std_logic_vector(31 downto 0);
        variable selected_rd     : std_logic_vector(4 downto 0);
        variable selected_write  : std_logic;
    begin
        selected_result := ex_unit_result;
        selected_rd := ex_unit_rd_addr;
        selected_write := ex_unit_reg_write;

        if fp_is_arithmetic = '1' then
            selected_result := fp_execute_result;
            selected_rd := fp_execute_rd;
            selected_write := fp_execute_writes_x;

            if fp_div_request = '1' then
                selected_result := fp_div_result;
                selected_rd := id_ex_instr(11 downto 7);
            end if;
        end if;

        if id_ex_instr(6 downto 0) = "1110011" and
           id_ex_instr(14 downto 12) /= "000" then
            selected_result := csr_read_data;
            selected_rd := id_ex_instr(11 downto 7);
            if id_ex_instr(11 downto 7) = "00000" then
                selected_write := '0';
            else
                selected_write := '1';
            end if;
        end if;

        ex_result <= selected_result;
        ex_rd_addr <= selected_rd;
        ex_reg_write <= selected_write;
    end process;

    ex_fp_write <= '1' when id_ex_valid = '1' and
        (((fp_execute_writes_fp = '1' and fp_is_arithmetic = '1') or
          (fp_div_request = '1' and fp_div_done = '1')) or
         fp_is_load = '1')
        else '0';
    ex_fp_load <= fp_is_load;

    ex_commit <= '1' when id_ex_valid = '1' and div_pending = '0' and
                           fp_pending = '0' and ex_trap = '0'
                 else '0';
    csr_commit <= '1' when ex_commit = '1' and
                           id_ex_instr(6 downto 0) = "1110011" and
                           id_ex_instr(14 downto 12) /= "000"
                  else '0';

    csr_fp_state_dirty <= '1' when
        (ex_commit = '1' and ex_fp_write = '1') or
        (csr_commit = '1' and id_ex_instr(31 downto 20) >= x"001" and
         id_ex_instr(31 downto 20) <= x"003")
        else '0';

    csr_external_exception <= '1' when id_ex_valid = '1' and
        (ex_execute_illegal = '1' or ex_misaligned = '1' or
         fp_execute_illegal = '1' or fp_access_illegal = '1' or
         csr_illegal = '1')
        else '0';

    process(ex_misaligned, ex_execute_illegal, fp_execute_illegal,
            fp_access_illegal, csr_illegal, ex_is_load, ex_fault_addr,
            id_ex_raw_instr)
    begin
        csr_external_cause <= x"00000002";
        csr_external_tval <= id_ex_raw_instr;

        if ex_misaligned = '1' then
            if ex_is_load = '1' then
                csr_external_cause <= x"00000004";
            else
                csr_external_cause <= x"00000006";
            end if;
            csr_external_tval <= ex_fault_addr;
        elsif ex_execute_illegal = '1' or fp_execute_illegal = '1' or
              fp_access_illegal = '1' or csr_illegal = '1' then
            csr_external_cause <= x"00000002";
            csr_external_tval <= id_ex_raw_instr;
        end if;
    end process;

    u_csr_unit : entity work.csr_unit
        port map(
            clk                      => clk,
            rst                      => rst,
            instr                    => id_ex_instr,
            pc                       => id_ex_pc,
            valid                    => id_ex_valid,
            rs1_data                 => ex_rs1_data,
            csr_commit               => csr_commit,
            fp_flags_valid           => fp_flags_valid_commit and ex_commit,
            fp_flags                 => fp_flags_for_commit,
            fp_state_dirty           => csr_fp_state_dirty,
            external_exception_valid => csr_external_exception,
            external_exception_cause => csr_external_cause,
            external_exception_tval  => csr_external_tval,
            retire_valid             => ex_commit,
            csr_read_data            => csr_read_data,
            csr_result_write         => csr_result_write,
            csr_result               => csr_result,
            csr_illegal              => csr_illegal,
            trap_valid               => csr_trap_valid,
            trap_cause               => csr_trap_cause,
            trap_tval                => csr_trap_tval,
            trap_target              => csr_trap_target,
            mret                     => csr_mret,
            mret_target              => csr_mret_target,
            fs_enabled               => csr_fs_enabled,
            frm                      => csr_frm,
            mepc                     => csr_mepc
        );

    ex_trap <= csr_trap_valid;
    ex_redirect_to_hazard <= ex_redirect or csr_mret;
    redirect_target_to_hazard <= csr_mret_target when csr_mret = '1'
                                 else ex_redirect_target;
    ex_mem_bubble_final <= ex_mem_bubble or ex_trap;

    data_addr <= mem_data_addr;
    data_width <= mem_data_width;
    data_write_data <= mem_data_write_data;
    data_write <= '1' when rst = '0' and mem_data_write = '1' else '0';

    u_ex_mem_reg : entity work.ex_mem_reg
        port map(
            clk                => clk,
            rst                => rst,
            bubble             => ex_mem_bubble_final,
            valid_in           => id_ex_valid and not ex_trap,
            rd_addr_in         => ex_rd_addr,
            result_in          => ex_result,
            reg_write_in       => ex_reg_write and ex_commit,
            fp_write_in        => ex_fp_write and ex_commit,
            is_load_in         => ex_is_load,
            is_fp_load_in      => ex_fp_load,
            mem_write_in       => ex_mem_write,
            mem_width_in       => ex_stage_mem_width,
            funct3_in          => id_ex_instr(14 downto 12),
            mem_addr_in        => ex_stage_mem_addr,
            store_data_in      => ex_store_data_pipe,
            fp_flags_in        => fp_flags_for_commit,
            fp_flags_valid_in  => fp_flags_valid_commit and ex_commit,
            valid_out          => ex_mem_valid,
            rd_addr_out        => ex_mem_rd,
            result_out         => ex_mem_result,
            reg_write_out      => ex_mem_reg_write,
            fp_write_out       => ex_mem_fp_write,
            is_load_out        => ex_mem_is_load,
            is_fp_load_out     => ex_mem_is_fp_load,
            mem_write_out      => ex_mem_mem_write,
            mem_width_out      => ex_mem_width,
            funct3_out         => ex_mem_funct3,
            mem_addr_out       => ex_mem_addr,
            store_data_out     => ex_mem_store_data,
            fp_flags_out       => ex_mem_fp_flags,
            fp_flags_valid_out => ex_mem_fp_flags_valid
        );

    u_memory_stage : entity work.memory_stage
        port map(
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
        port map(
            clk                => clk,
            rst                => rst,
            valid_in           => ex_mem_valid,
            rd_addr_in         => ex_mem_rd,
            reg_write_in       => ex_mem_reg_write,
            fp_write_in        => ex_mem_fp_write,
            write_data_in      => mem_load_result,
            fp_flags_in        => ex_mem_fp_flags,
            fp_flags_valid_in  => ex_mem_fp_flags_valid,
            valid_out          => mem_wb_valid,
            rd_addr_out        => mem_wb_rd,
            reg_write_out      => mem_wb_reg_write,
            fp_write_out       => mem_wb_fp_write,
            write_data_out     => mem_wb_data,
            fp_flags_out       => mem_wb_fp_flags,
            fp_flags_valid_out => mem_wb_fp_flags_valid
        );

    u_hazard_control : entity work.hazard_control
        port map(
            load_use_hazard => load_use_hazard,
            div_pending     => div_pending,
            fp_pending      => fp_pending,
            redirect        => ex_redirect_to_hazard,
            trap            => csr_trap_valid,
            csr_serialize   => csr_serialize,
            pc_sequential   => pc_sequential,
            redirect_target => redirect_target_to_hazard,
            trap_target     => csr_trap_target,
            pc_hold         => pc_hold,
            pc_next         => pc_next,
            if_id_hold      => if_id_hold,
            if_id_flush     => if_id_flush,
            id_ex_hold      => id_ex_hold,
            id_ex_bubble    => id_ex_bubble,
            ex_mem_bubble   => ex_mem_bubble
        );
end structural;
