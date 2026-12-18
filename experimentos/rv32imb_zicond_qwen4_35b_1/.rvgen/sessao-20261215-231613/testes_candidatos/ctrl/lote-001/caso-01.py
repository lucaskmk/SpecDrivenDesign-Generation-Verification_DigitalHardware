"""ctrl component test: store-class memory-write enable.

Focal causal behavior (one factor only): for a legal store-class instruction
word (opcode 0x23, class ST), ctrl asserts mem_write='1' in the same settled
combination as the rest of the ST class defaults, with zero latency and no
dependence on the operand ports or on any prior stimulus.

ctrl is purely combinational and memoryless: it declares no clk and no rst
port, so this test drives the three declared input ports (instr, rs1_data,
rs2_data), advances one settling interval, and samples the nine declared output
ports. No clock edge, no reset sequence, no enable or strobe handling, and no
ordering of stimuli is introduced.

Newly covered by this case: only mem_write='1' for a legal store word. The
co-observed ST class defaults are compared against the golden tuple per harness
convention but are NOT claimed as new coverage, and the pre-existing load-class
witness is context only, not a support sequence for this case.
"""

import cocotb
from cocotb.triggers import Timer


def assemble_rv32imb_zicond(funct7, rs2, rs1, funct3, rd, opcode):
    """Legal-source assembler for the RV32IMB_Zicond profile.

    Builds a 32-bit instruction word from the canonical field placement:

        (funct7 << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | opcode

    For an S-type store the `rd` slot carries imm[4:0] (bits [11:7]) and the
    `rs2` slot carries the stored register; imm[11:5] (bits [31:25]) is zero
    for offset #0. Stimulus words are always built with this helper and are
    never hand-encoded as hex literals.
    """
    return (
        ((funct7 & 0x7F) << 25)
        | ((rs2 & 0x1F) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((funct3 & 0x07) << 12)
        | ((rd & 0x1F) << 7)
        | (opcode & 0x7F)
    )


@cocotb.test()
async def test_store_class_asserts_mem_write(dut):
    """A legal SW word asserts mem_write='1' together with the ST class defaults.

    Stimulus (single width row, single word, no sweep): the SW row of the
    SB/SH/SW family, funct3 = 0x2, assembled from fields as

        sw x3, 0(x2) = (0x0 << 25) | (0x3 << 20) | (0x2 << 15) | (0x2 << 12)
                       | (0x0 << 7) | 0x23

    Both operand ports are held at one fixed, non-comparing pair
    (rs1_data = 0xFFFFFFFF, rs2_data = 0x00000001). No operand sweep, no width
    sweep, no word pair and no second class are introduced.

    Golden tuple for class ST with funct3 = 0x2 (SW), per the class-default
    table and invariant I14:
        reg_write = 0x0, wb_sel = 0x0, alu_src = 0x1, imm_sel = 0x1,
        pc_src = 0x0, branch_taken = 0x0, mem_write = 0x1,
        mem_width = 0x2, load_sel = 0x0.

    Only mem_write = 0x1 is claimed as newly covered by this case.
    """
    # ---- stimulus: one legal store word, built from fields ----
    store_opcode = 0x23  # opcode 0x23, class ST
    sw_funct3 = 0x2      # SW row (the byte row is 0x0, the halfword row is 0x1)
    base_reg = 0x2       # rs1 = x2
    stored_reg = 0x3     # rs2 = x3
    offset = 0x0         # imm = #0: imm[4:0] = 0x0 in bits [11:7], imm[11:5] = 0x0 in bits [31:25]

    instr = assemble_rv32imb_zicond(
        funct7=0x0,
        rs2=stored_reg,
        rs1=base_reg,
        funct3=sw_funct3,
        rd=offset & 0x1F,
        opcode=store_opcode,
    )

    # ---- field-by-field verification against the construction formula ----
    assert (instr & 0x7F) == store_opcode, (
        "opcode field of the store stimulus: expected 0x{:02X}, observed 0x{:02X}".format(
            store_opcode, instr & 0x7F
        )
    )
    assert ((instr >> 12) & 0x07) == sw_funct3, (
        "funct3 field of the store stimulus: expected 0x{:X} (SW row), observed 0x{:X}".format(
            sw_funct3, (instr >> 12) & 0x07
        )
    )
    assert ((instr >> 15) & 0x1F) == base_reg, (
        "rs1 field of the store stimulus: expected 0x{:X}, observed 0x{:X}".format(
            base_reg, (instr >> 15) & 0x1F
        )
    )
    assert ((instr >> 20) & 0x1F) == stored_reg, (
        "rs2 field of the store stimulus: expected 0x{:X}, observed 0x{:X}".format(
            stored_reg, (instr >> 20) & 0x1F
        )
    )
    assert ((instr >> 7) & 0x1F) == 0x0, (
        "imm[4:0] field of the store stimulus: expected 0x0, observed 0x{:X}".format(
            (instr >> 7) & 0x1F
        )
    )
    assert ((instr >> 25) & 0x7F) == 0x0, (
        "imm[11:5] field of the store stimulus: expected 0x0, observed 0x{:X}".format(
            (instr >> 25) & 0x7F
        )
    )
    # Cross-check against the canonical anchor for sw x3,0(x2). The stimulus is
    # the assembled word above; this literal is only a verification constant.
    assert instr == 0x00312023, (
        "assembled store word: expected canonical anchor 0x00312023 for "
        "sw x3,0(x2), observed 0x{:08X}".format(instr)
    )

    # ---- drive every declared input port, then let the combinational logic settle ----
    dut.instr.value = instr
    dut.rs1_data.value = 0xFFFFFFFF
    dut.rs2_data.value = 0x00000001

    # ctrl is purely combinational: one settling interval, no clock, no reset.
    await Timer(1, unit="ps")

    # ---- sample the nine declared output ports ----
    observed = (
        int(dut.reg_write.value),
        int(dut.wb_sel.value),
        int(dut.alu_src.value),
        int(dut.imm_sel.value),
        int(dut.pc_src.value),
        int(dut.branch_taken.value),
        int(dut.mem_write.value),
        int(dut.mem_width.value),
        int(dut.load_sel.value),
    )

    # Focal observation: the legal store class asserts the memory-write enable.
    assert observed[6] == 0x1, (
        "mem_write for legal store sw x3,0(x2) (0x{:08X}): expected 0x1 ('1'), "
        "observed 0x{:X}".format(instr, observed[6])
    )

    # Same settled tuple: the remaining ST class defaults are co-observable here
    # but are not claimed as newly covered by this case.
    golden = (0x0, 0x0, 0x1, 0x1, 0x0, 0x0, 0x1, 0x2, 0x0)
    assert observed == golden, (
        "full control tuple for legal store sw x3,0(x2) (0x{:08X}): expected "
        "(reg_write=0x0, wb_sel=0x0, alu_src=0x1, imm_sel=0x1, pc_src=0x0, "
        "branch_taken=0x0, mem_write=0x1, mem_width=0x2, load_sel=0x0), "
        "observed (reg_write=0x{:X}, wb_sel=0x{:X}, alu_src=0x{:X}, imm_sel=0x{:X}, "
        "pc_src=0x{:X}, branch_taken=0x{:X}, mem_write=0x{:X}, mem_width=0x{:X}, "
        "load_sel=0x{:X})".format(instr, *observed)
    )
