library ieee;
use ieee.std_logic_1164.all;

entity fp_forwarding_unit is
    port(
        id_fs1_addr         : in  std_logic_vector(4 downto 0);
        id_fs2_addr         : in  std_logic_vector(4 downto 0);
        id_fs3_addr         : in  std_logic_vector(4 downto 0);
        ex_fs1_addr         : in  std_logic_vector(4 downto 0);
        ex_fs2_addr         : in  std_logic_vector(4 downto 0);
        ex_fs3_addr         : in  std_logic_vector(4 downto 0);
        ex_mem_fp_reg_write : in  std_logic;
        ex_mem_fp_mem_read  : in  std_logic;
        ex_mem_fd_addr      : in  std_logic_vector(4 downto 0);
        mem_wb_fp_reg_write : in  std_logic;
        mem_wb_fd_addr      : in  std_logic_vector(4 downto 0);
        fp_fwd_a            : out std_logic_vector(1 downto 0);
        fp_fwd_b            : out std_logic_vector(1 downto 0);
        fp_fwd_c            : out std_logic_vector(1 downto 0);
        fp_wb_bypass_a      : out std_logic;
        fp_wb_bypass_b      : out std_logic;
        fp_wb_bypass_c      : out std_logic
    );
end fp_forwarding_unit;

architecture rtl of fp_forwarding_unit is
begin
    process(
        id_fs1_addr,
        id_fs2_addr,
        id_fs3_addr,
        ex_fs1_addr,
        ex_fs2_addr,
        ex_fs3_addr,
        ex_mem_fp_reg_write,
        ex_mem_fp_mem_read,
        ex_mem_fd_addr,
        mem_wb_fp_reg_write,
        mem_wb_fd_addr
    )
    begin
        -- Default: no forwarding and no WB-to-ID bypass
        fp_fwd_a       <= "00";
        fp_fwd_b       <= "00";
        fp_fwd_c       <= "00";
        fp_wb_bypass_a <= '0';
        fp_wb_bypass_b <= '0';
        fp_wb_bypass_c <= '0';

        -- Channel A (fs1): f0 is writable and never suppressed
        if ex_mem_fp_reg_write = '1' and ex_mem_fp_mem_read = '0' and ex_mem_fd_addr = ex_fs1_addr then
            fp_fwd_a <= "10";
        elsif mem_wb_fp_reg_write = '1' and mem_wb_fd_addr = ex_fs1_addr then
            fp_fwd_a <= "01";
        end if;

        -- Channel B (fs2): f0 is writable and never suppressed
        if ex_mem_fp_reg_write = '1' and ex_mem_fp_mem_read = '0' and ex_mem_fd_addr = ex_fs2_addr then
            fp_fwd_b <= "10";
        elsif mem_wb_fp_reg_write = '1' and mem_wb_fd_addr = ex_fs2_addr then
            fp_fwd_b <= "01";
        end if;

        -- Channel C (fs3): f0 is writable and never suppressed
        if ex_mem_fp_reg_write = '1' and ex_mem_fp_mem_read = '0' and ex_mem_fd_addr = ex_fs3_addr then
            fp_fwd_c <= "10";
        elsif mem_wb_fp_reg_write = '1' and mem_wb_fd_addr = ex_fs3_addr then
            fp_fwd_c <= "01";
        end if;

        -- WB-to-ID bypass for fs1, fs2, and fs3 across all f0..f31
        if mem_wb_fp_reg_write = '1' and mem_wb_fd_addr = id_fs1_addr then
            fp_wb_bypass_a <= '1';
        end if;

        if mem_wb_fp_reg_write = '1' and mem_wb_fd_addr = id_fs2_addr then
            fp_wb_bypass_b <= '1';
        end if;

        if mem_wb_fp_reg_write = '1' and mem_wb_fd_addr = id_fs3_addr then
            fp_wb_bypass_c <= '1';
        end if;
    end process;
end rtl;
