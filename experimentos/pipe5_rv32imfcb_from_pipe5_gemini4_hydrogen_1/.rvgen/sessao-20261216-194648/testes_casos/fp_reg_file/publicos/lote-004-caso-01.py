import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


def _assert_read_ports_zero(dut, phase: str, addr: int) -> None:
    for port_name, port_sig in (
        ("fs1_data", dut.fs1_data),
        ("fs2_data", dut.fs2_data),
        ("fs3_data", dut.fs3_data),
    ):
        observed = int(port_sig.value)
        assert observed == 0x00000000, (
            f"{phase} at reg 0x{addr:02X}: expected {port_name} = 0x00000000, "
            f"got 0x{observed:08X}"
        )


@cocotb.test()
async def test_fp_reg_file_async_reset_priority(dut):
    """Verify async reset clears populated registers, overrides bypass/writes, and retains zeros."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.fs1_addr.value = 0x0
    dut.fs2_addr.value = 0x0
    dut.fs3_addr.value = 0x0
    dut.fd_addr.value = 0x0
    dut.fd_data.value = 0x00000000
    dut.fp_reg_write.value = 0

    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start())

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Populate f0..f31 with distinct non-zero values.
    for idx in range(0x20):
        dut.fd_addr.value = idx
        dut.fd_data.value = ((idx + 1) << 24) | 0x005A5A00 | (idx + 1)
        dut.fp_reg_write.value = 1
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    # Assert asynchronous reset between clock edges with write enable inactive.
    dut.fp_reg_write.value = 0
    dut.fd_data.value = 0x00000000
    dut.rst.value = 1

    for addr in range(0x20):
        dut.fs1_addr.value = addr
        dut.fs2_addr.value = addr
        dut.fs3_addr.value = addr
        await Timer(1, unit="ns")
        _assert_read_ports_zero(dut, "async reset assertion", addr)

    # Verify reset overrides combinational write-to-read bypass and synchronous writes.
    for target_addr, write_val in ((0x00, 0xDEADBEEF), (0x15, 0xCAFEBABE)):
        dut.fd_addr.value = target_addr
        dut.fd_data.value = write_val
        dut.fs1_addr.value = target_addr
        dut.fs2_addr.value = target_addr
        dut.fs3_addr.value = target_addr
        dut.fp_reg_write.value = 1
        await Timer(1, unit="ns")
        _assert_read_ports_zero(dut, "reset over combinational bypass", target_addr)

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        _assert_read_ports_zero(dut, "reset over synchronous write", target_addr)

    # Deassert reset with write enable inactive and verify all 32 registers stay zero.
    dut.fp_reg_write.value = 0
    dut.fd_data.value = 0x00000000
    await Timer(1, unit="ns")
    dut.rst.value = 0

    for addr in range(0x20):
        dut.fs1_addr.value = addr
        dut.fs2_addr.value = addr
        dut.fs3_addr.value = addr
        await Timer(1, unit="ns")
        _assert_read_ports_zero(dut, "post-reset retention", addr)
