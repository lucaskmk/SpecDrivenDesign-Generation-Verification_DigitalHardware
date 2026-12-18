library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity pc_logic is
    port(
        clk : in std_logic;
        rst : in std_logic;
        pc : out std_logic_vector(31 downto 0);
        imm_j : in std_logic_vector(31 downto 0);
        imm_i : in std_logic_vector(31 downto 0);
        imm_b : in std_logic_vector(31 downto 0);
        rs1_data : in std_logic_vector(31 downto 0);
        branch_taken : in std_logic;
        jal : in std_logic;
        jalr : in std_logic
    );
end pc_logic;

architecture rtl of pc_logic is

    -- Program counter register. It is initialized to all zeros so the
    -- observable output is always a defined 32-bit word from time zero,
    -- independently of when (or whether) a reset event is observed.
    signal pc_r : std_logic_vector(31 downto 0) := (others => '0');

begin

    -- Single sequential process.
    --   * Asynchronous, active-high reset forces pc to 0x00000000 without
    --     waiting for any rising edge, and dominates every selector.
    --   * On every rising edge with rst = '0' the successor is recomputed
    --     from the pre-edge pc value, with the mandated priority:
    --       1) jal = '1'            -> (pc + imm_j) mod 2^32
    --       2) jalr = '1'           -> ((rs1_data + imm_i) mod 2^32) with
    --                                  bit 0 of the SUM cleared afterwards
    --       3) branch_taken = '1'   -> (pc + imm_b) mod 2^32
    --       4) otherwise            -> (pc + 4) mod 2^32
    -- Computing the successor here guarantees that no intermediate signal
    -- can remain unresolved and that no offset accumulates across edges.
    process(clk, rst)
        variable pc_cur   : unsigned(31 downto 0);
        variable jalr_sum : unsigned(31 downto 0);
        variable pc_nxt   : unsigned(31 downto 0);
    begin
        if rst = '1' then
            pc_r <= (others => '0');
        elsif rising_edge(clk) then
            pc_cur := unsigned(pc_r);

            if jal = '1' then
                -- Priority 1: JAL. No masking, natural 32-bit wrap.
                pc_nxt := pc_cur + unsigned(imm_j);
            elsif jalr = '1' then
                -- Priority 2: JALR. Add first (mod 2^32), then clear only
                -- bit 0 of the sum. Operands are never pre-masked and bit 1
                -- is preserved exactly as produced by the sum.
                jalr_sum := unsigned(rs1_data) + unsigned(imm_i);
                pc_nxt := unsigned(jalr_sum(31 downto 1) & '0');
            elsif branch_taken = '1' then
                -- Priority 3: taken branch. No masking, natural 32-bit wrap.
                pc_nxt := pc_cur + unsigned(imm_b);
            else
                -- Priority 4: default successor pc + 4.
                pc_nxt := pc_cur + to_unsigned(4, 32);
            end if;

            pc_r <= std_logic_vector(pc_nxt);
        end if;
    end process;

    -- pc is the registered current program counter: full 32 bits, never
    -- truncated, sign-extended or masked on output, and stable between
    -- two rising edges regardless of input changes.
    pc <= pc_r;

end rtl;
