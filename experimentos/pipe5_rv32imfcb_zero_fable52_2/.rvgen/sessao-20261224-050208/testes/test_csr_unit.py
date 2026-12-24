import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_misa_read_value(dut):
    """Smoke test: csr_addr = 0x301 (misa) reads the constant 0x40001126 on csr_rdata."""
    # Drive every input to a known value (no clock edges, reset released).
    dut.clk.value = 0
    dut.rst.value = 0
    dut.valid.value = 0
    dut.pc.value = 0x00000000
    dut.exc_valid.value = 0
    dut.exc_cause.value = 0x00
    dut.exc_tval.value = 0x00000000
    dut.mret.value = 0
    dut.csr_en.value = 0
    dut.csr_op.value = 0x0
    dut.csr_addr.value = 0x301
    dut.csr_wdata.value = 0x00000000
    dut.csr_src_zero.value = 0
    dut.fp_flags_valid.value = 0
    dut.fp_flags.value = 0x00
    dut.fp_dirty.value = 0

    # csr_rdata is combinational: wait a short time and sample.
    await Timer(1, unit="ns")

    observed = int(dut.csr_rdata.value)
    assert observed == 0x40001126, (
        f"misa (csr_addr=0x301) csr_rdata: expected 0x40001126, observed 0x{observed:08X}"
    )
