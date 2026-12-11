# 18-649 Final System Design Document: Tabletop Drive-by-Wire Car

**Team T01: Misho Alexandrov (mvalexan), Ore Abolade (oabolade), T'sairus Beasley (tbeasley)** · 2026-12-11

**Repository:** [github.com/o-abolade/18-649-Tabletop-Drive-by-Wire-Car](https://github.com/o-abolade/18-649-Tabletop-Drive-by-Wire-Car).
Final code is in `Lab5_Time_Sync/`. This document replaces the Lab 1 SDD
(`Doc/lab1/Requirement_Document.md`) with the design as built and measured.
Section 12 lists what changed since Lab 1. Measurement methods and captures
are in the Lab 3 and Lab 5 reports.

## 1. Objective and scope

The system gives electronic control of a tabletop car through three zones on
two independent CAN buses:
- driver steering, throttle, brake and turn-signal inputs become steering,
  drivetrain and blinker commands, with brake always overriding throttle;
- wheel speed is held by encoder feedback;
- every message goes on CAN A and CAN B in parallel, so losing one bus, or
  one node's link to one bus, costs no function and no switchover time;
- zone failures and degraded links are detected, and every zone takes a
  defined safe state and recovers without a reset;
- the nodes agree on the network state through Raft and share a global time,
  so front and rear blinkers switch together and the system enters a failure
  mode when the cockpit is lost.

**Zones:** N1 cockpit (Raspberry Pi 4), N2 front/steering and N3
rear/drivetrain (Nucleo-F401RE, Zephyr RTOS). A laptop proxy forwards the
Logitech wheel and pedals over UDP.

## 2. System architecture

![Figure 1: System architecture. Three zones, each with its own controller and transceiver on each bus; the laptop proxy feeds N1 over UDP; the cloud node is the Lab 5 extra credit](../assets/sdd/architecture.svg)

| Node | Hardware | Inputs | Outputs | Messages sent |
|---|---|---|---|---|
| N1 cockpit | Pi 4, Linux, `cockpit` service (`SCHED_FIFO` 80, CPU 3) | UDP wheel/pedals/buttons every 20 ms | HZ lamp, DEG/ERR LEDs, uplink to cloud | CTRL, BLINK, HB_N1, Raft, REF when leader |
| N2 steering | Nucleo-F401RE, Zephyr | CAN, B1 test button | servo, FL/FR lamps, DEG/ERR LEDs | HB_N2, FORCE, FAULT, Raft, relayed frames |
| N3 drivetrain | Nucleo-F401RE, Zephyr | CAN, 2 encoders, B1 test button | L298N (2 motors), RL/RR lamps, DEG/ERR LEDs | HB_N3, FAULT, Raft, relayed frames |

## 3. Hardware design

### 3.1 Demonstrated build (breadboard)

Each node has two XIAO CAN modules (MCP2515 controller + SN65HVD230 3.3 V
transceiver, 16 MHz crystal), one per bus, sharing the node's SPI bus with
separate CS and INT lines. Both buses are linear (N1–N2–N3) and terminated
by the P1 pad (120 Ω) of the N1 and N3 modules. Each tap has a CANH/CANL
jumper pair for fault injection.

![Figure 2: Dual-CAN wiring as built: bus termination, jumpers, SPI/CS/INT of every module and the test-point boards](../assets/lab3_wiring_schematic.drawio.png)

| Function | N2 / N3 (Nucleo) | N1 (Pi) |
|---|---|---|
| SPI (shared) | SCK PA5, MISO PA6, MOSI PA7 (SPI1, 5.25 MHz) | SPI0: GPIO11/9/10 |
| Bus A module: CS / INT | PB6 / PA10 | CE0 / GPIO25 |
| Bus B module: CS / INT | PC7 / PB5 | CE1 / GPIO24 |
| DEG_A / DEG_B / ERR LEDs | PC3 / PC2 / PC12 | GPIO, see `PIN_MAP.md` |
| Actuators | N2: servo PB4 (TIM3), FL PB9, FR PB8. N3: ENA PA0, ENB PB13, IN1–4 PC1/PC0/PA9/PB3, RL PB9, RR PB8 | HZ lamp GPIO12 |
| Encoders (N3) | right PA8/PA1, left PB4/PB0 (3V3 supplied) | — |
| Time sync | PPS PA4, REF_RX PB10, LEADER PC4, SYNC PC5 | PPS GPIO17, REF_RX GPIO4 |
| Test button | on-board B1 (PC13) | wheel button 6 |

Full pin map: `Lab5_Time_Sync/PIN_MAP.md`. Bus levels measured: idle about
2.2 V, dominant differential 2.07 V (A) and 1.97 V (B).

### 3.2 Custom PCB (Lab 4)

The Lab 4 board integrates both STM32 zones (2 × STM32F401RET6), six
MCP2515/SN65HVD230 pairs with jumpers, the L298 H-bridge, current sensing
(ACS712 per motor, shunt + INA180 on the servo) and three buck rails
(3V3, 5 V, 6V8) from a 12 V NiMH pack (Tenergy 11616, 4.2 Ah), with a fuse and
reverse-polarity P-MOSFET (IRF4905). Worst-case peak load is 9.79 A, within
the pack's 30 A rating; the rails still regulate at the 7.1 V sagged input.
The board was fabricated but bring-up was not completed, so the
demonstrated system runs on the breadboard build of 3.1 with the same
firmware.

<div class="grid2">
<figure><img src="../assets/sdd/pcb_sch_power.png" alt=""><figcaption>Power sheet</figcaption></figure>
<figure><img src="../assets/sdd/pcb_sch_front_steering.png" alt=""><figcaption>Front/steering zone</figcaption></figure>
<figure><img src="../assets/sdd/pcb_sch_rear_drivetrain.png" alt=""><figcaption>Rear/drivetrain zone</figcaption></figure>
<figure><img src="../assets/sdd/pcb_sch_cockpit.png" alt=""><figcaption>Cockpit (Pi) interface</figcaption></figure>
<figure><img src="../assets/sdd/pcb_layout_top.png" alt=""><figcaption>Layout, top</figcaption></figure>
<figure><img src="../assets/sdd/pcb_render_3d_chassis.png" alt=""><figcaption>3-D render on the chassis</figcaption></figure>
</div>

<p class="caption">Figure 3: Lab 4 PCB schematics and layout (full-size sheets in <code>Doc/assets/lab4/</code>).</p>

## 4. Software architecture

All three nodes share two plain-C libraries: `can_proto` (catalog,
sequence counters, CRCs) and the Lab 5 core (Raft, log, network state,
global time). Only the platform glue differs between Zephyr and Linux.

![Figure 4: Software layers per node. The purple band is compiled unchanged into all three nodes and the host tests](../assets/sdd/software.svg)

**Receive path:** the MCP2515 INT line wakes the driver's cooperative RX
thread, which reads the frame over SPI. `can_link` keeps the first copy of
each (ID, seq), drops the duplicate, checks the CTRL CRC-8 and hands the frame
to the task that owns it. **Send path:** one helper queues the frame on both
controllers back to back and bumps the sequence counter once.

| Task (STM32) | Prio | Period / trigger | Deadline | Job |
|---|---:|---|---|---|
| MCP2515 RX ×2 | coop 2 | per frame | — | SPI read, dedup, dispatch |
| CAN_TX ×2 | 0 | queued frame | — | one TX queue per controller |
| RELAY (N2, N3) | 1 | routed frame | — | forward to the other bus |
| DRIVE (N3) / STEER (N2) | 2 | CTRL, 20 ms | 2 ms / 50 ms | brake, PWM, servo |
| BLINK_F / BLINK_R | 3 | global-time edge | 1 ms sync | lamp edges |
| TEST_BTN | 4 | press | 10 ms | LOCAL_FAIL, FAULT |
| RAFT | 4 | 2 ms tick | 20 ms (REF) | Raft, time sync, client |
| PID (N3) | 5 | 10 ms | 10 ms | speed loop |
| HB_MON | 6 | 10 ms | 20 ms | link and zone health, state, IWDG feed |
| HB_TX | 7 | 20 ms | 20 ms | heartbeat |
| FORCE_TX (N2) | 8 | 50 ms | 50 ms | force frame |

On the Pi, the cockpit loop runs at `SCHED_FIFO` 80 on CPU 3, the PPS thread
at FIFO 85 on CPU 2, and the cloud uplink at `SCHED_OTHER` (nice 10) on CPU 1,
so network I/O never delays CTRL.

## 5. System state chart

![Figure 5: Zone state chart, identical on all three zones (HB byte 1 carries the state number). Bus health, Raft role and failure mode run concurrently and do not change the zone state](../assets/sdd/state_chart.svg)

- **Priority of the checks (HB_MON, every 10 ms):** LOCAL_FAIL, then zone
  lost, then FAULT from another zone, then CTRL stale or out of range;
  otherwise NORMAL.
- **Heartbeats:** sent in ERROR and NORMAL, so a healthy zone reacting to a
  fault elsewhere is not counted as a second failure. Stopped in LOCAL_FAIL.
  The cockpit also stops after 100 ms without UDP.
- **Isolated node:** hears no one, lights both DEG LEDs and takes its own
  safe state (ERROR). It reports nothing about the others, since it cannot
  tell whether it or they failed.
- **Failure mode (Lab 5):** when `COCKPIT_ERROR` is committed, every zone
  flashes hazards at 4 Hz instead of 2 Hz until `COCKPIT_OK` is committed.

## 6. Sequence diagrams (S1–S6, plus the Lab 5 failover)

![Figure 6: S1 throttle](../assets/sdd/s1_throttle.svg)

![Figure 7: S2 brake](../assets/sdd/s2_brake.svg)

![Figure 8: S3 steering and force feedback](../assets/sdd/s3_steering.svg)

![Figure 9: S4 turn signals and hazards on global time](../assets/sdd/s4_blinkers.svg)

![Figure 10: S5 self test (drivetrain failure shown; the same rules apply to every zone)](../assets/sdd/s5_self_test.svg)

![Figure 11: S6 CAN link fault, routing and restoration](../assets/sdd/s6_can_fault.svg)

![Figure 12: S7 (Lab 5) cockpit failure: election, failure mode and rejoin](../assets/sdd/s7_cockpit_failover.svg)

## 7. Traceability

Code paths are under `Lab5_Time_Sync/`. Status: every use case is
**Verified** on hardware except where noted.

| Use case | Requirements | Zones | Code | Verification |
|---|---|---|---|---|
| S1 throttle | R2.1, R3 | N1, N3 | `pi_cockpit/cockpit.c` (mapping), `stm32_drivetrain/src/main.c` (DRIVE), `pid_controller.c`, `motor_control.c`, `encoder.c` | Throttle chain 626 µs (Lab 3 photo 2); speed loop on the car |
| S2 brake | R2.2, R3 | N1, N3 | same as S1; `brake_locked()` | Brake chain 940 µs, relayed 1.1 ms (Lab 3 photos 1, 3) |
| S3 steering | R2.3, R3 | N1, N2 | `stm32_steering/src/steering.c`, `main.c` | Full range on the servo; RTA 13.1 ms. Force feedback is a dummy counter, not forwarded to the proxy (**Not met**) |
| S4 blinkers | R2.4, R3 | all | `cockpit.c` (latch, self-cancel), `common/zephyr/zone_core.c`, `gsync.c` | FL–RL 0.5 µs, FR–RR 1 µs (Lab 5 §1); self-cancel on the wheel |
| S5 self test | R2.5, R3, R4.5 | all | `zone_core.c` (TEST_BTN, HB_MON, IWDG), `cockpit.c` (UDP timeout) | Local fail 20 µs, error propagation 1.1 ms, restore (Lab 3 photos 12–13) |
| S6 CAN faults | R4.1–R4.8 | all | `common/zephyr/can_link.c`, `relay.c`, `common/raft/netstate.c`, `can_up.sh` (`restart-ms 100`) | Fault matrix §11; DEG 68.6 ms, clear 14.8 ms, isolation 68.4 ms |
| S7 consensus and sync | Lab 5 | all | `common/raft/*`, `common/zephyr/raft_node.c`, `gsync.c`, `pi_cockpit/pi_sync.c` | 38 host tests; Lab 5 checkoffs 1–10 and demo log `T01_lab5_raft.log` |

## 8. Timing analysis

Bounds are from the Lab 3 response-time analysis with measured WCETs (Lab 3
Appendix B); measurements are scope maxima over repeated runs.

| Requirement | Deadline | Analysis bound | Measured max | Result |
|---|---|---:|---:|---|
| Throttle response (R2.1) | 2 ms | 12.9 ms | 626 µs | met as measured |
| Brake response (R2.2) | 2 ms | 12.9 ms | 940 µs | met as measured |
| Brake via relay (scenario c) | 2 ms | 24.8 ms | 1.1 ms | met as measured |
| Steering response (R2.3) | 50 ms | 13.1 ms | — | met by analysis |
| Force frame period (R2.3) | 50 ms | 50 ms timer, R = 7.3 ms | — | frame met; proxy output not implemented |
| Turn-signal start (R2.4) | 100 ms | 15.5 ms + 50 ms start offset | — | met by analysis |
| Front/rear sync (R2.4) | 1 ms | Lab 3: 15.3 ms; Lab 5: edges from global time | 0.5 µs (Lab 3: 768 µs) | met |
| Local fail (R2.5) | 10 ms | 11.4 ms | 20 µs | met as measured |
| Error propagation, button (R2.5) | 100 ms | 37.0 ms | 1.1 ms | met |
| Error on zone silent / isolation (R4.5, R4.8d) | 100 ms | 96.9 ms | 68.4 ms | met |
| Heartbeat period (R4.5) | 20 ms ±10 % | absolute 20 ms schedule, R ≤ 7.2 ms | — | met by analysis |
| Degraded detection (R4.7) | 60 ms + poll | 70 ms | 68.6 ms | met |
| Degraded clear / bus-off recovery | 100 ms | — | 14.8 ms | met |
| Restoration to NORMAL (R4.8f) | 500 ms | — | 16.5 ms | met |
| Time-sync accuracy (Lab 5) | 1 ms | — | PPS < 1 µs; 6 µs after 83 s holdover | met |

**Analysis vs measurement.** Every bound over its deadline comes from one
term: Zephyr's MCP2515 driver charged for a burst of every frame arriving
at once (about 300 µs of SPI per frame, cooperative priority). The captures
never saw that alignment, but clock drift makes it possible, so the 2 ms
chains are met as measured but not guaranteed. Remedies (not implemented): a
leaner receive path or SPI DMA, and relaying only after a link is seen down,
which the Lab 5 routing now does (Section 9).

## 9. CAN message catalog and bus utilization

500 kbit/s, standard 11-bit IDs, DLC 8, every frame on both buses. Byte 0
holds a 4-bit sequence counter (per ID per sender) and flags; in Lab 5 frames
the high nibble is a CRC-4 of bytes 1–7. Lower ID wins arbitration, so the
safety frames come first. Lab 5 frames have one ID per sender (base + node),
so two nodes never send the same ID with different data.

| ID | Name | From → to | Period / trigger | Payload (bytes 1–7) |
|---|---|---|---|---|
| 0x010 | CTRL | N1 → N2, N3 | 20 ms (UDP) | steer int16 ±1000, throttle %, brake %, buttons, CRC-8 |
| 0x020 | FAULT | any → all | event, ≥20 ms apart | failing zone, reason (button / CTRL range / HB lost) |
| 0x025–27 | REF | leader → all | 20 ms | term, cycle, master time of the previous REF on this bus, flags |
| 0x031–33 / 35–37 | REQ_VOTE / VOTE | candidate ↔ voters | election | term, last index/term, pre-vote / granted |
| 0x041–43 / 45–47 | APPEND / APPEND_ACK | leader ↔ followers | per entry; empty every 100 ms | term, index, entry term, event, commit / match index |
| 0x051–53 | SNAPSHOT | leader → all | catch-up | term, index, 16-bit network state |
| 0x061–63 / 65–67 | EVENT / EVENT_RESP | client ↔ leader | on change, retry 50 ms | event code / result (OK, REDIRECT, NO_CHANGE) |
| 0x100–102 | HB_N1–N3 | each zone | 20 ms | zone state, own link health (used for routing) |
| 0x200 | BLINK | N1 → N2, N3 | on change + each 500 ms | side, phase, start time (global µs) |
| 0x300 | FORCE | N2 → N1 | 50 ms | force int8 (dummy counter) |

**Handling rules:** dedup by (ID, seq), accepting 1–7 ahead or after 100 ms
of silence; CTRL CRC-8 (poly 0x07) over bytes 0–5; out-of-range CTRL puts
the zone in ERROR and sends FAULT; Raft frames failing CRC-4, or with a term
more than 32 ahead, are dropped.

**Utilization** (270 µs per worst-case stuffed frame):

| Case | Per bus |
|---|---:|
| Lab 3 catalog, no relay: 6 × 270 µs / 20 ms + 270 µs / 50 ms | 8.6 % |
| + Lab 5: REF 1.35 % + empty APPEND 0.27 % | 10.2 % |
| Scenario (c): 11.3 % (Lab 3 frames, relayed) + up to 3.2 % Lab 5 frames | ≤ 14.5 % |
| Worst bus with Lab 3's always-on relay (no longer used) | 19.4 % |

All cases are far below the 50 % limit (R4.6).

## 10. Team-defined values (final)

| Value | Choice | Source |
|---|---|---|
| Steering | wheel ±32768 → steer ±1000 (monotonic); servo 1000/1500/2000 µs on 20 ms | `cockpit.c`, `steering.c` |
| Throttle / brake | pedals → 0–100 %; brake ≥ 5 % brakes and overrides throttle | `stm32_drivetrain/src/main.c` |
| Speed control | duty 55 % + 45 % × throttle, PID trim ±40 %, 10 ms, Kp 0.15, Ki 0.04, Kd 0; full throttle = 6500 encoder transitions/s | same |
| Turn signals | 1 Hz, 50 % duty; start 50 ms after BLINK; self-cancel at ±400 | `cockpit.c`, `zone_core.c` |
| Hazards | 2 Hz (ERROR, LOCAL_FAIL); 4 Hz in failure mode | `ZONE_HAZARD_HALF_MS` |
| Test button | first edge acts; 50 ms debounce; double press ≤ 500 ms restores | `ZONE_BTN_*` |
| Heartbeat / health | 20 ms; link or zone lost after 60 ms (HB_MON every 10 ms); CTRL timeout 100 ms; FAULT ≥ 20 ms apart | `zone_config.h` |
| Watchdog | STM32 IWDG 200 ms, fed by HB_MON | `ZONE_WDT_TIMEOUT_MS` |
| CAN bit timing | 500 kbit/s, 16 MHz crystal, 16 TQ, sample point 87.5 %, SJW 1 | `dual_can.overlay`, `can_up.sh` |
| Raft | N = 3, heartbeat (REF) 20 ms, 3 missed, jitter 0–39 ms, log 30000 (STM32: 256-entry ring + snapshot), node down after 200 ms | `raft_config.h` |
| Time sync | drift ratio over ≥ 4 s, filter 1/4; outlier 150 µs; SYNC valid 60 ms; relayed REF +400 µs | `gtime.c`, `refsync.c` |
| Indicators | DEG_A / DEG_B = link degraded; ERR = not NORMAL; LEADER, SYNC | `dual_can.overlay` |

## 11. Dual-CAN redundancy and fault-injection matrix

**Redundancy:** two independent controllers and transceivers per node, hot
parallel transmission, first-copy-wins reception. There is no switchover:
losing a bus only removes the duplicate. **Routing (Lab 5):** each node
derives a relay table from the committed network graph (`getNetwork()`),
and from the link health in heartbeats so the relay starts before the
report commits. Exactly one node relays (the lowest-numbered STM32 on both
buses); the Pi never relays because Linux has no worst-case timing bound.

| R4.8 | Fault (jumpers pulled) | Expected | DEG LEDs | Measured (hardware) |
|---|---|---|---|---|
| a / b | one node off A (or B) | all NORMAL, no switchover | that node's DEG_x | DEG on 68.6 ms max; all NORMAL |
| c | N1 and N2, or N1 and N3, off opposite buses | all NORMAL; the STM32 on both buses relays | each node its own DEG_x | all NORMAL; relayed brake 1.1 ms; Lab 5: exactly 2 link entries committed |
| c | N2 and N3 off opposite buses | needs the Pi to relay: not supported; fails safe (N3 brakes, hazards) | N2, N3 DEG_x | not run (excluded by the TA) |
| d | one node off A and B | others ERROR; isolated node fail-safe; N2 isolated holds steering | that node both DEG | others 68.4 ms, isolated 53.6 ms (≤ 100 ms) |
| e | every node off the same bus | all NORMAL on the other bus | all DEG_x | all NORMAL, CTRL gaps ≤ 39 ms |
| f | jumpers restored | DEG clears ≤ 100 ms; NORMAL ≤ 500 ms; no reset | clear | clear 14.8 ms; NORMAL 16.5 ms |
| Lab 5 | cockpit powered off while leader | election, `COCKPIT_ERROR` committed, 4 Hz hazards in sync | — | committed 153 ms after takeover; FL–RL 0.74 µs; logs identical |

Bus-off recovery: MCP2515 automatic on the STM32s, `restart-ms 100` on the Pi.

## 12. What changed from Lab 1 to Lab 5

| Area | Lab 1 design | Final design | Why |
|---|---|---|---|
| States | INIT, NORMAL, LOCAL_FAIL, SYSTEM_FAIL | ERROR (power-up), NORMAL, LOCAL_FAIL, plus failure mode | Lab 3 template states; INIT and SYSTEM_FAIL had the same outputs |
| CAN catalog | own proposal (0x080, 0x100, 0x300–302, 0x400) | course template (CTRL 0x010 … FORCE 0x300) + Lab 5 Raft and REF frames | same task set for every team's RTA |
| Integrity | sequence counter only | + CRC-8 on CTRL, CRC-4 and term guard on Raft frames | a loose Pi SPI wire delivered garbled frames with valid CAN CRCs |
| Pi ↔ STM32 link | Lab 2 UART | dual CAN only | Lab 3 zone architecture |
| Lost links | no relay (assumed every node stays reachable on its healthy bus) | Lab 3: N2 and N3 always relay. Lab 5: one relay, chosen from the committed network graph | always-on relay doubled traffic (worst bus 19.4 %) |
| Blinker sync | cockpit sends a frame per edge | edges computed from Raft global time; BLINK carries a start time | sync went from 768 µs to 0.5 µs, and holds through a leader change |
| Consensus | none | Raft on all three nodes (same C core); leader = time master | agreement on the network state and failure mode |
| Force feedback | measured load, −100…100 to the proxy | dummy counter every 50 ms (Lab 3 template), not forwarded | the servo current sensor is only on the PCB, which was not brought up |
| Hardware | custom PCB with jumpers | PCB designed and fabricated, not brought up; breadboard build with XIAO modules | bring-up not finished; demo on the breadboard |
| Verification tools | USB-CAN analyzer | scope on GPIO test points, `candump` on the Pi, console logs | test points time each stage of a chain directly |
| Cloud | none | Pi uplink to Redis + GUI (extra credit) | off the real-time path |

**Open items:** force feedback to the proxy (S3), N2/N3 off opposite buses
(needs a deterministic relay on N1), and bring-up of the PCB.
