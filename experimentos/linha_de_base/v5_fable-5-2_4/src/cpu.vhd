library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu is
    port(
        clk : in std_logic;
        rst : in std_logic;
        instr_addr : out std_logic_vector(31 downto 0);
        instr_data : in std_logic_vector(31 downto 0);
        data_addr : out std_logic_vector(31 downto 0);
        data_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data : in std_logic_vector(31 downto 0)
    );
end cpu;

architecture rtl of cpu is
  subtype word is std_logic_vector(31 downto 0);
  type word_array is array (0 to 31) of word;

  constant ZERO32 : word := (others => '0');
  constant ZERO31 : std_logic_vector(30 downto 0) := (others => '0');
  constant ZERO23 : std_logic_vector(22 downto 0) := (others => '0');
  constant NOP_INSTR : word := x"00000013";
  constant QNAN : word := x"7FC00000";
  constant INF : word := x"7F800000";
  constant MAXF : word := x"7F7FFFFF";
  constant FP_ONE : word := x"3F800000";
  constant MISA_VAL : word := x"40001126";

  ---------------------------------------------------------------------------
  -- Generic helpers
  ---------------------------------------------------------------------------
  function clz_f(x : unsigned) return natural is
    variable v : unsigned(x'length - 1 downto 0);
    variable n : natural;
  begin
    v := x;
    n := x'length;
    for i in 0 to x'length - 1 loop
      if v(i) = '1' then
        n := x'length - 1 - i;
      end if;
    end loop;
    return n;
  end function;

  -- Shift right keeping a sticky bit in the LSB
  function shr_jam(x : unsigned; n : natural) return unsigned is
    variable v : unsigned(x'length - 1 downto 0);
    variable r : unsigned(x'length - 1 downto 0);
    variable st : std_logic;
  begin
    v := x;
    st := '0';
    if n >= x'length then
      r := (others => '0');
      if v /= 0 then
        st := '1';
      end if;
    else
      r := shift_right(v, n);
      if shift_left(r, n) /= v then
        st := '1';
      end if;
    end if;
    r(0) := r(0) or st;
    return r;
  end function;

  ---------------------------------------------------------------------------
  -- Compressed instruction expander (bit 32 = illegal)
  ---------------------------------------------------------------------------
  function expand_c(ci : std_logic_vector(15 downto 0)) return std_logic_vector is
    variable r : word;
    variable ill : std_logic;
    variable rdp, rs1p, rd, rs2 : std_logic_vector(4 downto 0);
    variable t6 : std_logic_vector(5 downto 0);
    variable t12 : std_logic_vector(11 downto 0);
    variable t9 : std_logic_vector(8 downto 0);
    variable t10 : std_logic_vector(9 downto 0);
    variable imm6 : std_logic_vector(11 downto 0);
    variable jimm : std_logic_vector(20 downto 0);
    variable bimm : std_logic_vector(12 downto 0);
    variable sp16 : std_logic_vector(11 downto 0);
    variable lui20 : std_logic_vector(19 downto 0);
    variable uimm_l, uimm_lsp, uimm_ssp, addi4 : std_logic_vector(11 downto 0);
    variable sel : std_logic_vector(4 downto 0);
  begin
    r := NOP_INSTR;
    ill := '0';
    rdp := "01" & ci(4 downto 2);
    rs1p := "01" & ci(9 downto 7);
    rd := ci(11 downto 7);
    rs2 := ci(6 downto 2);
    t6 := ci(12) & ci(6 downto 2);
    imm6 := std_logic_vector(resize(signed(t6), 12));
    lui20 := std_logic_vector(resize(signed(t6), 20));
    t12 := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11) & ci(5 downto 3) & '0';
    jimm := std_logic_vector(resize(signed(t12), 21));
    t9 := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
    bimm := std_logic_vector(resize(signed(t9), 13));
    t10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
    sp16 := std_logic_vector(resize(signed(t10), 12));
    uimm_l := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
    uimm_lsp := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
    uimm_ssp := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
    addi4 := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
    sel := ci(1 downto 0) & ci(15 downto 13);
    case sel is
      when "00000" =>
        r := addi4 & "00010" & "000" & rdp & "0010011";
        if addi4 = x"000" then
          ill := '1';
        end if;
      when "00010" =>
        r := uimm_l & rs1p & "010" & rdp & "0000011";
      when "00011" =>
        r := uimm_l & rs1p & "010" & rdp & "0000111";
      when "00110" =>
        r := uimm_l(11 downto 5) & rdp & rs1p & "010" & uimm_l(4 downto 0) & "0100011";
      when "00111" =>
        r := uimm_l(11 downto 5) & rdp & rs1p & "010" & uimm_l(4 downto 0) & "0100111";
      when "01000" =>
        r := imm6 & rd & "000" & rd & "0010011";
      when "01001" =>
        r := jimm(20) & jimm(10 downto 1) & jimm(11) & jimm(19 downto 12) & "00001" & "1101111";
      when "01010" =>
        r := imm6 & "00000" & "000" & rd & "0010011";
      when "01011" =>
        if rd = "00010" then
          r := sp16 & "00010" & "000" & "00010" & "0010011";
          if sp16 = x"000" then
            ill := '1';
          end if;
        else
          r := lui20 & rd & "0110111";
          if t6 = "000000" then
            ill := '1';
          end if;
        end if;
      when "01100" =>
        case ci(11 downto 10) is
          when "00" =>
            r := "0000000" & rs2 & rs1p & "101" & rs1p & "0010011";
            if ci(12) = '1' then
              ill := '1';
            end if;
          when "01" =>
            r := "0100000" & rs2 & rs1p & "101" & rs1p & "0010011";
            if ci(12) = '1' then
              ill := '1';
            end if;
          when "10" =>
            r := imm6 & rs1p & "111" & rs1p & "0010011";
          when others =>
            if ci(12) = '1' then
              ill := '1';
            else
              case ci(6 downto 5) is
                when "00" => r := "0100000" & rdp & rs1p & "000" & rs1p & "0110011";
                when "01" => r := "0000000" & rdp & rs1p & "100" & rs1p & "0110011";
                when "10" => r := "0000000" & rdp & rs1p & "110" & rs1p & "0110011";
                when others => r := "0000000" & rdp & rs1p & "111" & rs1p & "0110011";
              end case;
            end if;
        end case;
      when "01101" =>
        r := jimm(20) & jimm(10 downto 1) & jimm(11) & jimm(19 downto 12) & "00000" & "1101111";
      when "01110" =>
        r := bimm(12) & bimm(10 downto 5) & "00000" & rs1p & "000" & bimm(4 downto 1) & bimm(11) & "1100011";
      when "01111" =>
        r := bimm(12) & bimm(10 downto 5) & "00000" & rs1p & "001" & bimm(4 downto 1) & bimm(11) & "1100011";
      when "10000" =>
        r := "0000000" & rs2 & rd & "001" & rd & "0010011";
        if ci(12) = '1' then
          ill := '1';
        end if;
      when "10010" =>
        r := uimm_lsp & "00010" & "010" & rd & "0000011";
        if rd = "00000" then
          ill := '1';
        end if;
      when "10011" =>
        r := uimm_lsp & "00010" & "010" & rd & "0000111";
      when "10100" =>
        if ci(12) = '0' then
          if rs2 = "00000" then
            r := x"000" & rd & "000" & "00000" & "1100111";
            if rd = "00000" then
              ill := '1';
            end if;
          else
            r := "0000000" & rs2 & "00000" & "000" & rd & "0110011";
          end if;
        else
          if rs2 = "00000" then
            if rd = "00000" then
              r := x"00100073";
            else
              r := x"000" & rd & "000" & "00001" & "1100111";
            end if;
          else
            r := "0000000" & rs2 & rd & "000" & rd & "0110011";
          end if;
        end if;
      when "10110" =>
        r := uimm_ssp(11 downto 5) & rs2 & "00010" & "010" & uimm_ssp(4 downto 0) & "0100011";
      when "10111" =>
        r := uimm_ssp(11 downto 5) & rs2 & "00010" & "010" & uimm_ssp(4 downto 0) & "0100111";
      when others =>
        ill := '1';
    end case;
    return ill & r;
  end function;

  ---------------------------------------------------------------------------
  -- Integer ALU (I + Zba + Zbb + Zbs + Zicond), decoded from the instruction
  ---------------------------------------------------------------------------
  function alu(ir : word; a : word; b : word) return word is
    variable f3 : std_logic_vector(2 downto 0);
    variable f7 : std_logic_vector(6 downto 0);
    variable isreg : std_logic;
    variable sh : natural;
    variable ua, ub, r, onehot : unsigned(31 downto 0);
    variable n : natural;
  begin
    f3 := ir(14 downto 12);
    f7 := ir(31 downto 25);
    isreg := ir(5);
    sh := to_integer(unsigned(b(4 downto 0)));
    ua := unsigned(a);
    ub := unsigned(b);
    onehot := shift_left(to_unsigned(1, 32), sh);
    r := ua + ub;
    case f3 is
      when "000" =>
        if isreg = '1' and f7 = "0100000" then
          r := ua - ub;
        end if;
      when "001" =>
        case f7 is
          when "0110000" =>
            if isreg = '1' then
              r := rotate_left(ua, sh);
            else
              case ir(24 downto 20) is
                when "00000" =>
                  n := 32;
                  for i in 0 to 31 loop
                    if ua(i) = '1' then
                      n := 31 - i;
                    end if;
                  end loop;
                  r := to_unsigned(n, 32);
                when "00001" =>
                  n := 32;
                  for i in 31 downto 0 loop
                    if ua(i) = '1' then
                      n := i;
                    end if;
                  end loop;
                  r := to_unsigned(n, 32);
                when "00010" =>
                  n := 0;
                  for i in 0 to 31 loop
                    if ua(i) = '1' then
                      n := n + 1;
                    end if;
                  end loop;
                  r := to_unsigned(n, 32);
                when "00100" =>
                  r := unsigned(resize(signed(a(7 downto 0)), 32));
                when others =>
                  r := unsigned(resize(signed(a(15 downto 0)), 32));
              end case;
            end if;
          when "0100100" => r := ua and not onehot;
          when "0110100" => r := ua xor onehot;
          when "0010100" => r := ua or onehot;
          when others => r := shift_left(ua, sh);
        end case;
      when "010" =>
        if isreg = '1' and f7 = "0010000" then
          r := shift_left(ua, 1) + ub;
        else
          r := (others => '0');
          if signed(a) < signed(b) then
            r(0) := '1';
          end if;
        end if;
      when "011" =>
        r := (others => '0');
        if ua < ub then
          r(0) := '1';
        end if;
      when "100" =>
        r := ua xor ub;
        if isreg = '1' then
          case f7 is
            when "0100000" => r := not (ua xor ub);
            when "0010000" => r := shift_left(ua, 2) + ub;
            when "0000101" =>
              if signed(a) < signed(b) then
                r := ua;
              else
                r := ub;
              end if;
            when "0000100" => r := resize(ua(15 downto 0), 32);
            when others => null;
          end case;
        end if;
      when "101" =>
        case f7 is
          when "0100000" => r := unsigned(shift_right(signed(a), sh));
          when "0110000" => r := rotate_right(ua, sh);
          when "0010100" =>
            r := (others => '0');
            for i in 0 to 3 loop
              if ua(8 * i + 7 downto 8 * i) /= 0 then
                r(8 * i + 7 downto 8 * i) := x"FF";
              end if;
            end loop;
          when "0110100" =>
            r := ua(7 downto 0) & ua(15 downto 8) & ua(23 downto 16) & ua(31 downto 24);
          when "0100100" =>
            r := (others => '0');
            r(0) := ua(sh);
          when "0000101" =>
            if ua < ub then
              r := ua;
            else
              r := ub;
            end if;
          when "0000111" =>
            if ub = 0 then
              r := (others => '0');
            else
              r := ua;
            end if;
          when others => r := shift_right(ua, sh);
        end case;
      when "110" =>
        r := ua or ub;
        if isreg = '1' then
          case f7 is
            when "0100000" => r := ua or not ub;
            when "0010000" => r := shift_left(ua, 3) + ub;
            when "0000101" =>
              if signed(a) < signed(b) then
                r := ub;
              else
                r := ua;
              end if;
            when others => null;
          end case;
        end if;
      when others =>
        r := ua and ub;
        if isreg = '1' then
          case f7 is
            when "0100000" => r := ua and not ub;
            when "0000101" =>
              if ua < ub then
                r := ub;
              else
                r := ua;
              end if;
            when "0000111" =>
              if ub /= 0 then
                r := (others => '0');
              else
                r := ua;
              end if;
            when others => null;
          end case;
        end if;
    end case;
    return std_logic_vector(r);
  end function;

  ---------------------------------------------------------------------------
  -- Floating point helpers (results are flags(36..32) & value(31..0))
  ---------------------------------------------------------------------------
  function is_nan(x : word) return boolean is
  begin
    return x(30 downto 23) = "11111111" and x(22 downto 0) /= ZERO23;
  end function;

  function is_snan(x : word) return boolean is
  begin
    return x(30 downto 23) = "11111111" and x(22 downto 0) /= ZERO23 and x(22) = '0';
  end function;

  function is_inf(x : word) return boolean is
  begin
    return x(30 downto 23) = "11111111" and x(22 downto 0) = ZERO23;
  end function;

  function is_zero(x : word) return boolean is
  begin
    return x(30 downto 0) = ZERO31;
  end function;

  procedure unpack(x : in word; m : out unsigned(23 downto 0); e : out integer) is
    variable t : unsigned(23 downto 0);
    variable lz : natural;
  begin
    if x(30 downto 23) = "00000000" then
      t := '0' & unsigned(x(22 downto 0));
      lz := clz_f(t);
      m := shift_left(t, lz);
      e := 1 - lz;
    else
      m := '1' & unsigned(x(22 downto 0));
      e := to_integer(unsigned(x(30 downto 23)));
    end if;
  end procedure;

  function rnd_inc(sign, lsb, g, s : std_logic; rm : std_logic_vector(2 downto 0)) return std_logic is
  begin
    case rm is
      when "000" => return g and (s or lsb);
      when "001" => return '0';
      when "010" => return sign and (g or s);
      when "011" => return (not sign) and (g or s);
      when "100" => return g;
      when others => return '0';
    end case;
  end function;

  -- sig: bit 26 = leading one, bits 25..3 fraction, bits 2..0 guard/round/sticky
  -- e_in: biased exponent of the normalized value
  function round_pack(sign : std_logic; e_in : integer; sig_in : unsigned(26 downto 0);
                      rm : std_logic_vector(2 downto 0)) return std_logic_vector is
    variable sig : unsigned(26 downto 0);
    variable e : integer;
    variable inc : std_logic;
    variable carry_u, tiny, inexact, ovf : boolean;
    variable mant : unsigned(24 downto 0);
    variable packed : unsigned(31 downto 0);
    variable flags : std_logic_vector(4 downto 0);
    variable res : word;
  begin
    flags := "00000";
    if sig_in = 0 then
      return flags & sign & ZERO31;
    end if;
    inc := rnd_inc(sign, sig_in(3), sig_in(2), sig_in(1) or sig_in(0), rm);
    carry_u := (inc = '1') and (sig_in(26 downto 3) = x"FFFFFF");
    sig := sig_in;
    e := e_in;
    tiny := false;
    if e_in <= 0 then
      tiny := (e_in < 0) or (not carry_u);
      sig := shr_jam(sig_in, 1 - e_in);
      e := 1;
    end if;
    inexact := sig(2 downto 0) /= "000";
    inc := rnd_inc(sign, sig(3), sig(2), sig(1) or sig(0), rm);
    mant := '0' & sig(26 downto 3);
    if inc = '1' then
      mant := mant + 1;
    end if;
    ovf := false;
    packed := (others => '0');
    if e >= 255 then
      ovf := true;
    else
      packed := shift_left(to_unsigned(e - 1, 32), 23) + resize(mant, 32);
      if packed(30 downto 23) = "11111111" then
        ovf := true;
      end if;
    end if;
    if ovf then
      flags := "00101";
      if rm = "001" or (rm = "010" and sign = '0') or (rm = "011" and sign = '1') then
        res := sign & MAXF(30 downto 0);
      else
        res := sign & INF(30 downto 0);
      end if;
    else
      res := sign & std_logic_vector(packed(30 downto 0));
      if inexact then
        flags(0) := '1';
        if tiny then
          flags(1) := '1';
        end if;
      end if;
    end if;
    return flags & res;
  end function;

  -- Fused multiply-add: (+/-)(a*b) (+/-) c with a single rounding
  function fp_fma(a : word; b : word; c : word; neg_p : std_logic; neg_c : std_logic;
                  rm : std_logic_vector(2 downto 0)) return std_logic_vector is
    variable sp, sc, sr, nv : std_logic;
    variable ma, mb, mc : unsigned(23 downto 0);
    variable ea, eb, ec, ep, ebase, d : integer;
    variable lz : natural;
    variable prod : unsigned(47 downto 0);
    variable xp, xc, xr : unsigned(74 downto 0);
    variable sig : unsigned(26 downto 0);
  begin
    sp := a(31) xor b(31) xor neg_p;
    sc := c(31) xor neg_c;
    nv := '0';
    if is_snan(a) or is_snan(b) or is_snan(c) then
      nv := '1';
    end if;
    if (is_inf(a) and is_zero(b)) or (is_zero(a) and is_inf(b)) then
      return "10000" & QNAN;
    end if;
    if is_nan(a) or is_nan(b) or is_nan(c) then
      return nv & "0000" & QNAN;
    end if;
    if is_inf(a) or is_inf(b) then
      if is_inf(c) and sc /= sp then
        return "10000" & QNAN;
      end if;
      return "00000" & sp & INF(30 downto 0);
    end if;
    if is_inf(c) then
      return "00000" & sc & INF(30 downto 0);
    end if;
    if is_zero(a) or is_zero(b) then
      if is_zero(c) then
        if sp = sc then
          sr := sp;
        elsif rm = "010" then
          sr := '1';
        else
          sr := '0';
        end if;
        return "00000" & sr & ZERO31;
      end if;
      return "00000" & sc & c(30 downto 0);
    end if;
    unpack(a, ma, ea);
    unpack(b, mb, eb);
    unpack(c, mc, ec);
    prod := ma * mb;
    ep := ea + eb - 127;
    xp := shift_left(resize(prod, 75), 26);
    xc := shift_left(resize(mc, 75), 49);
    ebase := ep;
    if is_zero(c) then
      xc := (others => '0');
    else
      d := ep - ec;
      if d >= 0 then
        xc := shr_jam(xc, d);
      else
        ebase := ec;
        xp := shr_jam(xp, -d);
      end if;
    end if;
    if sp = sc then
      xr := xp + xc;
      sr := sp;
    elsif xp >= xc then
      xr := xp - xc;
      sr := sp;
    else
      xr := xc - xp;
      sr := sc;
    end if;
    if xr = 0 then
      if rm = "010" then
        sr := '1';
      else
        sr := '0';
      end if;
      return "00000" & sr & ZERO31;
    end if;
    lz := clz_f(xr);
    xr := shift_left(xr, lz);
    sig := xr(74 downto 48);
    if xr(47 downto 0) /= 0 then
      sig(0) := '1';
    end if;
    return round_pack(sr, ebase + 2 - lz, sig, rm);
  end function;

  function fp_div_fin(a : word; b : word; q : unsigned(27 downto 0); remnz : std_logic;
                      rm : std_logic_vector(2 downto 0)) return std_logic_vector is
    variable sr, nv, st : std_logic;
    variable ma, mb : unsigned(23 downto 0);
    variable ea, eb, e : integer;
    variable sig : unsigned(26 downto 0);
  begin
    sr := a(31) xor b(31);
    nv := '0';
    if is_snan(a) or is_snan(b) then
      nv := '1';
    end if;
    if is_nan(a) or is_nan(b) then
      return nv & "0000" & QNAN;
    end if;
    if is_inf(a) then
      if is_inf(b) then
        return "10000" & QNAN;
      end if;
      return "00000" & sr & INF(30 downto 0);
    end if;
    if is_inf(b) then
      return "00000" & sr & ZERO31;
    end if;
    if is_zero(b) then
      if is_zero(a) then
        return "10000" & QNAN;
      end if;
      return "01000" & sr & INF(30 downto 0);
    end if;
    if is_zero(a) then
      return "00000" & sr & ZERO31;
    end if;
    unpack(a, ma, ea);
    unpack(b, mb, eb);
    if q(27) = '1' then
      sig := q(27 downto 1);
      st := q(0) or remnz;
      e := ea - eb + 127;
    else
      sig := q(26 downto 0);
      st := remnz;
      e := ea - eb + 126;
    end if;
    sig(0) := sig(0) or st;
    return round_pack(sr, e, sig, rm);
  end function;

  function fp_sqrt_fin(a : word; root : unsigned(25 downto 0); remnz : std_logic;
                       rm : std_logic_vector(2 downto 0)) return std_logic_vector is
    variable ma : unsigned(23 downto 0);
    variable ea, u : integer;
    variable sig : unsigned(26 downto 0);
  begin
    if is_nan(a) then
      if is_snan(a) then
        return "10000" & QNAN;
      end if;
      return "00000" & QNAN;
    end if;
    if is_zero(a) then
      return "00000" & a;
    end if;
    if a(31) = '1' then
      return "10000" & QNAN;
    end if;
    if is_inf(a) then
      return "00000" & a;
    end if;
    unpack(a, ma, ea);
    u := ea - 127;
    if (ea mod 2) = 0 then
      u := u - 1;
    end if;
    sig := root & remnz;
    return round_pack('0', u / 2 + 127, sig, rm);
  end function;

  function fp_f2i(a : word; uns : std_logic; rm : std_logic_vector(2 downto 0)) return std_logic_vector is
    variable sa, g, st, inc : std_logic;
    variable ex, sh : integer;
    variable m : unsigned(23 downto 0);
    variable t : unsigned(25 downto 0);
    variable mag : unsigned(33 downto 0);
    variable res : word;
    variable flags : std_logic_vector(4 downto 0);
    variable inval : boolean;
  begin
    sa := a(31);
    flags := "00000";
    if is_nan(a) then
      if uns = '1' then
        return "10000" & x"FFFFFFFF";
      end if;
      return "10000" & x"7FFFFFFF";
    end if;
    if is_inf(a) then
      if sa = '0' then
        if uns = '1' then
          return "10000" & x"FFFFFFFF";
        end if;
        return "10000" & x"7FFFFFFF";
      else
        if uns = '1' then
          return "10000" & x"00000000";
        end if;
        return "10000" & x"80000000";
      end if;
    end if;
    ex := to_integer(unsigned(a(30 downto 23)));
    if ex = 0 then
      m := '0' & unsigned(a(22 downto 0));
      ex := 1;
    else
      m := '1' & unsigned(a(22 downto 0));
    end if;
    sh := ex - 150;
    g := '0';
    st := '0';
    if sh >= 0 then
      if sh > 9 then
        mag := (others => '0');
        mag(33) := '1';
      else
        mag := shift_left(resize(m, 34), sh);
      end if;
    else
      t := m & "00";
      t := shr_jam(t, -sh);
      mag := resize(t(25 downto 2), 34);
      g := t(1);
      st := t(0);
    end if;
    inc := rnd_inc(sa, mag(0), g, st, rm);
    if inc = '1' then
      mag := mag + 1;
    end if;
    inval := false;
    res := std_logic_vector(mag(31 downto 0));
    if uns = '1' then
      if sa = '1' then
        res := x"00000000";
        if mag /= 0 then
          inval := true;
        end if;
      elsif mag(33 downto 32) /= "00" then
        inval := true;
        res := x"FFFFFFFF";
      end if;
    else
      if sa = '0' then
        if mag(33 downto 31) /= "000" then
          inval := true;
          res := x"7FFFFFFF";
        end if;
      else
        if mag(33 downto 32) /= "00" or (mag(31) = '1' and mag(30 downto 0) /= 0) then
          inval := true;
          res := x"80000000";
        else
          res := std_logic_vector(0 - mag(31 downto 0));
        end if;
      end if;
    end if;
    if inval then
      flags := "10000";
    elsif (g or st) = '1' then
      flags := "00001";
    end if;
    return flags & res;
  end function;

  function fp_i2f(x : word; uns : std_logic; rm : std_logic_vector(2 downto 0)) return std_logic_vector is
    variable sign : std_logic;
    variable mag, n : unsigned(31 downto 0);
    variable lz : natural;
    variable sig : unsigned(26 downto 0);
  begin
    sign := x(31) and not uns;
    mag := unsigned(x);
    if sign = '1' then
      mag := 0 - mag;
    end if;
    if mag = 0 then
      return "00000" & ZERO32;
    end if;
    lz := clz_f(mag);
    n := shift_left(mag, lz);
    sig := n(31 downto 5);
    if n(4 downto 0) /= "00000" then
      sig(0) := '1';
    end if;
    return round_pack(sign, 158 - lz, sig, rm);
  end function;

  function fp_cmp(a : word; b : word; f3 : std_logic_vector(2 downto 0)) return std_logic_vector is
    variable eq, lt : boolean;
    variable r : word;
    variable flags : std_logic_vector(4 downto 0);
  begin
    r := ZERO32;
    flags := "00000";
    if is_nan(a) or is_nan(b) then
      if f3 /= "010" or is_snan(a) or is_snan(b) then
        flags := "10000";
      end if;
      return flags & r;
    end if;
    eq := (a = b) or (is_zero(a) and is_zero(b));
    if is_zero(a) and is_zero(b) then
      lt := false;
    elsif a(31) /= b(31) then
      lt := a(31) = '1';
    elsif a(31) = '0' then
      lt := unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
    else
      lt := unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
    end if;
    case f3 is
      when "010" =>
        if eq then
          r(0) := '1';
        end if;
      when "001" =>
        if lt then
          r(0) := '1';
        end if;
      when others =>
        if lt or eq then
          r(0) := '1';
        end if;
    end case;
    return flags & r;
  end function;

  function fp_minmax(a : word; b : word; is_max : std_logic) return std_logic_vector is
    variable lt : boolean;
    variable flags : std_logic_vector(4 downto 0);
  begin
    flags := "00000";
    if is_snan(a) or is_snan(b) then
      flags := "10000";
    end if;
    if is_nan(a) and is_nan(b) then
      return flags & QNAN;
    end if;
    if is_nan(a) then
      return flags & b;
    end if;
    if is_nan(b) then
      return flags & a;
    end if;
    if a(31) /= b(31) then
      lt := a(31) = '1';
    elsif a(31) = '0' then
      lt := unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
    else
      lt := unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
    end if;
    if (lt and is_max = '0') or ((not lt) and is_max = '1') then
      return flags & a;
    end if;
    return flags & b;
  end function;

  function fp_class(x : word) return word is
    variable r : word;
  begin
    r := ZERO32;
    if x(30 downto 23) = "11111111" then
      if x(22 downto 0) = ZERO23 then
        if x(31) = '1' then
          r(0) := '1';
        else
          r(7) := '1';
        end if;
      elsif x(22) = '1' then
        r(9) := '1';
      else
        r(8) := '1';
      end if;
    elsif x(30 downto 23) = "00000000" then
      if x(22 downto 0) = ZERO23 then
        if x(31) = '1' then
          r(3) := '1';
        else
          r(4) := '1';
        end if;
      else
        if x(31) = '1' then
          r(2) := '1';
        else
          r(5) := '1';
        end if;
      end if;
    else
      if x(31) = '1' then
        r(1) := '1';
      else
        r(6) := '1';
      end if;
    end if;
    return r;
  end function;

  ---------------------------------------------------------------------------
  -- Architectural state
  ---------------------------------------------------------------------------
  signal regs : word_array := (others => (others => '0'));
  signal fregs : word_array := (others => (others => '0'));
  signal pc : word := (others => '0');

  -- IF stage
  signal if_comp, if_ill : std_logic;
  signal if_ir, if_raw : word;

  -- IF/ID
  signal ifid_valid : std_logic := '0';
  signal ifid_pc : word := (others => '0');
  signal ifid_ir : word := NOP_INSTR;
  signal ifid_raw : word := (others => '0');
  signal ifid_comp : std_logic := '0';
  signal ifid_ill : std_logic := '0';

  -- ID stage
  signal id_s1, id_s2, id_s3, id_dst : std_logic_vector(5 downto 0);
  signal id_wen, id_ill : std_logic;
  signal id_imm, id_a, id_b, id_c : word;
  signal stall_id : std_logic;

  -- ID/EX
  signal idex_valid : std_logic := '0';
  signal idex_pc : word := (others => '0');
  signal idex_ir : word := NOP_INSTR;
  signal idex_raw : word := (others => '0');
  signal idex_comp : std_logic := '0';
  signal idex_ill : std_logic := '0';
  signal idex_imm, idex_a, idex_b, idex_c : word := (others => '0');
  signal idex_s1, idex_s2, idex_s3, idex_dst : std_logic_vector(5 downto 0) := (others => '0');
  signal idex_wen : std_logic := '0';

  -- EX stage
  signal fa, fb, fc : word;
  signal mul_res, div_res : word;
  signal fpu_res : std_logic_vector(36 downto 0);
  signal ex_res, ex_tval, ex_target, ex_cause, ex_csr_wdata : word;
  signal ex_trap, ex_redirect, ex_mret, ex_iter, ex_csr_we, ex_load, ex_store : std_logic;
  signal ex_flags : std_logic_vector(4 downto 0);
  signal stall_ex : std_logic;

  -- Iterative unit (integer divide, fdiv, fsqrt)
  signal it_busy : std_logic := '0';
  signal it_done : std_logic := '0';
  signal it_cnt : integer range 0 to 63 := 0;
  signal it_q : unsigned(31 downto 0) := (others => '0');
  signal it_d : unsigned(31 downto 0) := (others => '0');
  signal it_rem : unsigned(33 downto 0) := (others => '0');
  signal it_rad : unsigned(51 downto 0) := (others => '0');

  -- EX/MEM
  signal exmem_res, exmem_wdata : word := (others => '0');
  signal exmem_load, exmem_store, exmem_wen : std_logic := '0';
  signal exmem_f3 : std_logic_vector(2 downto 0) := "010";
  signal exmem_dst : std_logic_vector(5 downto 0) := (others => '0');

  -- MEM stage
  signal mem_res : word;

  -- MEM/WB
  signal memwb_res : word := (others => '0');
  signal memwb_dst : std_logic_vector(5 downto 0) := (others => '0');
  signal memwb_wen : std_logic := '0';

  -- CSRs
  signal mstatus_mie, mstatus_mpie : std_logic := '0';
  signal mstatus_fs : std_logic_vector(1 downto 0) := "01";
  signal fflags : std_logic_vector(4 downto 0) := (others => '0');
  signal frm : std_logic_vector(2 downto 0) := (others => '0');
  signal mtvec, mepc, mcause, mtval, mscratch, mie : word := (others => '0');
  signal mcycle, minstret : unsigned(63 downto 0) := (others => '0');

begin

  ---------------------------------------------------------------------------
  -- IF stage
  ---------------------------------------------------------------------------
  instr_addr <= pc;
  if_comp <= '1' when instr_data(1 downto 0) /= "11" else '0';

  if_comb : process(all)
    variable e : std_logic_vector(32 downto 0);
  begin
    if instr_data(1 downto 0) /= "11" then
      e := expand_c(instr_data(15 downto 0));
      if_ir <= e(31 downto 0);
      if_ill <= e(32);
      if_raw <= x"0000" & instr_data(15 downto 0);
    else
      if_ir <= instr_data;
      if_ill <= '0';
      if_raw <= instr_data;
    end if;
  end process;

  ---------------------------------------------------------------------------
  -- ID stage: decode
  ---------------------------------------------------------------------------
  id_comb : process(all)
    variable ir : word;
    variable op : std_logic_vector(6 downto 0);
    variable f3 : std_logic_vector(2 downto 0);
    variable f7 : std_logic_vector(6 downto 0);
    variable rs1, rs2, rd : std_logic_vector(4 downto 0);
    variable ill, wr : std_logic;
    variable s1, s2, s3, dst : std_logic_vector(5 downto 0);
    variable imm : word;
    variable ts : std_logic_vector(11 downto 0);
    variable tb : std_logic_vector(12 downto 0);
    variable tj : std_logic_vector(20 downto 0);
    variable imm_s : word;
  begin
    ir := ifid_ir;
    op := ir(6 downto 0);
    f3 := ir(14 downto 12);
    f7 := ir(31 downto 25);
    rs1 := ir(19 downto 15);
    rs2 := ir(24 downto 20);
    rd := ir(11 downto 7);
    s1 := (others => '0');
    s2 := (others => '0');
    s3 := (others => '0');
    dst := (others => '0');
    wr := '0';
    ill := '0';
    imm := std_logic_vector(resize(signed(ir(31 downto 20)), 32));
    ts := ir(31 downto 25) & ir(11 downto 7);
    imm_s := std_logic_vector(resize(signed(ts), 32));
    tb := ir(31) & ir(7) & ir(30 downto 25) & ir(11 downto 8) & '0';
    tj := ir(31) & ir(19 downto 12) & ir(20) & ir(30 downto 21) & '0';

    case op is
      when "0110111" | "0010111" =>
        imm := ir(31 downto 12) & x"000";
        dst := '0' & rd;
        wr := '1';
      when "1101111" =>
        imm := std_logic_vector(resize(signed(tj), 32));
        dst := '0' & rd;
        wr := '1';
      when "1100111" =>
        if f3 /= "000" then
          ill := '1';
        end if;
        s1 := '0' & rs1;
        dst := '0' & rd;
        wr := '1';
      when "1100011" =>
        imm := std_logic_vector(resize(signed(tb), 32));
        s1 := '0' & rs1;
        s2 := '0' & rs2;
        if f3 = "010" or f3 = "011" then
          ill := '1';
        end if;
      when "0000011" =>
        s1 := '0' & rs1;
        dst := '0' & rd;
        wr := '1';
        if f3 = "011" or f3 = "110" or f3 = "111" then
          ill := '1';
        end if;
      when "0100011" =>
        imm := imm_s;
        s1 := '0' & rs1;
        s2 := '0' & rs2;
        if f3 /= "000" and f3 /= "001" and f3 /= "010" then
          ill := '1';
        end if;
      when "0010011" =>
        s1 := '0' & rs1;
        dst := '0' & rd;
        wr := '1';
        if f3 = "001" then
          case f7 is
            when "0000000" | "0100100" | "0110100" | "0010100" => null;
            when "0110000" =>
              if rs2 /= "00000" and rs2 /= "00001" and rs2 /= "00010" and rs2 /= "00100" and rs2 /= "00101" then
                ill := '1';
              end if;
            when others => ill := '1';
          end case;
        elsif f3 = "101" then
          case f7 is
            when "0000000" | "0100000" | "0110000" | "0100100" => null;
            when "0010100" =>
              if rs2 /= "00111" then
                ill := '1';
              end if;
            when "0110100" =>
              if rs2 /= "11000" then
                ill := '1';
              end if;
            when others => ill := '1';
          end case;
        end if;
      when "0110011" =>
        s1 := '0' & rs1;
        s2 := '0' & rs2;
        dst := '0' & rd;
        wr := '1';
        case f7 is
          when "0000000" | "0000001" => null;
          when "0100000" =>
            if f3 = "001" or f3 = "010" or f3 = "011" then
              ill := '1';
            end if;
          when "0010000" =>
            if f3 /= "010" and f3 /= "100" and f3 /= "110" then
              ill := '1';
            end if;
          when "0000101" =>
            if f3(2) = '0' then
              ill := '1';
            end if;
          when "0000100" =>
            if f3 /= "100" or rs2 /= "00000" then
              ill := '1';
            end if;
          when "0110000" | "0100100" =>
            if f3 /= "001" and f3 /= "101" then
              ill := '1';
            end if;
          when "0110100" | "0010100" =>
            if f3 /= "001" then
              ill := '1';
            end if;
          when "0000111" =>
            if f3 /= "101" and f3 /= "111" then
              ill := '1';
            end if;
          when others => ill := '1';
        end case;
      when "0001111" =>
        if f3 /= "000" then
          ill := '1';
        end if;
      when "1110011" =>
        if f3 = "000" then
          if ir /= x"00000073" and ir /= x"00100073" and ir /= x"30200073" and ir /= x"10500073" then
            ill := '1';
          end if;
        elsif f3 = "100" then
          ill := '1';
        else
          dst := '0' & rd;
          wr := '1';
          if f3(2) = '0' then
            s1 := '0' & rs1;
          end if;
        end if;
      when "0000111" =>
        if f3 /= "010" then
          ill := '1';
        end if;
        s1 := '0' & rs1;
        dst := '1' & rd;
        wr := '1';
      when "0100111" =>
        imm := imm_s;
        if f3 /= "010" then
          ill := '1';
        end if;
        s1 := '0' & rs1;
        s2 := '1' & rs2;
      when "1000011" | "1000111" | "1001011" | "1001111" =>
        if ir(26 downto 25) /= "00" then
          ill := '1';
        end if;
        s1 := '1' & rs1;
        s2 := '1' & rs2;
        s3 := '1' & ir(31 downto 27);
        dst := '1' & rd;
        wr := '1';
      when "1010011" =>
        dst := '1' & rd;
        wr := '1';
        s1 := '1' & rs1;
        case f7 is
          when "0000000" | "0000100" | "0001000" | "0001100" =>
            s2 := '1' & rs2;
          when "0101100" =>
            if rs2 /= "00000" then
              ill := '1';
            end if;
          when "0010000" =>
            s2 := '1' & rs2;
            if f3 /= "000" and f3 /= "001" and f3 /= "010" then
              ill := '1';
            end if;
          when "0010100" =>
            s2 := '1' & rs2;
            if f3 /= "000" and f3 /= "001" then
              ill := '1';
            end if;
          when "1010000" =>
            s2 := '1' & rs2;
            dst := '0' & rd;
            if f3 /= "000" and f3 /= "001" and f3 /= "010" then
              ill := '1';
            end if;
          when "1100000" =>
            dst := '0' & rd;
            if rs2(4 downto 1) /= "0000" then
              ill := '1';
            end if;
          when "1101000" =>
            s1 := '0' & rs1;
            if rs2(4 downto 1) /= "0000" then
              ill := '1';
            end if;
          when "1110000" =>
            dst := '0' & rd;
            if rs2 /= "00000" or (f3 /= "000" and f3 /= "001") then
              ill := '1';
            end if;
          when "1111000" =>
            s1 := '0' & rs1;
            if rs2 /= "00000" or f3 /= "000" then
              ill := '1';
            end if;
          when others => ill := '1';
        end case;
      when others =>
        ill := '1';
    end case;

    if ifid_ill = '1' then
      ill := '1';
    end if;
    if dst = "000000" or ill = '1' or ifid_valid = '0' then
      wr := '0';
    end if;
    if ill = '1' or ifid_valid = '0' then
      s1 := (others => '0');
      s2 := (others => '0');
      s3 := (others => '0');
    end if;

    id_s1 <= s1;
    id_s2 <= s2;
    id_s3 <= s3;
    id_dst <= dst;
    id_wen <= wr;
    id_ill <= ill;
    id_imm <= imm;
  end process;

  -- Register file read with WB->ID bypass (unified 6-bit id, bit 5 = FP bank)
  id_a <= ZERO32 when id_s1 = "000000" else
          memwb_res when (memwb_wen = '1' and memwb_dst = id_s1) else
          fregs(to_integer(unsigned(id_s1(4 downto 0)))) when id_s1(5) = '1' else
          regs(to_integer(unsigned(id_s1(4 downto 0))));
  id_b <= ZERO32 when id_s2 = "000000" else
          memwb_res when (memwb_wen = '1' and memwb_dst = id_s2) else
          fregs(to_integer(unsigned(id_s2(4 downto 0)))) when id_s2(5) = '1' else
          regs(to_integer(unsigned(id_s2(4 downto 0))));
  id_c <= ZERO32 when id_s3 = "000000" else
          memwb_res when (memwb_wen = '1' and memwb_dst = id_s3) else
          fregs(to_integer(unsigned(id_s3(4 downto 0)))) when id_s3(5) = '1' else
          regs(to_integer(unsigned(id_s3(4 downto 0))));

  -- Load-use hazard (integer and FP loads)
  stall_id <= '1' when (ifid_valid = '1' and idex_wen = '1' and
                        idex_ir(6 downto 3) = "0000" and idex_ir(1 downto 0) = "11" and
                        (idex_dst = id_s1 or idex_dst = id_s2 or idex_dst = id_s3)) else '0';

  ---------------------------------------------------------------------------
  -- EX stage: forwarding
  ---------------------------------------------------------------------------
  fa <= exmem_res when (exmem_wen = '1' and exmem_dst = idex_s1) else
        memwb_res when (memwb_wen = '1' and memwb_dst = idex_s1) else
        idex_a;
  fb <= exmem_res when (exmem_wen = '1' and exmem_dst = idex_s2) else
        memwb_res when (memwb_wen = '1' and memwb_dst = idex_s2) else
        idex_b;
  fc <= exmem_res when (exmem_wen = '1' and exmem_dst = idex_s3) else
        memwb_res when (memwb_wen = '1' and memwb_dst = idex_s3) else
        idex_c;

  -- Multiplier
  mul_comb : process(all)
    variable a33, b33 : signed(32 downto 0);
    variable p : signed(65 downto 0);
  begin
    mul_res <= ZERO32;
    if idex_ir(6 downto 0) = "0110011" and idex_ir(31 downto 25) = "0000001" and idex_ir(14) = '0' then
      if idex_ir(13 downto 12) = "11" then
        a33 := signed(resize(unsigned(fa), 33));
      else
        a33 := resize(signed(fa), 33);
      end if;
      if idex_ir(13 downto 12) = "01" then
        b33 := resize(signed(fb), 33);
      else
        b33 := signed(resize(unsigned(fb), 33));
      end if;
      p := a33 * b33;
      if idex_ir(13 downto 12) = "00" then
        mul_res <= std_logic_vector(p(31 downto 0));
      else
        mul_res <= std_logic_vector(p(63 downto 32));
      end if;
    end if;
  end process;

  -- Integer divide result fix-up (iterative unit provides |q| and |r|)
  div_comb : process(all)
    variable q, r : unsigned(31 downto 0);
  begin
    q := it_q;
    r := it_rem(31 downto 0);
    if fb = ZERO32 then
      q := (others => '1');
      r := unsigned(fa);
    elsif idex_ir(12) = '0' then
      if (fa(31) xor fb(31)) = '1' then
        q := 0 - q;
      end if;
      if fa(31) = '1' then
        r := 0 - r;
      end if;
    end if;
    if idex_ir(13) = '0' then
      div_res <= std_logic_vector(q);
    else
      div_res <= std_logic_vector(r);
    end if;
  end process;

  -- Floating point unit (combinational part)
  fpu_comb : process(all)
    variable op : std_logic_vector(6 downto 0);
    variable f3, rm : std_logic_vector(2 downto 0);
    variable f7 : std_logic_vector(6 downto 0);
    variable r : std_logic_vector(36 downto 0);
    variable remnz : std_logic;
  begin
    op := idex_ir(6 downto 0);
    f3 := idex_ir(14 downto 12);
    f7 := idex_ir(31 downto 25);
    r := (others => '0');
    if f3 = "111" then
      rm := frm;
    else
      rm := f3;
    end if;
    if it_rem /= 0 then
      remnz := '1';
    else
      remnz := '0';
    end if;
    if idex_valid = '1' then
      if op(6 downto 4) = "100" and op(1 downto 0) = "11" then
        r := fp_fma(fa, fb, fc, op(3), op(3) xor op(2), rm);
      elsif op = "1010011" then
        case f7 is
          when "0000000" => r := fp_fma(fa, FP_ONE, fb, '0', '0', rm);
          when "0000100" => r := fp_fma(fa, FP_ONE, fb, '0', '1', rm);
          when "0001000" => r := fp_fma(fa, fb, (fa(31) xor fb(31)) & ZERO31, '0', '0', rm);
          when "0001100" => r := fp_div_fin(fa, fb, it_q(27 downto 0), remnz, rm);
          when "0101100" => r := fp_sqrt_fin(fa, it_q(25 downto 0), remnz, rm);
          when "0010000" =>
            r(30 downto 0) := fa(30 downto 0);
            case f3 is
              when "000" => r(31) := fb(31);
              when "001" => r(31) := not fb(31);
              when others => r(31) := fa(31) xor fb(31);
            end case;
          when "0010100" => r := fp_minmax(fa, fb, f3(0));
          when "1010000" => r := fp_cmp(fa, fb, f3);
          when "1100000" => r := fp_f2i(fa, idex_ir(20), rm);
          when "1101000" => r := fp_i2f(fa, idex_ir(20), rm);
          when "1110000" =>
            if f3(0) = '0' then
              r(31 downto 0) := fa;
            else
              r(31 downto 0) := fp_class(fa);
            end if;
          when "1111000" => r(31 downto 0) := fa;
          when others => null;
        end case;
      end if;
    end if;
    fpu_res <= r;
  end process;

  ---------------------------------------------------------------------------
  -- EX stage: execute, CSR read, trap detection (commit point)
  ---------------------------------------------------------------------------
  ex_comb : process(all)
    variable op : std_logic_vector(6 downto 0);
    variable f3, rm : std_logic_vector(2 downto 0);
    variable f7 : std_logic_vector(6 downto 0);
    variable res, tval, target, addr, link, pcimm, csr_old, csr_src, csr_new, cause : word;
    variable trap, illegal, redirect, mret, iter, csr_we, is_ld, is_st : std_logic;
    variable ecall, ebreak, mis, taken, wr_csr, fp_ok, rm_bad : std_logic;
    variable flags : std_logic_vector(4 downto 0);
    variable csr_a : std_logic_vector(11 downto 0);
  begin
    op := idex_ir(6 downto 0);
    f3 := idex_ir(14 downto 12);
    f7 := idex_ir(31 downto 25);
    res := ZERO32;
    tval := ZERO32;
    cause := ZERO32;
    trap := '0';
    illegal := idex_ill;
    redirect := '0';
    mret := '0';
    iter := '0';
    csr_we := '0';
    is_ld := '0';
    is_st := '0';
    ecall := '0';
    ebreak := '0';
    mis := '0';
    taken := '0';
    flags := "00000";
    csr_new := ZERO32;
    addr := std_logic_vector(unsigned(fa) + unsigned(idex_imm));
    pcimm := std_logic_vector(unsigned(idex_pc) + unsigned(idex_imm));
    if idex_comp = '1' then
      link := std_logic_vector(unsigned(idex_pc) + 2);
    else
      link := std_logic_vector(unsigned(idex_pc) + 4);
    end if;
    target := pcimm;
    if mstatus_fs /= "00" then
      fp_ok := '1';
    else
      fp_ok := '0';
    end if;
    if f3 = "111" then
      rm := frm;
    else
      rm := f3;
    end if;
    if rm = "101" or rm = "110" or rm = "111" then
      rm_bad := '1';
    else
      rm_bad := '0';
    end if;

    if idex_ill = '0' and idex_valid = '1' then
      case op is
        when "0110111" =>
          res := idex_imm;
        when "0010111" =>
          res := pcimm;
        when "1101111" =>
          res := link;
          redirect := '1';
        when "1100111" =>
          res := link;
          redirect := '1';
          target := addr(31 downto 1) & '0';
        when "1100011" =>
          case f3 is
            when "000" =>
              if fa = fb then taken := '1'; end if;
            when "001" =>
              if fa /= fb then taken := '1'; end if;
            when "100" =>
              if signed(fa) < signed(fb) then taken := '1'; end if;
            when "101" =>
              if signed(fa) >= signed(fb) then taken := '1'; end if;
            when "110" =>
              if unsigned(fa) < unsigned(fb) then taken := '1'; end if;
            when others =>
              if unsigned(fa) >= unsigned(fb) then taken := '1'; end if;
          end case;
          redirect := taken;
        when "0000011" | "0000111" | "0100011" | "0100111" =>
          res := addr;
          if op(5) = '0' then
            is_ld := '1';
          else
            is_st := '1';
          end if;
          if op(2) = '1' and fp_ok = '0' then
            illegal := '1';
          end if;
          if (f3(1 downto 0) = "01" and addr(0) = '1') or
             (f3(1 downto 0) = "10" and addr(1 downto 0) /= "00") then
            mis := '1';
          end if;
        when "0010011" =>
          res := alu(idex_ir, fa, idex_imm);
        when "0110011" =>
          if f7 = "0000001" then
            if f3(2) = '0' then
              res := mul_res;
            else
              res := div_res;
              iter := '1';
            end if;
          else
            res := alu(idex_ir, fa, fb);
          end if;
        when "0001111" =>
          null;
        when "1110011" =>
          if f3 = "000" then
            if idex_ir(31 downto 20) = x"000" then
              ecall := '1';
            elsif idex_ir(31 downto 20) = x"001" then
              ebreak := '1';
            elsif idex_ir(31 downto 20) = x"302" then
              mret := '1';
            end if;
          else
            csr_a := idex_ir(31 downto 20);
            csr_src := ZERO32;
            if f3(2) = '1' then
              csr_src(4 downto 0) := idex_ir(19 downto 15);
            else
              csr_src := fa;
            end if;
            if f3(1 downto 0) = "01" or idex_ir(19 downto 15) /= "00000" then
              wr_csr := '1';
            else
              wr_csr := '0';
            end if;
            csr_old := ZERO32;
            case csr_a is
              when x"001" =>
                csr_old(4 downto 0) := fflags;
                if fp_ok = '0' then illegal := '1'; end if;
              when x"002" =>
                csr_old(2 downto 0) := frm;
                if fp_ok = '0' then illegal := '1'; end if;
              when x"003" =>
                csr_old(7 downto 0) := frm & fflags;
                if fp_ok = '0' then illegal := '1'; end if;
              when x"300" =>
                csr_old(3) := mstatus_mie;
                csr_old(7) := mstatus_mpie;
                csr_old(12 downto 11) := "11";
                csr_old(14 downto 13) := mstatus_fs;
                if mstatus_fs = "11" then
                  csr_old(31) := '1';
                end if;
              when x"301" => csr_old := MISA_VAL;
              when x"304" => csr_old := mie;
              when x"305" => csr_old := mtvec;
              when x"310" | x"344" | x"F11" | x"F12" | x"F13" | x"F14" | x"F15" => null;
              when x"340" => csr_old := mscratch;
              when x"341" => csr_old := mepc;
              when x"342" => csr_old := mcause;
              when x"343" => csr_old := mtval;
              when x"B00" | x"C00" => csr_old := std_logic_vector(mcycle(31 downto 0));
              when x"B80" | x"C80" => csr_old := std_logic_vector(mcycle(63 downto 32));
              when x"B02" | x"C02" => csr_old := std_logic_vector(minstret(31 downto 0));
              when x"B82" | x"C82" => csr_old := std_logic_vector(minstret(63 downto 32));
              when others => illegal := '1';
            end case;
            if wr_csr = '1' and csr_a(11 downto 10) = "11" then
              illegal := '1';
            end if;
            case f3(1 downto 0) is
              when "01" => csr_new := csr_src;
              when "10" => csr_new := csr_old or csr_src;
              when others => csr_new := csr_old and not csr_src;
            end case;
            res := csr_old;
            csr_we := wr_csr;
          end if;
        when "1000011" | "1000111" | "1001011" | "1001111" =>
          if fp_ok = '0' or rm_bad = '1' then
            illegal := '1';
          end if;
          res := fpu_res(31 downto 0);
          flags := fpu_res(36 downto 32);
        when "1010011" =>
          if fp_ok = '0' then
            illegal := '1';
          else
            case f7 is
              when "0000000" | "0000100" | "0001000" | "1100000" | "1101000" =>
                if rm_bad = '1' then
                  illegal := '1';
                end if;
              when "0001100" | "0101100" =>
                if rm_bad = '1' then
                  illegal := '1';
                else
                  iter := '1';
                end if;
              when others => null;
            end case;
          end if;
          res := fpu_res(31 downto 0);
          flags := fpu_res(36 downto 32);
        when others =>
          illegal := '1';
      end case;
    end if;

    if idex_valid = '1' then
      if illegal = '1' then
        trap := '1';
        cause := x"00000002";
        tval := idex_raw;
      elsif ecall = '1' then
        trap := '1';
        cause := x"0000000B";
      elsif ebreak = '1' then
        trap := '1';
        cause := x"00000003";
        tval := idex_pc;
      elsif mis = '1' then
        trap := '1';
        tval := addr;
        if is_ld = '1' then
          cause := x"00000004";
        else
          cause := x"00000006";
        end if;
      end if;
    end if;

    if trap = '1' then
      redirect := '1';
      target := mtvec(31 downto 2) & "00";
      iter := '0';
      csr_we := '0';
      flags := "00000";
      mret := '0';
      is_ld := '0';
      is_st := '0';
    elsif mret = '1' then
      redirect := '1';
      target := mepc;
    end if;

    ex_res <= res;
    ex_trap <= trap;
    ex_cause <= cause;
    ex_tval <= tval;
    ex_redirect <= redirect;
    ex_target <= target;
    ex_mret <= mret;
    ex_iter <= iter;
    ex_csr_we <= csr_we;
    ex_csr_wdata <= csr_new;
    ex_flags <= flags;
    ex_load <= is_ld;
    ex_store <= is_st;
  end process;

  stall_ex <= ex_iter and not it_done;

  ---------------------------------------------------------------------------
  -- MEM stage
  ---------------------------------------------------------------------------
  data_addr <= exmem_res when (exmem_load = '1' or exmem_store = '1') else ZERO32;
  data_write <= exmem_store and not rst;
  data_width <= exmem_f3(1 downto 0) when (exmem_load = '1' or exmem_store = '1') else "10";
  data_write_data <= exmem_wdata;

  mem_comb : process(all)
    variable sh : unsigned(31 downto 0);
    variable ld : word;
  begin
    sh := shift_right(unsigned(data_read_data), 8 * to_integer(unsigned(exmem_res(1 downto 0))));
    case exmem_f3 is
      when "000" => ld := std_logic_vector(resize(signed(sh(7 downto 0)), 32));
      when "001" => ld := std_logic_vector(resize(signed(sh(15 downto 0)), 32));
      when "100" => ld := std_logic_vector(resize(sh(7 downto 0), 32));
      when "101" => ld := std_logic_vector(resize(sh(15 downto 0), 32));
      when others => ld := std_logic_vector(sh);
    end case;
    if exmem_load = '1' then
      mem_res <= ld;
    else
      mem_res <= exmem_res;
    end if;
  end process;

  ---------------------------------------------------------------------------
  -- Sequential state: pipeline registers, register files, CSRs, iterative unit
  ---------------------------------------------------------------------------
  seq : process(clk, rst)
    variable vma, vmb : unsigned(23 downto 0);
    variable vea, veb : integer;
    variable vr, vt, vd : unsigned(33 downto 0);
    variable vq : unsigned(31 downto 0);
    variable csr_a : std_logic_vector(11 downto 0);
  begin
    if rst = '1' then
      pc <= (others => '0');
      regs <= (others => (others => '0'));
      fregs <= (others => (others => '0'));
      ifid_valid <= '0';
      ifid_pc <= (others => '0');
      ifid_ir <= NOP_INSTR;
      ifid_raw <= (others => '0');
      ifid_comp <= '0';
      ifid_ill <= '0';
      idex_valid <= '0';
      idex_pc <= (others => '0');
      idex_ir <= NOP_INSTR;
      idex_raw <= (others => '0');
      idex_comp <= '0';
      idex_ill <= '0';
      idex_imm <= (others => '0');
      idex_a <= (others => '0');
      idex_b <= (others => '0');
      idex_c <= (others => '0');
      idex_s1 <= (others => '0');
      idex_s2 <= (others => '0');
      idex_s3 <= (others => '0');
      idex_dst <= (others => '0');
      idex_wen <= '0';
      exmem_res <= (others => '0');
      exmem_wdata <= (others => '0');
      exmem_load <= '0';
      exmem_store <= '0';
      exmem_wen <= '0';
      exmem_f3 <= "010";
      exmem_dst <= (others => '0');
      memwb_res <= (others => '0');
      memwb_dst <= (others => '0');
      memwb_wen <= '0';
      it_busy <= '0';
      it_done <= '0';
      it_cnt <= 0;
      it_q <= (others => '0');
      it_d <= (others => '0');
      it_rem <= (others => '0');
      it_rad <= (others => '0');
      mstatus_mie <= '0';
      mstatus_mpie <= '0';
      mstatus_fs <= "01";
      fflags <= (others => '0');
      frm <= (others => '0');
      mtvec <= (others => '0');
      mepc <= (others => '0');
      mcause <= (others => '0');
      mtval <= (others => '0');
      mscratch <= (others => '0');
      mie <= (others => '0');
      mcycle <= (others => '0');
      minstret <= (others => '0');
    elsif rising_edge(clk) then
      mcycle <= mcycle + 1;

      -- WB: register file write
      if memwb_wen = '1' then
        if memwb_dst(5) = '1' then
          fregs(to_integer(unsigned(memwb_dst(4 downto 0)))) <= memwb_res;
        else
          regs(to_integer(unsigned(memwb_dst(4 downto 0)))) <= memwb_res;
        end if;
      end if;

      -- MEM/WB
      memwb_wen <= exmem_wen;
      memwb_dst <= exmem_dst;
      memwb_res <= mem_res;

      -- EX/MEM and architectural commit
      if stall_ex = '1' then
        exmem_wen <= '0';
        exmem_load <= '0';
        exmem_store <= '0';
      else
        exmem_res <= ex_res;
        exmem_wdata <= fb;
        exmem_load <= ex_load;
        exmem_store <= ex_store;
        exmem_f3 <= idex_ir(14 downto 12);
        exmem_dst <= idex_dst;
        exmem_wen <= idex_wen and not ex_trap;
        it_done <= '0';
        if idex_valid = '1' then
          if ex_trap = '1' then
            mepc <= idex_pc(31 downto 1) & '0';
            mcause <= ex_cause;
            mtval <= ex_tval;
            mstatus_mpie <= mstatus_mie;
            mstatus_mie <= '0';
          else
            minstret <= minstret + 1;
            if ex_mret = '1' then
              mstatus_mie <= mstatus_mpie;
              mstatus_mpie <= '1';
            end if;
            fflags <= fflags or ex_flags;
            if (idex_wen = '1' and idex_dst(5) = '1') or ((ex_flags and not fflags) /= "00000") then
              mstatus_fs <= "11";
            end if;
            if ex_csr_we = '1' then
              csr_a := idex_ir(31 downto 20);
              case csr_a is
                when x"001" =>
                  fflags <= ex_csr_wdata(4 downto 0);
                  mstatus_fs <= "11";
                when x"002" =>
                  frm <= ex_csr_wdata(2 downto 0);
                  mstatus_fs <= "11";
                when x"003" =>
                  frm <= ex_csr_wdata(7 downto 5);
                  fflags <= ex_csr_wdata(4 downto 0);
                  mstatus_fs <= "11";
                when x"300" =>
                  mstatus_mie <= ex_csr_wdata(3);
                  mstatus_mpie <= ex_csr_wdata(7);
                  mstatus_fs <= ex_csr_wdata(14 downto 13);
                when x"304" => mie <= ex_csr_wdata and x"00000888";
                when x"305" => mtvec <= ex_csr_wdata(31 downto 2) & '0' & ex_csr_wdata(0);
                when x"340" => mscratch <= ex_csr_wdata;
                when x"341" => mepc <= ex_csr_wdata(31 downto 1) & '0';
                when x"342" => mcause <= ex_csr_wdata;
                when x"343" => mtval <= ex_csr_wdata;
                when x"B00" => mcycle(31 downto 0) <= unsigned(ex_csr_wdata);
                when x"B80" => mcycle(63 downto 32) <= unsigned(ex_csr_wdata);
                when x"B02" => minstret(31 downto 0) <= unsigned(ex_csr_wdata);
                when x"B82" => minstret(63 downto 32) <= unsigned(ex_csr_wdata);
                when others => null;
              end case;
            end if;
          end if;
        end if;
      end if;

      -- Iterative unit
      if ex_iter = '1' and it_done = '0' then
        if it_busy = '0' then
          it_busy <= '1';
          if idex_ir(6) = '0' then
            -- integer divide / remainder
            if idex_ir(12) = '0' and fa(31) = '1' then
              it_q <= 0 - unsigned(fa);
            else
              it_q <= unsigned(fa);
            end if;
            if idex_ir(12) = '0' and fb(31) = '1' then
              it_d <= 0 - unsigned(fb);
            else
              it_d <= unsigned(fb);
            end if;
            it_rem <= (others => '0');
            it_cnt <= 32;
          elsif idex_ir(30) = '0' then
            -- fdiv
            unpack(fa, vma, vea);
            unpack(fb, vmb, veb);
            it_rem <= resize(vma, 34);
            it_d <= resize(vmb, 32);
            it_q <= (others => '0');
            it_cnt <= 28;
          else
            -- fsqrt
            unpack(fa, vma, vea);
            if (vea mod 2) = 0 then
              it_rad <= shift_left(resize(vma, 52), 28);
            else
              it_rad <= shift_left(resize(vma, 52), 27);
            end if;
            it_rem <= (others => '0');
            it_q <= (others => '0');
            it_cnt <= 26;
          end if;
        else
          vr := it_rem;
          vq := it_q;
          vd := resize(it_d, 34);
          if idex_ir(6) = '0' then
            vr := shift_left(vr, 1);
            vr(0) := vq(31);
            vq := shift_left(vq, 1);
            if vr >= vd then
              vr := vr - vd;
              vq(0) := '1';
            end if;
          elsif idex_ir(30) = '0' then
            vq := shift_left(vq, 1);
            if vr >= vd then
              vr := vr - vd;
              vq(0) := '1';
            end if;
            vr := shift_left(vr, 1);
          else
            vr := shift_left(vr, 2);
            vr(1 downto 0) := it_rad(51 downto 50);
            it_rad <= shift_left(it_rad, 2);
            vt := shift_left(resize(vq, 34), 2);
            vt(0) := '1';
            vq := shift_left(vq, 1);
            if vr >= vt then
              vr := vr - vt;
              vq(0) := '1';
            end if;
          end if;
          it_rem <= vr;
          it_q <= vq;
          if it_cnt = 1 then
            it_busy <= '0';
            it_done <= '1';
          end if;
          if it_cnt /= 0 then
            it_cnt <= it_cnt - 1;
          end if;
        end if;
      end if;

      -- ID/EX
      if stall_ex = '1' then
        -- keep operands alive while forwarding sources drain
        idex_a <= fa;
        idex_b <= fb;
        idex_c <= fc;
      elsif ex_redirect = '1' or stall_id = '1' then
        idex_valid <= '0';
        idex_ir <= NOP_INSTR;
        idex_ill <= '0';
        idex_wen <= '0';
        idex_s1 <= (others => '0');
        idex_s2 <= (others => '0');
        idex_s3 <= (others => '0');
        idex_dst <= (others => '0');
      else
        idex_valid <= ifid_valid;
        idex_pc <= ifid_pc;
        idex_ir <= ifid_ir;
        idex_raw <= ifid_raw;
        idex_comp <= ifid_comp;
        idex_ill <= id_ill and ifid_valid;
        idex_imm <= id_imm;
        idex_a <= id_a;
        idex_b <= id_b;
        idex_c <= id_c;
        idex_s1 <= id_s1;
        idex_s2 <= id_s2;
        idex_s3 <= id_s3;
        idex_dst <= id_dst;
        idex_wen <= id_wen;
      end if;

      -- IF/ID and PC
      if stall_ex = '1' then
        null;
      elsif ex_redirect = '1' then
        pc <= ex_target;
        ifid_valid <= '0';
        ifid_ir <= NOP_INSTR;
        ifid_ill <= '0';
      elsif stall_id = '1' then
        null;
      else
        ifid_valid <= '1';
        ifid_pc <= pc;
        ifid_ir <= if_ir;
        ifid_raw <= if_raw;
        ifid_comp <= if_comp;
        ifid_ill <= if_ill;
        if if_comp = '1' then
          pc <= std_logic_vector(unsigned(pc) + 2);
        else
          pc <= std_logic_vector(unsigned(pc) + 4);
        end if;
      end if;
    end if;
  end process;

end architecture rtl;
