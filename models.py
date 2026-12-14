"""The models the tools build for, and where each model's firmware repository is.

Every tool that does something different for each model takes `--model ID`, the id of the installer's model entry,
and reads what it needs here: which of Apple's firmware files the model's RainbOS patches, its SHA-256, where Apple's
code starts in it, and the firmware repository that owns the model's core and `sdk/`. The default is
ipod-4g-mono, the one model with a released firmware, so a command written before the other models still works.

A model's firmware repository is the one its variable names, or else the repository of that name beside this one,
as `rainbos-4g` is beside `rainbos-tools`.
"""

import os
import sys
from dataclasses import dataclass
from pathlib import Path

TOOLS = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Model:
    id: str             # the installer's model entry, and the manifest's compatibility target
    firmware: str       # the firmware repository's name
    variable: str       # the environment variable that names a checkout of it somewhere else
    retailos: str       # the version of Apple's software RainbOS replaces in About
    stock: str          # Apple's firmware file the patch applies to
    stock_sha256: str
    image_at: int       # the file offset of the code image's first byte (image offset 0)
    image_len: int      # the stock code image's length
    core_card: dict     # what the installer shows for the core
    # The manifest's file name, when two models share a firmware repository and so can't both take
    # <firmware>-manifest.json, as the Video 5G and 5.5G share rainbos-video.
    manifest_file: str = ""

    @property
    def manifest(self):
        """The firmware release's manifest file, such as rainbos-4g-manifest.json."""
        return self.manifest_file or f"{self.firmware}-manifest.json"


MODELS = {m.id: m for m in [
    Model(
        id="ipod-4g-mono",
        firmware="rainbos-4g",
        variable="RAINBOS_FIRMWARE",
        retailos="3.1.1",
        stock="Firmware-4.3.1.1",
        stock_sha256="5b5ce4e560ce03859a2ec30ca7f36ada01dd68e15ce0ca62b3bf847158378d58",
        image_at=0x4600,
        image_len=0x356F14,
        core_card={
            "name": "RainbOS",
            "description": "Safe start, EQ fixes, long audiobook fixes, memory fixes, and what every feature below "
                           "needs.",
        },
    ),
    # The iPod mini 2G on 1.4.1, from iPod_7.1.4.1.ipsw. The id is the one the installer's model entry is to take
    # (ticket 0184). Measured in rainbos-mini's docs/research/mini-2g-firmware-layout.md.
    Model(
        id="ipod-mini-2g",
        firmware="rainbos-mini",
        variable="RAINBOS_MINI_FIRMWARE",
        retailos="1.4.1",
        stock="Firmware-7.2.6.1",
        stock_sha256="752118f56366d8993cf5920629763f07b82564456cb91881f0b7ae9a219babcd",
        image_at=0x4600,
        image_len=0x33EC40,
        core_card={
            "name": "RainbOS mini",
            "description": "Safe start, the extension loader, a crash screen, and what every feature below needs.",
        },
    ),
    Model(
        id="ipod-4g-color",
        firmware="rainbos-color",
        variable="RAINBOS_COLOR_FIRMWARE",
        retailos="1.2.1",
        stock="Firmware-11.4.2.1",
        stock_sha256="98d3933b125e0fa911d79c21e28dad930c426fdccdd7f4006b398eb083395606",
        image_at=0x4600,
        image_len=0x523514,
        core_card={
            "name": "RainbOS Color",
            "description": "Safe start, the crash screen, and what every feature below needs.",
        },
    ),
    # The iPod 3G on RetailOS 2.3, from iPod_2.2.3.ipsw. Its firmware is format version 2, so the code image starts
    # at its directory offset, 0x4400, with no leading block. The installer has no 3G entry yet (ticket 0187), so
    # the id is the one ticket 0247 chose. Measured in rainbos-3g's docs/research/3g-firmware-layout.md.
    Model(
        id="ipod-3g",
        firmware="rainbos-3g",
        variable="RAINBOS_3G_FIRMWARE",
        retailos="2.3",
        stock="Firmware-2.2.3",
        stock_sha256="73817276159e53cbe3d988a76843c663706a621a19cccc6af4eb957d735f63c3",
        image_at=0x4400,
        image_len=0x346368,
        core_card={
            "name": "RainbOS 3G",
            "description": "Safe start, the extension loader, a crash screen, and what every feature below needs.",
        },
    ),
    # The Video's 5G and 5.5G run the same 1.3 code, laid out for 512-byte and 2048-byte sectors, so the two
    # files and their hashes differ while every address is the same. One core build serves both; each entry
    # names its own file. rainbos-video's docs/research/video-firmware-layout.md has the layouts.
    Model(
        id="ipod-video-5g",
        firmware="rainbos-video",
        variable="RAINBOS_VIDEO_FIRMWARE",
        retailos="1.3",
        stock="Firmware-13.6.3",
        stock_sha256="0bcb7219a9a7c05fa1e742ac070b9e2ad5c58745fdd9ed67e58182be07d0ca47",
        image_at=0x4600,
        image_len=0x735A00,
        core_card={
            "name": "RainbOS Video",
            "description": "Safe start, the crash screen, and the extension loader.",
        },
        manifest_file="rainbos-video-5g-manifest.json",
    ),
    Model(
        id="ipod-video-5-5g",
        firmware="rainbos-video",
        variable="RAINBOS_VIDEO_FIRMWARE",
        retailos="1.3",
        stock="Firmware-25.6.3",
        stock_sha256="c32abc5ffcd68df22df5c90f13c1df272456baa703648e8ce48c9e856ae0eeb9",
        image_at=0x5000,
        image_len=0x736000,
        core_card={
            "name": "RainbOS Video",
            "description": "Safe start, the crash screen, and the extension loader.",
        },
        manifest_file="rainbos-video-5-5g-manifest.json",
    ),
]}
DEFAULT = "ipod-4g-mono"


def model(model_id=DEFAULT):
    """The model with this id, or exit naming the ones there are."""
    if model_id not in MODELS:
        sys.exit(f"no model {model_id!r}; the models are {', '.join(MODELS)}")
    return MODELS[model_id]


def firmware(m, given=None):
    """The firmware repository of model m: given, else the one m's variable names, else the one beside this
    repository. Exits when it isn't a firmware repository, which has sdk/apple.ld and sdk/rainbos.h."""
    path = Path(given or os.environ.get(m.variable) or TOOLS.parent / m.firmware).expanduser().resolve()
    if not (path / "sdk" / "apple.ld").is_file() or not (path / "sdk" / "rainbos.h").is_file():
        sys.exit(f"{path} is not {m.firmware}, the firmware repository for {m.id}: check it out beside "
                 f"{TOOLS.name}, or name it with {m.variable} or --firmware")
    return path
