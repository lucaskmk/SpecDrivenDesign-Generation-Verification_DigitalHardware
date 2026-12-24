import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _encode(source):
    """Assemble a single instruction and return its instruction word."""
    return int(assemble_rv32imfcb_zicond_zicsr(source)[0])


def _observe(dut):
    """Return (instr_addr, id_valid, id_pc, id_raw)."""
    return (
        int(dut.instr_addr.value),
        int(dut.id_valid.value),
        int(dut.id_pc.value),
        int(dut.id_raw.value),
    )


def _describe(state):
    instr_addr, id_valid, id_pc, id_raw = state
    return (
        f"instr_addr=0x{instr_addr:08X} id_valid={id_valid} "
        f"id_pc=0x{id_pc:08X} id_raw=0x{id_raw:08X}"
    )


@cocotb.test()
async def stall_holds_pc_and_valid_if_id_entry(dut):
    """Stall keeps the PC and a valid IF/ID entry while instr_data changes."""
    captured_word = _encode("addi x5, x0, 0x123")
    stalled_words = [
        _encode("lui x6, 0xABCDE"),
        _encode("c.addi x10, 1"),
        _encode("xor x7, x8, x9"),
        _encode("c.li x11, -1"),
    ]

    # Stimulus sanity: an unwanted capture or PC advance must be visible.
    assert captured_word & 0x3 == 0x3, (
        f"captured word must be 32-bit, observed 0x{captured_word:08X}"
    )
    assert captured_word not in stalled_words, (
        "stalled words must differ from the captured word"
    )
    length_classes = {word & 0x3 == 0x3 for word in stalled_words}
    assert length_classes == {True, False}, (
        "stalled words must include both 16-bit and 32-bit instructions, "
        f"observed {[hex(word) for word in stalled_words]}"
    )

    dut.rst.value = 1
    dut.stall.value = 0
    dut.redirect.value = 0
    dut.redirect_pc.value = 0x00000800
    dut.instr_data.value = captured_word
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Release reset away from the rising edge.
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Support: one normal advance yields a valid entry and a non-zero PC.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    held = (0x00000004, 1, 0x00000000, captured_word)
    observed = _observe(dut)
    assert observed == held, (
        "state before stall: "
        f"expected {_describe(held)}, observed {_describe(observed)}"
    )

    for edge, word in enumerate(stalled_words, start=1):
        await FallingEdge(dut.clk)
        dut.stall.value = 1
        dut.instr_data.value = word

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        observed = _observe(dut)
        assert observed == held, (
            f"stalled edge {edge} with instr_data=0x{word:08X}: "
            f"expected {_describe(held)}, observed {_describe(observed)}"
        )
