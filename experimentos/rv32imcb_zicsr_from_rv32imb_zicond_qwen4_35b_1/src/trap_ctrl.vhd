library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity trap_ctrl is
    port(
        illegal     : in  std_logic;
        ecall       : in  std_logic;
        ebreak      : in  std_logic;
        opcode      : in  std_logic_vector(6 downto 0);
        funct3      : in  std_logic_vector(2 downto 0);
        pc          : in  std_logic_vector(31 downto 0);
        instr_fetch : in  std_logic_vector(31 downto 0);
        data_addr   : in  std_logic_vector(31 downto 0);
        trap        : out std_logic;
        cause       : out std_logic_vector(31 downto 0);
        mtval       : out std_logic_vector(31 downto 0)
    );
end entity trap_ctrl;

architecture rtl of trap_ctrl is

    constant OP_LOAD  : std_logic_vector(6 downto 0) := "0000011";  -- 0x03
    constant OP_STORE : std_logic_vector(6 downto 0) := "0100011";  -- 0x23

    constant F3_HALF : std_logic_vector(2 downto 0) := "001";  -- LH / SH
    constant F3_WORD : std_logic_vector(2 downto 0) := "010";  -- LW / SW
    constant F3_LHU  : std_logic_vector(2 downto 0) := "101";  -- LHU

    constant CAUSE_ILLEGAL   : std_logic_vector(31 downto 0) := x"00000002";
    constant CAUSE_EBREAK    : std_logic_vector(31 downto 0) := x"00000003";
    constant CAUSE_LOAD_MIS  : std_logic_vector(31 downto 0) := x"00000004";
    constant CAUSE_STORE_MIS : std_logic_vector(31 downto 0) := x"00000006";
    constant CAUSE_ECALL     : std_logic_vector(31 downto 0) := x"0000000B";

begin

    -- Pure combinational exception aggregator.
    -- Single process => single driver per output, no multi-driver resolution.
    process(illegal, ecall, ebreak, opcode, funct3, pc, instr_fetch, data_addr)
        variable half_class : std_logic;
        variable word_class : std_logic;
        variable load_mis   : std_logic;
        variable store_mis  : std_logic;
    begin
        -- Defaults: no cause active.
        trap  <= '0';
        cause <= (others => '0');
        mtval <= (others => '0');

        -- Halfword-class accesses: LH ("001") and LHU ("101").
        -- Word-class accesses: LW/SW ("010").
        -- Byte accesses (LB "000", LBU "100", SB "000") never misalign.
        half_class := '0';
        word_class := '0';
        if (funct3 = F3_HALF) or (funct3 = F3_LHU) then
            half_class := '1';
        end if;
        if funct3 = F3_WORD then
            word_class := '1';
        end if;

        load_mis  := '0';
        store_mis := '0';
        if opcode = OP_LOAD then
            if (half_class = '1' and data_addr(0) = '1') or
               (word_class = '1' and data_addr(1 downto 0) /= "00") then
                load_mis := '1';
            end if;
        elsif opcode = OP_STORE then
            if (half_class = '1' and data_addr(0) = '1') or
               (word_class = '1' and data_addr(1 downto 0) /= "00") then
                store_mis := '1';
            end if;
        end if;

        -- Fixed priority: ECALL > EBREAK > illegal > load misaligned > store misaligned.
        if ecall = '1' then
            trap  <= '1';
            cause <= CAUSE_ECALL;
            mtval <= (others => '0');
        elsif ebreak = '1' then
            trap  <= '1';
            cause <= CAUSE_EBREAK;
            mtval <= pc;
        elsif illegal = '1' then
            trap  <= '1';
            cause <= CAUSE_ILLEGAL;
            mtval <= instr_fetch;
        elsif load_mis = '1' then
            trap  <= '1';
            cause <= CAUSE_LOAD_MIS;
            mtval <= data_addr;
        elsif store_mis = '1' then
            trap  <= '1';
            cause <= CAUSE_STORE_MIS;
            mtval <= data_addr;
        end if;
    end process;

end architecture rtl;
