library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_addmul is
    port(
        clk : in std_logic;
        rst : in std_logic;
        flush : in std_logic;
        start : in std_logic;
        opcode : in std_logic_vector(6 downto 0);
        funct7 : in std_logic_vector(6 downto 0);
        rm : in std_logic_vector(2 downto 0);
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        c : in std_logic_vector(31 downto 0);
        busy : out std_logic;
        done : out std_logic;
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0)
    );
end fpu_addmul;

architecture rtl of fpu_addmul is

    type state_t is (ST_IDLE, ST_S1, ST_S2, ST_S3, ST_DONE);
    signal state : state_t;

    -- Captured inputs
    signal a_r, b_r, c_r : std_logic_vector(31 downto 0);
    signal op_r, f7_r : std_logic_vector(6 downto 0);
    signal rm_r : std_logic_vector(2 downto 0);

    -- Stage 1 registers (unpack + multiply)
    signal prod_r : unsigned(47 downto 0);
    signal mz_r : unsigned(23 downto 0);
    signal ep_r, ez_r : integer range -2048 to 2047;
    signal psign_r, zsign_r : std_logic;
    signal pzero_r, zzero_r : std_logic;
    signal spec_r : std_logic;
    signal spec_res_r : std_logic_vector(31 downto 0);
    signal spec_flags_r : std_logic_vector(4 downto 0);

    -- Stage 2 registers (align + add)
    signal sum_r : unsigned(52 downto 0);
    signal bexp_r : integer range -2048 to 2047;
    signal rsign_r : std_logic;

    -- Rounder interface
    signal rnd_sig : std_logic_vector(26 downto 0);
    signal rnd_exp : signed(11 downto 0);
    signal rnd_res : std_logic_vector(31 downto 0);
    signal rnd_flags : std_logic_vector(4 downto 0);

    -- Output registers
    signal res_r : std_logic_vector(31 downto 0);
    signal flags_r : std_logic_vector(4 downto 0);

    -- Unpack a binary32 word into a normalized 24-bit significand and
    -- the biased exponent of its leading one, plus class flags.
    procedure unpack(
        w : in std_logic_vector(31 downto 0);
        m : out unsigned(23 downto 0);
        e : out integer;
        is_zero : out std_logic;
        is_inf : out std_logic;
        is_nan : out std_logic;
        is_snan : out std_logic) is
        variable mv : unsigned(23 downto 0);
        variable ev : integer;
        variable lz : integer;
        variable ef : unsigned(7 downto 0);
        variable fr : unsigned(22 downto 0);
    begin
        ef := unsigned(w(30 downto 23));
        fr := unsigned(w(22 downto 0));
        is_zero := '0';
        is_inf := '0';
        is_nan := '0';
        is_snan := '0';
        if ef = 0 then
            mv := '0' & fr;
            ev := 1;
            if fr = 0 then
                is_zero := '1';
            end if;
        else
            mv := '1' & fr;
            ev := to_integer(ef);
        end if;
        if ef = 255 then
            if fr = 0 then
                is_inf := '1';
            else
                is_nan := '1';
                if fr(22) = '0' then
                    is_snan := '1';
                end if;
            end if;
        end if;
        if mv /= 0 then
            lz := 0;
            for i in 23 downto 0 loop
                if mv(i) = '1' then
                    lz := 23 - i;
                    exit;
                end if;
            end loop;
            mv := shift_left(mv, lz);
            ev := ev - lz;
        end if;
        m := mv;
        e := ev;
    end procedure;

    -- Right shift collecting all discarded bits into bit 0 (sticky).
    function shr_sticky(v : unsigned(51 downto 0); d : natural) return unsigned is
        variable r : unsigned(51 downto 0);
    begin
        if d >= 52 then
            r := (others => '0');
            if v /= 0 then
                r(0) := '1';
            end if;
        else
            r := shift_right(v, d);
            if shift_left(r, d) /= v then
                r(0) := '1';
            end if;
        end if;
        return r;
    end function;

begin

    busy <= '1' when (state = ST_S1 or state = ST_S2 or state = ST_S3) else '0';
    done <= '1' when state = ST_DONE else '0';
    result <= res_r;
    flags <= flags_r;

    u_round : entity work.fp_round
        port map(
            sign => rsign_r,
            exp => rnd_exp,
            sig => rnd_sig,
            rm => rm_r,
            result => rnd_res,
            flags => rnd_flags
        );

    -- Leading-zero normalization of the registered sum
    norm_proc : process(sum_r, bexp_r)
        variable lz : integer;
        variable nrm : unsigned(52 downto 0);
        variable ev : integer;
        variable sg : std_logic_vector(26 downto 0);
    begin
        rnd_sig <= (others => '0');
        rnd_exp <= (others => '0');
        if sum_r /= 0 then
            lz := 0;
            for i in 52 downto 0 loop
                if sum_r(i) = '1' then
                    lz := 52 - i;
                    exit;
                end if;
            end loop;
            nrm := shift_left(sum_r, lz);
            sg(26 downto 1) := std_logic_vector(nrm(52 downto 27));
            if nrm(26 downto 0) /= 0 then
                sg(0) := '1';
            else
                sg(0) := '0';
            end if;
            ev := bexp_r + 2 - lz;
            rnd_sig <= sg;
            rnd_exp <= to_signed(ev, 12);
        end if;
    end process;

    main_proc : process(clk, rst)
        variable xw, yw, zw : std_logic_vector(31 downto 0);
        variable mx, my, mz : unsigned(23 downto 0);
        variable ex, ey, ez : integer;
        variable x_zero, x_inf, x_nan, x_snan : std_logic;
        variable y_zero, y_inf, y_nan, y_snan : std_logic;
        variable z_zero, z_inf, z_nan, z_snan : std_logic;
        variable is_opfp, is_mul : std_logic;
        variable psign, zsign : std_logic;
        variable any_nan, any_snan, inv_mul, p_inf, inf_inf : std_logic;
        variable pfr, zfr, big, small : unsigned(51 downto 0);
        variable p_big : boolean;
        variable d : integer;
        variable bsign, ssign, rs : std_logic;
        variable sumv : unsigned(52 downto 0);
    begin
        if rst = '1' then
            state <= ST_IDLE;
            a_r <= (others => '0');
            b_r <= (others => '0');
            c_r <= (others => '0');
            op_r <= (others => '0');
            f7_r <= (others => '0');
            rm_r <= (others => '0');
            prod_r <= (others => '0');
            mz_r <= (others => '0');
            ep_r <= 0;
            ez_r <= 0;
            psign_r <= '0';
            zsign_r <= '0';
            pzero_r <= '0';
            zzero_r <= '0';
            spec_r <= '0';
            spec_res_r <= (others => '0');
            spec_flags_r <= (others => '0');
            sum_r <= (others => '0');
            bexp_r <= 0;
            rsign_r <= '0';
            res_r <= (others => '0');
            flags_r <= (others => '0');
        elsif rising_edge(clk) then
            if flush = '1' then
                state <= ST_IDLE;
            else
                case state is
                    when ST_IDLE =>
                        if start = '1' then
                            a_r <= a;
                            b_r <= b;
                            c_r <= c;
                            op_r <= opcode;
                            f7_r <= funct7;
                            rm_r <= rm;
                            state <= ST_S1;
                        end if;

                    when ST_S1 =>
                        -- Operation decode: express everything as x*y + z
                        is_opfp := op_r(4);
                        is_mul := f7_r(3);
                        xw := a_r;
                        if is_opfp = '1' then
                            if is_mul = '1' then
                                yw := b_r;
                                zw := (others => '0');
                                psign := a_r(31) xor b_r(31);
                                zsign := psign;
                            else
                                yw := x"3F800000";
                                zw := b_r;
                                psign := a_r(31);
                                zsign := b_r(31) xor f7_r(2);
                            end if;
                        else
                            yw := b_r;
                            zw := c_r;
                            psign := a_r(31) xor b_r(31) xor op_r(3);
                            zsign := c_r(31) xor op_r(2);
                        end if;

                        unpack(xw, mx, ex, x_zero, x_inf, x_nan, x_snan);
                        unpack(yw, my, ey, y_zero, y_inf, y_nan, y_snan);
                        unpack(zw, mz, ez, z_zero, z_inf, z_nan, z_snan);

                        any_nan := x_nan or y_nan or z_nan;
                        any_snan := x_snan or y_snan or z_snan;
                        inv_mul := (x_zero and y_inf) or (x_inf and y_zero);
                        p_inf := (x_inf or y_inf) and not inv_mul;
                        inf_inf := p_inf and z_inf and (psign xor zsign);

                        spec_r <= '0';
                        spec_res_r <= (others => '0');
                        spec_flags_r <= (others => '0');
                        if any_nan = '1' or inv_mul = '1' or inf_inf = '1' then
                            spec_r <= '1';
                            spec_res_r <= x"7FC00000";
                            if any_snan = '1' or inv_mul = '1' or inf_inf = '1' then
                                spec_flags_r <= "10000";
                            end if;
                        elsif p_inf = '1' then
                            spec_r <= '1';
                            spec_res_r <= psign & "1111111" & x"800000";
                        elsif z_inf = '1' then
                            spec_r <= '1';
                            spec_res_r <= zsign & "1111111" & x"800000";
                        end if;

                        prod_r <= mx * my;
                        mz_r <= mz;
                        ep_r <= ex + ey - 127;
                        ez_r <= ez;
                        psign_r <= psign;
                        zsign_r <= zsign;
                        pzero_r <= x_zero or y_zero;
                        zzero_r <= z_zero;
                        state <= ST_S2;

                    when ST_S2 =>
                        -- Frame: product bit 46 at bit 50, 3 exact guard bits, sticky at bit 0
                        pfr := prod_r & "0000";
                        zfr := '0' & mz_r & to_unsigned(0, 27);
                        p_big := (zzero_r = '1') or (pzero_r = '0' and ep_r >= ez_r);
                        if p_big then
                            d := ep_r - ez_r;
                        else
                            d := ez_r - ep_r;
                        end if;
                        if d < 0 then
                            d := 0;
                        elsif d > 52 then
                            d := 52;
                        end if;
                        if p_big then
                            big := pfr;
                            small := shr_sticky(zfr, d);
                            bsign := psign_r;
                            ssign := zsign_r;
                            bexp_r <= ep_r;
                        else
                            big := zfr;
                            small := shr_sticky(pfr, d);
                            bsign := zsign_r;
                            ssign := psign_r;
                            bexp_r <= ez_r;
                        end if;

                        if bsign = ssign then
                            sumv := ('0' & big) + ('0' & small);
                            rs := bsign;
                        elsif big >= small then
                            sumv := ('0' & big) - ('0' & small);
                            rs := bsign;
                        else
                            sumv := ('0' & small) - ('0' & big);
                            rs := ssign;
                        end if;

                        if sumv = 0 then
                            if pzero_r = '1' and zzero_r = '1' and psign_r = zsign_r then
                                rs := psign_r;
                            elsif rm_r = "010" then
                                rs := '1';
                            else
                                rs := '0';
                            end if;
                        end if;

                        sum_r <= sumv;
                        rsign_r <= rs;
                        state <= ST_S3;

                    when ST_S3 =>
                        if spec_r = '1' then
                            res_r <= spec_res_r;
                            flags_r <= spec_flags_r;
                        else
                            res_r <= rnd_res;
                            flags_r <= rnd_flags;
                        end if;
                        state <= ST_DONE;

                    when ST_DONE =>
                        state <= ST_IDLE;
                end case;
            end if;
        end if;
    end process;

end rtl;
