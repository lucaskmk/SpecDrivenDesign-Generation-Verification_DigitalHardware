import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_csrw_mscratch_verbatim_commit(dut):
    # Independently initialize every port and assert asynchronous reset.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = 0x340          # mscratch: verbatim MRW scratch register
    dut.sys_op.value = 0x0              # no CSR operation during reset
    dut.rs1_data.value = 0x00000000
    dut.zimm.value = 0x0
    dut.trap_en.value = 0
    dut.trap_pc.value = 0x00000000
    dut.trap_cause.value = 0x00000000
    dut.trap_val.value = 0x00000000
    dut.mret.value = 0
    dut.instret_inc.value = 0

    # Let reset settle. csr_rdata is purely combinational, so the reset
    # contents of the addressed CSR are observable without any clock edge.
    await Timer(1, unit="ns")

    # Support witness: pre-transaction read establishes prior reset contents.
    pre_value = int(dut.csr_rdata.value)
    assert pre_value == 0x00000000, (
        f"expected mscratch reset value 0x00000000, observed 0x{pre_value:08X}"
    )

    # Release reset; with no clock edge the state remains at reset values.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Focal stimulus: one register-form CSR write (CSRRW) toward mscratch.
    # The source operand differs from the reset contents and exercises
    # verbatim storage with no sign extension or masking.
    dut.csr_addr.value = 0x340
    dut.sys_op.value = 0x9              # "1001" = CSRRW
    dut.rs1_data.value = 0xDEADBEEF
    # Every other update source stays inactive.
    dut.trap_en.value = 0
    dut.mret.value = 0
    dut.instret_inc.value = 0

    # Permit the synchronous update to commit on a rising edge.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # Focal observation: post-commit combinational read returns the stored
    # operand bit-for-bit.
    post_value = int(dut.csr_rdata.value)
    assert post_value == 0xDEADBEEF, (
        f"expected mscratch 0xDEADBEEF after CSRRW commit, "
        f"observed 0x{post_value:08X}"
    )
