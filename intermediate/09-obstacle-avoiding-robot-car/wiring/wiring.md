# Wiring Notes — Obstacle-Avoiding Robot Car

```
Raspberry Pi                    L298N Motor Driver
------------                    --------------------
GPIO23 (pin 16) ----------------> IN1 (left motor)
GPIO24 (pin 18) ----------------> IN2 (left motor)
GPIO12 (pin 32) ----------------> ENA (left motor PWM speed)
GPIO27 (pin 13) ----------------> IN3 (right motor)
GPIO22 (pin 15) ----------------> IN4 (right motor)
GPIO13 (pin 33) ----------------> ENB (right motor PWM speed)
GND    (pin 6)  ----------------> GND (shared with Pi logic ground)

L298N OUT1/OUT2 -----------------> Left DC motor terminals
L298N OUT3/OUT4 -----------------> Right DC motor terminals
L298N 12V/GND ---------------------> Motor battery pack (NOT the Pi's supply)

Raspberry Pi                    HC-SR04 (front-facing)
------------                    ------------------------
5V    (pin 2)  -----------------> VCC
GND   (pin 6)  -----------------> GND
GPIO5 (pin 29) -----------------> TRIG
GPIO6 (pin 31) --<--[1k]--+--[2k]--> GND   (voltage divider on ECHO)
                            |
                        GPIO6 (pin 31)
```

Notes:
- Power the L298N's motor supply (12V terminal block) from a dedicated
  battery pack sized for your motors — **do not** power motors from the
  Pi's 5V rail, as motor stall current can brown out or damage the Pi.
- Tie the L298N's logic GND, motor battery GND, and Pi GND all together
  (common ground) even though the motor supply is separate — otherwise
  the PWM/direction signals have no shared reference.
- The HC-SR04 ECHO line needs the same 1k/2k voltage divider used in the
  basic-tier parking sensor project, since it outputs 5V and Pi GPIO
  inputs are 3.3V-max.
- Mount the HC-SR04 facing forward at roughly bumper height for reliable
  obstacle detection.
