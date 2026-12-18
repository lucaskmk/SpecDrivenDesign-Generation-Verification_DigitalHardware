import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


def _init_inputs(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = 0x300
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


@cocotb.test()
async def test_csr_unit_fp_legality_across_mstatus_fs(dut):
    _init_inputs(dut)
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    fs_states = (
        ("Off", 0x0, 1),
        ("Initial", 0x1, 0),
        ("Clean", 0x2, 0),
        ("Dirty", 0x3, 0),
    )

    probed_csrs = (
        (0x001, "fflags", True),
        (0x002, "frm", True),
        (0x003, "fcsr", True),
        (0x340, "mscratch", False),
    )

    access_modes = (
        ("read-only", 0x2, 0, 0x00000000),
        ("write-requested", 0x1, 1, 0x00000001),
    )

    for state_name, fs_code, expected_fs_off in fs_states:
        await FallingEdge(dut.clk)
        mstatus_val = (fs_code << 13) | 0x00001800
        dut.csr_addr.value = 0x300
        dut.csr_op.value = 0x1
        dut.csr_wdata.value = mstatus_val
        dut.csr_we_req.value = 1
        dut.csr_commit.value = 1

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        dut.csr_commit.value = 0
        dut.csr_we_req.value = 0
        dut.csr_op.value = 0x2
        dut.csr_wdata.value = 0x00000000
        await Timer(1, unit="ns")

        obs_fs_off = int(dut.fs_off_out.value)
        assert obs_fs_off == expected_fs_off, (
            f"Expected fs_off_out={expected_fs_off} in mstatus.FS {state_name} "
            f"(0x{fs_code:01X}), got {obs_fs_off}"
        )

        for csr_addr, csr_name, is_fp_csr in probed_csrs:
            expected_illegal = expected_fs_off if is_fp_csr else 0
            for mode_name, csr_op, csr_we_req, csr_wdata in access_modes:
                dut.csr_addr.value = csr_addr
                dut.csr_op.value = csr_op
                dut.csr_we_req.value = csr_we_req
                dut.csr_wdata.value = csr_wdata
                dut.csr_commit.value = 0
                await Timer(1, unit="ns")

                obs_fs_off = int(dut.fs_off_out.value)
                assert obs_fs_off == expected_fs_off, (
                    f"Expected fs_off_out={expected_fs_off} while probing "
                    f"{csr_name} (0x{csr_addr:03X}) in mstatus.FS {state_name} "
                    f"(0x{fs_code:01X}) under {mode_name}, got {obs_fs_off}"
                )

                obs_illegal = int(dut.csr_illegal.value)
                assert obs_illegal == expected_illegal, (
                    f"Expected csr_illegal={expected_illegal} for {csr_name} "
                    f"(0x{csr_addr:03X}) under {mode_name} (csr_op=0x{csr_op:01X}, "
                    f"csr_we_req={csr_we_req}) in mstatus.FS {state_name} "
                    f"(0x{fs_code:01X}), got {obs_illegal}"
                )
