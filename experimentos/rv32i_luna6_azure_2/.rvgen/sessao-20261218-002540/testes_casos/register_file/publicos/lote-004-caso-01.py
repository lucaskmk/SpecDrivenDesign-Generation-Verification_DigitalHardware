import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_disabled_write_preserves_register(dut):
    register = 0x0D
    initial_value = 0x13579BDF
    disabled_write_value = 0x2468ACE0

    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = register
    dut.rs2_addr.value = register
    dut.rd_we.value = 0
    dut.rd_addr.value = register
    dut.rd_data.value = 0x00000000

    await Timer(1, unit="ns")
    for port_name in ("rs1_data", "rs2_data"):
        observed = int(getattr(dut, port_name).value)
        assert observed == 0x00000000, (
            f"Expected {port_name}=0x00000000 during reset, "
            f"observed 0x{observed:08X}"
        )

    dut.rst.value = 0
    dut.rd_we.value = 1
    dut.rd_data.value = initial_value
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")
    for port_name in ("rs1_data", "rs2_data"):
        observed = int(getattr(dut, port_name).value)
        assert observed == initial_value, (
            f"Expected initialized {port_name}=0x{initial_value:08X}, "
            f"observed 0x{observed:08X}"
        )

    dut.clk.value = 0
    await Timer(1, unit="ns")
    dut.rd_we.value = 0
    dut.rd_data.value = disabled_write_value
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")
    for port_name in ("rs1_data", "rs2_data"):
        observed = int(getattr(dut, port_name).value)
        assert observed == initial_value, (
            f"Expected disabled write to preserve {port_name}="
            f"0x{initial_value:08X}, observed 0x{observed:08X}"
        )
