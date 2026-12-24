library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity hazard_unit is
    port(
        id_rs1 : in std_logic_vector(4 downto 0);
        id_rs2 : in std_logic_vector(4 downto 0);
        id_rs3 : in std_logic_vector(4 downto 0);
        id_use_rs1 : in std_logic;
        id_use_rs2 : in std_logic;
        id_use_frs1 : in std_logic;
        id_use_frs2 : in std_logic;
        id_use_frs3 : in std_logic;
        ex_rs1 : in std_logic_vector(4 downto 0);
        ex_rs2 : in std_logic_vector(4 downto 0);
        ex_rs3 : in std_logic_vector(4 downto 0);
        ex_use_frs1 : in std_logic;
        ex_use_frs2 : in std_logic;
        ex_rd : in std_logic_vector(4 downto 0);
        ex_is_load : in std_logic;
        ex_x_we : in std_logic;
        ex_f_we : in std_logic;
        mem_rd : in std_logic_vector(4 downto 0);
        mem_x_we : in std_logic;
        mem_f_we : in std_logic;
        wb_rd : in std_logic_vector(4 downto 0);
        wb_x_we : in std_logic;
        wb_f_we : in std_logic;
        fwd_a : out std_logic_vector(1 downto 0);
        fwd_b : out std_logic_vector(1 downto 0);
        fwd_c : out std_logic_vector(1 downto 0);
        load_use_stall : out std_logic
    );
end hazard_unit;

architecture rtl of hazard_unit is

    -- Returns '1' when a producer writes the source register in the selected space.
    function dest_match(
        src     : std_logic_vector(4 downto 0);
        use_fp  : std_logic;
        rd      : std_logic_vector(4 downto 0);
        x_we    : std_logic;
        f_we    : std_logic
    ) return boolean is
    begin
        if use_fp = '1' then
            return f_we = '1' and rd = src;
        else
            return x_we = '1' and rd = src and rd /= "00000";
        end if;
    end function;

begin

    -- Forwarding for EX operand A (EX/MEM has priority over MEM/WB).
    forward_a : process(ex_rs1, ex_use_frs1, mem_rd, mem_x_we, mem_f_we,
                        wb_rd, wb_x_we, wb_f_we)
    begin
        fwd_a <= "00";
        if dest_match(ex_rs1, ex_use_frs1, mem_rd, mem_x_we, mem_f_we) then
            fwd_a <= "01";
        elsif dest_match(ex_rs1, ex_use_frs1, wb_rd, wb_x_we, wb_f_we) then
            fwd_a <= "10";
        end if;
    end process;

    -- Forwarding for EX operand B.
    forward_b : process(ex_rs2, ex_use_frs2, mem_rd, mem_x_we, mem_f_we,
                        wb_rd, wb_x_we, wb_f_we)
    begin
        fwd_b <= "00";
        if dest_match(ex_rs2, ex_use_frs2, mem_rd, mem_x_we, mem_f_we) then
            fwd_b <= "01";
        elsif dest_match(ex_rs2, ex_use_frs2, wb_rd, wb_x_we, wb_f_we) then
            fwd_b <= "10";
        end if;
    end process;

    -- Forwarding for EX operand C (floating-point only).
    forward_c : process(ex_rs3, mem_rd, mem_f_we, wb_rd, wb_f_we)
    begin
        fwd_c <= "00";
        if mem_f_we = '1' and mem_rd = ex_rs3 then
            fwd_c <= "01";
        elsif wb_f_we = '1' and wb_rd = ex_rs3 then
            fwd_c <= "10";
        end if;
    end process;

    -- Load-use detection between the load in EX and the instruction in ID.
    load_use : process(id_rs1, id_rs2, id_rs3, id_use_rs1, id_use_rs2,
                       id_use_frs1, id_use_frs2, id_use_frs3,
                       ex_rd, ex_is_load, ex_x_we, ex_f_we)
    begin
        load_use_stall <= '0';
        if ex_is_load = '1' then
            if ex_x_we = '1' and ex_rd /= "00000" then
                if (id_use_rs1 = '1' and id_rs1 = ex_rd) or
                   (id_use_rs2 = '1' and id_rs2 = ex_rd) then
                    load_use_stall <= '1';
                end if;
            end if;
            if ex_f_we = '1' then
                if (id_use_frs1 = '1' and id_rs1 = ex_rd) or
                   (id_use_frs2 = '1' and id_rs2 = ex_rd) or
                   (id_use_frs3 = '1' and id_rs3 = ex_rd) then
                    load_use_stall <= '1';
                end if;
            end if;
        end if;
    end process;

end rtl;
