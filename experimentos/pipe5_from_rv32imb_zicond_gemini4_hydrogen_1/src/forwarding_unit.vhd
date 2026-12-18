library ieee;
use ieee.std_logic_1164.all;

entity forwarding_unit is
    port(
        id_rs1_addr      : in  std_logic_vector(4 downto 0);
        id_rs2_addr      : in  std_logic_vector(4 downto 0);
        ex_rs1_addr      : in  std_logic_vector(4 downto 0);
        ex_rs2_addr      : in  std_logic_vector(4 downto 0);
        ex_mem_reg_write : in  std_logic;
        ex_mem_mem_read  : in  std_logic;
        ex_mem_rd_addr   : in  std_logic_vector(4 downto 0);
        mem_wb_reg_write : in  std_logic;
        mem_wb_rd_addr   : in  std_logic_vector(4 downto 0);
        fwd_a            : out std_logic_vector(1 downto 0);
        fwd_b            : out std_logic_vector(1 downto 0);
        wb_bypass_a      : out std_logic;
        wb_bypass_b      : out std_logic
    );
end forwarding_unit;

architecture rtl of forwarding_unit is
    constant ZERO_REG : std_logic_vector(4 downto 0) := "00000";
begin
    -- Combinational forwarding and WB-to-ID bypass evaluation
    process(
        id_rs1_addr, id_rs2_addr,
        ex_rs1_addr, ex_rs2_addr,
        ex_mem_reg_write, ex_mem_mem_read, ex_mem_rd_addr,
        mem_wb_reg_write, mem_wb_rd_addr
    )
        variable ex_mem_valid : boolean;
        variable mem_wb_valid : boolean;
    begin
        -- Default outputs (no forwarding / no bypass)
        fwd_a       <= "00";
        fwd_b       <= "00";
        wb_bypass_a <= '0';
        wb_bypass_b <= '0';

        ex_mem_valid := (ex_mem_reg_write = '1') and
                        (ex_mem_mem_read = '0') and
                        (ex_mem_rd_addr /= ZERO_REG);

        mem_wb_valid := (mem_wb_reg_write = '1') and
                        (mem_wb_rd_addr /= ZERO_REG);

        -- EX operand A forwarding (EX/MEM has strict priority over MEM/WB)
        if ex_mem_valid and (ex_mem_rd_addr = ex_rs1_addr) then
            fwd_a <= "10";
        elsif mem_wb_valid and (mem_wb_rd_addr = ex_rs1_addr) then
            fwd_a <= "01";
        end if;

        -- EX operand B forwarding (EX/MEM has strict priority over MEM/WB)
        if ex_mem_valid and (ex_mem_rd_addr = ex_rs2_addr) then
            fwd_b <= "10";
        elsif mem_wb_valid and (mem_wb_rd_addr = ex_rs2_addr) then
            fwd_b <= "01";
        end if;

        -- WB-to-ID register file bypass for rs1
        if mem_wb_valid and (mem_wb_rd_addr = id_rs1_addr) then
            wb_bypass_a <= '1';
        end if;

        -- WB-to-ID register file bypass for rs2
        if mem_wb_valid and (mem_wb_rd_addr = id_rs2_addr) then
            wb_bypass_b <= '1';
        end if;
    end process;
end rtl;
