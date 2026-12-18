library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_file is
    port(
        clk : in std_logic;
        rst : in std_logic;
        csr_addr : in std_logic_vector(11 downto 0);
        csr_rdata : out std_logic_vector(31 downto 0);
        sys_op : in std_logic_vector(3 downto 0);
        rs1_data : in std_logic_vector(31 downto 0);
        zimm : in std_logic_vector(4 downto 0);
        trap_en : in std_logic;
        trap_pc : in std_logic_vector(31 downto 0);
        trap_cause : in std_logic_vector(31 downto 0);
        trap_val : in std_logic_vector(31 downto 0);
        mret : in std_logic;
        instret_inc : in std_logic
    );
end csr_file;

architecture rtl of csr_file is
    -- Writable machine-mode CSR state
    signal mstatus_mie  : std_logic := '0';
    signal mstatus_mpie : std_logic := '0';
    signal mtvec_r    : std_logic_vector(31 downto 0) := (others => '0');
    signal mscratch_r : std_logic_vector(31 downto 0) := (others => '0');
    signal mepc_r     : std_logic_vector(31 downto 0) := (others => '0');
    signal mcause_r   : std_logic_vector(31 downto 0) := (others => '0');
    signal mtval_r    : std_logic_vector(31 downto 0) := (others => '0');
    signal cycle_cnt   : unsigned(63 downto 0) := (others => '0');
    signal instret_cnt : unsigned(63 downto 0) := (others => '0');

    -- Combinational read value (drives the output port)
    signal csr_read_val : std_logic_vector(31 downto 0);

    -- misa: MXL = 01 (bits 31:30), M = bit 12, I = bit 8, C = bit 2
    constant MISA_CONST : std_logic_vector(31 downto 0) := x"40001104";
begin

    csr_rdata <= csr_read_val;

    ----------------------------------------------------------------
    -- Combinational read path: pure function of csr_addr and state
    ----------------------------------------------------------------
    process(csr_addr, mstatus_mie, mstatus_mpie, mtvec_r, mscratch_r, mepc_r,
            mcause_r, mtval_r, cycle_cnt, instret_cnt)
        variable tmp : std_logic_vector(31 downto 0);
    begin
        tmp := (others => '0');
        case csr_addr is
            when x"300" =>              -- mstatus: MIE(3), MPIE(7), MPP=11(12:11)
                tmp(3)  := mstatus_mie;
                tmp(7)  := mstatus_mpie;
                tmp(12) := '1';
                tmp(11) := '1';
            when x"301" =>              -- misa (constant)
                tmp := MISA_CONST;
            when x"305" =>              -- mtvec
                tmp := mtvec_r;
            when x"340" =>              -- mscratch
                tmp := mscratch_r;
            when x"341" =>              -- mepc
                tmp := mepc_r;
            when x"342" =>              -- mcause
                tmp := mcause_r;
            when x"343" =>              -- mtval
                tmp := mtval_r;
            when x"B00" | x"C00" =>     -- mcycle / cycle
                tmp := std_logic_vector(cycle_cnt(31 downto 0));
            when x"B02" | x"C02" =>     -- minstret / instret
                tmp := std_logic_vector(instret_cnt(31 downto 0));
            when x"B80" | x"C80" =>     -- mcycleh / cycleh
                tmp := std_logic_vector(cycle_cnt(63 downto 32));
            when x"B82" | x"C82" =>     -- minstreth / instreth
                tmp := std_logic_vector(instret_cnt(63 downto 32));
            when x"F14" =>              -- mhartid (constant zero)
                tmp := (others => '0');
            when others =>              -- unmapped: read as zero
                tmp := (others => '0');
        end case;
        csr_read_val <= tmp;
    end process;

    ----------------------------------------------------------------
    -- Synchronous update path: writes, trap entry, MRET, counters
    ----------------------------------------------------------------
    process(clk, rst)
        variable wdata        : std_logic_vector(31 downto 0);
        variable zimm_ext     : std_logic_vector(31 downto 0);
        variable old_val      : std_logic_vector(31 downto 0);
        variable wr_eff       : boolean;
        variable cycle_next   : unsigned(63 downto 0);
        variable instret_next : unsigned(63 downto 0);
    begin
        if rst = '1' then
            mstatus_mie <= '0';
            mstatus_mpie <= '0';
            mtvec_r <= (others => '0');
            mscratch_r <= (others => '0');
            mepc_r <= (others => '0');
            mcause_r <= (others => '0');
            mtval_r <= (others => '0');
            cycle_cnt <= (others => '0');
            instret_cnt <= (others => '0');
        elsif rising_edge(clk) then
            -- Zero-extend the 5-bit immediate (never sign-extended)
            zimm_ext := (others => '0');
            zimm_ext(4 downto 0) := zimm;

            -- Pre-write contents of the addressed CSR
            old_val := csr_read_val;

            -- Compute the write value for each Zicsr operation
            case sys_op is
                when "1001" => wdata := rs1_data;                    -- CSRRW
                when "1010" => wdata := old_val or rs1_data;         -- CSRRS
                when "1011" => wdata := old_val and (not rs1_data);  -- CSRRC
                when "1101" => wdata := zimm_ext;                    -- CSRRWI
                when "1110" => wdata := old_val or zimm_ext;         -- CSRRSI
                when "1111" => wdata := old_val and (not zimm_ext);  -- CSRRCI
                when others => wdata := (others => '0');
            end case;

            -- A write is committed for the six CSR operations only.
            -- Immediate set/clear forms are omitted when zimm = 0.
            wr_eff := (sys_op = "1001" or sys_op = "1010" or sys_op = "1011" or
                       sys_op = "1101" or sys_op = "1110" or sys_op = "1111");
            if (sys_op = "1110" or sys_op = "1111") and (zimm = "00000") then
                wr_eff := false;
            end if;

            -- Trap entry (highest precedence)
            if trap_en = '1' then
                mepc_r       <= trap_pc(31 downto 1) & '0';  -- bit 0 forced to 0
                mcause_r     <= '0' & trap_cause(30 downto 0); -- bit 31 forced to 0
                mtval_r      <= trap_val;
                mstatus_mpie <= mstatus_mie;
                mstatus_mie  <= '0';
            end if;

            -- MRET (second precedence; suppressed when trapping)
            if mret = '1' and trap_en = '0' then
                mstatus_mie  <= mstatus_mpie;
                mstatus_mpie <= '1';
            end if;

            -- CSR writes (lowest precedence)
            if wr_eff then
                case csr_addr is
                    when x"300" =>  -- mstatus: only bits 3 and 7 are writable
                        if trap_en = '0' and mret = '0' then
                            mstatus_mie  <= wdata(3);
                            mstatus_mpie <= wdata(7);
                        end if;
                    when x"305" =>  -- mtvec
                        mtvec_r <= wdata;
                    when x"340" =>  -- mscratch
                        mscratch_r <= wdata;
                    when x"341" =>  -- mepc: bit 0 forced to 0 (WARL, IALIGN=16)
                        if trap_en = '0' then
                            mepc_r <= wdata(31 downto 1) & '0';
                        end if;
                    when x"342" =>  -- mcause (explicit write does not force bit 31)
                        if trap_en = '0' then
                            mcause_r <= wdata;
                        end if;
                    when x"343" =>  -- mtval
                        if trap_en = '0' then
                            mtval_r <= wdata;
                        end if;
                    when others =>
                        null;  -- misa, mhartid, mirrors: writes ignored
                end case;
            end if;

            -- Counter updates: increment first, then explicit writes win
            -- for the half they address.
            cycle_next := cycle_cnt + 1;
            if instret_inc = '1' then
                instret_next := instret_cnt + 1;
            else
                instret_next := instret_cnt;
            end if;

            if wr_eff then
                case csr_addr is
                    when x"B00" => cycle_next(31 downto 0) := unsigned(wdata);
                    when x"B80" => cycle_next(63 downto 32) := unsigned(wdata);
                    when x"B02" => instret_next(31 downto 0) := unsigned(wdata);
                    when x"B82" => instret_next(63 downto 32) := unsigned(wdata);
                    when others => null;
                end case;
            end if;

            cycle_cnt <= cycle_next;
            instret_cnt <= instret_next;
        end if;
    end process;

end architecture rtl;
