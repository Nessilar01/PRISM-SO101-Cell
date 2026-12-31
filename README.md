# PRISM: automated pick-and-place cell with an SO-101 arm

**2nd Prize, Delta Cup 2026** (106 submissions from 9 countries), team Mekkharm, 3 members.

| Demo (2.5x speed) | At Delta Cup 2026 |
|---|---|
| ![Pick-and-place demo](images/demo.gif) | ![SO-101 arm at the conveyor](images/arm.jpg) |

[Watch the clip at normal speed](demo.mp4). In this run the arm picks a white block and a red block and places them in different bins.

## What it does

1. A servo feeder pushes a block from the magazine onto the conveyor.
2. An IR sensor detects the block at the pick point and the belt stops.
3. The SO-101 arm picks the block and places it in the correct slot.

## My part (Waikoonnart Jariyasuthamkul)

- CAD and 3D printing: magazine, brackets and belt tensioner
- Automation: testing and tuning of the feeder, conveyor and pick cycle
- Wiring of the emergency stop, fuse box and power supply

Teammates set up the Raspberry Pi and Arduino Mega and taught the arm poses. A teammate built the camera system.
The SO-101 arm is an open-source design and is not my own.

| CAD model | Built cell, during development |
|---|---|
| ![CAD model](images/cad.jpg) | ![Built cell](images/cell_top.jpg) |

## Hardware

- SO-101 arm with six STS3215 servos
- Conveyor with a DC gear motor and encoder, and a BTS7960 driver
- IR sensor at the pick point
- Arduino controller; software nodes communicate over MQTT (Mosquitto)

## Test results on the real cell (23 Oct 2026)

Four logged runs of 100 full cycles (feed, transport, grip, carry, release), with a shorter cycle each time:

| Average time per cycle | Completed | Main problem | Log |
|---|---|---|---|
| 15.2 s | 99 of 100 | 1 belt watchdog fault | [CSV](logs/real_cycles_20261023_141150.csv) |
| 10.6 s | 99 of 100 | 1 belt watchdog fault | [CSV](logs/real_cycles_20261023_144453.csv) |
| 9.1 s | 82 of 100 | 15 belt watchdog faults, with the next block fed while the arm was still working | [CSV](logs/real_cycles_20261023_210804.csv) |
| 5.3 s | 0 confirmed | 10 missed grips, 87 grips flagged as uncertain by a new check | [CSV](logs/real_cycles_20261023_222658.csv) |

"Completed" means that the controller confirmed every step. The final position of each block was not measured separately.
The control settings and the grip check also changed between runs, so cycle time is not the only difference.

## Code and logs

- [`code/riff-real.py`](code/riff-real.py): runs the pick cycle on the real cell over USB serial, recovers after a failed cycle, and logs temperature, current, speed and position of every motor. It has a small local web page to set the parameters.
- [`code/compare_runs.py`](code/compare_runs.py): compares two logged runs side by side.
- [`firmware/so101_mega_controller/`](firmware/so101_mega_controller/): Arduino Mega firmware for the arm, conveyor, feeder and sensors, by a teammate and shared with permission. The belt watchdog described below is in `belt_module.h`. Libraries: SCServo, OneWire, DallasTemperature.
- [`code/so101_dpad_poses.json`](code/so101_dpad_poses.json): arm poses taught by a teammate, as servo positions for this cell only.
- [`logs/`](logs/): one row per cycle for the four runs above.

The program is the version of 12 Nov 2026. The logged runs used earlier versions of it.
The camera code is not included. The program needs the real cell and the poses taught for it, so it is here to read, not to run elsewhere.

```bash
python code/compare_runs.py logs/real_cycles_20261023_141150.csv logs/real_cycles_20261023_144453.csv
```

## Later results (12-13 Nov 2026)

| Runs | Completed cycles |
|---|---|
| Best long run | 199 of 200 |
| Worst long run | 4 of 27 |
| All runs on both days, including development runs | 709 of 790 (90%) |

The logs count a cycle as completed when the program finished every step. A person did not check each block.

## Conveyor delivery test (24 Oct 2026)

| Speed setting | Result |
|---|---|
| 100 rpm | 16 of 16 blocks reached the pick point |
| 80 rpm | 1 of 10 cycles timed out |
| 20 rpm | All 3 cycles timed out |

These results measure block delivery to the pick point, not the success rate of the arm.

## Problems solved

- **Belt faults in 15 of 100 cycles:** the controller watchdog was set to 500 ms. After a change to 1,500 ms, there were no belt faults in 997 later logged cycles. Other parts of the system also changed in this period.
- **Belt running in the wrong direction:** I swapped the two motor drive signals, then the encoder A/B signals so that the count matched the new direction.
- **Magazine redesign that stopped working:** I changed the design too quickly, traced the cause and fixed it. I now list the effects of a change before I make it.

## Award

![Team Mekkharm receiving the Second Prize](images/award.jpg)
