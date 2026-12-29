"""Generate reference results for D2 arithmetic."""

import os
import random
import struct
import subprocess
import sys

from paths import BUILD, ROOT


def numbers():
    """Include both signed zeroes and the normal range boundaries."""
    values = [0, 1, (1 << 52) - 1, 1 << 52, (2047 << 52) - 1, 0x3FF0000000000000]
    values += [x | 1 << 63 for x in values]
    rng = random.Random(39178)
    for _ in range(500):
        value = rng.getrandbits(64)
        if (value >> 52) & 2047 != 2047:
            values.append(value)
    head = struct.pack(
        "<5sHHIIBBcHc", b"D2IR\2", 1, 1, 1, 0, 1, 0, b"d", len(values) + 1, b"d"
    )
    return (
        head + b"".join(struct.pack("<BBQ", 2, 1, x) for x in values) + bytes([44, 1])
    )


def fixtures(path, suites):
    if "float" in suites or "test" in suites:
        (path / "numbers.d2").write_bytes(numbers())
    if "float" in suites:
        # Test both sides of the rounding threshold, including subnormals.
        values = [
            0.0,
            2.0**-150,
            2.0**-149,
            2.0**-126,
            1 + 2.0**-24,
            1 + 3 * 2.0**-24,
            2.0**128 - 2.0**104,
            2.0**128 - 2.0**103,
            float("inf"),
        ]
        rng = random.Random(1837)
        values.extend(rng.random() * 2.0**i for i in range(-151, 132))
        values.extend(
            k * 2.0**i
            for i in range(-126, 128)
            for k in (1 - 2.0**-53, 1.0, 1 + 2.0**-52)
        )
        for i in range(-126, 128):
            # Halfway cases with even and odd significands, including just before an exponent
            # change.
            mantissa = rng.randrange(1 << 22) * 2
            for bits in (mantissa, mantissa + 1, 0x7FFFFF):
                x = (1 + (bits + 0.5) * 2.0**-23) * 2.0**i
                values.extend((x - 2.0 ** (i - 52), x, x + 2.0 ** (i - 52)))
        rows = bytearray()
        for x in values:
            for v in (x, -x):
                try:
                    raw = struct.pack("<f", v)
                except OverflowError:
                    raw = struct.pack("<f", float("inf") if v > 0 else -float("inf"))
                rows.extend(
                    struct.pack("<d", v)
                    + raw
                    + struct.pack("<d", struct.unpack("<f", raw)[0])
                )
        (path / "numbers32.bin").write_bytes(rows)
    if "isa" not in suites:
        return
    rng = random.Random(2703)
    bounds = [-2147483648, -2147483647, -65537, -1, 0, 1, 2, 65535, 65536, 2147483647]
    pairs = [(x, y) for x in bounds for y in bounds if y]
    pairs.extend((rng.getrandbits(32), rng.randrange(1, 2**32)) for _ in range(1200))

    def signed(n):
        return (n + 2**31) % (2**32) - 2**31

    with (path / "integer.txt").open("w", encoding="ascii") as output:
        for x, y in pairs:
            a, b = x % 2**32, y % 2**32
            values = [
                x,
                y,
                x * y,
                (signed(x) * signed(y)) >> 32,
                (a * b) >> 32,
                a // b,
                a % b,
            ]
            print(*(signed(n) for n in values), file=output)


if __name__ == "__main__":
    suites = sys.argv[1:] or ["isa", "float", "limits", "fuzz", "debugger"]
    BUILD.mkdir(exist_ok=True)
    fixtures(BUILD, suites)
    subprocess.run([os.environ.get("LUAJIT", "luajit"), "core/tests/run.lua", *suites],
                   cwd=ROOT, check=True)
