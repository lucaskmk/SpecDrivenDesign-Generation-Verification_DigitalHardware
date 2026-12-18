library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_forwarding_unit is
    port(
        fs1_addr          : in  std_logic_vector(4 downto 0);
        fs2_addr          : in  std_logic_vector(4 downto 0);
        fs3_addr          : in  std_logic_vector(4 downto 0);
        fs1_data_in       : in  std_logic_vector(31 downto 0);
        fs2_data_in       : in  std_logic_vector(31 downto 0);
        fs3_data_in       : in  std_logic_vector(31 downto 0);
        ex_mem_fp_write   : in  std_logic;
        ex_mem_fp_load    : in  std_logic;
        ex_mem_fd         : in  std_logic_vector(4 downto 0);
        ex_mem_fp_result  : in  std_logic_vector(31 downto 0);
        mem_wb_fp_write   : in  std_logic;
        mem_wb_fd         : in  std_logic_vector(4 downto 0);
        mem_wb_fp_data    : in  std_logic_vector(31 downto 0);
        fs1_data_out      : out std_logic_vector(31 downto 0);
        fs2_data_out      : out std_logic_vector(31 downto 0);
        fs3_data_out      : out std_logic_vector(31 downto 0)
    );
end entity fp_forwarding_unit;

architecture rtl of fp_forwarding_unit is
begin
    process(all)
    begin
        fs1_data_out <= fs1_data_in;
        fs2_data_out <= fs2_data_in;
        fs3_data_out <= fs3_data_in;

        if ex_mem_fp_write = '1' and ex_mem_fp_load = '0' then
            if ex_mem_fd = fs1_addr then
                fs1_data_out <= ex_mem_fp_result;
            elsif mem_wb_fp_write = '1' and mem_wb_fd = fs1_addr then
                fs1_data_out <= mem_wb_fp_data;
            end if;

            if ex_mem_fd = fs2_addr then
                fs2_data_out <= ex_mem_fp_result;
            elsif mem_wb_fp_write = '1' and mem_wb_fd = fs2_addr then
                fs2_data_out <= mem_wb_fp_data;
            end if;

            if ex_mem_fd = fs3_addr then
                fs3_data_out <= ex_mem_fp_result;
            elsif mem_wb_fp_write = '1' and mem_wb_fd = fs3_addr then
                fs3_data_out <= mem_wb_fp_data;
            end if;
        else
            if mem_wb_fp_write = '1' and mem_wb_fd = fs1_addr then
                fs1_data_out <= mem_wb_fp_data;
            end if;

            if mem_wb_fp_write = '1' and mem_wb_fd = fs2_addr then
                fs2_data_out <= mem_wb_fp_data;
            end if;

            if mem_wb_fp_write = '1' and mem_wb_fd = fs3_addr then
                fs3_data_out <= mem_wb_fp_data;
            end if;
        end if;
    end process;
end architecture rtl;
