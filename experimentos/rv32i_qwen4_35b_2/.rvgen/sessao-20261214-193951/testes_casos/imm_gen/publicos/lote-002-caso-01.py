import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i

@cocotb.test()
async def test_imm_u_verbatim_and_zero_fill(dut):
    """
    Verify imm_u is the U-type immediate: instr(31:12) appears verbatim
    in imm_u(31:12) with the low twelve bits forced to zero.
    """
    # Use a legal U-type instruction (lui) with a non-zero upper immediate
    # field and non-zero low instruction bits (rd and opcode) to detect any
    # leakage from the low bits into imm_u.
    program = assemble_rv32i("lui x1, 0xABCDE")
    instr = program[0]
    
    # Drive the stimulus and wait for combinational settling
    dut.instr.value = instr
    await Timer(1, unit="ns")
    
    # Observe the focal output
    imm_u = int(dut.imm_u.value)
    
    # Expected imm_u: upper 20 bits from instr, lower 12 bits zero
    expected_imm_u = instr & 0xFFFFF000
    
    assert imm_u == expected_imm_u, (
        f"imm_u expected {expected_imm_u:#010x}, observed {imm_u:#010x}"
    )
    
    # Explicitly verify the zero-fill of the low 12 bits
    assert (imm_u & 0x00000FFF) == 0, (
        f"imm_u(11:0) zero-fill expected 0x000, observed {(imm_u & 0x00000FFF):#05x}"
    )
    
    # Explicitly verify the verbatim placement of the upper 20 bits
    assert (imm_u & 0xFFFFF000) == (instr & 0xFFFFF000), (
        f"imm_u(31:12) verbatim placement expected {(instr & 0xFFFFF000):#010x}, "
        f"observed {(imm_u & 0xFFFFF000):#010x}"
    )
