"""Cocotb regression module for entity regfile (src/regfile.vhd).

Recorded failure evidence: tests 2..6 aborted with
RuntimeError("Starting clock that has already been started.") raised from
cocotb/clock.py before any assertion could run.  The harness kept a single
Clock object but called Clock.start() again at the beginning of every test,
and a Clock object refuses a second start().  The first test passed, which
shows that regfile.vhd elaborates and satisfies the observed contract; the
defect is purely in the harness clock lifecycle, not in the DUT.

Harness fix: instead of tracking a task handle (cocotb cancels the
coroutines scheduled by a test when that test completes, and a Clock object
cannot be restarted once it has been started), the clock line itself is
observed.  _start_clock() samples dut.clk over more than one full period
and builds and starts a Clock object only when the line is idle.  The
object used by a previous test then drives nothing, so exactly one clock
task is ever active on dut.clk and start() is never called twice on the
same object.

Only the declared DUT ports are used.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

CLOCK_PERIOD_NS = 10

# The single Clock object currently driving dut.clk.  It is (re)built only
# while the clock line is idle, so never two clocks are active at once.
_clock = None


def v(n):
    """Canonical distinguishable value V(n) = 0x01010101 * n."""
    return (0x01010101 * n) & 0xFFFFFFFF


def w(n):
    """Byte-wise complement of V(n); distinct from every V(m) and from 0."""
    return (~v(n)) & 0xFFFFFFFF


class RefModel:
    """Software reference model of the 32 x 32-bit register file."""

    def __init__(self):
        self.regs = [0x00000000] * 32

    def reset(self):
        # Asynchronous destructive reset clears x1..x31; x0 stays zero.
        self.regs = [0x00000000] * 32

    def commit(self, addr, data):
        # Only a rising edge with rst='0' and rd_write='1' commits; x0 is
        # hardwired to zero and ignores every write.
        if addr != 0:
            self.regs[addr] = data & 0xFFFFFFFF


async def _clock_is_running(dut):
    """True when a clock task is actively toggling dut.clk.

    The line is sampled every 2 ns over 14 ns, i.e. more than one full
    10 ns period, so a running clock is always observed changing at least
    once.  An idle or undriven line never changes and reports False.
    """
    first = dut.clk.value
    if first is None:
        return False
    for _ in range(7):
        await Timer(2, unit="ns")
        if dut.clk.value != first:
            return True
    return False


async def _start_clock(dut):
    """Ensure exactly one clock is toggling for the current test.

    cocotb cancels the coroutines scheduled by a test when that test
    completes, so the clock started by the previous test may already be
    gone, while a Clock object that was started once refuses to start
    again.  The line is therefore observed first and a Clock object is
    built and started only when dut.clk is idle.  The object left over
    from a previous test drives nothing, so exactly one clock is ever
    active and no test calls start() on an already started object.
    """
    global _clock
    if not await _clock_is_running(dut):
        _clock = Clock(dut.clk, CLOCK_PERIOD_NS, unit="ns")
        cocotb.start_soon(_clock.start())
    await Timer(1, unit="ns")


async def _set_rst(dut, level):
    """Drive rst to a defined level, synchronized away from clock edges."""
    await RisingEdge(dut.clk)
    await Timer(2, unit="ns")
    dut.rst.value = level
    await Timer(2, unit="ns")


async def _reset(dut, ref):
    """BRP-0: asynchronous reset with no write committed."""
    dut.rd_write.value = 0
    dut.rd_addr.value = 0x00 & 0x1F
    dut.rd_data.value = 0x00000000 & 0xFFFFFFFF
    await _set_rst(dut, 1)
    ref.reset()
    await _set_rst(dut, 0)


async def _read(dut, rs1_addr, rs2_addr):
    """Asynchronous read of both ports; returns (rs1_data, rs2_data)."""
    dut.rs1_addr.value = rs1_addr & 0x1F
    dut.rs2_addr.value = rs2_addr & 0x1F
    await Timer(1, unit="ns")
    return int(dut.rs1_data.value), int(dut.rs2_data.value)


async def _apply_write_edge(dut, ref, addr, data, write, rst):
    """Apply one rising edge with the given write-port stimulus.

    rst must already be at a defined, stable level before the edge.  The
    reference model is updated only for a committing edge (rst='0' and
    rd_write='1').  The write enable is deasserted right after the edge so
    that no later edge can commit a stale value.
    """
    dut.rd_addr.value = addr & 0x1F
    dut.rd_data.value = data & 0xFFFFFFFF
    dut.rd_write.value = write
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    if rst == 0 and write == 1:
        ref.commit(addr, data)
    dut.rd_write.value = 0


async def _sweep_and_compare(dut, expected, label):
    """Read all 32 addresses through both ports and compare to expected."""
    dut.rd_write.value = 0
    for addr in range(32):
        other = (addr + 1) & 0x1F
        r1, r2 = await _read(dut, addr, other)
        assert r1 == expected[addr], (
            f"{label}: rs1_data at address 0x{addr:02X} is 0x{r1:08X}, "
            f"expected 0x{expected[addr]:08X}"
        )
        assert r2 == expected[other], (
            f"{label}: rs2_data at address 0x{other:02X} is 0x{r2:08X}, "
            f"expected 0x{expected[other]:08X}"
        )


@cocotb.test()
async def test_regfile_array_evidence(dut):
    """Regression for the recorded regfile.vhd elaboration failure.

    The simulator log shows the register-array type declaration failed to
    elaborate, so the DUT could not be built at all (exit code 1).  This
    test exercises the fundamental 32 x 32-bit register array through the
    public ports: after asynchronous reset every register must read
    0x00000000, and after committing V(n) to x1..x31 every read must return
    exactly V(n), with x0 reading 0x00000000.
    """
    await _start_clock(dut)
    ref = RefModel()

    # BRP-0: zero baseline.
    await _reset(dut, ref)
    await _sweep_and_compare(dut, [0x00000000] * 32, "after BRP-0")

    # BRP-31: commit V(n) to x1..x31 in increasing order.
    for n in range(1, 32):
        await _apply_write_edge(dut, ref, n, v(n), write=1, rst=0)

    # Canonical expectation: x0 = 0x00000000 and x_n = V(n).
    canonical = [0x00000000] + [v(n) for n in range(1, 32)]
    await _sweep_and_compare(dut, canonical, "after BRP-31")

    await _reset(dut, ref)


@cocotb.test()
async def test_x0_hardwired_zero(dut):
    """Edge case: x0 reads 0x00000000 always and writes to x0 are ignored."""
    await _start_clock(dut)
    ref = RefModel()
    await _reset(dut, ref)

    # (a) No writes at all: every address reads 0x00000000.
    await _sweep_and_compare(dut, [0x00000000] * 32, "x0 after BRP-0")

    # Populate x1..x31 with distinct non-zero values.
    for n in range(1, 32):
        await _apply_write_edge(dut, ref, n, v(n), write=1, rst=0)
    snapshot = list(ref.regs)

    # (b) A committed edge with rd_addr=0x00 and rd_data=0xFFFFFFFF changes
    # nothing anywhere.
    await _apply_write_edge(dut, ref, 0x00, 0xFFFFFFFF, write=1, rst=0)
    await _sweep_and_compare(dut, snapshot, "x0 after ignored write")

    # Explicit port checks: x0 = 0x00000000 and x1 still holds V(1).
    r1, r2 = await _read(dut, 0x00, 0x01)
    assert r1 == 0x00000000, f"x0 read is 0x{r1:08X}, expected 0x00000000"
    assert r2 == v(1), f"x1 read is 0x{r2:08X}, expected 0x{v(1):08X}"

    # Negative control: the same edge shape with rd_addr=0x01 commits,
    # proving the ignore is a property of address 0x00, not of the enable.
    await _apply_write_edge(dut, ref, 0x01, 0xFFFFFFFF, write=1, rst=0)
    r1, _ = await _read(dut, 0x01, 0x00)
    assert r1 == 0xFFFFFFFF, f"x1 read is 0x{r1:08X}, expected 0xFFFFFFFF"

    await _reset(dut, ref)


@cocotb.test()
async def test_async_reset_destructive(dut):
    """Edge case: asynchronous reset clears the storage, not just masks the
    read outputs.  After rst falls with clk idle, no pre-reset value may
    reappear."""
    await _start_clock(dut)
    ref = RefModel()
    await _reset(dut, ref)

    # Populate every writable register.
    for n in range(1, 32):
        await _apply_write_edge(dut, ref, n, v(n), write=1, rst=0)

    # (a) Assert rst with clk idle: all reads go to 0x00000000 immediately.
    await _set_rst(dut, 1)
    ref.reset()
    await _sweep_and_compare(dut, [0x00000000] * 32, "rst asserted")

    # (b) Rising edges while rst='1' commit nothing, even with rd_write='1'.
    for _ in range(3):
        await _apply_write_edge(dut, ref, 0x0D, 0xFFFFFFFF, write=1, rst=1)

    # Deassert rst with clk idle: the cleared state is stored, not masked.
    await _set_rst(dut, 0)
    await _sweep_and_compare(dut, [0x00000000] * 32, "rst deasserted")

    # (c) A new committed edge after reset writes x13 only.
    await _apply_write_edge(dut, ref, 0x0D, 0xFFFFFFFF, write=1, rst=0)
    expected = [0x00000000] * 32
    expected[0x0D] = 0xFFFFFFFF
    await _sweep_and_compare(dut, expected, "write after reset")

    await _reset(dut, ref)


@cocotb.test()
async def test_write_enable_gating(dut):
    """Edge case: a rising edge commits only when rst='0' and rd_write='1'."""
    await _start_clock(dut)
    ref = RefModel()
    await _reset(dut, ref)

    # Populate x1..x31; x7 = V(7) before the first test edge.
    for n in range(1, 32):
        await _apply_write_edge(dut, ref, n, v(n), write=1, rst=0)

    # rd_write='0': the rising edge does not commit.
    await _apply_write_edge(dut, ref, 0x07, 0xDEADBEEF, write=0, rst=0)
    r1, _ = await _read(dut, 0x07, 0x00)
    assert r1 == v(7), f"x7 read is 0x{r1:08X}, expected 0x{v(7):08X}"

    # rd_write='1': the rising edge commits.
    await _apply_write_edge(dut, ref, 0x07, 0xDEADBEEF, write=1, rst=0)
    r1, _ = await _read(dut, 0x07, 0x00)
    assert r1 == 0xDEADBEEF, f"x7 read is 0x{r1:08X}, expected 0xDEADBEEF"

    # rd_write='1' with rst='1': the edge is discarded.  Reset is
    # destructive, so the observable state is the cleared register file.
    await _set_rst(dut, 1)
    ref.reset()
    await _apply_write_edge(dut, ref, 0x07, 0x12345678, write=1, rst=1)
    await _set_rst(dut, 0)
    r1, _ = await _read(dut, 0x07, 0x00)
    assert r1 == 0x00000000, (
        f"x7 read is 0x{r1:08X}, expected 0x00000000: rst='1' holds the "
        f"file in reset, so the write-enabled edge is discarded"
    )

    # Hold rd_write='0' across 32 rising edges while rd_addr sweeps all
    # encodings: no register changes.
    snapshot = list(ref.regs)
    for addr in range(32):
        await _apply_write_edge(dut, ref, addr, 0xA5A5A5A5, write=0, rst=0)
    await _sweep_and_compare(dut, snapshot, "rd_write='0' sweep")

    await _reset(dut, ref)


@cocotb.test()
async def test_read_during_write_no_bypass(dut):
    """Edge case: reads of the written address return the pre-edge value in
    the cycle before a committing edge; there is no rd_data bypass."""
    await _start_clock(dut)
    ref = RefModel()
    await _reset(dut, ref)

    # Establish x5 = V(5).
    await _apply_write_edge(dut, ref, 0x05, v(5), write=1, rst=0)

    # Cycle before the edge: both read ports on x5, write port also x5.
    dut.rs1_addr.value = 0x05 & 0x1F
    dut.rs2_addr.value = 0x05 & 0x1F
    dut.rd_addr.value = 0x05 & 0x1F
    dut.rd_data.value = 0x11111111 & 0xFFFFFFFF
    dut.rd_write.value = 1
    await Timer(2, unit="ns")
    r1, r2 = int(dut.rs1_data.value), int(dut.rs2_data.value)
    assert r1 == v(5), f"pre-edge rs1_data is 0x{r1:08X}, expected 0x{v(5):08X}"
    assert r2 == v(5), f"pre-edge rs2_data is 0x{r2:08X}, expected 0x{v(5):08X}"

    # Rising edge commits 0x11111111 into x5.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    ref.commit(0x05, 0x11111111)
    r1, r2 = int(dut.rs1_data.value), int(dut.rs2_data.value)
    assert r1 == 0x11111111, f"post-edge rs1_data is 0x{r1:08X}, expected 0x11111111"
    assert r2 == 0x11111111, f"post-edge rs2_data is 0x{r2:08X}, expected 0x11111111"

    # Negative control: re-commit V(5), then write x5 while reading x6 too.
    await _apply_write_edge(dut, ref, 0x05, v(5), write=1, rst=0)
    dut.rs1_addr.value = 0x06 & 0x1F
    dut.rs2_addr.value = 0x05 & 0x1F
    dut.rd_addr.value = 0x05 & 0x1F
    dut.rd_data.value = 0x22222222 & 0xFFFFFFFF
    dut.rd_write.value = 1
    await Timer(2, unit="ns")
    r1, r2 = int(dut.rs1_data.value), int(dut.rs2_data.value)
    assert r1 == 0x00000000, f"pre-edge rs1_data (x6) is 0x{r1:08X}, expected 0x00000000"
    assert r2 == v(5), f"pre-edge rs2_data is 0x{r2:08X}, expected 0x{v(5):08X}"

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    ref.commit(0x05, 0x22222222)
    r1, r2 = int(dut.rs1_data.value), int(dut.rs2_data.value)
    assert r1 == 0x00000000, f"post-edge rs1_data (x6) is 0x{r1:08X}, expected 0x00000000"
    assert r2 == 0x22222222, f"post-edge rs2_data is 0x{r2:08X}, expected 0x22222222"

    await _reset(dut, ref)


@cocotb.test()
async def test_boundary_addresses_and_dual_ports(dut):
    """Edge case: boundary addresses 0x00/0x01/0x0F/0x10/0x1E/0x1F are all
    valid, and the two read ports are independent and simultaneous."""
    await _start_clock(dut)
    ref = RefModel()
    await _reset(dut, ref)

    # Canonical baseline.
    for n in range(1, 32):
        await _apply_write_edge(dut, ref, n, v(n), write=1, rst=0)

    # Boundary writes: W(1) to x1 and W(31) to x31.
    await _apply_write_edge(dut, ref, 0x01, w(1), write=1, rst=0)
    await _apply_write_edge(dut, ref, 0x1F, w(31), write=1, rst=0)

    # Mid-boundary pair x15/x16 with extreme data values.
    await _apply_write_edge(dut, ref, 0x0F, 0x80000000, write=1, rst=0)
    await _apply_write_edge(dut, ref, 0x10, 0x7FFFFFFF, write=1, rst=0)

    # Boundary reads through both ports simultaneously.
    r1, r2 = await _read(dut, 0x01, 0x1F)
    assert r1 == w(1), f"x1 read is 0x{r1:08X}, expected 0x{w(1):08X}"
    assert r2 == w(31), f"x31 read is 0x{r2:08X}, expected 0x{w(31):08X}"

    r1, r2 = await _read(dut, 0x0F, 0x10)
    assert r1 == 0x80000000, f"x15 read is 0x{r1:08X}, expected 0x80000000"
    assert r2 == 0x7FFFFFFF, f"x16 read is 0x{r2:08X}, expected 0x7FFFFFFF"

    # Same address on both ports: identical value, no priority.
    r1, r2 = await _read(dut, 0x00, 0x00)
    assert r1 == 0x00000000, f"rs1_data at 0x00 is 0x{r1:08X}, expected 0x00000000"
    assert r2 == 0x00000000, f"rs2_data at 0x00 is 0x{r2:08X}, expected 0x00000000"

    # Distinct address pairs, each port reflecting its own address.
    for a, b in ((0x00, 0x1F), (0x1F, 0x00), (0x01, 0x02),
                 (0x05, 0x0A), (0x1F, 0x01)):
        r1, r2 = await _read(dut, a, b)
        assert r1 == ref.regs[a], (
            f"rs1_data at 0x{a:02X} is 0x{r1:08X}, expected 0x{ref.regs[a]:08X}"
        )
        assert r2 == ref.regs[b], (
            f"rs2_data at 0x{b:02X} is 0x{r2:08X}, expected 0x{ref.regs[b]:08X}"
        )

    await _reset(dut, ref)
