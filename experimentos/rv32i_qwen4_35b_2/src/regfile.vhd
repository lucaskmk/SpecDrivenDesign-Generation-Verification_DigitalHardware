library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity regfile is
    port(
        clk : in std_logic;
        rst : in std_logic;
        rs1_addr : in std_logic_vector(4 downto 0);
        rs2_addr : in std_logic_vector(4 downto 0);
        rd_addr : in std_logic_vector(4 downto 0);
        rd_write : in std_logic;
        rd_data : in std_logic_vector(31 downto 0);
        rs1_data : out std_logic_vector(31 downto 0);
        rs2_data : out std_logic_vector(31 downto 0)
    );
end regfile;

architecture rtl of regfile is

    type reg_array is array (0 to 31) of std_logic_vector(31 downto 0);

    signal regs : reg_array := (others => (others => '0'));

    -- Pure helper: convert a 5-bit address into an array index without
    -- propagating undefined values into numeric_std conversions.
    function to_index(a : std_logic_vector(4 downto 0)) return integer is
        variable v : std_logic_vector(4 downto 0);
    begin
        for i in 0 to 4 loop
            if a(i) = '1' then
                v(i) := '1';
            else
                v(i) := '0';
            end if;
        end loop;
        return to_integer(unsigned(v));
    end function to_index;

begin

    -- Synchronous write port with asynchronous active-high reset.
    -- While rst = '1' the storage is cleared and no rising edge commits a write.
    -- Writes to x0 are discarded.
    write_p : process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if rd_write = '1' and rd_addr /= "00000" then
                regs(to_index(rd_addr)) <= rd_data;
            end if;
        end if;
    end process write_p;

    -- Asynchronous read ports.
    -- Concurrent assignments are sensitive to the storage itself, so a value
    -- committed on a rising edge becomes visible on the read ports without any
    -- additional event on the address inputs. Before the committing edge the
    -- ports still show the pre-write value (read-old-data, no forwarding).
    -- x0 is hardwired to zero and rst forces both ports to zero combinationally.
    rs1_data <= (others => '0') when (rst = '1' or rs1_addr = "00000")
                else regs(to_index(rs1_addr));

    rs2_data <= (others => '0') when (rst = '1' or rs2_addr = "00000")
                else regs(to_index(rs2_addr));

end rtl;
