# Copyright 2026 KB3OMS
# SPDX-License-Identifier: Apache-2.0
"""Tune the UV-K5 V3 from the PC and check that it is set up for VARA FM.

Needs the DIG5 firmware or newer, and pyserial. Works through the AIOC cable or
the radio's own USB-C port. It never transmits.

  python radio_remote.py ports
  python radio_remote.py status
  python radio_remote.py check --bandwidth wide
  python radio_remote.py tune 145.050
  python radio_remote.py tune 146.940 --tx 146.340 --mode fm --tx-tone 100.0

Add --port COM5 if the AIOC is not found by itself.
"""
import argparse
import struct
import sys
import time

KEY = bytes.fromhex("166c14e62e910d402135d5401303e980")
STATUS, TUNE = 0x07A0, 0x07A2

RESULTS = {
    0: "ok",
    1: "the command was too short",
    2: "a mode, bandwidth, power or tone was out of range",
    3: "the radio cannot tune to that frequency",
    4: "the radio is transmitting",
    5: "the radio is scanning or not on its main screen",
}
MODES = {0: "FM", 1: "DIG", 2: "other"}
POWERS = ["user", "low1", "low2", "low3", "low4", "low5", "mid", "high"]
CTCSS = [
    670, 693, 719, 744, 770, 797, 825, 854, 885, 915,
    948, 974, 1000, 1035, 1072, 1109, 1148, 1188, 1230, 1273,
    1318, 1365, 1413, 1462, 1514, 1567, 1598, 1622, 1655, 1679,
    1713, 1738, 1773, 1799, 1835, 1862, 1899, 1928, 1966, 1995,
    2035, 2065, 2107, 2181, 2257, 2291, 2336, 2418, 2503, 2541,
]
FIELDS = ("result version flags function rx tx rx_code_type rx_code tx_code_type tx_code "
          "mode bandwidth power squelch dual_watch cross_band battery_save mic_level "
          "tx_timeout compander battery vfo rssi channel").split()
REPLY = struct.Struct("<4B2I16B2H")
FLAGS = ("tx_allowed", "memory", "busy_lock", "reverse", "scanning", "serial_lock", "vox", "key_lock")


def crc16(data):
    crc = 0
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return crc


def scramble(data):
    return bytes(b ^ KEY[i % 16] for i, b in enumerate(data))


def frame(command, payload=b""):
    body = struct.pack("<HH", command, len(payload)) + payload
    return (b"\xab\xcd" + struct.pack("<H", len(body))
            + scramble(body + struct.pack("<H", crc16(body))) + b"\xdc\xba")


def find_reply(data, command):
    """The payload of the first complete reply to this command, or None."""
    start = data.find(b"\xab\xcd")
    while start >= 0:
        if len(data) >= start + 4:
            size = struct.unpack_from("<H", data, start + 2)[0]
            end = start + 4 + size + 4
            if len(data) >= end and data[end - 2:end] == b"\xdc\xba":
                body = scramble(data[start + 4:start + 4 + size])
                if size >= 4 and struct.unpack_from("<H", body)[0] == command + 1:
                    return body[4:]
        start = data.find(b"\xab\xcd", start + 1)
    return None


def decode(payload):
    if len(payload) != REPLY.size:
        raise SystemExit(f"Unexpected reply length {len(payload)}: script and firmware do not match.")
    state = dict(zip(FIELDS, REPLY.unpack(payload)))
    if state["version"] != 1:
        raise SystemExit(f"Reply version {state['version']} is not known to this script.")
    state.update({name: bool(state["flags"] >> bit & 1) for bit, name in enumerate(FLAGS)})
    return state


def tune_payload(rx, tx, rx_tone=(0, 0), tx_tone=(0, 0), mode=1, bandwidth=0, power=0xFF):
    return struct.pack("<2I8B", rx, tx, *rx_tone, *tx_tone, mode, bandwidth, power, 0)


def check(state, bandwidth):
    """(level, text) for each setting that matters for VARA FM."""
    out = []

    def rule(good, level, ok_text, bad_text):
        out.append(("ok", ok_text) if good else (level, bad_text))

    want = "wide" if bandwidth == 0 else "narrow"
    rule(state["mode"] == 1, "FAIL", "Mode is DIG", f"Mode is {MODES.get(state['mode'])}, needs DIG")
    rule(state["bandwidth"] == bandwidth, "FAIL", f"Bandwidth is {want}", f"Bandwidth is not {want}")
    rule(state["tx_allowed"], "FAIL", "Transmit is allowed here", "The frequency lock blocks transmitting here")
    rule(state["rx_code_type"] == 0, "FAIL", "No receive tone", "A receive tone is set, it can mute data")
    rule(not state["dual_watch"], "FAIL", "Dual watch is off", "Dual watch is on, it leaves the frequency")
    rule(not state["cross_band"], "FAIL", "Cross-band is off", "Cross-band is on")
    rule(not state["scanning"], "FAIL", "Not scanning", "The radio is scanning")
    rule(not state["busy_lock"], "FAIL", "Busy lock is off", "Busy lock is on, it can block transmitting")
    rule(not state["reverse"], "FAIL", "Reverse is off", "Frequency reverse is on")
    rule(state["battery"] > 0, "FAIL", "Battery is good enough", "Battery is too low to transmit")
    rule(not state["serial_lock"], "FAIL", "No programming session", "A programming session blocks transmit for a few seconds")
    rule(state["squelch"] == 0, "warn", "Squelch is open (0)",
         f"Squelch is {state['squelch']}; 0 is safest, a closed squelch can cut the start of a frame")
    rule(state["battery_save"] == 0, "warn", "Battery save is off", "Battery save is on, it can miss the start of a frame")
    seconds = (state["tx_timeout"] + 1) * 5
    rule(seconds >= 30, "warn", f"Transmit time limit is {seconds} s", f"Transmit time limit is only {seconds} s")
    if state["mode"] == 1 and state["tx_code_type"]:
        out.append(("warn", "A transmit tone is set, but DIG mode does not send tones"))
    return out


def hz10(text):
    value = round(float(text) * 100000)
    if not 0 < value < 2 ** 32:
        raise argparse.ArgumentTypeError("frequency in MHz, such as 145.050")
    return value


def tone(text):
    value = round(float(text) * 10)
    if value not in CTCSS:
        raise argparse.ArgumentTypeError(f"{text} Hz is not a CTCSS tone of this radio")
    return 1, CTCSS.index(value)


def show(state):
    def code(kind, index):
        return {0: "none", 1: f"CTCSS {CTCSS[index] / 10} Hz" if index < len(CTCSS) else "?"}.get(kind, f"DCS no. {index}")

    print(f"  Receive    {state['rx'] / 1e5:.5f} MHz, tone {code(state['rx_code_type'], state['rx_code'])}")
    print(f"  Transmit   {state['tx'] / 1e5:.5f} MHz, tone {code(state['tx_code_type'], state['tx_code'])}")
    print(f"  Mode       {MODES.get(state['mode'])}, {'narrow' if state['bandwidth'] else 'wide'}")
    power = state["power"]
    print(f"  Power      {POWERS[power] if power < len(POWERS) else power}")
    print(f"  Squelch    {state['squelch']}")
    print(f"  Mic menu   +{state['mic_level'] * 4} dB (level {state['mic_level']} of 8)")
    print(f"  Source     {'memory channel ' + str(state['channel'] + 1) if state['memory'] else 'VFO'} "
          f"{'B' if state['vfo'] else 'A'}")


def aioc_ports():
    from serial.tools import list_ports
    return [p.device for p in list_ports.comports() if (p.vid, p.pid) == (0x1209, 0x7388)]


def ask(port_name, command, payload=b"", tries=3):
    import serial
    port = serial.Serial()
    port.port, port.baudrate, port.timeout = port_name, 38400, 0.05
    # The AIOC keys the radio when DTR is on and RTS is off: keep both off.
    port.dtr = port.rts = False
    port.open()
    try:
        for _ in range(tries):
            port.reset_input_buffer()
            port.write(frame(command, payload))
            data, end = b"", time.monotonic() + 0.7
            while time.monotonic() < end:
                data += port.read(256)
                answer = find_reply(data, command)
                if answer is not None:
                    return decode(answer)
    finally:
        port.close()
    raise SystemExit(f"No answer on {port_name}. Is the radio on, not transmitting, not in an app, and on DIG5?")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("ports")
    sub.add_parser("status")
    p = sub.add_parser("check")
    p.add_argument("--bandwidth", choices=["wide", "narrow"], default="wide")
    p = sub.add_parser("tune")
    p.add_argument("rx", type=hz10, help="MHz")
    p.add_argument("--tx", type=hz10, help="MHz, the same as receive if left out")
    p.add_argument("--mode", choices=["dig", "fm"], default="dig")
    p.add_argument("--bandwidth", choices=["wide", "narrow"], default="wide")
    p.add_argument("--power", choices=POWERS)
    p.add_argument("--rx-tone", type=tone, default=(0, 0), help="CTCSS in Hz")
    p.add_argument("--tx-tone", type=tone, default=(0, 0), help="CTCSS in Hz, not sent in DIG mode")
    args = parser.parse_args()

    if args.action == "ports":
        from serial.tools import list_ports
        for item in list_ports.comports():
            print(item.device, item.description, "(AIOC)" if item.device in aioc_ports() else "")
        return 0

    if not args.port:
        found = aioc_ports()
        if len(found) != 1:
            raise SystemExit("Give the port with --port; 'ports' lists them.")
        args.port = found[0]

    if args.action == "tune":
        wanted = dict(rx=args.rx, tx=args.tx or args.rx, mode=int(args.mode == "dig"),
                      bandwidth=int(args.bandwidth == "narrow"))
        state = ask(args.port, TUNE, tune_payload(
            wanted["rx"], wanted["tx"], args.rx_tone, args.tx_tone, wanted["mode"], wanted["bandwidth"],
            POWERS.index(args.power) if args.power else 0xFF))
        if state["result"]:
            print("Refused:", RESULTS.get(state["result"], state["result"]))
            print("The radio is still on:")
            show(state)
            return 1
        wrong = [name for name, value in wanted.items() if state[name] != value]
        print("Tuned and confirmed:" if not wrong else f"NOT as asked ({', '.join(wrong)}):")
        show(state)
        return bool(wrong)

    state = ask(args.port, STATUS)
    show(state)
    if args.action == "check":
        print()
        results = check(state, int(args.bandwidth == "narrow"))
        for level, text in results:
            print(f"  [{level:4}] {text}")
        failed = any(level == "FAIL" for level, _ in results)
        print("\nNOT ready for VARA FM" if failed else "\nReady for VARA FM")
        return int(failed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
