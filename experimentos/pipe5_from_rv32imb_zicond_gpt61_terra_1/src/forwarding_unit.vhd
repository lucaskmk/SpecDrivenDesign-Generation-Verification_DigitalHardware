library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity forwarding_unit is
    port(
        id_rs1_index     : in  std_logic_vector(4 downto 0);
        id_rs2_index     : in  std_logic_vector(4 downto 0);
        id_rs1_data      : in  std_logic_vector(31 downto 0);
        id_rs2_data      : in  std_logic_vector(31 downto 0);
        ex_rs1_index     : in  std_logic_vector(4 downto 0);
        ex_rs2_index     : in  std_logic_vector(4 downto 0);
        ex_rs1_data      : in  std_logic_vector(31 downto 0);
        ex_rs2_data      : in  std_logic_vector(31 downto 0);
        ex_mem_valid     : in  std_logic;
        ex_mem_reg_write : in  std_logic;
        ex_mem_mem_read  : in  std_logic;
        ex_mem_rd        : in  std_logic_vector(4 downto 0);
        ex_mem_value     : in  std_logic_vector(31 downto 0);
        mem_wb_valid     : in  std_logic;
        mem_wb_reg_write : in  std_logic;
        mem_wb_rd        : in  std_logic_vector(4 downto 0);
        mem_wb_value     : in  std_logic_vector(31 downto 0);
        id_operand1      : out std_logic_vector(31 downto 0);
        id_operand2      : out std_logic_vector(31 downto 0);
        ex_operand1      : out std_logic_vector(31 downto 0);
        ex_operand2      : out std_logic_vector(31 downto 0)
    );
end entity forwarding_unit;

architecture rtl of forwarding_unit is
begin
    process(all)
        variable wb_eligible  : boolean;
        variable mem_eligible : boolean;
    begin
        wb_eligible := mem_wb_valid = '1' and
                       mem_wb_reg_write = '1' and
                       mem_wb_rd /= "00000";

        mem_eligible := ex_mem_valid = '1' and
                        ex_mem_reg_write = '1' and
                        ex_mem_mem_read = '0' and
                        ex_mem_rd /= "00000";

        id_operand1 <= id_rs1_data;
        if id_rs1_index = "00000" then
            id_operand1 <= (others => '0');
        elsif wb_eligible and mem_wb_rd = id_rs1_index then
            id_operand1 <= mem_wb_value;
        end if;

        id_operand2 <= id_rs2_data;
        if id_rs2_index = "00000" then
            id_operand2 <= (others => '0');
        elsif wb_eligible and mem_wb_rd = id_rs2_index then
            id_operand2 <= mem_wb_value;
        end if;

        ex_operand1 <= ex_rs1_data;
        if ex_rs1_index = "00000" then
            ex_operand1 <= (others => '0');
        elsif mem_eligible and ex_mem_rd = ex_rs1_index then
            ex_operand1 <= ex_mem_value;
        elsif wb_eligible and mem_wb_rd = ex_rs1_index then
            ex_operand1 <= mem_wb_value;
        end if;

        ex_operand2 <= ex_rs2_data;
        if ex_rs2_index = "00000" then
            ex_operand2 <= (others => '0');
        elsif mem_eligible and ex_mem_rd = ex_rs2_index then
            ex_operand2 <= ex_mem_value;
        elsif wb_eligible and mem_wb_rd = ex_rs2_index then
            ex_operand2 <= mem_wb_value;
        end if;
    end process;
end architecture rtl;
