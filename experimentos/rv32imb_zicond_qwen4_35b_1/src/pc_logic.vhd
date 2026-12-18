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
        pc_plus4 : out std_logic_vector(31 downto 0);
        next_pc  : out std_logic_vector(31 downto 0)
    );
end entity pc_logic;

architecture rtl of pc_logic is

    constant FOUR      : unsigned(31 downto 0) := to_unsigned(4, 32);
    constant JALR_MASK : unsigned(31 downto 0) := x"FFFFFFFE";

begin

    -- Fully combinational next-PC selector (no clock, no state, no reset).
    --
    -- Fix: the selector pc_src is a controlling input of this process and was
    -- missing from the sensitivity list, so a transition in which only pc_src
    -- changed (targets numerically equal, e.g. not-taken branches, JAL x0,0,
    -- or the post-reset settling window) left next_pc holding the previously
    -- selected target. The process is now sensitive to every primary input and
    -- computes all four candidates from local variables read directly from the
    -- inputs, so the outputs can never reflect a stale selection.
    process (pc, imm_i, imm_b, imm_j, rs1_data, pc_src)
        variable pc_v   : unsigned(31 downto 0);
        variable seq_v  : unsigned(31 downto 0);
        variable br_v   : unsigned(31 downto 0);
        variable jalr_v : unsigned(31 downto 0);
        variable jal_v  : unsigned(31 downto 0);
    begin
        -- All additions wrap modulo 2^32; immediates arrive pre-extended.
        pc_v   := unsigned(pc);
        seq_v  := pc_v + FOUR;                                  -- pc + 4
        br_v   := pc_v + unsigned(imm_b);                       -- taken branch
        jalr_v := (unsigned(rs1_data) + unsigned(imm_i))
                  and JALR_MASK;                                -- JALR, bit0 = 0
        jal_v  := pc_v + unsigned(imm_j);                       -- JAL

        -- Always-on sequential successor: depends only on pc.
        pc_plus4 <= std_logic_vector(seq_v);

        -- Priority encoded in pc_src: "11" JAL > "10" JALR > "01" branch > "00" pc+4.
        case pc_src is
            when "00"   => next_pc <= std_logic_vector(seq_v);
            when "01"   => next_pc <= std_logic_vector(br_v);
            when "10"   => next_pc <= std_logic_vector(jalr_v);
            when "11"   => next_pc <= std_logic_vector(jal_v);
            when others => next_pc <= std_logic_vector(seq_v);
        end case;
    end process;

end architecture rtl;
