import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


ADDI_IMMEDIATE = 0x00000055
WORD_WIDTH_CODE = 0x2


def read_resolved(handle, name, context):
    """Return the integer value of a port, requiring every bit to be 0 or 1."""
    text = str(handle.value)
    assert all(ch in "01" for ch in text), (
        f"{context}: {name} expected every bit resolved to 0 or 1, observed {text}"
    )
    return int(handle.value)


def sample_outputs(dut, context):
    """Sample all five public outputs, each one fully resolved."""
    return {
        "instr_addr": read_resolved(dut.instr_addr, "instr_addr", context),
        "data_addr": read_resolved(dut.data_addr, "data_addr", context),
        "data_write": read_resolved(dut.data_write, "data_write", context),
        "data_width": read_resolved(dut.data_width, "data_width", context),
        "data_write_data": read_resolved(
            dut.data_write_data, "data_write_data", context
        ),
    }


async def present(dut, word, context):
    """Drive an instruction word with no clock edge and sample the settled outputs."""
    dut.instr_data.value = word
    await Timer(2, unit="ns")
    return sample_outputs(dut, context)


def check_probe(outputs, word, expected_pc, expected_value, context):
    """Check the store probe outputs: register value, write strobe, address, width."""
    pc = outputs["instr_addr"]
    prefix = f"{context} (pc=0x{pc:08X}, instr_data=0x{word:08X})"
    assert outputs["data_write_data"] == expected_value, (
        f"{prefix}: data_write_data expected 0x{expected_value:08X}, "
        f"observed 0x{outputs['data_write_data']:08X}"
    )
    assert outputs["data_write"] == 1, (
        f"{prefix}: data_write expected 1, observed {outputs['data_write']}"
    )
    assert outputs["data_addr"] == 0x00000000, (
        f"{prefix}: data_addr expected 0x00000000, "
        f"observed 0x{outputs['data_addr']:08X}"
    )
    assert outputs["data_width"] == WORD_WIDTH_CODE, (
        f"{prefix}: data_width expected 0x{WORD_WIDTH_CODE:X}, "
        f"observed 0x{outputs['data_width']:X}"
    )
    assert pc == expected_pc, (
        f"{prefix}: instr_addr expected 0x{expected_pc:08X}, observed 0x{pc:08X}"
    )


def check_not_store(outputs, word, expected_pc, context):
    """Check that a non-store word keeps data_write low and leaves the PC alone."""
    pc = outputs["instr_addr"]
    prefix = f"{context} (pc=0x{pc:08X}, instr_data=0x{word:08X})"
    assert outputs["data_write"] == 0, (
        f"{prefix}: data_write expected 0, observed {outputs['data_write']}"
    )
    assert pc == expected_pc, (
        f"{prefix}: instr_addr expected 0x{expected_pc:08X}, observed 0x{pc:08X}"
    )


@cocotb.test()
async def test_addi_writes_back_immediate_to_destination_register(dut):
    """ADDI rd!=x0, x0, imm sampled at one rising edge commits imm to rd (seen via SW probe)."""
    # Address 0x0: focal ADDI. Address 0x4: store probe. Address 0x8: NOP.
    program = assemble_rv32i("addi x5, x0, 85\nsw x5, 0(x0)\naddi x0, x0, 0")
    addi_word = program[0]
    probe_word = program[4]
    nop_word = program[8]

    # Drive every input to a known value; the clock is driven by hand (no Clock started).
    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = addi_word
    dut.data_read_data.value = 0x00000000
    await Timer(2, unit="ns")

    # Asynchronous reset pulse, asserted and released while clk is stopped low.
    dut.rst.value = 1
    await Timer(2, unit="ns")
    in_reset = sample_outputs(dut, "during reset")
    assert in_reset["instr_addr"] == 0x00000000, (
        f"during reset: instr_addr expected 0x00000000, "
        f"observed 0x{in_reset['instr_addr']:08X}"
    )
    dut.rst.value = 0
    await Timer(2, unit="ns")

    # After release, with the ADDI presented at address zero and no edge yet.
    outputs = await present(dut, addi_word, "ADDI presented before the edge")
    check_not_store(outputs, addi_word, 0x00000000, "ADDI presented before the edge")

    # Probe before the edge: the destination register is still zero.
    outputs = await present(dut, probe_word, "probe before the edge")
    check_probe(outputs, probe_word, 0x00000000, 0x00000000, "probe before the edge")

    # Remove the probe and present the ADDI again, stable well before the edge.
    outputs = await present(dut, addi_word, "ADDI presented for the edge")
    check_not_store(outputs, addi_word, 0x00000000, "ADDI presented for the edge")

    # Exactly one rising edge, with the ADDI on instr_data.
    dut.clk.value = 1
    await Timer(1, unit="ns")
    after_edge = sample_outputs(dut, "after the single rising edge")
    assert after_edge["instr_addr"] == 0x00000004, (
        f"after the single rising edge (instr_data=0x{addi_word:08X}): "
        f"instr_addr expected 0x00000004, observed 0x{after_edge['instr_addr']:08X}"
    )
    assert after_edge["data_write"] == 0, (
        f"after the single rising edge (instr_data=0x{addi_word:08X}): "
        f"data_write expected 0, observed {after_edge['data_write']}"
    )

    # Return the clock low (falling edge only); no further rising edge is applied.
    await Timer(4, unit="ns")
    dut.clk.value = 0
    await Timer(2, unit="ns")
    after_fall = sample_outputs(dut, "after the falling edge")
    assert after_fall["instr_addr"] == 0x00000004, (
        f"after the falling edge (instr_data=0x{addi_word:08X}): "
        f"instr_addr expected 0x00000004, observed 0x{after_fall['instr_addr']:08X}"
    )

    # Probe after the edge: the committed immediate is visible, full 32-bit equality.
    outputs = await present(dut, probe_word, "probe after the edge")
    check_probe(
        outputs, probe_word, 0x00000004, ADDI_IMMEDIATE, "probe after the edge"
    )

    # Finish with a NOP presented: not a store, PC still four.
    outputs = await present(dut, nop_word, "NOP presented at the end")
    check_not_store(outputs, nop_word, 0x00000004, "NOP presented at the end")
