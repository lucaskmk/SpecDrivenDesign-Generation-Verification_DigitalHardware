# SpecHDL Wishbone Classic CPU Interface — Draft v2

Status: proposed interface profile for LLM-generated VHDL. This file does not
activate the profile. The current `cpu.md`, generator and validators still use
the existing fixed-latency memory interface until explicitly adapted together.

Normative language: MUST, MUST NOT and SHALL describe mandatory requirements.
This document defines a restricted project profile of Wishbone B4 Classic;
project-specific simplifications below are explicitly labeled and MUST NOT be
interpreted as universal Wishbone requirements.
References:
- OpenCores WISHBONE B4 specification: https://cdn.opencores.org/downloads/wbspec_b4.pdf
- Wishbone Classic rules (B3 reproduction): https://wishbone-interconnect.readthedocs.io/en/latest/03_classic.html

This document is deliberately split into two parts:
- **Part A (Sections 1–5):** Generic Wishbone B4 Classic bus protocol rules
  (independent of any ISA).
- **Part B (Section 6):** RISC-V CPU binding (fetches, compressed instructions,
  redirects, traps, interrupts, and atomics).

---

# Part A — Generic Wishbone Classic Bus Protocol

## 1. Scope and integration

- The master exposes separate instruction (`iwb_*`) and data (`dwb_*`) ports.
- Each port has at most ONE outstanding transfer. Both ports may operate
  simultaneously and independently.
- Transfers are Classic single transfers. Pipelined mode (`STALL`), retry
  (`RTY`), bursts, tags, `LOCK`, and optional `CTI`/`BTE` signals are NOT used.
- All bus participants share the rising edge of `clk`. Clock-domain crossings
  require an external bridge; this protocol does not implement one.
- Data width is 32 bits, byte granularity is 8 bits, byte order is little-endian.
- Addresses are 32-bit BYTE addresses. Every bus request is word-aligned:
  `adr(1 downto 0) = "00"`.
- Memory, interconnect, arbitration and peripherals remain outside `entity cpu`.
- Memory map, RAM size, interrupt controller and OS specs are separate documents.

When selected, this profile REPLACES the legacy `instr_*` and `data_*` ports;
it does not expose two active memory interfaces. Existing profiles remain intact.

## 2. Exact memory ports

The entity has `clk : in std_logic` and `rst : in std_logic`, followed by these
memory ports (directions relative to the master):

```vhdl
iwb_cyc   : out std_logic;
iwb_stb   : out std_logic;
iwb_adr   : out std_logic_vector(31 downto 0);
iwb_sel   : out std_logic_vector(3 downto 0);
iwb_dat_r : in  std_logic_vector(31 downto 0);
iwb_ack   : in  std_logic;
iwb_err   : in  std_logic;
dwb_cyc   : out std_logic;
dwb_stb   : out std_logic;
dwb_adr   : out std_logic_vector(31 downto 0);
dwb_we    : out std_logic;
dwb_sel   : out std_logic_vector(3 downto 0);
dwb_dat_w : out std_logic_vector(31 downto 0);
dwb_dat_r : in  std_logic_vector(31 downto 0);
dwb_ack   : in  std_logic;
dwb_err   : in  std_logic;
```

The instruction port is read-only: its bridge supplies constant `WE = '0'` and
`DAT_W = x"00000000"` when connecting to a generic Wishbone slave. `iwb_sel` is
always `"1111"` (`0xF`) during an active request.

## 3. Transfer rules (apply independently to each port)

1. Idle means `CYC = '0'` and `STB = '0'`. In this profile `CYC` and `STB` are
   always equal. Outside reset, `ADR`, `SEL`, `WE` and `DAT_W` are don't-care
   while idle (keeping them registered at their previous values or zero is both
   legal; slaves MUST ignore them when `CYC = STB = '0'`).
2. **Registered master outputs (no combinational loop):** `CYC`, `STB`, `ADR`,
   `SEL`, `WE` and `DAT_W` MUST be driven from registered state (FSM registers),
   NOT combinational logic depending on `ACK`, `ERR` or `DAT_R`. This prevents
   combinational loops when connected to a zero-wait slave.
3. Start a transfer by asserting `CYC = STB = '1'` with valid `ADR`, `SEL`, and
   (on `dwb_*`) `WE` and `DAT_W`. `SEL` MUST be nonzero on any active transfer.
4. Completion is sampled ONLY on a rising edge where `CYC = STB = '1'` and
   either `ACK = '1'` (success) or `ERR = '1'` (failure). `ACK` and `ERR` MUST
   NOT both be `'1'`.
5. Until that completion edge, the master MUST hold `CYC`, `STB`, `ADR`, `SEL`,
   `WE` and `DAT_W` completely stable. Internal stalls or control changes MUST
   NOT alter or withdraw an outstanding request.
6. On a successful read, sample `DAT_R` on the completion edge only. `DAT_R` is
   undefined at all other times. A write completes on its `ACK` edge.
7. **Mandatory 1-cycle idle gap (project simplification):** after completion,
   the master MUST deassert `CYC` and `STB` for at least one sampled rising edge
   before asserting them for the next transfer on that port.
   - *Rationale:* simplifies FSM logic and eliminates back-to-back handoff bugs
     in LLM-generated masters and slaves.
   - *Not a universal requirement:* Wishbone B4 Classic allows back-to-back
     cycles, and an idle gap is NOT strictly necessary to guarantee single
     commit when slaves qualify writes with `CYC & STB & ACK`.
   - *Performance cost:* limits each port to at most **1 transfer every 2 clock
     cycles** (`≤ 0.5` req/cycle/port). Without a prefetch buffer or cache, a
     scalar CPU fetching one instruction per transfer has effective `CPI ≥ 2`.
     Any benchmark comparison against the legacy zero-wait interface MUST report
     this bus overhead explicitly.
8. A slave may respond combinationally in the request cycle or after any number
   of wait cycles. Waiting means `ACK = ERR = '0'`, not acceptance.
9. A slave MUST apply each write exactly once, on its successful completion
   edge. An `ERR` response MUST NOT modify state. MMIO read side effects
   likewise occur once per successful read completion.
10. Slave responses are qualified by the active request and cleared when idle.
    The master MUST ignore `ACK`/`ERR` while idle. Unmapped addresses MUST return
    `ERR` from the interconnect rather than succeeding silently or hanging.

Example, one delayed read followed by a zero-wait write (values immediately
BEFORE each rising edge):

| Edge | CYC/STB | WE | ACK | ERR | Result |
|---|---|---|---|---|---|
| E0 | 1 | 0 | 0 | 0 | Hold read request |
| E1 | 1 | 0 | 0 | 0 | Hold the same read request |
| E2 | 1 | 0 | 1 | 0 | Sample `DAT_R`; complete read once |
| E3 | 0 | X | 0 | 0 | Mandatory idle gap (other outputs don't-care) |
| E4 | 1 | 1 | 1 | 0 | Zero-wait write commits once on `ACK` (if `ERR=1`, no write) |
| E5 | 0 | X | 0 | 0 | Mandatory idle gap |

## 4. Data lanes, alignment and external IP compatibility

- Lane `n` corresponds to `DAT[8*n+7 : 8*n]` and byte address `ADR + n`.
- Write lane encoding (for `dwb_*`):
  - Byte write at `A`: `ADR = A & 0xFFFFFFFC`, `SEL = 1 << A[1:0]`, source byte
    placed in the selected lane.
  - Halfword write at `A` (`A[0] = '0'`): `SEL = 0x3` (offset 0) or `0xC`
    (offset 2), source halfword placed in the selected lanes.
  - Word write at `A` (`A[1:0] = "00"`): `SEL = 0xF`, `DAT_W` = source word.
  - Unselected write lanes MUST be zero; `DAT_W` MUST be zero on reads.
- On reads, slaves return selected bytes in their original lanes; unselected
  lanes are unspecified. The master extracts and extends the selected bytes.

Example: byte write of `0xAB` at `0x00010003` issues `ADR = 0x00010000`,
`SEL = 0x8`, `DAT_W = 0xAB000000`. Halfword write of `0x1234` at `0x00010002`
issues `ADR = 0x00010000`, `SEL = 0xC`, `DAT_W = 0x12340000`.

### Adapting external slaves and IPs

When connecting this master to third-party Wishbone slaves, LiteX/Amaranth-SoC
blocks, or FPGA on-chip RAM/MMIO IPs, the interconnect/bridge MUST explicitly
handle:

| Aspect | This profile | Required bridge adaptation |
|---|---|---|
| Addressing | 32-bit **byte** address (`adr[1:0]="00"`) | Shift right by 2 (`adr[31:2]`) for word-addressed slaves/BRAMs |
| Byte enables | 4-bit `SEL` | Map directly to `byteena[3:0]` on 32-bit M20K/BRAM IP |
| Missing `ERR` | Master expects `ERR` on unmapped/fault | Tie `ERR='0'` only for always-valid ranges; decode unmapped space in the interconnect and assert `ERR='1'` |
| `CYC`/`STB` | Always equal, 1-cycle idle gap | Generic Classic slaves work directly; pipelined slaves (`STALL`) require a Classic-to-Pipelined shim |

## 5. Reset coordination (asynchronous CPU reset ↔ synchronous bus reset)

The Wishbone Classic rules require reset to last at least one complete clock
cycle and all bus participants to start in a known idle state on the first
active clock edge after release.

To integrate the SpecHDL CPU's active-high asynchronous `rst` with synchronous
bus slaves and interconnects:

1. **Assertion:** `rst` may assert asynchronously. While `rst = '1'`, the master
   MUST immediately drive `iwb_cyc = iwb_stb = '0'`, `dwb_cyc = dwb_stb = '0'`,
   and zero all other master outputs (`adr`, `sel`, `we`, `dat_w`).
2. **Minimum duration:** the external system reset controller MUST hold
   `rst = '1'` across **at least 2 rising edges of `clk`** (satisfying the ≥1
   full-cycle Classic rule with margin).
3. **Synchronized release:** `rst` deassertion MUST be synchronized to `clk`
   (reset bridge / 2-FF synchronizer) so the master, interconnect and every
   slave exit reset on the **same rising edge** of `clk`.
4. **First post-reset edge:** masters and slaves MUST remain idle (`CYC=STB=0`,
   `ACK=ERR=0`) on the release edge itself. The earliest legal transfer start is
   after that release edge.
5. **In-flight reset semantics:** asserting `rst` may abort an unfinished
   transfer, but cannot undo an already acknowledged write. Slaves MUST clear
   pending responses during reset so no pre-reset `ACK`/`ERR` or `DAT_R` leaks
   into post-reset execution.

---

# Part B — RISC-V CPU Binding

## 6. Fetch, stalls, traps, interrupts and atomics

These rules belong to the RISC-V CPU profile, not to generic Wishbone:

- **Instruction fetch & RV32C:** instruction reads return aligned 32-bit words.
  For compressed instructions (`Zca`/`Zcf`), the CPU selects the relevant
  halfword internally. A 32-bit instruction starting at byte offset `2` requires
  two sequential aligned fetches; assemble the first word's upper halfword and
  the second word's lower halfword in order.
- **Misaligned data accesses:** halfword (`A[0]='1'`) and word (`A[1:0]/="00"`)
  misalignments MUST raise the corresponding address-misaligned exception
  locally, without issuing a bus request. Automatic split data accesses are not
  supported.
- **Single-consumption guarantee:** a wait state on one port MUST NOT corrupt an
  active transfer on the other port, advance an instruction twice, or duplicate
  a store.
- **Redirects during fetch:** on a branch/jump/trap redirect, the master MUST
  complete any in-flight `iwb_*` fetch and discard its response (including any
  `ERR`) when it belongs to the abandoned path. Do NOT cancel a request mid-
  transfer or execute stale instructions.
- **Non-speculative data side effects:** loads/stores to potentially
  side-effecting addresses (e.g. MMIO) MUST NOT be issued speculatively; older
  control flow and traps must be resolved first.
- **Interrupt deferral:** while a `dwb_*` request is outstanding, defer
  asynchronous interrupt entry until completion and the corresponding precise
  instruction boundary. A write acknowledged on the same edge an interrupt
  becomes pending is already committed and MUST NOT be replayed.
- **Bus error traps:**
  - Fetch `ERR` → instruction access fault (`mcause = 1`), `mtval` = address of
    the failing instruction portion.
  - Load `ERR` → load access fault (`mcause = 5`), `mtval` = original effective
    byte address.
  - Store `ERR` → store/AMO access fault (`mcause = 7`), `mtval` = original
    effective byte address.
  - Do NOT commit a faulting instruction; set `mepc` to its instruction PC.
- **No implicit master timeout:** a system interconnect or slave may implement a
  timeout returning `ERR`. Simulation uses a watchdog to catch hangs.
- **Atomic operations (`RV32A` / `LR.W` / `SC.W` / `AMO*.W`):**
  - Because `CYC` is deasserted after **every** transfer and there is no `LOCK`
    signal, this profile **cannot** guarantee bus-level atomicity for a
    read-modify-write `AMO*` sequence against another bus master.
  - Enabling `RV32A` is valid ONLY under a separately validated single-master
    RAM policy (e.g., the CPU is the sole master of RAM, with no DMA, second
    hart, or live JTAG memory writer during execution).
  - Adding any DMA, debug writer, or multi-core arbiter requires an explicit
    locking/reservation-snooping extension; this spec MUST NOT be cited as
    multi-master `RV32A` support.

---

# Verification

## 7. Required executable verification before enabling this profile

The existing fixed-latency testbenches cannot validate this profile unchanged.
All checks below operate strictly on public ports.

### Executable artifacts to provide
1. **Wishbone Classic BFM (slave responder):** supports zero-wait combinational
   responses, fixed delays (`1, 2, 7` cycles), reproducible randomized latency,
   and programmable `ERR` injection on specified addresses/transfers.
2. **Protocol monitor / formal assertions:** tailored specifically to **this**
   Classic single-transfer profile (`CYC=STB`, stability while waiting, mutual
   exclusion of `ACK`/`ERR`, mandatory 1-cycle idle gap, reset idle rules).
   *Do NOT attach a pipelined checker (e.g., unmodified `fwb_master.v`) directly
   without adapting it to Classic mode and the idle-gap rule.*

### Mandatory test matrix
1. Fetch/load/store with 0-wait, fixed waits (`1, 2, 7` cycles), and seeded
   random latency.
2. Request stability during waits, registered master outputs (no combinational
   loop from `ACK`/`ERR`/`DAT_R`), and mandatory 1-cycle idle gap on both ports.
3. Byte/halfword/word lane mapping and preservation of unselected bytes.
4. Side-effect counting: exactly one write/MMIO read per `ACK`, zero on `ERR`,
   including interrupts coincident with the completion edge.
5. Independent `iwb_*` and `dwb_*` latencies with simultaneous active requests.
6. Redirect during a pending fetch, including a discarded stale `ERR`.
7. Compressed (`RV32C`) fetches crossing a 4-byte word boundary.
8. Fetch/load/store `ERR` traps, misaligned data accesses, precise `mepc`/`mtval`.
9. Asynchronous `rst` asserted mid-transfer with synchronized release across
   ≥ 2 cycles; verify no stale post-reset response leaks through.
10. Full ISA regressions under variable wait states, followed by FPGA synthesis
    and timing verification (reporting the 1-cycle idle-gap throughput impact).
    Never infer CPU/SoC correctness from a bus-only test.
