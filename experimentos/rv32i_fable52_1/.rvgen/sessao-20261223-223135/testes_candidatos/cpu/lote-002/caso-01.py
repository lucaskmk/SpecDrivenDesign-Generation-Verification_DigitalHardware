import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


MASK32 = 0xFFFFFFFF
WORD_WIDTH_CODE = 0x2
EXPECTED_STORE_ADDR = 0xFFFFFFFC  # zero base + sign-extended S offset of -4


def _resolved_int(signal, name, context):
    """Return the integer value of a signal after checking every bit is 0 or 1."""
    text = str(signal.value)
    assert all(ch in "01" for ch in text), (
        f"{context}: {name} expected every bit resolved to 0 or 1, observed '{text}'"
    )
    return int(signal.value)


def _sample_outputs(dut, context):
    """Sample all five public outputs, requiring every bit to be resolved."""
    return {
        "instr_addr": _resolved_int(dut.instr_addr, "instr_addr", context),
        "data_addr": _resolved_int(dut.data_addr, "data_addr", context),
        "data_write": _resolved_int(dut.data_write, "data_write", context),
        "data_width": _resolved_int(dut.data_width, "data_width", context),
        "data_write_data": _resolved_int(dut.data_write_data, "data_write_data", context),
    }


def _sign_extend_12(value):
    """Sign-extend a 12-bit field to a 32-bit two's-complement value."""
    value &= 0xFFF
    if value & 0x800:
        value -= 0x1000
    return value & MASK32


def _check_baseline(out, word, context):
    """Non-store baseline: PC is zero and no write is requested."""
    assert out["instr_addr"] == 0x00000000, (
        f"{context}: instr_data=0x{word:08X} instr_addr expected 0x00000000, "
        f"observed 0x{out['instr_addr']:08X}"
    )
    assert out["data_write"] == 0, (
        f"{context}: pc=0x{out['instr_addr']:08X} instr_data=0x{word:08X} "
        f"data_write expected 0x0, observed 0x{out['data_write']:X}"
    )


def _check_store(out, word, i_alternative, context):
    """Store presented under reset: data outputs follow the store combinationally."""
    pc = out["instr_addr"]
    assert pc == 0x00000000, (
        f"{context}: instr_data=0x{word:08X} instr_addr expected 0x00000000, "
        f"observed 0x{pc:08X}"
    )
    assert out["data_write"] == 1, (
        f"{context}: pc=0x{pc:08X} instr_data=0x{word:08X} "
        f"data_write expected 0x1, observed 0x{out['data_write']:X}"
    )
    assert out["data_width"] == WORD_WIDTH_CODE, (
        f"{context}: pc=0x{pc:08X} instr_data=0x{word:08X} "
        f"data_width expected 0x{WORD_WIDTH_CODE:X} (word), observed 0x{out['data_width']:X}"
    )
    assert out["data_addr"] != i_alternative, (
        f"{context}: pc=0x{pc:08X} instr_data=0x{word:08X} "
        f"data_addr expected 0x{EXPECTED_STORE_ADDR:08X} (S immediate), observed "
        f"0x{out['data_addr']:08X}, which is the I-immediate reading of the store word"
    )
    assert out["data_addr"] == EXPECTED_STORE_ADDR, (
        f"{context}: pc=0x{pc:08X} instr_data=0x{word:08X} "
        f"data_addr expected 0x{EXPECTED_STORE_ADDR:08X}, observed 0x{out['data_addr']:08X}"
    )
    assert out["data_write_data"] == 0x00000000, (
        f"{context}: pc=0x{pc:08X} instr_data=0x{word:08X} "
        f"data_write_data expected 0x00000000, observed 0x{out['data_write_data']:08X}"
    )


@cocotb.test()
async def test_store_outputs_follow_instr_data_during_reset(dut):
    """With rst held high, a word store on instr_data drives the data outputs with no edge."""
    # Each program is assembled at address 0, which is the PC forced by reset.
    nop_program = assemble_rv32i("addi x0, x0, 0")
    store_program = assemble_rv32i("sw x5, -4(x2)")

    # Drive every input to a known value; the clock is stopped low (no edge).
    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = nop_program[0]
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Assert the asynchronous reset and hold it for the whole case.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    pc = _resolved_int(dut.instr_addr, "instr_addr", "reset asserted")
    assert pc == 0x00000000, (
        f"reset asserted: instr_addr expected 0x00000000, observed 0x{pc:08X}"
    )
    nop_word = nop_program[pc]
    store_word = store_program[pc]

    # Test-side sanity: the S and I readings of the store word must differ,
    # and the S reading must be the planned negative offset.
    s_imm = _sign_extend_12(((store_word >> 25) & 0x7F) << 5 | ((store_word >> 7) & 0x1F))
    i_alternative = _sign_extend_12((store_word >> 20) & 0xFFF)
    assert s_imm == EXPECTED_STORE_ADDR, (
        f"store word 0x{store_word:08X}: S immediate expected 0x{EXPECTED_STORE_ADDR:08X}, "
        f"observed 0x{s_imm:08X}"
    )
    assert i_alternative != EXPECTED_STORE_ADDR, (
        f"store word 0x{store_word:08X}: I reading 0x{i_alternative:08X} expected to differ "
        f"from S reading 0x{EXPECTED_STORE_ADDR:08X}"
    )

    # 1) Non-store baseline.
    dut.instr_data.value = nop_word
    await Timer(1, unit="ns")
    out = _sample_outputs(dut, "NOP before store")
    _check_baseline(out, nop_word, "NOP before store")

    # 2) Present the store: outputs must follow with no rising edge.
    dut.instr_data.value = store_word
    await Timer(1, unit="ns")
    out = _sample_outputs(dut, "store presented, no edge")
    _check_store(out, store_word, i_alternative, "store presented, no edge")

    # 3) Back to the NOP: outputs follow instr_data combinationally.
    dut.instr_data.value = nop_word
    await Timer(1, unit="ns")
    out = _sample_outputs(dut, "NOP after store")
    _check_baseline(out, nop_word, "NOP after store")

    # 4) A rising edge while reset is high changes nothing: the PC stays zero
    #    and the store is still reflected on the data outputs.
    dut.instr_data.value = store_word
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    out = _sample_outputs(dut, "store after rising edge in reset")
    _check_store(out, store_word, i_alternative, "store after rising edge in reset")

    dut.clk.value = 0
    await Timer(1, unit="ns")
    out = _sample_outputs(dut, "store after falling edge in reset")
    _check_store(out, store_word, i_alternative, "store after falling edge in reset")

    # Leave the DUT in a known state: reset still asserted, NOP presented.
    dut.instr_data.value = nop_word
    await Timer(1, unit="ns")
    out = _sample_outputs(dut, "final NOP")
    _check_baseline(out, nop_word, "final NOP")
