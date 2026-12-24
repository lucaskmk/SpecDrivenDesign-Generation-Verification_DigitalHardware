import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def normal_advance_captures_pc_and_instruction(dut):
    """A normal advance fills IF/ID and moves the PC to the next 32-bit word."""
    # Fixed RV32I encodings, so the stimulus does not depend on the
    # return format of an external assembler helper.
    words = [
        0x12330293,  # addi x5, x6, 291
        0xABCDE537,  # lui x10, 0xABCDE
    ]
    assert len(words) == 2, f"expected 2 assembled words, observed {len(words)}"
    assert words[0] != words[1], (
        f"expected distinct instruction words, observed 0x{words[0]:08X} twice"
    )
    for word in words:
        assert word & 0x3 == 0x3, (
            "stimulus must be uncompressed: expected low bits 0x3, "
            f"observed word 0x{word:08X}"
        )

    # Initialize every input and hold reset across the first rising edge.
    dut.rst.value = 1
    dut.stall.value = 0
    dut.redirect.value = 0
    dut.redirect_pc.value = 0x00000000
    dut.instr_data.value = words[0]
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0  # Released away from the rising edge.

    for step, word in enumerate(words):
        dut.instr_data.value = word
        await Timer(1, unit="ns")
        pc_before = int(dut.instr_addr.value)
        expected_pc = 4 * step
        assert pc_before == expected_pc, (
            f"advance {step}: instr_addr before the edge expected "
            f"0x{expected_pc:08X}, observed 0x{pc_before:08X}"
        )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        id_valid = int(dut.id_valid.value)
        id_pc = int(dut.id_pc.value)
        id_raw = int(dut.id_raw.value)
        next_pc = int(dut.instr_addr.value)

        assert id_valid == 1, (
            f"advance {step}: id_valid expected 1, observed {id_valid}"
        )
        assert id_pc == pc_before, (
            f"advance {step}: id_pc expected 0x{pc_before:08X}, "
            f"observed 0x{id_pc:08X}"
        )
        assert id_raw == word, (
            f"advance {step}: id_raw expected 0x{word:08X}, "
            f"observed 0x{id_raw:08X}"
        )
        assert next_pc == pc_before + 4, (
            f"advance {step}: instr_addr expected 0x{pc_before + 4:08X}, "
            f"observed 0x{next_pc:08X}"
        )

        await FallingEdge(dut.clk)
