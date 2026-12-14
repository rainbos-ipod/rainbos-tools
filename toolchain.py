"""The compiler flags and the checks every RainbOS build shares: each model's core and every extension.

Every PortalPlayer iPod RainbOS supports runs Apple's code on an ARM7TDMI in ARM state, so the flags and the
instruction check are the same for each model. A firmware repository's core/build.py and build_ext.py both import
them from here, so the core and its extensions are compiled alike.
"""

import re
import subprocess
import sys

CFLAGS = [
    "--target=arm-none-eabi", "-mcpu=arm7tdmi", "-marm", "-mfloat-abi=soft", "-mno-unaligned-access",
    "-ffreestanding", "-fno-builtin", "-nostdlib", "-fno-unwind-tables", "-fno-asynchronous-unwind-tables",
    "-ffunction-sections", "-fdata-sections", "-Os", "-std=c11", "-Wall", "-Wextra", "-Werror",
]

COND = r"(?:eq|ne|cs|hs|cc|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|al)?"
# Every mnemonic the ARM7TDMI runs in ARM state, as GNU objdump prints them. Anything else is refused, which
# catches MOVW, MOVT, BLX, CLZ, LDRD and the rest of ARMv5 and later.
ARMV4T = [
    rf"(?:and|eor|sub|rsb|add|adc|sbc|rsc|orr|bic|mov|mvn|lsl|lsr|asr|ror|rrx){COND}s?{COND}",
    rf"(?:tst|teq|cmp|cmn){COND}",
    rf"(?:mul|mla|umull|umlal|smull|smlal){COND}s?{COND}",
    rf"(?:ldr|str){COND}(?:b|h|sb|sh|t|bt)?{COND}",
    rf"(?:ldm|stm){COND}(?:ia|ib|da|db|fd|ed|fa|ea)?{COND}",
    rf"(?:push|pop){COND}",
    rf"swpb?{COND}",
    rf"(?:b|bl|bx){COND}",
    rf"(?:mrs|msr|svc|swi){COND}",
]
ARMV4T_RE = re.compile("^(?:" + "|".join(ARMV4T) + ")$")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{' '.join(map(str, cmd))}\n{r.stdout}{r.stderr}")
    return r.stdout


def symbols(elf):
    # --special-syms keeps the ARM mapping symbols, $a, $t and $d, which mark ARM code, Thumb code and data.
    out = {}
    for line in run(["arm-none-eabi-nm", "--special-syms", elf]).splitlines():
        parts = line.split()
        if len(parts) == 3:
            out[parts[2]] = int(parts[0], 16)
    return out


def check_instructions(elf, syms):
    """Refuses Thumb code and any instruction outside ARMv4T."""
    thumb = [n for n in syms if n == "$t" or n.startswith("$t.")]
    if thumb:
        sys.exit("the core contains Thumb code, which the firmware never switches to")
    bad = []
    for line in run(["arm-none-eabi-objdump", "-d", elf]).splitlines():
        m = re.match(r"^\s*[0-9a-f]+:\s+([0-9a-f]{8})\s+(\S+)", line)
        if not m or m.group(2).startswith("."):
            continue
        word, mnemonic = m.groups()
        # objdump calls both mov r0, r0 and ARMv6K's hint `nop`; only the first runs on the ARM7TDMI.
        ok = word == "e1a00000" if mnemonic == "nop" else ARMV4T_RE.match(mnemonic)
        if not ok:
            bad.append(line.strip())
    if bad:
        sys.exit("the core uses instructions the ARM7TDMI cannot run:\n  " + "\n  ".join(bad))
