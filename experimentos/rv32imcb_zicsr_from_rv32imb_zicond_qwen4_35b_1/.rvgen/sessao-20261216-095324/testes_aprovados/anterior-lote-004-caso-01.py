"""Cocotb test: TS-13 new factor — store width encoding on the public bus.

Single focal behavior: a legal store instruction (SB / SH / SW) presented at
the reset vector after asynchronous reset deassertion drives the public
``data_width`` from its ``funct3`` field.  SB selects the byte encoding, SH
the halfword encoding and SW the word encoding; the three encodings are
observed on the public ports and must be pairwise distinct.

Only declared public DUT ports are observed.  No internal selector
(``mem_width``, ``load_sel`` or any ``ctrl`` output) is inspected, no
register readback or prior architectural state is required, and
``data_width`` is never treated as constrained for a non-store instruction.
"""

import cocotb
from cocotb.triggers import Timer


# --------------------------------------------------------------------------
# Legal-source assembler for the RV32IMB_Zicond profile.
#
# The conformance directive forbids hand-encoding nonzero instruction words,
# so every instruction presented to the DUT is produced here from the
# documented RISC-V field positions.  This test only presents store forms,
# therefore only the S-type store mnemonics are accepted; any other mnemonic
# raises instead of silently emitting an opaque literal.
# --------------------------------------------------------------------------

_STORE_OPCODE = 0x23                        # S-type store opcode
_STORE_FUNCT3 = {"sb": 0x0, "sh": 0x1, "sw": 0x2}


def _reg_index(name):
    """Return the 5-bit register index for 'x0'..'x31', 'zero', or an int."""
    if isinstance(name, int):
        idx = name
    else:
        text = str(name).strip().lower()
        if text == "zero":
            idx = 0
        elif text.startswith("x"):
            idx = int(text[1:])
        else:
            raise ValueError("unsupported register specifier: %r" % (name,))
    if not 0 <= idx <= 31:
        raise ValueError("register index out of range: %r" % (name,))
    return idx


def assemble_rv32imb_zicond(mnemonic, rs1=0, rs2=0, imm=0):
    """Assemble one legal RV32IMB_Zicond instruction word.

    Only the store forms needed by this test are implemented.  The word is
    built from documented field positions (S-type: imm[11:5] | rs2 | rs1 |
    funct3 | imm[4:0] | opcode); the caller never writes a raw nonzero
    instruction literal.
    """
    mnemonic = str(mnemonic).strip().lower()
    if mnemonic not in _STORE_FUNCT3:
        raise NotImplementedError(
            "assemble_rv32imb_zicond: mnemonic %r is not supported here"
            % (mnemonic,)
        )
    funct3 = _STORE_FUNCT3[mnemonic]
    r1 = _reg_index(rs1)
    r2 = _reg_index(rs2)
    imm_hi = (imm >> 5) & 0x7F              # imm[11:5]
    imm_lo = imm & 0x1F                     # imm[4:0]
    word = (
        (imm_hi << 25)
        | (r2 << 20)
        | (r1 << 15)
        | (funct3 << 12)
        | (imm_lo << 7)
        | _STORE_OPCODE
    )
    return word & 0xFFFFFFFF


# Public data_width encodings fixed by the component contract.
_WIDTH_BYTE = 0x0                           # SB
_WIDTH_HALF = 0x1                           # SH
_WIDTH_WORD = 0x2                           # SW


@cocotb.test()
async def test_store_selects_public_data_width(dut):
    """Store class: funct3 selects the public data_width encoding.

    For each of SB, SH and SW the instruction is placed at the reset vector
    (word address 0x00000000), asynchronous reset is deasserted, and the
    public data_width is sampled within the store's cycle.  Expected:
    SB -> 0x0 (byte), SH -> 0x1 (halfword), SW -> 0x2 (word), pairwise
    distinct.  The public write control is also confirmed asserted so the
    legal store is genuinely witnessed on the bus.
    """

    cases = (
        ("SB", assemble_rv32imb_zicond("sb", rs1="x0", rs2="x0", imm=0), _WIDTH_BYTE),
        ("SH", assemble_rv32imb_zicond("sh", rs1="x0", rs2="x0", imm=0), _WIDTH_HALF),
        ("SW", assemble_rv32imb_zicond("sw", rs1="x0", rs2="x0", imm=0), _WIDTH_WORD),
    )

    observed_width = {}

    for name, word, expected_width in cases:
        # ---- independent reset / initialization for this case ------------
        # clk is held low so the store word stays presented at PC = 0x0 and
        # its combinational bus outputs can be sampled within its cycle.
        dut.clk.value = 0
        dut.rst.value = 1
        dut.data_read_data.value = 0x00000000
        dut.instr_data.value = 0x00000000       # known placeholder during reset

        # Program-word map: the legal store lives at the reset vector.
        rom = {0: word}

        # Let the asynchronous reset take effect (no clock edge required);
        # instr_addr is forced to 0x00000000.
        await Timer(10, unit="ns")

        # Answer the reset-vector fetch with the legal store word.
        fetch_addr = int(dut.instr_addr.value)
        dut.instr_data.value = rom.get(fetch_addr >> 2, 0x00000000)
        await Timer(1, unit="ns")

        # Deassert reset; execution context is PC = 0x00000000 with every
        # architectural register reading 0x00000000.
        dut.rst.value = 0
        await Timer(1, unit="ns")

        # Re-answer the fetch address and let the combinational datapath
        # settle inside the store's cycle.
        fetch_addr = int(dut.instr_addr.value)
        dut.instr_data.value = rom.get(fetch_addr >> 2, 0x00000000)
        await Timer(10, unit="ns")

        # ---- public observations -----------------------------------------
        # A legal store asserts the public write control for its whole cycle.
        write = int(dut.data_write.value)
        assert write == 1, (
            "{}: expected public data_write = 1 for a legal store at the "
            "reset vector, observed {}".format(name, write)
        )

        # The store's funct3 selects the public data_width encoding.
        width = int(dut.data_width.value)
        assert width == expected_width, (
            "{}: expected data_width = {:#x}, observed {:#x}".format(
                name, expected_width, width
            )
        )
        observed_width[name] = width

    # ---- the three encodings are pairwise distinct ------------------------
    widths = (observed_width["SB"], observed_width["SH"], observed_width["SW"])
    assert len(set(widths)) == 3, (
        "expected SB/SH/SW data_width encodings to be pairwise distinct, "
        "observed SB={:#x}, SH={:#x}, SW={:#x}".format(*widths)
    )
