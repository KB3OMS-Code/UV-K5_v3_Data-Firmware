# UV-K5 V3 Data Firmware

F4HWN Fusion v8.0.0 for the Quansheng UV-K5 V3 and UV-K1, with an added **DIG** mode for data modems such as VARA FM Wide.

**This is a modified version of the [F4HWN firmware by Armel (F4HWN) and muzkr](https://github.com/armel/uv-k1-k5v3-firmware-custom).** Almost all of the work here is theirs and that of the authors before them. It is not an official F4HWN release, so please report DIG problems here and not to them.

> [!WARNING]
> **This is an experimental build. Use it at your own risk.** It comes with no warranty, and flashing it could leave your radio not working.
>
> Only for radios with bootloader 7.x: the UV-K5 V3 and UV-K1. Do not flash it to an older UV-K5.

## Amateur radio use

DIG mode is for licensed amateur radio operators. You are responsible for what you transmit:

- Follow your local rules on frequencies, bandwidth and digital modes.
- Check your deviation before regular use. It was measured on only one radio, and too much Mic gain makes the signal too wide.
- Test at low power or into a dummy load first.

## Install

Follow the **[installation guide](INSTALL.md)**. It uses the UV Studio web flasher, so there is nothing to install.

| File in [release](release/) | What it is | Status |
|---|---|---|
| `f4hwn.fusion.v8.0.0-DIG7.bin` | Current version | Flashed and working on a UV-K5 V3 |
| `f4hwn.fusion.v8.0.0-DIG6.bin` | Previous version | Flashed and working on a UV-K5 V3 |
| `f4hwn.fusion.v8.0.0-DIG5.bin` | Older version | Runs on a UV-K5 V3; remote reading and tuning confirmed |
| `f4hwn.fusion.v8.0.0.bin` | Official F4HWN Fusion v8.0.0, unmodified | For going back |

Changes:

- **DIG7:** in DIG mode with squelch 0, the radio starts receiving right away after a frequency change or a transmission. Before, it could sometimes stay silent after tuning with the up and down keys.
- **DIG6:** remote tuning sets a 5 kHz frequency step instead of 12.5 kHz.

## What is added

- **DIG modulation.** FM with a flat audio path in both directions: no 300 Hz or 3 kHz filters, no emphasis, no automatic level control. VARA FM Wide needs audio up to about 5.7 kHz.
- **No extra sounds on the data.** In DIG mode the radio sends no CTCSS/DCS, DTMF, roger beep, tail tone, 1750 Hz tone or time-out alert.
- **Mic menu sets the deviation** in DIG mode, about 3 dB per step.
- **Remote tuning over serial.** Command `0x07A0` reads the settings and `0x07A2` tunes the main VFO. Tuning is not saved: the old channel returns at power-on.

Everything else is F4HWN Fusion. See the [original README](README-F4HWN.md) for its features. Older firmware versions and the add-on apps are in the [original repository](https://github.com/armel/uv-k1-k5v3-firmware-custom/tree/v8.0.0/archive).

## Set up for VARA FM Wide

1. Set the modulation to DIG and the bandwidth to wide.
2. Turn off dual watch, battery save and busy lock, and set squelch to 0.
3. Set Mic to +24. Ping another station and try the steps either side, then keep the one with the best report.

If the signal has hum on it, disconnect external monitors and chargers from the computer. They can form a ground loop through the audio cable.

DIG mode was tested with an AIOC cable. Its deviation was measured on one radio, so check yours if you can.

## Check and tune from a PC

[tools/radio_remote.py](tools/radio_remote.py) needs Python and pyserial. It never transmits. It finds an AIOC by itself; for another cable, put `--port COM5` (your port) before the command.

```
pip install pyserial
python tools/radio_remote.py status
python tools/radio_remote.py check --bandwidth wide
python tools/radio_remote.py tune 145.050
```

## Build

With Docker, from a Bash shell:

```
./compile-firmware.sh Fusion
```

The image is written to `build/Fusion`.

## Credits

- [Armel / F4HWN](https://github.com/armel) and [muzkr](https://github.com/muzkr): the [firmware this is based on](https://github.com/armel/uv-k1-k5v3-firmware-custom) and its port to the UV-K5 V3 and UV-K1. Armel also makes the [UV Studio](https://armel.github.io/uvstudio/) flasher.
- [Egzumer](https://github.com/egzumer/uv-k5-firmware-custom), [OneOfEleven](https://github.com/OneOfEleven) and [fagci](https://github.com/fagci): earlier firmware that F4HWN builds on.
- [DualTachyon](https://github.com/DualTachyon/uv-k5-firmware): the first open-source UV-K5 firmware.
- KB3OMS: the DIG mode and remote tuning.

The DIG mode and remote tuning were written with help from AI (Claude) and tested on a real UV-K5 V3 by KB3OMS.

The [original README](README-F4HWN.md#credits) has the full list. To support the firmware, see its author's [donation page](https://www.paypal.com/paypalme/F4HWN).

## License

[Apache License 2.0](LICENSE), the same as the original firmware. Copyright 2023 Dual Tachyon, with later work by the authors named in [NOTICE](NOTICE) and in the source files. Changes copyright 2026 KB3OMS.

Some parts have their own terms:

- `tools/m5stack/` is GPL version 3 or later.
- Third-party libraries keep their own licenses, listed in [NOTICE](NOTICE).
