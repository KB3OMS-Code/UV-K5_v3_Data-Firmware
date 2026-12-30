# Install with the UV Studio web flasher

[UV Studio](https://armel.github.io/uvstudio/) is made by Armel (F4HWN). It runs in the browser, with nothing to install.

> [!WARNING]
> **This is an experimental build. Use it at your own risk.** It comes with no warranty, and flashing it could leave your radio not working.
>
> Only for the UV-K5 V3 and UV-K1 (bootloader 7.x). Do not flash this to an older UV-K5.

## You need

- A computer with Chrome, Edge, Opera or Firefox 151 or newer
- A data cable: USB-C, a two-pin programming cable, or an AIOC
- A charged battery in the radio
- [`f4hwn.fusion.v8.0.0-DIG6.bin`](release/f4hwn.fusion.v8.0.0-DIG6.bin): open the link and click the download button

DIG6 is flashed and working on a UV-K5 V3. The previous version, [`f4hwn.fusion.v8.0.0-DIG5.bin`](release/f4hwn.fusion.v8.0.0-DIG5.bin), is there if you need to go back.

## 1. Back up the calibration

Every radio has its own calibration, so do this first.

1. Write down your Mic, power and squelch settings.
2. Connect the cable and switch the radio on normally.
3. Close any other program that uses the cable, such as CHIRP or VARA FM.
4. Open [Back up calibration](https://armel.github.io/uvstudio/#dump-calib).
5. Click **Read calibration data** and pick the cable's port.
6. Click **Download calibration backup** and keep the file somewhere safe.

## 2. Put the radio in flash mode

1. Switch the radio off.
2. Hold **PTT** and switch it on.

The light stays on and the screen stays blank. That is flash mode, which UV Studio calls DFU mode.

## 3. Flash

1. Open [Flash Firmware](https://armel.github.io/uvstudio/#flash).
2. Leave the official firmware list alone. Under **or load a local file**, choose the `.bin` file you downloaded.
3. Click **Flash firmware** and pick the cable's port.
4. Leave the cable and the radio alone until it says **Done**. The radio restarts by itself.
5. If it asks you to **Select the radio**, pick the port again.

## 4. Check

1. The radio starts and receives, and your channels are still there.
2. **DIG** is in the modulation list.
3. Set it up for data as described in the [README](README.md#set-up-for-vara-fm-wide).

## If something goes wrong

| Problem | Try this |
|---|---|
| The port is not in the list | Unplug the cable and plug it in again. Try another cable, as some only charge. |
| The port will not open | Close other programs that use it, then reload the page. |
| Flashing does not start | Check that the screen is blank and the light is on. If not, repeat step 2. |
| It stops partway | Switch the radio off, then repeat steps 2 and 3. |
| The radio does not start | Hold PTT while switching on. Flash mode should still work, so flash the official file below. |

## Go back to the official firmware

Flash [`f4hwn.fusion.v8.0.0.bin`](release/f4hwn.fusion.v8.0.0.bin) in the same way, or pick a version from the official list in UV Studio.

Restore the calibration only if it was lost, and only from a backup of that same radio: [Restore calibration](https://armel.github.io/uvstudio/#restore-calib).

## Check the download (optional)

Compare the file with [SHA256SUMS.txt](release/SHA256SUMS.txt). In PowerShell:

```
Get-FileHash f4hwn.fusion.v8.0.0-DIG6.bin
```
