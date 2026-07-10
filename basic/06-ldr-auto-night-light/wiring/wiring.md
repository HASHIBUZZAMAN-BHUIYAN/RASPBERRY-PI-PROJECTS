# Wiring Notes — LDR Automatic Night Light

```
3.3V (pin 1) ---[ LDR ]---+---[ 1uF cap ]--- GND (pin 6)
                           |
                       GPIO18 (pin 12)

Raspberry Pi                    Relay Module
------------                    ------------
GPIO23 (pin 16) ----------------> IN
5V     (pin 4)  ----------------> VCC
GND    (pin 9)  ----------------> GND

Relay module (mains side)       Lamp circuit
--------------------------      ------------
COM  --------------------------> Live wire (from plug)
NO   --------------------------> Live wire (to lamp socket)
```

Notes:
- The RC sensing node (GPIO18) sits at the junction between the LDR and
  the capacitor — this single pin is reused as an output (to discharge
  the cap) and then as an input (to time the recharge), which is how we
  read a pseudo-analog value without an ADC chip.
- **Mains safety:** only the relay's low-voltage control side (IN/VCC/GND)
  connects to the Pi. The COM/NO/NC terminals switch mains voltage — if
  you're not experienced with mains wiring, use a pre-made relay-controlled
  smart plug/socket instead of wiring a bare lamp cord.
- Most 5V relay modules have opto-isolation and can be triggered directly
  from a 3.3V GPIO signal; check your specific module's datasheet.
