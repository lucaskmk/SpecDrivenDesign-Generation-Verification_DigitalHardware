import cocotb
from cocotb.triggers import Timer

# ---------------------------------------------------------------------------
# Regression module for entity `ctrl` (src/ctrl.vhd).
#
# Failure evidence under test (immutable):
#   Component test failed for entity ctrl (src/ctrl.vhd).
#   GHDL elaboration errors in the SYSTEM (opcode 1110011) / FENCE (0001111)
#   decode region: "target (variable \"rw\"/\"wbs\"/\"asrc\"/\"isel\"/\"psrc\")
#   is not a signal", "choice others must be the last alternative",
#   "duplicate others choice".
#
# The DUT therefore cannot elaborate; every test below drives only the public
# ports of `ctrl` and checks the normative twelve-element output tuple for the
# exact SYSTEM/FENCE decode paths named in the failing source region.
#
# Tuple layout used everywhere (fixed order):
#   (reg_write, wb_sel, alu_src, imm_sel, pc_src, branch_taken,
#    mem_write, mem_width, load_sel, illegal, sys_op, csr_addr)
# ---------------------------------------------------------------------------


def csr_of(instr):
    """Unconditional pass-through: csr_addr = instr[31:20]."""
    return (instr >> 20) & 0xFFF


def sc_tuple(sys_op, csr):
    """Class SC (six CSRR* forms): legal-key default tuple."""
    return (1, 3, 0, 0, 0, 0, 0, 0, 0, 0, sys_op, csr)


def ss_tuple(sys_op, csr):
    """Class SS (ECALL/EBREAK/MRET): legal-key default tuple."""
    return (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, sys_op, csr)


def fn_tuple(csr):
    """Class FN (FENCE decoded as architectural NOP)."""
    return (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 10, csr)


def no_effect_tuple(csr):
    """Normative no-effect tuple (illegal='1')."""
    return (0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, csr)


async def sample(dut, instr, rs1=0x00000000, rs2=0x00000000):
    """Drive one stimulus triple and settle the purely combinational outputs."""
    dut.instr.value = instr
    dut.rs1_data.value = rs1
    dut.rs2_data.value = rs2
    # ctrl has no clock; wait for delta settling only.
    await Timer(1, unit="ps")
    return (
        int(dut.reg_write.value),
        int(dut.wb_sel.value),
        int(dut.alu_src.value),
        int(dut.imm_sel.value),
        int(dut.pc_src.value),
        int(dut.branch_taken.value),
        int(dut.mem_write.value),
        int(dut.mem_width.value),
        int(dut.load_sel.value),
        int(dut.illegal.value),
        int(dut.sys_op.value),
        int(dut.csr_addr.value),
    )


def assert_tuple(name, instr, observed, expected):
    assert observed == expected, (
        f"{name}: instr=0x{instr:08X} expected {expected} "
        f"(reg_write,wb_sel,alu_src,imm_sel,pc_src,branch_taken,"
        f"mem_write,mem_width,load_sel,illegal,sys_op,csr_addr) "
        f"but observed {observed}"
    )


# ---------------------------------------------------------------------------
# Test for the exact failure evidence: the SYSTEM-decode region that failed
# elaboration must produce the canonical CSRRW anchor tuple.
# Anchor derivation (normative):
#   csrrw x1, mscratch(0x340), x2
#     = (0x340<<20) | (2<<15) | (001<<12) | (1<<7) | 0x73
#     = 0x340110F3
# ---------------------------------------------------------------------------
@cocotb.test()
async def test_ctrl_system_csrrw_anchor(dut):
    instr = 0x340110F3
    # Operands are irrelevant for non-branch words; use discriminating values.
    observed = await sample(dut, instr, 0xFFFFFFFF, 0x00000001)
    expected = sc_tuple(0x1, 0x340)
    assert_tuple("csrrw x1,mscratch,x2 anchor", instr, observed, expected)


# ---------------------------------------------------------------------------
# Edge case 1: CSRRS against a read-only CSR with rs1 field = x0 is LEGAL.
# The effectiveness test is on instr[19:15], not on rs1_data.
#   csrrs x3, mhartid(0xF14), x0
#     = (0xF14<<20) | (0<<15) | (010<<12) | (3<<7) | 0x73 = 0xF14021F3
# ---------------------------------------------------------------------------
@cocotb.test()
async def test_ctrl_csrrs_readonly_rs1_zero_is_legal(dut):
    instr = 0xF14021F3
    observed = await sample(dut, instr, 0x00000000, 0x00000000)
    expected = sc_tuple(0x2, 0xF14)
    assert_tuple("csrrs x3,mhartid,x0 (legal)", instr, observed, expected)


# ---------------------------------------------------------------------------
# Edge case 2: effective writes into csr[11:10]="11" are illegal.
#   a) csrrw x3, mhartid, x0 = 0xF14011F3  -> CSRRW always writes -> illegal
#   b) csrrs x3, mhartid, x5 = 0xF142A1F3  -> rs1 field != 0 -> illegal,
#      even when rs1_data = 0x00000000 (field-based, not value-based)
# Both must yield the full no-effect tuple with csr_addr still passed through.
# ---------------------------------------------------------------------------
@cocotb.test()
async def test_ctrl_csrrw_readonly_illegal(dut):
    instr_a = 0xF14011F3
    observed_a = await sample(dut, instr_a, 0x00000000, 0x00000000)
    expected_a = no_effect_tuple(0xF14)
    assert_tuple("csrrw x3,mhartid,x0 (illegal)", instr_a, observed_a, expected_a)

    instr_b = 0xF142A1F3
    observed_b = await sample(dut, instr_b, 0x00000000, 0x00000000)
    expected_b = no_effect_tuple(0xF14)
    assert_tuple("csrrs x3,mhartid,x5 with rs1_data=0 (illegal)",
                 instr_b, observed_b, expected_b)


# ---------------------------------------------------------------------------
# Edge case 3: SYSTEM funct3=000 refinement on funct12 and rd/rs1 fields.
#   ecall  = 0x00000073 -> sys_op=0111, legal
#   ebreak = 0x00100073 -> sys_op=1000, legal
#   mret   = 0x30200073 -> sys_op=1001, legal, pc_src="00"
#   mret with rd=x1 (0x302000F3) -> no-effect
#   SFENCE.VMA (0x10400073) -> no-effect
# ---------------------------------------------------------------------------
@cocotb.test()
async def test_ctrl_system_ecall_ebreak_mret(dut):
    observed = await sample(dut, 0x00000073)
    assert_tuple("ecall", 0x00000073, observed, ss_tuple(0x7, 0x000))

    observed = await sample(dut, 0x00100073)
    assert_tuple("ebreak", 0x00100073, observed, ss_tuple(0x8, 0x001))

    observed = await sample(dut, 0x30200073)
    assert_tuple("mret", 0x30200073, observed, ss_tuple(0x9, 0x302))

    # mret with rd != 00000 is no-effect.
    observed = await sample(dut, 0x302000F3)
    assert_tuple("mret rd=x1 (illegal)", 0x302000F3,
                 observed, no_effect_tuple(0x302))

    # Unassigned funct12 (SFENCE.VMA) is no-effect.
    observed = await sample(dut, 0x10400073)
    assert_tuple("sfence.vma (illegal)", 0x10400073,
                 observed, no_effect_tuple(0x104))


# ---------------------------------------------------------------------------
# Edge case 4: SYSTEM funct3=100 is unassigned -> no-effect.
#   (4<<12) | 0x73 = 0x00004073
# ---------------------------------------------------------------------------
@cocotb.test()
async def test_ctrl_system_funct3_100_illegal(dut):
    instr = 0x00004073
    observed = await sample(dut, instr)
    expected = no_effect_tuple(0x000)
    assert_tuple("system funct3=100 (illegal)", instr, observed, expected)


# ---------------------------------------------------------------------------
# Edge case 5: FENCE (opcode 0001111) with funct3=000 is an architectural NOP
# regardless of the other 25 bits; funct3=001 (FENCE.I) is no-effect.
#   fence 0,0 = 0x0000000F          -> sys_op=1010, illegal='0'
#   fence.tso/hint variants         -> same tuple, fields don't-care
#   fence.i  = 0x0000100F           -> no-effect, illegal='1'
# ---------------------------------------------------------------------------
@cocotb.test()
async def test_ctrl_fence_nop_and_fence_i(dut):
    observed = await sample(dut, 0x0000000F)
    assert_tuple("fence 0,0 (NOP)", 0x0000000F, observed, fn_tuple(0x000))

    # Non-zero pred/succ/rs1/rd fields must not change anything (I20).
    # Correct hex derivation for [31:20]=0xFFF, [19:15]=0, [11:7]=0, funct3=000:
    #   (0xFFF << 20) | 0x0000000F = 0xFFF0000F
    instr_hint = 0xFFF0000F
    observed = await sample(dut, instr_hint)
    assert_tuple("fence hint fields (NOP)", instr_hint, observed,
                 fn_tuple(0xFFF))

    # A FENCE word with non-zero rs1/rd fields and funct3=000 is still a NOP.
    #   rs1=0x01 (bits[19:15]), rd=0x01 (bits[11:7]), funct3=000, csr=0x000:
    #   (0x01 << 15) | (0x01 << 7) | 0x0000000F = 0x0000808F
    instr_tso = 0x0000808F
    observed = await sample(dut, instr_tso)
    assert_tuple("fence.tso-style (NOP)", instr_tso, observed,
                 fn_tuple(0x000))

    # FENCE.I is not part of this ISA: no-effect with illegal='1'.
    instr_fence_i = 0x0000100F
    observed = await sample(dut, instr_fence_i)
    assert_tuple("fence.i (illegal)", instr_fence_i, observed,
                 no_effect_tuple(0x000))
