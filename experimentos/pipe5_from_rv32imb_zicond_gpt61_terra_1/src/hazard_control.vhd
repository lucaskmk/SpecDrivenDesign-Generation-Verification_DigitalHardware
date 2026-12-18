library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity hazard_control is
    port(
        id_valid     : in  std_logic;
        id_rs1_index : in  std_logic_vector(4 downto 0);
        id_rs2_index : in  std_logic_vector(4 downto 0);
        id_uses_rs1  : in  std_logic;
        id_uses_rs2  : in  std_logic;
        ex_valid     : in  std_logic;
        ex_rd        : in  std_logic_vector(4 downto 0);
        ex_mem_read  : in  std_logic;
        ex_is_div    : in  std_logic;
        div_done     : in  std_logic;
        ex_redirect  : in  std_logic;
        pc_hold      : out std_logic;
        pc_redirect  : out std_logic;
        if_id_hold   : out std_logic;
        if_id_flush  : out std_logic;
        id_ex_hold   : out std_logic;
        id_ex_flush  : out std_logic;
        ex_mem_flush : out std_logic
    );
end entity hazard_control;

architecture rtl of hazard_control is
begin
    process(all)
    begin
        pc_hold      <= '0';
        pc_redirect  <= '0';
        if_id_hold   <= '0';
        if_id_flush  <= '0';
        id_ex_hold   <= '0';
        id_ex_flush  <= '0';
        ex_mem_flush <= '0';

        if ex_valid = '1' and ex_is_div = '1' and div_done = '0' then
            pc_hold      <= '1';
            if_id_hold   <= '1';
            id_ex_hold   <= '1';
            ex_mem_flush <= '1';
        elsif ex_valid = '1' and ex_redirect = '1' then
            pc_redirect <= '1';
            if_id_flush <= '1';
            id_ex_flush <= '1';
        elsif id_valid = '1' and ex_valid = '1' and ex_mem_read = '1'
              and ex_rd /= "00000"
              and ((id_uses_rs1 = '1' and id_rs1_index = ex_rd)
                or (id_uses_rs2 = '1' and id_rs2_index = ex_rd)) then
            pc_hold     <= '1';
            if_id_hold  <= '1';
            id_ex_flush <= '1';
        end if;
    end process;
end architecture rtl;
