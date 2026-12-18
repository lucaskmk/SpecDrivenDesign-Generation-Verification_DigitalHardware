library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity hazard_control is
    port(
        load_use_hazard : in  std_logic;
        div_pending     : in  std_logic;
        fp_pending      : in  std_logic;
        redirect        : in  std_logic;
        trap            : in  std_logic;
        csr_serialize   : in  std_logic;
        pc_sequential   : in  std_logic_vector(31 downto 0);
        redirect_target : in  std_logic_vector(31 downto 0);
        trap_target     : in  std_logic_vector(31 downto 0);
        pc_hold         : out std_logic;
        pc_next         : out std_logic_vector(31 downto 0);
        if_id_hold      : out std_logic;
        if_id_flush     : out std_logic;
        id_ex_hold      : out std_logic;
        id_ex_bubble    : out std_logic;
        ex_mem_bubble   : out std_logic
    );
end entity hazard_control;

architecture rtl of hazard_control is
begin
    process(all)
    begin
        pc_hold       <= '0';
        pc_next       <= pc_sequential;
        if_id_hold    <= '0';
        if_id_flush   <= '0';
        id_ex_hold    <= '0';
        id_ex_bubble  <= '0';
        ex_mem_bubble <= '0';

        if trap = '1' then
            pc_next       <= trap_target;
            if_id_flush   <= '1';
            id_ex_bubble  <= '1';
            ex_mem_bubble <= '1';
        elsif div_pending = '1' or fp_pending = '1' then
            pc_hold       <= '1';
            if_id_hold    <= '1';
            id_ex_hold    <= '1';
            ex_mem_bubble <= '1';
        elsif redirect = '1' then
            pc_next      <= redirect_target;
            if_id_flush  <= '1';
            id_ex_bubble <= '1';
        elsif load_use_hazard = '1' or csr_serialize = '1' then
            pc_hold      <= '1';
            if_id_hold   <= '1';
            id_ex_bubble <= '1';
        end if;
    end process;
end architecture rtl;
