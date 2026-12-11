# Lab 5 Pin Map (breadboard build)

Everything that connects to the two Nucleo-F401RE boards and the Pi in the
Lab 5 build. Taken from the flashed firmware:
`stm32_steering/boards/nucleo_f401re.overlay`,
`stm32_drivetrain/boards/nucleo_f401re.overlay`,
`common/zephyr/dual_can.overlay`, and the Pi's `/boot/firmware/config.txt`
and `pi_cockpit/cockpit.c`. If you change a pin, change the overlay too.

"D" and "A" pins are the Arduino headers. "CN7-x" and "CN10-x" are the long
morpho headers (CN7 on the left, CN10 on the right, pin 1 at the top).

## 1. CAN modules (XIAO MCP2515)

Both Nucleos are wired the same. The module's labels are not the SPI names,
and the handout figure has MISO and MOSI swapped.

| Module pin | Function | Nucleo pin | STM32 |
|---|---|---|---|
| 3V3 | power | 3V3 | — |
| GND | ground | GND | — |
| D8 | SCK, shared by both modules | D13 | PA5 |
| D9 | MISO, shared | D12 | PA6 |
| D10 | MOSI, shared | D11 | PA7 |
| D7 | CS, bus A module | D10 | PB6 |
| D6 | INT, bus A module | D2 | PA10 |
| D7 | CS, bus B module | D9 | PC7 |
| D6 | INT, bus B module | D4 | PB5 |
| screw terminal | CANH / CANL | bus A or bus B rails | — |

Pi (same module pin labels):

| Module pin | Pi |
|---|---|
| 3V3 / GND | pin 1 or 17 / any GND |
| SCK | GPIO11, pin 23 |
| MOSI | GPIO10, pin 19 |
| MISO | GPIO9, pin 21 |
| CS | bus A: CE0, pin 24. Bus B: CE1, pin 26 |
| INT | bus A: GPIO25, pin 22. Bus B: GPIO24, pin 18 |

**Rules:**
- **3.3 V only.** The modules have no level shifting.
- **Crystal must be 16 MHz** (marked 16.000). Every node assumes it.
- **Termination:** each bus needs exactly two 120 Ω terminations, one at each
  end (CANH to CANL reads about 60 Ω with power off). On these modules the
  **P1** solder bridge switches the module's 120 Ω in. When you replace a
  module, copy the old module's P1 setting. A bus with no termination looks
  permanently busy, and no node can send on it.

## 2. Steering Nucleo (N2, front)

| Connect | Nucleo pin | STM32 |
|---|---|---|
| Servo signal | D5 | PB4 (TIM3 CH1) |
| Servo + | external 5–6 V supply, **not** the Nucleo | — |
| Servo GND | supply GND, tied to Nucleo GND | — |
| Front-left blinker (FL) | D14 | PB9 |
| Front-right blinker (FR) | D15 | PB8 |
| RELAY_TX test point | CN7-21 | PB7 |

## 3. Drivetrain Nucleo (N3, rear)

L298N motor driver:

| L298N pin | Nucleo pin | STM32 |
|---|---|---|
| ENA (left PWM) | A0 | PA0 (TIM2 CH1) |
| IN1 | A4 | PC1 |
| IN2 | A5 | PC0 |
| ENB (right PWM) | CN10-30 | PB13 (TIM1 CH1N) |
| IN3 | D8 | PA9 |
| IN4 (also the DIR_A test point) | D3 | PB3 |
| GND | Nucleo GND | — |
| 12 V / VS | motor supply | — |

Encoders and blinkers:

| Connect | Nucleo pin | STM32 |
|---|---|---|
| Right encoder A | D7 | PA8 |
| Right encoder B | A1 | PA1 |
| Left encoder A | D5 | PB4 |
| Left encoder B | A3 | PB0 |
| Rear-left blinker (RL) | D14 | PB9 |
| Rear-right blinker (RR) | D15 | PB8 |
| PWM_SET test point | CN10-4 | PC6 |
| PWM_OUT test point | A0 (same pin as ENA) | PA0 |

**Rules:**
- **Remove the ENA and ENB jumper caps** on the L298N before wiring A0 and
  CN10-30, or the motors ignore the PWM and run at full speed.
- **Never connect the L298N's 5V pin to the Nucleo.** Share GND only. The
  L298N inputs accept the Nucleo's 3.3 V signals.
- **Power the encoders from 3V3, not 5V.** A1 and A3 (PA1, PB0) are not
  5 V tolerant.
- **Right motor brake only changes IN4.** Forward is IN3=1, IN4=0; brake is
  IN3=1, IN4=1. Probe IN4 (D3) to see a forward-to-brake change.
- **Lift the wheels off the table** the first time the motors have power.
  The drivetrain drives as soon as the wheel sends a command.

## 4. Status LEDs, test points and time sync (same on both Nucleos)

| Signal | Nucleo pin | STM32 |
|---|---|---|
| CAN_RX_A | CN10-2 | PC8 |
| CAN_RX_B | CN10-1 | PC9 |
| CAN_TX_A | CN7-1 | PC10 |
| CAN_TX_B | CN7-2 | PC11 |
| DEG_A LED | CN7-37 | PC3 |
| DEG_B LED | CN7-35 | PC2 |
| ERR LED | CN7-3 | PC12 |
| PPS | A2 | PA4 |
| REF_RX | D6 | PB10 |
| LEADER LED | CN10-34 | PC4 |
| SYNC LED | CN10-6 | PC5 |
| Test button | on-board blue B1 | PC13 |

## 5. Pi (N1) test points and LEDs

| Signal | BCM GPIO | Header pin |
|---|---|---|
| UDP_RX | 18 | 12 |
| CMD_TX | 27 | 13 |
| CAN_TX_A | 22 | 15 |
| CAN_TX_B | 23 | 16 |
| DEG_A LED | 6 | 31 |
| DEG_B LED | 5 | 29 |
| PPS | 17 | 11 |
| REF_RX | 4 | 7 |
| LEADER LED | 26 | 37 |
| SYNC LED | 16 | 36 |
| Hazard lamp (HZ) | 12 | 32 |

## Pins you must not reuse

- **PA2 / PA3:** the ST-Link console. Reassigning them breaks the shell.
- **Pin numbers 5 and 10 for any other interrupt:** the CAN INTs use EXTI5
  and EXTI10.
- **PA5:** also drives the Nucleo's green user LED (LD2), which will flicker
  with SPI traffic. That's expected.
