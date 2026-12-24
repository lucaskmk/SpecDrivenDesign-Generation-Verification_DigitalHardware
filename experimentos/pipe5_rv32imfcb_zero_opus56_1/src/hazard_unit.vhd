library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity hazard_unit is
    port(
        id_valid : in std_logic;
        id_serialize : in std_logic;
        id_rs1 : in std_logic_vector(4 downto 0);
        id_rs2 : in std_logic_vector(4 downto 0);
        id_rs3 : in std_logic_vector(4 downto 0);
        id_use_rs1 : in std_logic;
        id_use_rs2 : in std_logic;
        id_use_fs1 : in std_logic;
        id_use_fs2 : in std_logic;
        id_use_fs3 : in std_logic;
        ex_valid : in std_logic;
        ex_serialize : in std_logic;
        ex_mem_read : in std_logic;
        ex_int_we : in std_logic;
        ex_fp_we : in std_logic;
        ex_rd : in std_logic_vector(4 downto 0);
        ex_rs1 : in std_logic_vector(4 downto 0);
        ex_rs2 : in std_logic_vector(4 downto 0);
        ex_rs3 : in std_logic_vector(4 downto 0);
        ex_wait : in std_logic;
        ex_redirect : in std_logic;
        mem_valid : in std_logic;
        mem_serialize : in std_logic;
        mem_mem_read : in std_logic;
        mem_int_we : in std_logic;
        mem_fp_we : in std_logic;
        mem_rd : in std_logic_vector(4 downto 0);
        mem_redirect : in std_logic;
        wb_valid : in std_logic;
        wb_int_we : in std_logic;
        wb_fp_we : in std_logic;
        wb_rd : in std_logic_vector(4 downto 0);
        fwd_rs1 : out std_logic_vector(1 downto 0);
        fwd_rs2 : out std_logic_vector(1 downto 0);
        fwd_fs1 : out std_logic_vector(1 downto 0);
        fwd_fs2 : out std_logic_vector(1 downto 0);
        fwd_fs3 : out std_logic_vector(1 downto 0);
        stall_pc : out std_logic;
        stall_if_id : out std_logic;
        stall_id_ex : out std_logic;
        flush_if_id : out std_logic;
        flush_id_ex : out std_logic;
        flush_ex_mem : out std_logic
    );
end hazard_unit;

architecture rtl of hazard_unit is
    constant REG_ZERO : std_logic_vector(4 downto 0) := "00000";

    -- Producer stage may forward to the given register file
    signal mem_int_ok : std_logic;
    signal mem_fp_ok : std_logic;
    signal wb_int_ok : std_logic;
    signal wb_fp_ok : std_logic;

    signal int_load_use : std_logic;
    signal fp_load_use : std_logic;
    signal serialize_wait : std_logic;
    signal id_stall : std_logic;

    -- EX/MEM (younger producer) has priority over MEM/WB
    function fwd_select(
        src : std_logic_vector(4 downto 0);
        mem_ok : std_logic;
        mem_dst : std_logic_vector(4 downto 0);
        wb_ok : std_logic;
        wb_dst : std_logic_vector(4 downto 0)
    ) return std_logic_vector is
        variable sel : std_logic_vector(1 downto 0);
    begin
        sel := "00";
        if mem_ok = '1' and mem_dst = src then
            sel := "01";
        elsif wb_ok = '1' and wb_dst = src then
            sel := "10";
        end if;
        return sel;
    end function;
begin
    -- Integer producers exclude x0; FP producers never exclude f0
    mem_int_ok <= '1' when mem_valid = '1' and mem_int_we = '1'
                           and mem_mem_read = '0' and mem_rd /= REG_ZERO
                  else '0';
    mem_fp_ok <= '1' when mem_valid = '1' and mem_fp_we = '1'
                          and mem_mem_read = '0'
                 else '0';
    wb_int_ok <= '1' when wb_valid = '1' and wb_int_we = '1'
                          and wb_rd /= REG_ZERO
                 else '0';
    wb_fp_ok <= '1' when wb_valid = '1' and wb_fp_we = '1' else '0';

    fwd_rs1 <= fwd_select(ex_rs1, mem_int_ok, mem_rd, wb_int_ok, wb_rd);
    fwd_rs2 <= fwd_select(ex_rs2, mem_int_ok, mem_rd, wb_int_ok, wb_rd);
    fwd_fs1 <= fwd_select(ex_rs1, mem_fp_ok, mem_rd, wb_fp_ok, wb_rd);
    fwd_fs2 <= fwd_select(ex_rs2, mem_fp_ok, mem_rd, wb_fp_ok, wb_rd);
    fwd_fs3 <= fwd_select(ex_rs3, mem_fp_ok, mem_rd, wb_fp_ok, wb_rd);

    int_load_use <= '1' when ex_valid = '1' and ex_mem_read = '1'
                             and ex_int_we = '1' and ex_rd /= REG_ZERO
                             and ((id_use_rs1 = '1' and id_rs1 = ex_rd)
                                  or (id_use_rs2 = '1' and id_rs2 = ex_rd))
                    else '0';

    fp_load_use <= '1' when ex_valid = '1' and ex_mem_read = '1'
                            and ex_fp_we = '1'
                            and ((id_use_fs1 = '1' and id_rs1 = ex_rd)
                                 or (id_use_fs2 = '1' and id_rs2 = ex_rd)
                                 or (id_use_fs3 = '1' and id_rs3 = ex_rd))
                   else '0';

    serialize_wait <= '1' when (id_serialize = '1'
                                and (ex_valid = '1' or mem_valid = '1'))
                               or (ex_valid = '1' and ex_serialize = '1')
                               or (mem_valid = '1' and mem_serialize = '1')
                      else '0';

    id_stall <= id_valid and (int_load_use or fp_load_use or serialize_wait);

    control : process(all)
    begin
        stall_pc <= '0';
        stall_if_id <= '0';
        stall_id_ex <= '0';
        flush_if_id <= '0';
        flush_id_ex <= '0';
        flush_ex_mem <= '0';

        if mem_redirect = '1' then
            -- Trap or MRET: discard every younger instruction
            flush_if_id <= '1';
            flush_id_ex <= '1';
            flush_ex_mem <= '1';
        elsif ex_wait = '1' then
            -- Multicycle operation pending: hold the front, bubble EX/MEM
            stall_pc <= '1';
            stall_if_id <= '1';
            stall_id_ex <= '1';
            flush_ex_mem <= '1';
        elsif ex_redirect = '1' then
            -- Taken branch or jump: discard the two younger instructions
            flush_if_id <= '1';
            flush_id_ex <= '1';
        elsif id_stall = '1' then
            -- Hold the ID instruction and send a bubble to EX
            stall_pc <= '1';
            stall_if_id <= '1';
            flush_id_ex <= '1';
        end if;
    end process control;
end rtl;
