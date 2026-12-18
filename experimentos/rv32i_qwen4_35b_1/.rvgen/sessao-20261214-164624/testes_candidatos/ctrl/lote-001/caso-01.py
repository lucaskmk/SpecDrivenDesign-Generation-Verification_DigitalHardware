import cocotb
from cocotb.triggers import Timer


def _defined_int(port, name):
    """Read one DUT output port and require a fully defined logic level.

    Returns the integer value of the port ('0' -> 0, '1' -> 1, vector ->
    base-2 value). If any bit carries 'U', 'X', 'Z', 'W' or 'H', the integer
    conversion cannot succeed and the test fails with an explicit message,
    so an unknown or high-impedance level can never pass silently.
    """
    raw = port.value
    try:
        return int(raw)
    except Exception as exc:
        raise AssertionError(
            f"{name} is not at a defined logic level for the defined input "
            f"word instr = 0x00000000: got {raw!r}"
        ) from exc


@cocotb.test()
async def test_undecoded_opcode_falls_back_to_safe_default_tuple(dut):
    """Safe-default decode class: an opcode outside the nine decoded opcodes.

    Focal causal behavior: an instruction word whose seven-bit opcode field is
    not one of the nine supported opcodes produces the complete, fully
    specified default tuple. The sole stimulus is the all-zero word
    0x00000000, whose opcode field 0000000 is undecoded; this is exactly the
    condition a zeroed instruction memory presents at the reset address.
    Every bit of the word is held at a defined logic level, the word is
    stable, and the nine outputs are sampled once after combinational
    settling. No second word, sequence, state or field variation is involved.

    The entity `ctrl` declares neither `clk` nor `rst`: it is purely
    combinational with zero-cycle latency, so no clock or reset is driven or
    awaited anywhere in this test.

    Expected default tuple (literal expectations, independent of any model):
      reg_write = 0     no value committed to the destination register field
      alu_src   = 0     second ALU operand taken from the register file (rs2)
      alu_op    = 0x0   ADD selector; reserved codes 0xB..0xF are never emitted
      mem_read  = 0     no load requested
      mem_write = 0     no store requested
      mem_width = 0x0   byte-width encoding used for every non-memory
                        instruction; the unreachable encoding 0x3 never appears
      branch    = 0     no conditional branch requested
      jump      = 0     no unconditional control transfer requested
      wb_sel    = 0     write-back source selects the ALU result
    """
    # Drive the single declared input to a stable, fully defined undecoded
    # word before reading anything. Opcode 0000000 is outside the nine
    # supported opcodes, so this word reaches the default decode class by
    # opcode-level discrimination alone.
    dut.instr.value = 0x00000000

    # Purely combinational component: outputs settle within the same
    # simulation time step. Wait one short delay, then sample each output
    # exactly once. Each read also witnesses that the level is defined.
    await Timer(1, unit="ns")

    reg_write = _defined_int(dut.reg_write, "reg_write")
    alu_src = _defined_int(dut.alu_src, "alu_src")
    alu_op = _defined_int(dut.alu_op, "alu_op")
    mem_read = _defined_int(dut.mem_read, "mem_read")
    mem_write = _defined_int(dut.mem_write, "mem_write")
    mem_width = _defined_int(dut.mem_width, "mem_width")
    branch = _defined_int(dut.branch, "branch")
    jump = _defined_int(dut.jump, "jump")
    wb_sel = _defined_int(dut.wb_sel, "wb_sel")

    # No register commit for the undecoded class.
    assert reg_write == 0, (
        "instr = 0x00000000 (undecoded opcode 0000000) must not request a "
        f"register write: expected reg_write = 0, observed {reg_write}"
    )

    # Second ALU operand comes from the register file, not the immediate.
    assert alu_src == 0, (
        "instr = 0x00000000 (undecoded opcode 0000000) must select the "
        "register-file ALU operand: expected alu_src = 0, observed "
        f"{alu_src}"
    )

    # ADD selector is emitted; this also excludes every reserved code
    # 0xB..0xF, which the contract forbids emitting for any input.
    assert alu_op == 0x0, (
        "instr = 0x00000000 (undecoded opcode 0000000) must emit the ADD "
        "selector and never a reserved code: expected alu_op = 0x0, observed "
        f"0x{alu_op:X}"
    )

    # No memory transaction of any width is requested.
    assert mem_read == 0, (
        "instr = 0x00000000 (undecoded opcode 0000000) must not request a "
        f"memory read: expected mem_read = 0, observed {mem_read}"
    )
    assert mem_write == 0, (
        "instr = 0x00000000 (undecoded opcode 0000000) must not request a "
        f"memory write: expected mem_write = 0, observed {mem_write}"
    )

    # Byte-width encoding is carried for every non-memory instruction; the
    # fourth encoding 0x3 is unreachable.
    assert mem_width == 0x0, (
        "instr = 0x00000000 (undecoded opcode 0000000) must carry the "
        "byte-width encoding: expected mem_width = 0x0, observed "
        f"0x{mem_width:X}"
    )

    # No control transfer of either kind is requested.
    assert branch == 0, (
        "instr = 0x00000000 (undecoded opcode 0000000) must not request a "
        f"branch: expected branch = 0, observed {branch}"
    )
    assert jump == 0, (
        "instr = 0x00000000 (undecoded opcode 0000000) must not request a "
        f"jump: expected jump = 0, observed {jump}"
    )

    # Write-back source selects the ALU result, not memory read data.
    assert wb_sel == 0, (
        "instr = 0x00000000 (undecoded opcode 0000000) must select the ALU "
        f"result for write-back: expected wb_sel = 0, observed {wb_sel}"
    )

    # Cross-signal invariants, witnessed now that an inactive tuple is
    # observed: they hold trivially for this word and document the boundary
    # between the decoded and undecoded classes.
    assert not (mem_read == 1 and mem_write == 1), (
        "mem_read and mem_write must never both be active: observed "
        f"mem_read = {mem_read}, mem_write = {mem_write}"
    )
    assert not (reg_write == 1 and mem_write == 1), (
        "reg_write and mem_write must never both be active: observed "
        f"reg_write = {reg_write}, mem_write = {mem_write}"
    )
    assert not (branch == 1 and jump == 1), (
        "branch and jump must never both be active: observed "
        f"branch = {branch}, jump = {jump}"
    )
    assert not (branch == 1 and reg_write == 1), (
        "branch and reg_write must never both be active: observed "
        f"branch = {branch}, reg_write = {reg_write}"
    )
