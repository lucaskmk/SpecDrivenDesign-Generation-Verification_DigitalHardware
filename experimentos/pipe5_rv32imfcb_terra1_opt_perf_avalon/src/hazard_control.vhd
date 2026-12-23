library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity hazard_control is
    port(
        id_valid, ex_valid : in std_logic;
        id_index1, id_index2, id_index3, ex_rd : in std_logic_vector(4 downto 0);
        id_kind1, id_kind2, id_kind3, ex_dst_kind : in std_logic_vector(1 downto 0);
        ex_mem_read, ex_multicycle, ex_done, ex_trap, ex_redirect, serialize_hold : in std_logic;
        pc_hold, pc_redirect, if_id_hold, if_id_flush,
        id_ex_hold, id_ex_flush, ex_mem_flush : out std_logic
    );
end entity hazard_control;

architecture rtl of hazard_control is
    function source_matches(
        source_kind : std_logic_vector(1 downto 0);
        source_index : std_logic_vector(4 downto 0);
        dest_kind : std_logic_vector(1 downto 0);
        dest_index : std_logic_vector(4 downto 0)
    ) return boolean is
    begin
        return source_kind = dest_kind
            and source_index = dest_index
            and (dest_kind = "10" or
                 (dest_kind = "01" and dest_index /= "00000"));
    end function;
begin
    process(all)
        variable load_use : boolean;
    begin
        pc_hold      <= '0';
        pc_redirect  <= '0';
        if_id_hold   <= '0';
        if_id_flush  <= '0';
        id_ex_hold   <= '0';
        id_ex_flush  <= '0';
        ex_mem_flush <= '0';

        load_use := id_valid = '1' and ex_valid = '1' and
                    ex_mem_read = '1' and
                    (source_matches(id_kind1, id_index1, ex_dst_kind, ex_rd) or
                     source_matches(id_kind2, id_index2, ex_dst_kind, ex_rd) or
                     source_matches(id_kind3, id_index3, ex_dst_kind, ex_rd));

        if ex_valid = '1' and ex_trap = '1' then
            pc_redirect  <= '1';
            if_id_flush  <= '1';
            id_ex_flush  <= '1';
            ex_mem_flush <= '1';
        elsif ex_valid = '1' and ex_multicycle = '1' and ex_done = '0' then
            pc_hold      <= '1';
            if_id_hold   <= '1';
            id_ex_hold   <= '1';
            ex_mem_flush <= '1';
        elsif ex_valid = '1' and ex_redirect = '1' then
            pc_redirect <= '1';
            if_id_flush <= '1';
            id_ex_flush <= '1';
        elsif serialize_hold = '1' or load_use then
            pc_hold     <= '1';
            if_id_hold  <= '1';
            id_ex_flush <= '1';
        end if;
    end process;
end architecture rtl;
