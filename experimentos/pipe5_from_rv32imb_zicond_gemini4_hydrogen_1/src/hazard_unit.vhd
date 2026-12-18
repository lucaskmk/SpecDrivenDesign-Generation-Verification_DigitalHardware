library ieee;
use ieee.std_logic_1164.all;

entity hazard_unit is
    port(
        id_rs1_addr    : in  std_logic_vector(4 downto 0);
        id_rs2_addr    : in  std_logic_vector(4 downto 0);
        id_opcode      : in  std_logic_vector(6 downto 0);
        id_ex_mem_read : in  std_logic;
        id_ex_rd_addr  : in  std_logic_vector(4 downto 0);
        div_busy       : in  std_logic;
        ex_redirect    : in  std_logic;
        pc_en          : out std_logic;
        if_id_en       : out std_logic;
        if_id_flush    : out std_logic;
        id_ex_en       : out std_logic;
        id_ex_flush    : out std_logic;
        ex_mem_flush   : out std_logic
    );
end hazard_unit;

architecture rtl of hazard_unit is
begin
    process(id_rs1_addr, id_rs2_addr, id_opcode, id_ex_mem_read, id_ex_rd_addr, div_busy, ex_redirect)
        variable uses_rs1        : std_logic;
        variable uses_rs2        : std_logic;
        variable load_use_hazard : std_logic;
    begin
        -- Decode source register usage from IF/ID opcode
        uses_rs1 := '0';
        uses_rs2 := '0';

        case id_opcode is
            when "1100111" | "0000011" | "0010011" =>
                -- JALR (0x67), LOAD (0x03), OP-IMM (0x13)
                uses_rs1 := '1';
                uses_rs2 := '0';
            when "1100011" | "0100011" | "0110011" =>
                -- BRANCH (0x63), STORE (0x23), OP (0x33)
                uses_rs1 := '1';
                uses_rs2 := '1';
            when others =>
                -- LUI (0x37), AUIPC (0x17), JAL (0x6F), bubbles, and unallocated opcodes
                uses_rs1 := '0';
                uses_rs2 := '0';
        end case;

        -- Detect ID/EX load-use hazard against ID source registers (excluding x0)
        load_use_hazard := '0';
        if (id_ex_mem_read = '1') and (id_ex_rd_addr /= "00000") then
            if ((uses_rs1 = '1') and (id_rs1_addr = id_ex_rd_addr)) or
               ((uses_rs2 = '1') and (id_rs2_addr = id_ex_rd_addr)) then
                load_use_hazard := '1';
            end if;
        end if;

        -- Default: normal pipeline advance
        pc_en        <= '1';
        if_id_en     <= '1';
        if_id_flush  <= '0';
        id_ex_en     <= '1';
        id_ex_flush  <= '0';
        ex_mem_flush <= '0';

        -- Priority: div_busy stall > EX control redirect flush > ID load-use stall > normal advance
        if div_busy = '1' then
            pc_en        <= '0';
            if_id_en     <= '0';
            if_id_flush  <= '0';
            id_ex_en     <= '0';
            id_ex_flush  <= '0';
            ex_mem_flush <= '1';
        elsif ex_redirect = '1' then
            pc_en        <= '1';
            if_id_en     <= '1';
            if_id_flush  <= '1';
            id_ex_en     <= '1';
            id_ex_flush  <= '1';
            ex_mem_flush <= '0';
        elsif load_use_hazard = '1' then
            pc_en        <= '0';
            if_id_en     <= '0';
            if_id_flush  <= '0';
            id_ex_en     <= '1';
            id_ex_flush  <= '1';
            ex_mem_flush <= '0';
        end if;
    end process;
end rtl;
