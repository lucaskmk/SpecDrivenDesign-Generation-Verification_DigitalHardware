import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_csr_unit_address_decode_readback(dut):
    """Verify combinational csr_rdata decoding across all implemented and unimplemented CSRs."""
    # Drive all inputs to known states before starting the clock
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = 0x000
    dut.csr_op.value = 0x0
    dut.is_csr.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs1_data.value = 0x00000000
    dut.trap_enter.value = 0
    dut.trap_cause.value = 0x00000000
    dut.trap_pc.value = 0x00000000
    dut.trap_val.value = 0x00000000
    dut.is_mret.value = 0
    dut.instret_inc.value = 0

    # Use a 1000 ns period so the combinational sweep completes while clk is stationary
    cocotb.start_soon(Clock(dut.clk, 1000, unit="ns").start())

    # Apply asynchronous reset and release before the first clock edge
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Populate all 10 writable CSRs with distinct non-zero patterns via CSRRW (csr_op = 0x1).
    # Write mcycleh before mcycle, and write mcycle last so its explicit write overrides
    # the cycle increment on the final rising edge without further clock edges occurring.
    writable_csr_values = [
        (0x300, 0x00001888),  # mstatus (MIE=1, MPIE=1, MPP=0x3)
        (0x305, 0x11110004),  # mtvec
        (0x340, 0x22220008),  # mscratch
        (0x341, 0x33330012),  # mepc (half-word aligned, bit 0 = 0)
        (0x342, 0x84440020),  # mcause
        (0x343, 0x55550040),  # mtval
        (0xB82, 0x88880200),  # minstreth
        (0xB02, 0x99990400),  # minstret
        (0xB80, 0x66660080),  # mcycleh
        (0xB00, 0x77770100),  # mcycle
    ]

    for addr, value in writable_csr_values:
        dut.csr_addr.value = addr
        dut.csr_op.value = 0x1
        dut.is_csr.value = 1
        dut.rs1_addr.value = 0x01
        dut.rs1_data.value = value
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    # Deactivate CSR write qualification and keep instret_inc disabled during sweep
    dut.is_csr.value = 0
    dut.csr_op.value = 0x0
    dut.rs1_addr.value = 0x00
    dut.rs1_data.value = 0x00000000
    dut.instret_inc.value = 0

    expected_csr_map = [
        # Implemented writable CSRs
        (0x300, 0x00001888, "mstatus"),
        (0x305, 0x11110004, "mtvec"),
        (0x340, 0x22220008, "mscratch"),
        (0x341, 0x33330012, "mepc"),
        (0x342, 0x84440020, "mcause"),
        (0x343, 0x55550040, "mtval"),
        (0xB00, 0x77770100, "mcycle"),
        (0xB80, 0x66660080, "mcycleh"),
        (0xB02, 0x99990400, "minstret"),
        (0xB82, 0x88880200, "minstreth"),
        # Constant CSRs
        (0x301, 0x40001104, "misa"),
        (0xF14, 0x00000000, "mhartid"),
        # Read-only counter mirrors
        (0xC00, 0x77770100, "cycle"),
        (0xC80, 0x66660080, "cycleh"),
        (0xC02, 0x99990400, "instret"),
        (0xC82, 0x88880200, "instreth"),
        # Representative unimplemented CSR addresses
        (0x000, 0x00000000, "unimpl_0x000"),
        (0x302, 0x00000000, "unimpl_0x302"),
        (0x304, 0x00000000, "unimpl_0x304"),
        (0x344, 0x00000000, "unimpl_0x344"),
        (0xB01, 0x00000000, "unimpl_0xB01"),
        (0xC01, 0x00000000, "unimpl_0xC01"),
        (0xF11, 0x00000000, "unimpl_0xF11"),
        (0xFFF, 0x00000000, "unimpl_0xFFF"),
    ]

    for addr, expected, name in expected_csr_map:
        dut.csr_addr.value = addr
        await Timer(1, unit="ns")
        observed = int(dut.csr_rdata.value)
        assert observed == expected, (
            f"csr_rdata mismatch for {name} (0x{addr:03X}): "
            f"expected 0x{expected:08X}, got 0x{observed:08X}"
        )
