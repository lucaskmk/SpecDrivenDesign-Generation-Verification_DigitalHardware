library ieee;
use ieee.std_logic_1164.all;

entity hazard_unit is
    port(
        id_rs1_addr       : in  std_logic_vector(4 downto 0);
        id_rs2_addr       : in  std_logic_vector(4 downto 0);
        id_uses_rs1       : in  std_logic;
        id_uses_rs2       : in  std_logic;
        id_fs1_addr       : in  std_logic_vector(4 downto 0);
        id_fs2_addr       : in  std_logic_vector(4 downto 0);
        id_fs3_addr       : in  std_logic_vector(4 downto 0);
        id_uses_fs1       : in  std_logic;
        id_uses_fs2       : in  std_logic;
        id_uses_fs3       : in  std_logic;
        id_is_csr_or_mret : in  std_logic;
        id_ex_valid       : in  std_logic;
        id_ex_mem_read    : in  std_logic;
        id_ex_fp_mem_read : in  std_logic;
        id_ex_rd_addr     : in  std_logic_vector(4 downto 0);
        ex_mem_valid      : in  std_logic;
        div_busy          : in  std_logic;
        fpu_busy          : in  std_logic;
        ex_redirect       : in  std_logic;
        ex_trap           : in  std_logic;
        pc_en             : out std_logic;
        if_id_en          : out std_logic;
        if_id_flush       : out std_logic;
        id_ex_en          : out std_logic;
        id_ex_flush       : out std_logic;
        ex_mem_flush      : out std_logic
    );
end hazard_unit;

architecture rtl of hazard_unit is
begin
    process(
        id_rs1_addr, id_rs2_addr, id_uses_rs1, id_uses_rs2,
        id_fs1_addr, id_fs2_addr, id_fs3_addr, id_uses_fs1, id_uses_fs2, id_uses_fs3,
        id_is_csr_or_mret, id_ex_valid, id_ex_mem_read, id_ex_fp_mem_read, id_ex_rd_addr,
        ex_mem_valid, div_busy, fpu_busy, ex_redirect, ex_trap
    )
        variable int_load_use : std_logic;
        variable fp_load_use  : std_logic;
        variable csr_stall    : std_logic;
        variable id_stall     : std_logic;
        variable ex_busy      : std_logic;
    begin
        -- Integer load-use hazard detection (excluding x0)
        int_load_use := '0';
        if (id_ex_valid = '1') and (id_ex_mem_read = '1') and (id_ex_rd_addr /= "00000") then
            if ((id_uses_rs1 = '1') and (id_rs1_addr = id_ex_rd_addr)) or
               ((id_uses_rs2 = '1') and (id_rs2_addr = id_ex_rd_addr)) then
                int_load_use := '1';
            end if;
        end if;

        -- Floating-point load-use hazard detection (f0 is writable and included)
        fp_load_use := '0';
        if (id_ex_valid = '1') and (id_ex_fp_mem_read = '1') then
            if ((id_uses_fs1 = '1') and (id_fs1_addr = id_ex_rd_addr)) or
               ((id_uses_fs2 = '1') and (id_fs2_addr = id_ex_rd_addr)) or
               ((id_uses_fs3 = '1') and (id_fs3_addr = id_ex_rd_addr)) then
                fp_load_use := '1';
            end if;
        end if;

        -- CSR / MRET serialization stall while older valid instructions drain from EX and MEM
        csr_stall := '0';
        if (id_is_csr_or_mret = '1') and ((id_ex_valid = '1') or (ex_mem_valid = '1')) then
            csr_stall := '1';
        end if;

        id_stall := int_load_use or fp_load_use or csr_stall;
        ex_busy  := div_busy or fpu_busy;

        -- Default: normal pipeline advance
        pc_en        <= '1';
        if_id_en     <= '1';
        if_id_flush  <= '0';
        id_ex_en     <= '1';
        id_ex_flush  <= '0';
        ex_mem_flush <= '0';

        -- Priority: EX trap > multicycle EX busy > EX redirect > ID stall > normal advance
        if ex_trap = '1' then
            pc_en        <= '1';
            if_id_en     <= '1';
            if_id_flush  <= '1';
            id_ex_en     <= '1';
            id_ex_flush  <= '1';
            ex_mem_flush <= '1';
        elsif ex_busy = '1' then
            pc_en        <= '0';
            if_id_en     <= '0';
            if_id_flush  <= '0';
            id_ex_en     <= '0';
            id_ex_flush  <= '0';
            ex_mem_flush <= '1';
        elsif ex_redirect = '1' then
            pc_en        <= '1';
            if_id_en     <= '1';
            if_id_flush  <= '1';
            id_ex_en     <= '1';
            id_ex_flush  <= '1';
            ex_mem_flush <= '0';
        elsif id_stall = '1' then
            pc_en        <= '0';
            if_id_en     <= '0';
            if_id_flush  <= '0';
            id_ex_en     <= '1';
            id_ex_flush  <= '1';
            ex_mem_flush <= '0';
        end if;
    end process;
end rtl;
