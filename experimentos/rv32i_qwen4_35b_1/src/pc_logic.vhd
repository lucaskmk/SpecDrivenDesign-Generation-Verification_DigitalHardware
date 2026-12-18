library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Program counter register and next-PC selection for a single-cycle RV32I core.
-- The current instruction address is registered and presented on `pc`.
-- Next-PC priority: JAL/JALR (jump='1') > taken branch > pc + 4.
-- Reset is asynchronous and active high: pc becomes 0x00000000 immediately.
entity pc_logic is
    port(
        clk          : in  std_logic;
        rst          : in  std_logic;
        pc           : out std_logic_vector(31 downto 0);
        imm_b        : in  std_logic_vector(31 downto 0);
        imm_j        : in  std_logic_vector(31 downto 0);
        imm_i        : in  std_logic_vector(31 downto 0);
        rs1          : in  std_logic_vector(31 downto 0);
        branch_taken : in  std_logic;
        jump         : in  std_logic
    );
end entity pc_logic;

architecture rtl of pc_logic is

    -- Current instruction address (registered output).
    signal pc_reg : unsigned(31 downto 0) := (others => '0');

begin

    -- Sequential update with asynchronous active-high reset.
    process (clk, rst)
        variable next_pc : unsigned(31 downto 0);
    begin
        if rst = '1' then
            -- Asynchronous reset dominates every other rule.
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            if jump = '1' then
                if branch_taken = '1' then
                    -- JALR target: (rs1 + sext(I)) with bit 0 forced to '0'.
                    next_pc := unsigned(rs1) + unsigned(imm_i);
                    next_pc(0) := '0';
                else
                    -- JAL target: pc + sext(J), modulo 2^32.
                    next_pc := pc_reg + unsigned(imm_j);
                end if;
            elsif branch_taken = '1' then
                -- Taken conditional branch: pc + sext(B), modulo 2^32.
                next_pc := pc_reg + unsigned(imm_b);
            else
                -- Sequential: pc + 4, modulo 2^32.
                next_pc := pc_reg + to_unsigned(4, 32);
            end if;
            pc_reg <= next_pc;
        end if;
    end process;

    -- Registered output: stable for the whole cycle in which the
    -- instruction at this address is executed.
    pc <= std_logic_vector(pc_reg);

end architecture rtl;
