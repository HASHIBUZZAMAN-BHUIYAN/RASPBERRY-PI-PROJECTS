# Wiring Notes — Local LLM Voice Assistant

```
Raspberry Pi                    Relay Module (demo smart-home target)
------------                    ----------------------------------------
GPIO17 (pin 11) ----------------> IN
5V     (pin 2)  ----------------> VCC
GND    (pin 6)  ----------------> GND

Raspberry Pi                    Listening/Thinking Indicator LED
------------                    -----------------------------------
GPIO27 (pin 13) ---[330R]-------> Anode (+)
GND    (pin 6)  ------------------> Cathode (-)
```

Notes:
- Microphone and speaker connect via USB / the 3.5mm jack, not GPIO.
- The relay is a stand-in for "a real smart-home device" — wire its
  COM/NO terminals to an actual lamp only if you're comfortable with
  mains wiring; otherwise a relay-controlled smart plug or simply the
  bare relay clicking on/off is enough to demo the voice-to-action path.
- The LED gives clear visual feedback for exactly when the assistant is
  actively listening vs. idle, useful since wake-word systems can
  otherwise feel like a black box.
