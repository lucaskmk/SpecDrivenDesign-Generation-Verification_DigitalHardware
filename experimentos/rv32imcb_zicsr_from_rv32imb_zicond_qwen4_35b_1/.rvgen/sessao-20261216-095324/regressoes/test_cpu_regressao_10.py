"""Regression module 10 for entity `cpu` (src/cpu.vhd).

Failure evidence being re-tested
--------------------------------
The previous run failed with RuntimeError("Starting clock that has already
been started.") in tests 2-4: the testbench kept a single module-global
`Clock` instance and called `_clock.start()` again in every test, but
cocotb's `Clock.start()` refuses a second start on an already-started
instance.  The cancellation loop only cancelled the stored background
tasks; it did not reset the `Clock` object's started flag, so the exception
was deterministic and aborted tests 2-4 before any assertion.

The fix is purely in the testbench clock lifecycle: cocotb cancels
background tasks when a test ends, so the clock driving task must be
restarted for every test.  Because a `Clock` instance cannot be started
twice, a fresh `Clock` object is created for each test after cancelling the
previous clock task.  The previous task is cancelled before the new one is
started, so exactly one clock is ever active on `dut.clk` and every test
observes a running clock.

This module re-establishes the most basic observable contract of the DUT
through its public ports only, so that a non-elaborating or non-functional
`cpu` is caught immediately:

  1. evidence test  -- the DUT must elaborate, honour the asynchronous reset
     (`instr_addr` = 0x00000000, `data_write` = '0', no clock edge required)
     and then execute a short program that places a known value on the data
     bus (addi + sw + halt);
  2. edge case      -- a store encoding at the reset vector must NOT assert
     the public `data_write` while `rst` = '1' (reset qualification), but
     must assert it once reset is released;
  3. edge case      -- a mixed 16/32-bit instruction stream: a compressed
     instruction at 0x00000000 followed by a 32-bit instruction at 0x00000002
     (4k+2) must advance the PC by 2 then by 4, reaching 0x00000006;
  4. edge case      -- a compressed halt loop (`C.J 0` = 0xA001) must hold
     `instr_addr` constant across successive edges.

Only the ports declared by `entity cpu` are used.  No internal signal, no
hierarchical reference and no DUT-internal memory is touched.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

# ---------------------------------------------------------------------------
# External instruction-memory model.
#
# Byte-addressed dictionary.  `instr_data` is presented as the little-endian
# concatenation of the four bytes at `instr_addr`..`instr_addr+3`, exactly as
# the fetch contract requires.  This exercises both the asynchronous read and
# IALIGN=16: a 16-bit instruction at an odd-word address and a 32-bit
# instruction at 4k+2 are both delivered complete.
# ---------------------------------------------------------------------------

_rom = {}


def _clear_rom():
    _rom.clear()


def _put16(addr, half):
    _rom[addr & 0xFFFFFFFF] = half & 0xFF
    _rom[(addr + 1) & 0xFFFFFFFF] = (half >> 8) & 0xFF


def _put32(addr, word):
    for i in range(4):
        _rom[(addr + i) & 0xFFFFFFFF] = (word >> (8 * i)) & 0xFF


def _fetch_word(addr):
    b0 = _rom.get(addr & 0xFFFFFFFF, 0)
    b1 = _rom.get((addr + 1) & 0xFFFFFFFF, 0)
    b2 = _rom.get((addr + 2) & 0xFFFFFFFF, 0)
    b3 = _rom.get((addr + 3) & 0xFFFFFFFF, 0)
    return ((b3 << 24) | (b2 << 16) | (b1 << 8) | b0) & 0xFFFFFFFF


def _read_int(sig):
    """Integer value of a signal; 0 when the value is still unknown."""
    try:
        return int(sig.value)
    except (ValueError, TypeError):
        return 0


# ---------------------------------------------------------------------------
# Clock / fetch-driver lifecycle.
#
# cocotb cancels background tasks when a test ends, so the clock driving task
# (and the fetch driver task) must be restarted at the beginning of every
# test.  A `Clock` instance refuses a second `start()` call, therefore a
# fresh `Clock` object is created for each test.  The previous clock task is
# cancelled first, so exactly one clock and one fetch driver are ever active
# on the DUT.
# ---------------------------------------------------------------------------

_clock = None
_bg_tasks = []


async def _fetch_driver(dut):
    """Continuously present the instruction word at the current instr_addr."""
    while True:
        dut.instr_data.value = _fetch_word(_read_int(dut.instr_addr))
        await Timer(1, unit="ns")


async def _ensure_clock(dut):
    """(Re)start the clock and the fetch driver for the current test."""
    global _clock

    # Cancel any background task left over from a previous test so that only
    # one clock and one fetch driver are ever running.
    for task in _bg_tasks:
        task.cancel()
    _bg_tasks.clear()

    # Drive every DUT input to a known value before the first observation.
    dut.data_read_data.value = 0x00000000

    # A fresh Clock instance is required for every test: the previous clock
    # task was cancelled above, and Clock.start() refuses a second start on
    # an already-started instance.  Only one clock is ever active.
    _clock = Clock(dut.clk, 10, unit="ns")

    _bg_tasks.append(cocotb.start_soon(_clock.start()))
    _bg_tasks.append(cocotb.start_soon(_fetch_driver(dut)))


# ---------------------------------------------------------------------------
# Test 1 -- evidence test: the DUT must elaborate, honour the asynchronous
# reset and execute a short program that places a known value on the data bus.
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_elaboration_reset_and_store(dut):
    _clear_rom()
    await _ensure_clock(dut)

    #   0x00: addi x5, x0, 42      -> x5 = 0x0000002A
    #   0x04: sw   x5, 0x100(x0)   -> word store of 0x2A to address 0x00000100
    #   0x08: jal  x0, 0           -> halt loop
    _put32(0x00000000, 0x02A00293)
    _put32(0x00000004, 0x10502023)
    _put32(0x00000008, 0x0000006F)

    # Asynchronous reset: no clock edge is required.
    dut.rst.value = 1
    await Timer(2, unit="ns")

    assert _read_int(dut.instr_addr) == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )
    assert _read_int(dut.data_write) == 0, (
        f"expected data_write=0 during reset, "
        f"observed {_read_int(dut.data_write)}"
    )

    # Release reset; the first instruction (addi) is presented at PC=0.
    dut.rst.value = 0
    await Timer(2, unit="ns")

    assert _read_int(dut.instr_addr) == 0x00000000, (
        f"expected instr_addr=0x00000000 after reset release, "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )
    assert _read_int(dut.data_write) == 0, (
        f"expected data_write=0 for the addi instruction, "
        f"observed {_read_int(dut.data_write)}"
    )

    await RisingEdge(dut.clk)
    await Timer(2, unit="ns")

    # Cycle at PC=0x00000004: sw x5, 0x100(x0).
    assert _read_int(dut.instr_addr) == 0x00000004, (
        f"expected instr_addr=0x00000004 after the addi edge, "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )
    assert _read_int(dut.data_write) == 1, (
        f"expected data_write=1 for the sw instruction, "
        f"observed {_read_int(dut.data_write)}"
    )
    assert _read_int(dut.data_addr) == 0x00000100, (
        f"expected data_addr=0x00000100, "
        f"observed 0x{_read_int(dut.data_addr):08X}"
    )
    assert _read_int(dut.data_width) == 0x2, (
        f"expected data_width=0x2 (word) for the sw instruction, "
        f"observed 0x{_read_int(dut.data_width):X}"
    )
    assert _read_int(dut.data_write_data) == 0x0000002A, (
        f"expected data_write_data=0x0000002A, "
        f"observed 0x{_read_int(dut.data_write_data):08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(2, unit="ns")

    # Cycle at PC=0x00000008: jal x0, 0 (halt). The PC must hold.
    assert _read_int(dut.instr_addr) == 0x00000008, (
        f"expected instr_addr=0x00000008 after the sw edge, "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(2, unit="ns")

    assert _read_int(dut.instr_addr) == 0x00000008, (
        f"expected instr_addr=0x00000008 (halt loop), "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )


# ---------------------------------------------------------------------------
# Test 2 -- edge case: reset qualification with a store at the reset vector.
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_reset_qualifies_store_at_vector(dut):
    _clear_rom()
    await _ensure_clock(dut)

    #   0x00: sw x5, 0(x6)   -> store opcode at the reset vector
    #   0x04: jal x0, 0      -> halt
    _put32(0x00000000, 0x00532023)
    _put32(0x00000004, 0x0000006F)

    dut.rst.value = 1
    await Timer(2, unit="ns")

    assert _read_int(dut.instr_addr) == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )
    assert _read_int(dut.data_write) == 0, (
        f"expected data_write=0 during reset even with a store at the vector, "
        f"observed {_read_int(dut.data_write)}"
    )

    # Align to a rising edge and release reset just after it.  The store at
    # PC=0 then owns a full clock cycle, so its combinational data_write is
    # observable during the store's own cycle, before any free-running edge
    # can commit it and advance the PC to the halt word.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    assert _read_int(dut.data_write) == 1, (
        f"expected data_write=1 for the store after reset release, "
        f"observed {_read_int(dut.data_write)}"
    )


# ---------------------------------------------------------------------------
# Test 3 -- edge case: mixed 16/32-bit fetch stream (IALIGN=16).
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_mixed_16_32_fetch_stream(dut):
    _clear_rom()
    await _ensure_clock(dut)

    _put16(0x00000000, 0x0001)      # C.NOP (16-bit)
    _put32(0x00000002, 0x00000013)  # addi x0, x0, 0 (32-bit at 4k+2)
    _put32(0x00000006, 0x0000006F)  # jal x0, 0 (halt)

    dut.rst.value = 1
    await Timer(2, unit="ns")
    assert _read_int(dut.instr_addr) == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )

    # Align to a rising edge and release reset just after it, so the first
    # post-reset observation window is a full clock period long and no
    # free-running edge can advance the PC before it is checked.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Cycle at PC=0x00000000: C.NOP.
    assert _read_int(dut.instr_addr) == 0x00000000, (
        f"expected instr_addr=0x00000000 after reset release, "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )
    assert (_read_int(dut.instr_addr) & 0x1) == 0, (
        f"expected instr_addr to be 2-byte aligned, "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(2, unit="ns")

    # Cycle at PC=0x00000002: 32-bit instruction reached from a compressed one.
    assert _read_int(dut.instr_addr) == 0x00000002, (
        f"expected instr_addr=0x00000002 after the compressed instruction, "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(2, unit="ns")

    # Cycle at PC=0x00000006: the 32-bit instruction at 4k+2 advanced by 4.
    assert _read_int(dut.instr_addr) == 0x00000006, (
        f"expected instr_addr=0x00000006 after the 32-bit instruction at 4k+2, "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(2, unit="ns")

    # Halt loop holds the PC.
    assert _read_int(dut.instr_addr) == 0x00000006, (
        f"expected instr_addr=0x00000006 (halt loop), "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )


# ---------------------------------------------------------------------------
# Test 4 -- edge case: compressed halt loop (C.J 0).
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_compressed_halt_loop(dut):
    _clear_rom()
    await _ensure_clock(dut)

    _put16(0x00000000, 0xA001)  # C.J 0

    dut.rst.value = 1
    await Timer(2, unit="ns")
    assert _read_int(dut.instr_addr) == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, "
        f"observed 0x{_read_int(dut.instr_addr):08X}"
    )

    dut.rst.value = 0
    await Timer(2, unit="ns")

    for _ in range(5):
        await RisingEdge(dut.clk)
        await Timer(2, unit="ns")
        assert _read_int(dut.instr_addr) == 0x00000000, (
            f"expected instr_addr=0x00000000 (C.J 0 halt loop), "
            f"observed 0x{_read_int(dut.instr_addr):08X}"
        )
