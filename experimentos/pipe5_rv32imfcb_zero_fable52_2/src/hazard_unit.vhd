library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity hazard_unit is
    port(
        id_rs1 : in std_logic_vector(4 downto 0);
        id_rs2 : in std_logic_vector(4 downto 0);
        id_rs3 : in std_logic_vector(4 downto 0);
        id_rs1_int_used : in std_logic;
        id_rs2_int_used : in std_logic;
        id_rs1_fp_used : in std_logic;
        id_rs2_fp_used : in std_logic;
        id_rs3_fp_used : in std_logic;
        id_valid : in std_logic;
        id_serial : in std_logic;
        ex_rs1 : in std_logic_vector(4 downto 0);
        ex_rs2 : in std_logic_vector(4 downto 0);
        ex_rs3 : in std_logic_vector(4 downto 0);
        ex_rs1_fp : in std_logic;
        ex_rs2_fp : in std_logic;
        ex_rd : in std_logic_vector(4 downto 0);
        ex_reg_write : in std_logic;
        ex_fp_write : in std_logic;
        ex_mem_read : in std_logic;
        ex_valid : in std_logic;
        ex_serial : in std_logic;
        mem_rd : in std_logic_vector(4 downto 0);
        mem_reg_write : in std_logic;
        mem_fp_write : in std_logic;
        mem_valid : in std_logic;
        mem_serial : in std_logic;
        wb_rd : in std_logic_vector(4 downto 0);
        wb_reg_write : in std_logic;
        wb_fp_write : in std_logic;
        exec_busy : in std_logic;
        ex_redirect : in std_logic;
        mem_redirect : in std_logic;
        fwd_a : out std_logic_vector(1 downto 0);
        fwd_b : out std_logic_vector(1 downto 0);
        fwd_c : out std_logic_vector(1 downto 0);
        stall_pc : out std_logic;
        stall_if_id : out std_logic;
        stall_id_ex : out std_logic;
        flush_if_id : out std_logic;
        flush_id_ex : out std_logic;
        flush_ex_mem : out std_logic;
        unit_flush : out std_logic
    );
end hazard_unit;

architecture rtl of hazard_unit is

    -- Pure forwarding selector for one operand.
    function fwd_sel(
        s      : std_logic_vector(4 downto 0);
        is_fp  : std_logic;
        m_rd   : std_logic_vector(4 downto 0);
        m_int  : std_logic;
        m_fp   : std_logic;
        w_rd   : std_logic_vector(4 downto 0);
        w_int  : std_logic;
        w_fp   : std_logic
    ) return std_logic_vector is
        variable mem_match : boolean;
        variable wb_match  : boolean;
    begin
        if is_fp = '1' then
            mem_match := (m_fp = '1') and (m_rd = s);
            wb_match  := (w_fp = '1') and (w_rd = s);
        else
            mem_match := (m_int = '1') and (m_rd /= "00000") and (m_rd = s);
            wb_match  := (w_int = '1') and (w_rd /= "00000") and (w_rd = s);
        end if;
        if mem_match then
            return "01";
        elsif wb_match then
            return "10";
        else
            return "00";
        end if;
    end function;

begin

    fwd_a <= fwd_sel(ex_rs1, ex_rs1_fp, mem_rd, mem_reg_write, mem_fp_write,
                     wb_rd, wb_reg_write, wb_fp_write);
    fwd_b <= fwd_sel(ex_rs2, ex_rs2_fp, mem_rd, mem_reg_write, mem_fp_write,
                     wb_rd, wb_reg_write, wb_fp_write);
    fwd_c <= fwd_sel(ex_rs3, '1', mem_rd, mem_reg_write, mem_fp_write,
                     wb_rd, wb_reg_write, wb_fp_write);

    control : process(all)
        variable int_load_use : boolean;
        variable fp_load_use  : boolean;
        variable load_use     : boolean;
        variable serial_stall : boolean;
        variable m_c          : boolean;
        variable b_c          : boolean;
        variable x_c          : boolean;
        variable s_c          : boolean;
    begin
        int_load_use := (ex_reg_write = '1') and (ex_rd /= "00000") and
                        ((id_rs1_int_used = '1' and id_rs1 = ex_rd) or
                         (id_rs2_int_used = '1' and id_rs2 = ex_rd));

        fp_load_use := (ex_fp_write = '1') and
                       ((id_rs1_fp_used = '1' and id_rs1 = ex_rd) or
                        (id_rs2_fp_used = '1' and id_rs2 = ex_rd) or
                        (id_rs3_fp_used = '1' and id_rs3 = ex_rd));

        load_use := (id_valid = '1') and (ex_valid = '1') and (ex_mem_read = '1') and
                    (int_load_use or fp_load_use);

        serial_stall := (id_valid = '1') and
                        ((id_serial = '1' and (ex_valid = '1' or mem_valid = '1')) or
                         (ex_valid = '1' and ex_serial = '1') or
                         (mem_valid = '1' and mem_serial = '1'));

        m_c := (mem_redirect = '1');
        b_c := (exec_busy = '1') and not m_c;
        x_c := (ex_redirect = '1') and (exec_busy = '0') and not m_c;
        s_c := (load_use or serial_stall) and not m_c and not b_c and not x_c;

        stall_pc     <= '0';
        stall_if_id  <= '0';
        stall_id_ex  <= '0';
        flush_if_id  <= '0';
        flush_id_ex  <= '0';
        flush_ex_mem <= '0';
        unit_flush   <= '0';

        if b_c or s_c then
            stall_pc    <= '1';
            stall_if_id <= '1';
        end if;
        if b_c then
            stall_id_ex <= '1';
        end if;
        if m_c or x_c then
            flush_if_id <= '1';
        end if;
        if m_c or x_c or s_c then
            flush_id_ex <= '1';
        end if;
        if m_c or b_c then
            flush_ex_mem <= '1';
        end if;
        if m_c then
            unit_flush <= '1';
        end if;
    end process;

end rtl;
