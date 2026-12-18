library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity branch_unit is
    port(
        rs1_data : in  std_logic_vector(31 downto 0);
        rs2_data : in  std_logic_vector(31 downto 0);
        funct3   : in  std_logic_vector(2 downto 0);
        is_branch : in std_logic;
        taken    : out std_logic
    );
end branch_unit;

architecture combinational of branch_unit is
    signal cond : std_logic;
begin

    -- Condition selection based on funct3.
    -- funct3(2) = '0' : equality class ("000" = beq, "001" = bne)
    -- funct3(2) = '1' : ordering class
    --   funct3(1) = '0' : signed   ("100" = blt,  "101" = bge)
    --   funct3(1) = '1' : unsigned ("110" = bltu, "111" = bgeu)
    --   funct3(0) = '0' : less-than polarity
    --   funct3(0) = '1' : greater-or-equal polarity
    process(rs1_data, rs2_data, funct3)
        variable s1 : signed(31 downto 0);
        variable s2 : signed(31 downto 0);
        variable u1 : unsigned(31 downto 0);
        variable u2 : unsigned(31 downto 0);
        variable c  : std_logic;
    begin
        s1 := signed(rs1_data);
        s2 := signed(rs2_data);
        u1 := unsigned(rs1_data);
        u2 := unsigned(rs2_data);

        c := '0';

        case funct3 is
            when "000" =>
                if rs1_data = rs2_data then
                    c := '1';
                end if;
            when "001" =>
                if rs1_data /= rs2_data then
                    c := '1';
                end if;
            when "100" =>
                if s1 < s2 then
                    c := '1';
                end if;
            when "101" =>
                if s1 >= s2 then
                    c := '1';
                end if;
            when "110" =>
                if u1 < u2 then
                    c := '1';
                end if;
            when "111" =>
                if u1 >= u2 then
                    c := '1';
                end if;
            when others =>
                -- "010" and "011" are reserved: no condition holds.
                c := '0';
        end case;

        cond <= c;
    end process;

    -- is_branch masks the condition unconditionally.
    taken <= cond and is_branch;

end combinational;
