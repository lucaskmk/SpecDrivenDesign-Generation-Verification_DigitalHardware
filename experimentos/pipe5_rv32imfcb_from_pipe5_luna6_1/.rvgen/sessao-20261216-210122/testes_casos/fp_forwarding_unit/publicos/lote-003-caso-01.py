import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ex_mem_write_enable_gates_fp_forwarding(dut):
    inputs = (0x13579BDF, 0x2468ACE0, 0xA5C3697E)
    ex_mem_data = 0x0F1E2D3C
    mem_wb_data = 0xC3D2E1F0

    async def drive_and_check(
        label,
        addresses,
        ex_mem_write,
        ex_mem_fd,
        mem_wb_write,
        expected,
    ):
        dut.fs1_addr.value = addresses[0]
        dut.fs2_addr.value = addresses[1]
        dut.fs3_addr.value = addresses[2]
        dut.fs1_data_in.value = inputs[0]
        dut.fs2_data_in.value = inputs[1]
        dut.fs3_data_in.value = inputs[2]
        dut.ex_mem_fp_write.value = ex_mem_write
        dut.ex_mem_fp_load.value = 0
        dut.ex_mem_fd.value = ex_mem_fd
        dut.ex_mem_fp_result.value = ex_mem_data
        dut.mem_wb_fp_write.value = mem_wb_write
        dut.mem_wb_fd.value = 5
        dut.mem_wb_fp_data.value = mem_wb_data

        await Timer(1, unit="ns")

        outputs = (
            dut.fs1_data_out,
            dut.fs2_data_out,
            dut.fs3_data_out,
        )
        for index, (signal, wanted) in enumerate(zip(outputs, expected), start=1):
            observed = int(signal.value)
            assert observed == wanted, (
                f"{label}: expected fs{index} data 0x{wanted:08X}, "
                f"observed 0x{observed:08X}"
            )

    # Pass-through witness: none of the source addresses match either destination.
    await drive_and_check(
        "pass-through witness",
        addresses=(1, 2, 3),
        ex_mem_write=0,
        ex_mem_fd=4,
        mem_wb_write=0,
        expected=inputs,
    )

    # Eligible EX/MEM witness for fs3; the other source ports remain nonmatching.
    await drive_and_check(
        "eligible EX/MEM fs3 witness",
        addresses=(1, 2, 3),
        ex_mem_write=1,
        ex_mem_fd=3,
        mem_wb_write=0,
        expected=(inputs[0], inputs[1], ex_mem_data),
    )

    # The same fs3 destination match does not forward when EX/MEM writing is disabled.
    await drive_and_check(
        "EX/MEM write-enable gating",
        addresses=(1, 2, 3),
        ex_mem_write=0,
        ex_mem_fd=3,
        mem_wb_write=0,
        expected=inputs,
    )
