library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Floating-point register file f0..f31.
-- Three asynchronous read ports with write-through bypass, one write port.
-- f0 is an ordinary writable register.
entity fp_regfile is
    port(
        clk : in std_logic;
        rst : in std_logic;
        fs1_addr : in std_logic_vector(4 downto 0);
        fs2_addr : in std_logic_vector(4 downto 0);
        fs3_addr : in std_logic_vector(4 downto 0);
        fs1_data : out std_logic_vector(31 downto 0);
        fs2_data : out std_logic_vector(31 downto 0);
        fs3_data : out std_logic_vector(31 downto 0);
        we : in std_logic;
        fd_addr : in std_logic_vector(4 downto 0);
        fd_data : in std_logic_vector(31 downto 0)
    );
end fp_regfile;

architecture rtl of fp_regfile is

    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);

    signal regs : reg_array_t := (others => (others => '0'));

begin

    -- Synchronous write with asynchronous reset.
    write_proc : process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if we = '1' then
                regs(to_integer(unsigned(fd_addr))) <= fd_data;
            end if;
        end if;
    end process write_proc;

    -- Read port 1: reset, then bypass, then stored value.
    read1_proc : process(rst, we, fs1_addr, fd_addr, fd_data, regs)
    begin
        if rst = '1' then
            fs1_data <= (others => '0');
        elsif we = '1' and fs1_addr = fd_addr then
            fs1_data <= fd_data;
        else
            fs1_data <= regs(to_integer(unsigned(fs1_addr)));
        end if;
    end process read1_proc;

    -- Read port 2: reset, then bypass, then stored value.
    read2_proc : process(rst, we, fs2_addr, fd_addr, fd_data, regs)
    begin
        if rst = '1' then
            fs2_data <= (others => '0');
        elsif we = '1' and fs2_addr = fd_addr then
            fs2_data <= fd_data;
        else
            fs2_data <= regs(to_integer(unsigned(fs2_addr)));
        end if;
    end process read2_proc;

    -- Read port 3: reset, then bypass, then stored value.
    read3_proc : process(rst, we, fs3_addr, fd_addr, fd_data, regs)
    begin
        if rst = '1' then
            fs3_data <= (others => '0');
        elsif we = '1' and fs3_addr = fd_addr then
            fs3_data <= fd_data;
        else
            fs3_data <= regs(to_integer(unsigned(fs3_addr)));
        end if;
    end process read3_proc;

end rtl;
