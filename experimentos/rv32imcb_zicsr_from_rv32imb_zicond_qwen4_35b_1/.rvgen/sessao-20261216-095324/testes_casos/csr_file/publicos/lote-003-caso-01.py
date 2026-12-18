import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_misa_constant_read(dut):
    # Focal behavior: the misa CSR (address 0x301) presents its fixed
    # encoding 0x40001104 combinationally, independent of any write,
    # counter state, trap entry, or MRET.
    #
    # Stimulus per plan: rst inactive, every update-control input at its
    # no-effect setting, misa selected on csr_addr. csr_rdata is purely
    # combinational, so no clock edge is required; clk is held stable.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.csr_addr.value = 0x301  # misa
    dut.sys_op.value = 0x0      # no write requested
    dut.rs1_data.value = 0x00000000
    dut.zimm.value = 0x0
    dut.trap_en.value = 0
    dut.trap_pc.value = 0x00000000
    dut.trap_cause.value = 0x00000000
    dut.trap_val.value = 0x00000000
    dut.mret.value = 0
    dut.instret_inc.value = 0

    await Timer(1, unit="ns")

    expected = 0x40001104
    observed = int(dut.csr_rdata.value)
    assert observed == expected, (
        f"expected misa constant 0x{expected:08X}, observed 0x{observed:08X}"
    )
