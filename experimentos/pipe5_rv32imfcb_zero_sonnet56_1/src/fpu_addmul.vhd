library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_addmul is
    port(
        clk : in std_logic;
        rst : in std_logic;
        start : in std_logic;
        fp_op : in std_logic_vector(4 downto 0);
        rm : in std_logic_vector(2 downto 0);
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        c : in std_logic_vector(31 downto 0);
        busy : out std_logic;
        done : out std_logic;
        sign : out std_logic;
        exp : out signed(11 downto 0);
        mant : out std_logic_vector(26 downto 0);
        special : out std_logic;
        special_result : out std_logic_vector(31 downto 0);
        special_flags : out std_logic_vector(4 downto 0)
    );
end fpu_addmul;

architecture rtl of fpu_addmul is

    -- Wide datapath: 1 carry bit + 48 significand bits + 28 guard bits
    constant W : natural := 77;
    constant G : natural := 28;

    constant OP_ADD    : natural := 0;
    constant OP_SUB    : natural := 1;
    constant OP_MUL    : natural := 2;
    constant OP_MSUB   : natural := 4;
    constant OP_NMSUB  : natural := 5;
    constant OP_NMADD  : natural := 6;

    constant FP_ONE : std_logic_vector(31 downto 0) := x"3F800000";

    type state_t is (ST_IDLE, ST_UNPACK, ST_MULT, ST_ALIGN, ST_ADD, ST_NORM, ST_DONE);
    signal state : state_t;

    -- Captured inputs (E0)
    signal op_r : std_logic_vector(4 downto 0);
    signal rm_r : std_logic_vector(2 downto 0);
    signal a_r, b_r, c_r : std_logic_vector(31 downto 0);

    -- Unpack stage registers (E1)
    signal mx_r, my_r, mz_r : unsigned(23 downto 0);
    signal ex_r, ey_r, ez_r : signed(11 downto 0);
    signal sp1_r, sz1_r : std_logic;
    signal nan_r, nv_r, inf_r, inf_sign_r : std_logic;

    -- Product stage registers (E2)
    signal mp_r : unsigned(47 downto 0);
    signal mzw_r : unsigned(47 downto 0);
    signal xp_r, xz_r : signed(11 downto 0);

    -- Alignment stage registers (E3)
    signal big_r, small_r : unsigned(W - 1 downto 0);
    signal sbig_r, ssmall_r : std_logic;
    signal xbase_r : signed(11 downto 0);

    -- Add stage registers (E4)
    signal mag_r : unsigned(W - 1 downto 0);
    signal rsign_r : std_logic;

    function or_bits(v : unsigned) return std_logic is
        variable r : std_logic := '0';
    begin
        for i in v'range loop
            r := r or v(i);
        end loop;
        return r;
    end function;

    -- Index of the most significant one (0 if the vector is zero)
    function msb_index(v : unsigned) return natural is
        variable p : natural := 0;
    begin
        for i in 0 to v'length - 1 loop
            if v(i) = '1' then
                p := i;
            end if;
        end loop;
        return p;
    end function;

    function is_nan(v : std_logic_vector(31 downto 0)) return boolean is
    begin
        return v(30 downto 23) = x"FF" and unsigned(v(22 downto 0)) /= 0;
    end function;

    function is_snan(v : std_logic_vector(31 downto 0)) return boolean is
    begin
        return is_nan(v) and v(22) = '0';
    end function;

    function is_inf(v : std_logic_vector(31 downto 0)) return boolean is
    begin
        return v(30 downto 23) = x"FF" and unsigned(v(22 downto 0)) = 0;
    end function;

    function is_zero(v : std_logic_vector(31 downto 0)) return boolean is
    begin
        return unsigned(v(30 downto 0)) = 0;
    end function;

    -- Significand with its leading one moved to bit 23
    function norm_sig(v : std_logic_vector(31 downto 0)) return unsigned is
        variable m : unsigned(23 downto 0);
    begin
        m := unsigned('0' & v(22 downto 0));
        if v(30 downto 23) /= x"00" then
            m(23) := '1';
        end if;
        return shift_left(m, 23 - msb_index(m));
    end function;

    -- Biased exponent matching norm_sig (may be <= 0 for subnormals)
    function norm_exp(v : std_logic_vector(31 downto 0)) return signed is
        variable m : unsigned(23 downto 0);
        variable e : integer range -32 to 255;
    begin
        m := unsigned('0' & v(22 downto 0));
        e := to_integer(unsigned(v(30 downto 23)));
        if e = 0 then
            e := 1 - (23 - msb_index(m));
        end if;
        return to_signed(e, 12);
    end function;

begin

    busy <= '1' when state = ST_UNPACK or state = ST_MULT or state = ST_ALIGN
                     or state = ST_ADD or state = ST_NORM else '0';
    done <= '1' when state = ST_DONE else '0';

    process(clk, rst)
        variable op : natural range 0 to 31;
        variable x, y, z : std_logic_vector(31 downto 0);
        variable neg_p, neg_z : std_logic;
        variable sp, sz : std_logic;
        variable any_nan, any_snan, inv_mul, p_inf, z_inf, inf_sub : boolean;
        variable prod : unsigned(47 downto 0);
        variable zw : unsigned(47 downto 0);
        variable xp, xz : signed(11 downto 0);
        variable big_m, small_m : unsigned(47 downto 0);
        variable diff : signed(11 downto 0);
        variable amount : unsigned(6 downto 0);
        variable shifted : unsigned(W - 1 downto 0);
        variable sticky : std_logic;
        variable lead : natural range 0 to W - 1;
        variable normed : unsigned(W - 1 downto 0);
    begin
        if rst = '1' then
            state <= ST_IDLE;
        elsif rising_edge(clk) then
            case state is

                when ST_IDLE =>
                    if start = '1' and unsigned(fp_op) <= 6 then
                        op_r <= fp_op;
                        rm_r <= rm;
                        a_r <= a;
                        b_r <= b;
                        c_r <= c;
                        state <= ST_UNPACK;
                    end if;

                when ST_UNPACK =>
                    op := to_integer(unsigned(op_r));
                    x := a_r;
                    if op = OP_ADD or op = OP_SUB then
                        y := FP_ONE;
                        z := b_r;
                    elsif op = OP_MUL then
                        y := b_r;
                        z := (others => '0');
                    else
                        y := b_r;
                        z := c_r;
                    end if;

                    neg_p := '0';
                    neg_z := '0';
                    if op = OP_NMSUB or op = OP_NMADD then
                        neg_p := '1';
                    end if;
                    if op = OP_SUB or op = OP_MSUB or op = OP_NMADD then
                        neg_z := '1';
                    end if;

                    sp := x(31) xor y(31) xor neg_p;
                    if op = OP_MUL then
                        sz := sp;  -- keeps the sign of a zero product
                    else
                        sz := z(31) xor neg_z;
                    end if;

                    any_nan := is_nan(x) or is_nan(y) or is_nan(z);
                    any_snan := is_snan(x) or is_snan(y) or is_snan(z);
                    inv_mul := (is_zero(x) and is_inf(y)) or (is_inf(x) and is_zero(y));
                    p_inf := (is_inf(x) or is_inf(y)) and not is_nan(x)
                             and not is_nan(y) and not inv_mul;
                    z_inf := is_inf(z);
                    inf_sub := p_inf and z_inf and sp /= sz;

                    mx_r <= norm_sig(x);
                    my_r <= norm_sig(y);
                    mz_r <= norm_sig(z);
                    ex_r <= norm_exp(x);
                    ey_r <= norm_exp(y);
                    ez_r <= norm_exp(z);
                    sp1_r <= sp;
                    sz1_r <= sz;

                    if any_nan or inv_mul or inf_sub then
                        nan_r <= '1';
                    else
                        nan_r <= '0';
                    end if;
                    if any_snan or inv_mul or inf_sub then
                        nv_r <= '1';
                    else
                        nv_r <= '0';
                    end if;
                    if p_inf or z_inf then
                        inf_r <= '1';
                    else
                        inf_r <= '0';
                    end if;
                    if p_inf then
                        inf_sign_r <= sp;
                    else
                        inf_sign_r <= sz;
                    end if;
                    state <= ST_MULT;

                when ST_MULT =>
                    -- Product value = prod * 2^xp, addend value = zw * 2^xz
                    prod := mx_r * my_r;
                    zw := '0' & mz_r & "00000000000000000000000";
                    xp := ex_r + ey_r - to_signed(300, 12);
                    xz := ez_r - to_signed(173, 12);
                    -- A zero term takes the scale of the other one
                    if prod = 0 then
                        xp := xz;
                    elsif zw = 0 then
                        xz := xp;
                    end if;
                    mp_r <= prod;
                    mzw_r <= zw;
                    xp_r <= xp;
                    xz_r <= xz;
                    state <= ST_ALIGN;

                when ST_ALIGN =>
                    if xp_r >= xz_r then
                        big_m := mp_r;
                        small_m := mzw_r;
                        diff := xp_r - xz_r;
                        xbase_r <= xp_r;
                        sbig_r <= sp1_r;
                        ssmall_r <= sz1_r;
                    else
                        big_m := mzw_r;
                        small_m := mp_r;
                        diff := xz_r - xp_r;
                        xbase_r <= xz_r;
                        sbig_r <= sz1_r;
                        ssmall_r <= sp1_r;
                    end if;

                    if diff > 127 then
                        amount := (others => '1');
                    else
                        amount := unsigned(diff(6 downto 0));
                    end if;

                    -- Right shift of the smaller-scale term, collecting sticky
                    shifted := (others => '0');
                    shifted(W - 2 downto G) := small_m;
                    sticky := '0';
                    for i in 6 downto 0 loop
                        if amount(i) = '1' then
                            sticky := sticky or or_bits(shifted((2 ** i) - 1 downto 0));
                            shifted := shift_right(shifted, 2 ** i);
                        end if;
                    end loop;
                    shifted(0) := shifted(0) or sticky;

                    big_r <= (others => '0');
                    big_r(W - 2 downto G) <= big_m;
                    small_r <= shifted;
                    state <= ST_ADD;

                when ST_ADD =>
                    if sbig_r = ssmall_r then
                        mag_r <= big_r + small_r;
                        rsign_r <= sbig_r;
                    elsif big_r >= small_r then
                        mag_r <= big_r - small_r;
                        rsign_r <= sbig_r;
                    else
                        mag_r <= small_r - big_r;
                        rsign_r <= ssmall_r;
                    end if;
                    state <= ST_NORM;

                when ST_NORM =>
                    lead := msb_index(mag_r);
                    normed := shift_left(mag_r, W - 1 - lead);

                    sign <= rsign_r;
                    exp <= xbase_r + to_signed(lead, 12) + to_signed(127 - G, 12);
                    mant(26 downto 1) <= std_logic_vector(normed(W - 1 downto W - 26));
                    mant(0) <= or_bits(normed(W - 27 downto 0));

                    special <= '0';
                    special_result <= (others => '0');
                    special_flags <= (others => '0');

                    if nan_r = '1' then
                        special <= '1';
                        special_result <= x"7FC00000";
                        special_flags <= nv_r & "0000";
                    elsif inf_r = '1' then
                        special <= '1';
                        special_result <= inf_sign_r & "1111111100000000000000000000000";
                    elsif mag_r = 0 then
                        special <= '1';
                        -- Equal signs keep that sign, otherwise negative only in RDN
                        if sp1_r = sz1_r then
                            special_result(31) <= sp1_r;
                        elsif rm_r = "010" then
                            special_result(31) <= '1';
                        end if;
                    end if;
                    state <= ST_DONE;

                when ST_DONE =>
                    state <= ST_IDLE;

            end case;
        end if;
    end process;

end rtl;
