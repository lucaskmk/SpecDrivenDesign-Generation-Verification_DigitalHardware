library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity pc_logic is
    port(
        pc       : in  std_logic_vector(31 downto 0);
        imm_i    : in  std_logic_vector(31 downto 0);
        imm_b    : in  std_logic_vector(31 downto 0);
        imm_j    : in  std_logic_vector(31 downto 0);
        rs1_data : in  std_logic_vector(31 downto 0);
        pc_src   : in  std_logic_vector(1 downto 0);
        is_compr : in  std_logic;
        trap     : in  std_logic;
        trap_vec : in  std_logic_vector(31 downto 0);
        mepc     : in  std_logic_vector(31 downto 0);
        mret     : in  std_logic;
        pc_seq   : out std_logic_vector(31 downto 0);
        next_pc  : out std_logic_vector(31 downto 0)
    );
end entity pc_logic;

architecture rtl of pc_logic is

    constant TWO       : unsigned(31 downto 0) := to_unsigned(2, 32);
    constant FOUR      : unsigned(31 downto 0) := to_unsigned(4, 32);
    constant JALR_MASK : unsigned(31 downto 0) := x"FFFFFFFE";

begin

    -- Fully combinational next-PC selector (no clock, no state, no reset).
    --
    -- The process is sensitive to every primary input and assigns both outputs
    -- on every evaluation, so no latch is inferred and no stale selection can
    -- ever be observed while pc_src, trap, mret or is_compr are transitioning.
    --
    -- pc_seq depends only on pc and is_compr: pc + 2 for a 16-bit compressed
    -- instruction, pc + 4 for a 32-bit instruction, modulo 2^32. It doubles as
    -- the link value written by JAL/JALR/C.JAL/C.JALR.
    --
    -- next_pc priority: synchronous trap > MRET > JAL > JALR > taken branch >
    -- pc_seq. The pc_src encoding is taken directly from ctrl:
    --   "00" sequential, "01" taken branch, "10" JAL, "11" JALR.
    process (pc, imm_i, imm_b, imm_j, rs1_data, pc_src, is_compr,
             trap, trap_vec, mepc, mret)
        variable pc_v   : unsigned(31 downto 0);
        variable seq_v  : unsigned(31 downto 0);
        variable br_v   : unsigned(31 downto 0);
        variable jalr_v : unsigned(31 downto 0);
        variable jal_v  : unsigned(31 downto 0);
        variable trap_v : std_logic_vector(31 downto 0);
    begin
        -- All additions wrap modulo 2^32; immediates arrive pre-extended.
        pc_v   := unsigned(pc);

        if is_compr = '1' then
            seq_v := pc_v + TWO;      -- 16-bit instruction: pc + 2
        else
            seq_v := pc_v + FOUR;     -- 32-bit instruction: pc + 4
        end if;

        br_v   := pc_v + unsigned(imm_b);                       -- taken branch
        jal_v  := pc_v + unsigned(imm_j);                       -- JAL / C.J / C.JAL
        jalr_v := (unsigned(rs1_data) + unsigned(imm_i))
                  and JALR_MASK;                                -- JALR: clear bit 0 only

        -- Trap vector: bits [31:2] copied, bits [1:0] forced to "00".
        trap_v := trap_vec(31 downto 2) & "00";

        -- Always-on sequential successor (also the link value).
        pc_seq <= std_logic_vector(seq_v);

        -- Priority mux: trap > MRET > JAL > JALR > taken branch > pc_seq.
        if trap = '1' then
            next_pc <= trap_v;
        elsif mret = '1' then
            next_pc <= mepc;                                    -- passed through unmasked
        else
            case pc_src is
                when "00"   => next_pc <= std_logic_vector(seq_v);
                when "01"   => next_pc <= std_logic_vector(br_v);
                when "10"   => next_pc <= std_logic_vector(jal_v);
                when "11"   => next_pc <= std_logic_vector(jalr_v);
                when others => next_pc <= std_logic_vector(seq_v);
            end case;
        end if;
    end process;

end architecture rtl;
