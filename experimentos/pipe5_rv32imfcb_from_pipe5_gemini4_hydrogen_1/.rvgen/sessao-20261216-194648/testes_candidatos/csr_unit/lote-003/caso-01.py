import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_csr_unit_address_decoding_and_mirror_isolation(dut):
    """Verify distinct CSR address decoding, RO counter mirrors, and misa write invariance."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = 0x000
    dut.csr_op.value = 0x2
    dut.csr_wdata.value = 0x00000000
    dut.csr_we_req.value = 0
    dut.csr_commit.value = 0
    dut.fp_commit.value = 0
    dut.fp_flags_in.value = 0x00
    dut.fp_dirty.value = 0
    dut.trap_enter.value = 0
    dut.trap_pc.value = 0x00000000
    dut.trap_cause.value = 0x00000000
    dut.trap_val.value = 0x00000000
    dut.mret_exec.value = 0
    dut.instret_inc.value = 0

    await Timer(1, unit="ns")
    dut.rst.value = 0

    cocotb.start_soon(Clock(dut.clk, 200, unit="ns").start())

    async def commit_csr_write(addr, value):
        dut.csr_addr.value = addr
        dut.csr_op.value = 0x1
        dut.csr_wdata.value = value
        dut.csr_we_req.value = 1
        dut.csr_commit.value = 1
        await Timer(1, unit="ns")
        illegal = int(dut.csr_illegal.value)
        assert illegal == 0, (
            f"Expected csr_illegal=0 during committed write to CSR 0x{addr:03X}, "
            f"got {illegal}"
        )
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    # Populate every writable CSR with a distinct valid pattern, keeping FP enabled
    # and writing mcycleh/mcycle last so counter halves remain fixed during the sweep.
    await commit_csr_write(0x003, 0x0000005A)  # fcsr
    await commit_csr_write(0x002, 0x00000005)  # frm -> fcsr becomes 0x000000BA
    await commit_csr_write(0x001, 0x00000013)  # fflags -> fcsr becomes 0x000000B3
    await commit_csr_write(0x300, 0x00007888)  # mstatus (MIE=1, MPIE=1, MPP=0x3, FS=0x3)
    await commit_csr_write(0x301, 0x40000100)  # misa (legal write, must be ignored)
    await commit_csr_write(0x305, 0x10000200)  # mtvec (word-aligned base)
    await commit_csr_write(0x340, 0xCAFEBABE)  # mscratch
    await commit_csr_write(0x341, 0x00002002)  # mepc (halfword-aligned)
    await commit_csr_write(0x342, 0x00000007)  # mcause
    await commit_csr_write(0x343, 0xDEADBEEF)  # mtval
    await commit_csr_write(0xB02, 0x22222222)  # minstret
    await commit_csr_write(0xB82, 0x33333333)  # minstreth
    await commit_csr_write(0xB80, 0x55555555)  # mcycleh
    await commit_csr_write(0xB00, 0x44444444)  # mcycle

    dut.csr_we_req.value = 0
    dut.csr_commit.value = 0
    dut.csr_op.value = 0x2
    dut.csr_wdata.value = 0x00000000

    expected_map = [
        (0x001, "fflags", 0x00000013),
        (0x002, "frm", 0x00000005),
        (0x003, "fcsr", 0x000000B3),
        (0x300, "mstatus", 0x00007888),
        (0x301, "misa", 0x40001124),
        (0x305, "mtvec", 0x10000200),
        (0x340, "mscratch", 0xCAFEBABE),
        (0x341, "mepc", 0x00002002),
        (0x342, "mcause", 0x00000007),
        (0x343, "mtval", 0xDEADBEEF),
        (0xB00, "mcycle", 0x44444444),
        (0xB80, "mcycleh", 0x55555555),
        (0xB02, "minstret", 0x22222222),
        (0xB82, "minstreth", 0x33333333),
        (0xC00, "cycle", 0x44444444),
        (0xC80, "cycleh", 0x55555555),
        (0xC02, "instret", 0x22222222),
        (0xC82, "instreth", 0x33333333),
        (0xF14, "mhartid", 0x00000000),
    ]

    observed = {}
    for addr, name, expected in expected_map:
        dut.csr_addr.value = addr
        await Timer(1, unit="ns")
        illegal = int(dut.csr_illegal.value)
        rdata = int(dut.csr_rdata.value)
        assert illegal == 0, (
            f"Expected csr_illegal=0 for read-only access to {name} (0x{addr:03X}), "
            f"got {illegal}"
        )
        assert rdata == expected, (
            f"Expected csr_rdata=0x{expected:08X} for {name} (0x{addr:03X}), "
            f"got 0x{rdata:08X}"
        )
        observed[addr] = rdata

    assert observed[0xC00] == observed[0xB00], (
        f"Expected cycle (0xC00) to mirror mcycle (0xB00)=0x{observed[0xB00]:08X}, "
        f"got 0x{observed[0xC00]:08X}"
    )
    assert observed[0xC80] == observed[0xB80], (
        f"Expected cycleh (0xC80) to mirror mcycleh (0xB80)=0x{observed[0xB80]:08X}, "
        f"got 0x{observed[0xC80]:08X}"
    )
    assert observed[0xC02] == observed[0xB02], (
        f"Expected instret (0xC02) to mirror minstret (0xB02)=0x{observed[0xB02]:08X}, "
        f"got 0x{observed[0xC02]:08X}"
    )
    assert observed[0xC82] == observed[0xB82], (
        f"Expected instreth (0xC82) to mirror minstreth (0xB82)=0x{observed[0xB82]:08X}, "
        f"got 0x{observed[0xC82]:08X}"
    )
