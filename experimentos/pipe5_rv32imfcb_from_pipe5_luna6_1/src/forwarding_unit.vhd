library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity forwarding_unit is
    port(
        rs1_addr       : in  std_logic_vector(4 downto 0);
        rs2_addr       : in  std_logic_vector(4 downto 0);
        rs1_data_in    : in  std_logic_vector(31 downto 0);
        rs2_data_in    : in  std_logic_vector(31 downto 0);
        ex_mem_reg_write : in  std_logic;
        ex_mem_is_load : in  std_logic;
        ex_mem_rd      : in  std_logic_vector(4 downto 0);
        ex_mem_result  : in  std_logic_vector(31 downto 0);
        mem_wb_reg_write : in  std_logic;
        mem_wb_rd      : in  std_logic_vector(4 downto 0);
        mem_wb_data    : in  std_logic_vector(31 downto 0);
        rs1_data_out   : out std_logic_vector(31 downto 0);
        rs2_data_out   : out std_logic_vector(31 downto 0)
    );
end entity forwarding_unit;

architecture rtl of forwarding_unit is
begin
    process(all)
    begin
        rs1_data_out <= rs1_data_in;
        rs2_data_out <= rs2_data_in;

        if rs1_addr /= "00000" then
            if ex_mem_reg_write = '1' and
               ex_mem_is_load = '0' and
               ex_mem_rd /= "00000" and
               ex_mem_rd = rs1_addr then
                rs1_data_out <= ex_mem_result;
            elsif mem_wb_reg_write = '1' and
                  mem_wb_rd /= "00000" and
                  mem_wb_rd = rs1_addr then
                rs1_data_out <= mem_wb_data;
            end if;
        end if;

        if rs2_addr /= "00000" then
            if ex_mem_reg_write = '1' and
               ex_mem_is_load = '0' and
               ex_mem_rd /= "00000" and
               ex_mem_rd = rs2_addr then
                rs2_data_out <= ex_mem_result;
            elsif mem_wb_reg_write = '1' and
                  mem_wb_rd /= "00000" and
                  mem_wb_rd = rs2_addr then
                rs2_data_out <= mem_wb_data;
            end if;
        end if;
    end process;
end architecture rtl;
