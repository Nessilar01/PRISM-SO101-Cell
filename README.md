# PRISM: automated pick-and-place cell with an SO-101 arm

**2nd Prize, Delta Cup 2026** (106 submissions from 9 countries), team Mekkharm, 3 members.

PRISM is a decision-support system that helps a factory run its machines efficiently while aiming to use as little energy as possible. This repository holds the pick-and-place cell that we built to demonstrate it.

Energy result (26 Oct 2026, belt set to 20 rpm): when the feeder ran empty, the line used about 11 J before it stopped with PRISM in control (three logged events), against about 114 J when it only observed (one logged event). This counts the motors only, and the arm part is an estimate from servo current. While blocks flow, the energy per block is about the same either way (about 21 to 24 J). These energy logs are not in this repository.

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

### Printed parts

STL files of 11 parts are in [`cad/`](cad/). GitHub shows each one in 3D.

![Printed parts](images/cad_parts.png)

| Parts | Purpose |
|---|---|
| M05 bottom, mid, top | Block magazine in three sections |
| M06, M07 | Feeder blade and servo mount |
| M03a, M03b | Belt tensioner carriage and bracket |
| M36 post, saddle | IR sensor holder at the pick point |
| M15 | Rest cradle for the arm |
| M20 | Emergency stop enclosure |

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
| 5.3 s | 0 confirmed | 10 missed grips, 87 grips flagged as uncertain by a new check that proved too strict | [CSV](logs/real_cycles_20261023_222658.csv) |

"Completed" means that the controller confirmed every step. The final position of each block was not measured separately.
The control settings and the grip check also changed between runs, so cycle time is not the only difference.
The new check compared the gripper current with a limit. It also flagged most clean grips, so the current program leaves it off by default.
Shorter development runs from the same day are not in this table.

## Code and logs

- [`code/riff-real.py`](code/riff-real.py): runs the pick cycle on the real cell over USB serial, recovers after a failed cycle, and logs temperature, current, speed and position of every motor. It has a small local web page to set the parameters.
- [`code/compare_runs.py`](code/compare_runs.py): compares two logged runs side by side.
- [`firmware/so101_mega_controller/`](firmware/so101_mega_controller/): Arduino Mega firmware for the arm, conveyor, feeder and sensors, by a teammate and shared with permission. The belt watchdog described below is in `belt_module.h`. Libraries: SCServo, OneWire, DallasTemperature.
- [`code/so101_dpad_poses.json`](code/so101_dpad_poses.json): arm poses taught by a teammate, as servo positions for this cell only.
- [`logs/`](logs/): one row per cycle for the four runs above, for the runs used in the watchdog comparison below, and for all November runs.

`riff-real.py` is the version of 12 Nov 2026. The October runs used earlier versions of it. The November runs in `logs/november/` used another program of the team, `auto_en_new.py`, which is not included here.
The camera code is not included. The program needs the real cell and the poses taught for it, so it is here to read, not to run elsewhere.

```bash
python code/compare_runs.py logs/real_cycles_20261023_141150.csv logs/real_cycles_20261023_144453.csv
```

## Later results (10-14 Nov 2026)

All logged runs of the five days, including development runs:

| Day | Completed cycles |
|---|---|
| 10 Nov | 47 of 85 (55%) |
| 11 Nov | 43 of 92 (47%) |
| 12 Nov | 203 of 250 (81%) |
| 13 Nov | 506 of 540 (94%) |
| 14 Nov | 171 of 175 (98%) |

- The best long run completed 199 of 200 cycles (13 Nov). On 12-13 Nov together, 709 of 790 cycles completed (90%), and the worst long run completed 4 of 27.
- Every run is in [`logs/november/`](logs/november/), with one row per run in [`summary.csv`](logs/november/summary.csv).
- The logs count a cycle as completed when the program finished every step. A person did not check each block.

## Conveyor delivery test (24 Oct 2026)

| Speed setting | Blocks that reached the pick point |
|---|---|
| 100 | 57 of 60, in two runs (20 of 23, then 37 of 37) |
| 80 | 9 of 10 |
| 20 | 0 of 3 |

The other cycles timed out. The cause of the three timeouts at setting 100 was not recorded.
The speed setting is not the real speed in rpm. The encoder constant was wrong at that time, so the belt motor turned about 9 times slower than the setting.
These results measure block delivery to the pick point, not the success rate of the arm.

## Problems solved

- **Belt watchdog faults:** when the next block was fed while the arm was still working, the 500 ms controller watchdog stopped the belt 26 times in 168 cycles (logs [21:08](logs/real_cycles_20261023_210804.csv) and [21:33](logs/real_cycles_20261023_213339.csv)). After a change to 1,500 ms, the next 202 cycles had no watchdog fault (logs [22:02](logs/real_cycles_20261023_220234.csv), [22:08](logs/real_cycles_20261023_220832.csv), [22:22](logs/real_cycles_20261023_222213.csv) and [22:26](logs/real_cycles_20261023_222658.csv)). One of these cycles had a belt stall fault, which is a different problem. Other settings also changed between the runs. The November logs have no watchdog fault in 1,142 cycles, but some of those runs still used 500 ms.
- **Belt running in the wrong direction:** I swapped the two motor drive signals, then the encoder A/B signals so that the count matched the new direction.
- **Magazine redesign that stopped working:** I changed the design too quickly, traced the cause and fixed it. I now list the effects of a change before I make it.

## Award

![Team Mekkharm receiving the Second Prize](images/award.jpg)
