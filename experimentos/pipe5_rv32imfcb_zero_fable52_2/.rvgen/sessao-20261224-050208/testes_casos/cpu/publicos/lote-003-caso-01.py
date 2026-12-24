import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


STORE_PERIOD = 3          # period that follows the third active rising edge (G6)
WINDOW_PERIODS = 14       # observed periods after reset release
DATA_READ_CONSTANT = 0x00000000


def _bits(signal):
    """Return the raw textual value of a signal (one character per bit)."""
    return str(signal.value)


def _is_resolved(text):
    """True when every bit of the textual value is a plain 0 or 1."""
    return len(text) > 0 and all(ch in "01" for ch in text)


def _check_fetch_and_respond(dut, program, where):
    """Check the instr_addr invariants, then answer the fetch combinationally."""
    addr_text = _bits(dut.instr_addr)
    assert _is_resolved(addr_text), (
        f"{where}: instr_addr expected fully resolved 0/1 bits, observed {addr_text}"
    )
    addr = int(dut.instr_addr.value)
    assert (addr & 0x1) == 0x0, (
        f"{where}: instr_addr bit 0 expected 0x0, observed address 0x{addr:08X}"
    )
    dut.instr_data.value = program.get(addr, 0x00000000) & 0xFFFFFFFF
    return addr


def _read_data_write(dut, where):
    """Return data_write as an int after checking it is a resolved 0 or 1."""
    text = _bits(dut.data_write)
    assert text in ("0", "1"), (
        f"{where}: data_write expected a resolved 0 or 1, observed {text}"
    )
    return int(text)


@cocotb.test()
async def test_first_store_after_reset_single_period_pulse(dut):
    """G6/G4: a dependency-free word store at address 0 pulses data_write for
    exactly the period after the third active rising edge, with a valid bus."""
    program = assemble_rv32imfcb_zicond_zicsr(
        "sw x0, 0(x0)\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "halt: jal x0, halt\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0"
    )

    # Drive every input to a known value before the first observation.
    dut.rst.value = 1
    dut.instr_data.value = program.get(0x00000000, 0x00000000) & 0xFFFFFFFF
    dut.data_read_data.value = DATA_READ_CONSTANT

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # --- Reset asserted: data_write must be low ---------------------------
    await Timer(1, unit="ns")
    where = "reset (initial)"
    dw = _read_data_write(dut, where)
    assert dw == 0, f"{where}: data_write expected 0, observed {dw}"
    _check_fetch_and_respond(dut, program, where)

    for i in range(2):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        where = f"reset (edge {i + 1} with rst high)"
        dw = _read_data_write(dut, where)
        assert dw == 0, f"{where}: data_write expected 0, observed {dw}"
        _check_fetch_and_respond(dut, program, where)

    # --- Release reset between clock edges --------------------------------
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")

    where = "period 0 (after reset release, before first active edge)"
    dw = _read_data_write(dut, where)
    assert dw == 0, f"{where}: data_write expected 0, observed {dw}"
    _check_fetch_and_respond(dut, program, where)

    # --- Observe the window of periods ------------------------------------
    write_periods = []
    for period in range(1, WINDOW_PERIODS + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        where = f"period {period} (after active edge {period})"

        _check_fetch_and_respond(dut, program, where)
        dw = _read_data_write(dut, where)

        if dw == 1:
            write_periods.append(period)

            # The bus must be fully resolved and valid in the store period.
            addr_text = _bits(dut.data_addr)
            width_text = _bits(dut.data_width)
            wdata_text = _bits(dut.data_write_data)
            assert _is_resolved(addr_text), (
                f"{where}: data_addr expected fully resolved, observed {addr_text}"
            )
            assert _is_resolved(width_text), (
                f"{where}: data_width expected fully resolved, observed {width_text}"
            )
            assert _is_resolved(wdata_text), (
                f"{where}: data_write_data expected fully resolved, "
                f"observed {wdata_text}"
            )

            data_addr = int(dut.data_addr.value)
            data_width = int(dut.data_width.value)
            data_wdata = int(dut.data_write_data.value)
            assert data_addr == 0x00000000, (
                f"{where}: data_addr expected 0x00000000, observed 0x{data_addr:08X}"
            )
            assert data_width == 0x2, (
                f"{where}: data_width expected 0x2 (word), observed 0x{data_width:X}"
            )
            assert data_wdata == 0x00000000, (
                f"{where}: data_write_data expected 0x00000000, "
                f"observed 0x{data_wdata:08X}"
            )

        if period < STORE_PERIOD:
            assert dw == 0, (
                f"{where}: data_write expected 0 before store period "
                f"{STORE_PERIOD}, observed {dw}"
            )
        elif period == STORE_PERIOD:
            assert dw == 1, (
                f"{where}: data_write expected 1 in the period after the third "
                f"active rising edge, observed {dw}"
            )
        else:
            assert dw == 0, (
                f"{where}: data_write expected 0 after store period "
                f"{STORE_PERIOD}, observed {dw}"
            )

    # Exactly one write period in the whole window, and it is the G6 period.
    assert write_periods == [STORE_PERIOD], (
        f"data_write high periods: expected [{STORE_PERIOD}], "
        f"observed {write_periods}"
    )
