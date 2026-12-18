library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity forwarding_unit is
    port(
        id_index1, id_index2, id_index3,
        ex_index1, ex_index2, ex_index3 : in std_logic_vector(4 downto 0);
        id_kind1, id_kind2, id_kind3,
        ex_kind1, ex_kind2, ex_kind3 : in std_logic_vector(1 downto 0);
        id_data1, id_data2, id_data3,
        ex_data1, ex_data2, ex_data3 : in std_logic_vector(31 downto 0);
        ex_mem_valid, ex_mem_mem_read : in std_logic;
        ex_mem_kind : in std_logic_vector(1 downto 0);
        ex_mem_rd : in std_logic_vector(4 downto 0);
        ex_mem_value : in std_logic_vector(31 downto 0);
        mem_wb_valid : in std_logic;
        mem_wb_kind : in std_logic_vector(1 downto 0);
        mem_wb_rd : in std_logic_vector(4 downto 0);
        mem_wb_value : in std_logic_vector(31 downto 0);
        id_operand1, id_operand2, id_operand3,
        ex_operand1, ex_operand2, ex_operand3 : out std_logic_vector(31 downto 0)
    );
end entity forwarding_unit;

architecture rtl of forwarding_unit is
    function eligible(
        valid : std_logic;
        kind  : std_logic_vector(1 downto 0);
        rd    : std_logic_vector(4 downto 0)
    ) return boolean is
    begin
        return valid = '1' and
               (kind = "10" or (kind = "01" and rd /= "00000"));
    end function;

    function select_operand(
        kind           : std_logic_vector(1 downto 0);
        index          : std_logic_vector(4 downto 0);
        original_data  : std_logic_vector(31 downto 0);
        allow_ex_mem   : boolean;
        ex_valid       : std_logic;
        ex_is_load     : std_logic;
        ex_kind        : std_logic_vector(1 downto 0);
        ex_rd          : std_logic_vector(4 downto 0);
        ex_value       : std_logic_vector(31 downto 0);
        wb_valid       : std_logic;
        wb_kind        : std_logic_vector(1 downto 0);
        wb_rd          : std_logic_vector(4 downto 0);
        wb_value       : std_logic_vector(31 downto 0)
    ) return std_logic_vector is
    begin
        if kind /= "01" and kind /= "10" then
            return x"00000000";
        elsif kind = "01" and index = "00000" then
            return x"00000000";
        elsif allow_ex_mem and ex_is_load = '0' and
              eligible(ex_valid, ex_kind, ex_rd) and
              kind = ex_kind and index = ex_rd then
            return ex_value;
        elsif eligible(wb_valid, wb_kind, wb_rd) and
              kind = wb_kind and index = wb_rd then
            return wb_value;
        else
            return original_data;
        end if;
    end function;
begin
    id_operand1 <= select_operand(
        id_kind1, id_index1, id_data1, false,
        ex_mem_valid, ex_mem_mem_read, ex_mem_kind, ex_mem_rd, ex_mem_value,
        mem_wb_valid, mem_wb_kind, mem_wb_rd, mem_wb_value);

    id_operand2 <= select_operand(
        id_kind2, id_index2, id_data2, false,
        ex_mem_valid, ex_mem_mem_read, ex_mem_kind, ex_mem_rd, ex_mem_value,
        mem_wb_valid, mem_wb_kind, mem_wb_rd, mem_wb_value);

    id_operand3 <= select_operand(
        id_kind3, id_index3, id_data3, false,
        ex_mem_valid, ex_mem_mem_read, ex_mem_kind, ex_mem_rd, ex_mem_value,
        mem_wb_valid, mem_wb_kind, mem_wb_rd, mem_wb_value);

    ex_operand1 <= select_operand(
        ex_kind1, ex_index1, ex_data1, true,
        ex_mem_valid, ex_mem_mem_read, ex_mem_kind, ex_mem_rd, ex_mem_value,
        mem_wb_valid, mem_wb_kind, mem_wb_rd, mem_wb_value);

    ex_operand2 <= select_operand(
        ex_kind2, ex_index2, ex_data2, true,
        ex_mem_valid, ex_mem_mem_read, ex_mem_kind, ex_mem_rd, ex_mem_value,
        mem_wb_valid, mem_wb_kind, mem_wb_rd, mem_wb_value);

    ex_operand3 <= select_operand(
        ex_kind3, ex_index3, ex_data3, true,
        ex_mem_valid, ex_mem_mem_read, ex_mem_kind, ex_mem_rd, ex_mem_value,
        mem_wb_valid, mem_wb_kind, mem_wb_rd, mem_wb_value);
end architecture rtl;
