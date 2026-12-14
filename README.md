# rainbos-tools

The tools every RainbOS firmware repository and the extensions share: the extension builder, the release scripts,
the step that fetches Apple's firmware for a workflow, the regression runner and testlib, which builds the test
disks. They used to live in [rainbos-4g](https://github.com/rainbos-ipod/rainbos-4g); they moved here when RainbOS
began to grow to more models (ticket 0224), so each model's firmware repository and
[rainbos-extensions](https://github.com/rainbos-ipod/rainbos-extensions) use one copy.

Nothing here holds Apple's bytes, and nothing here may: Apple's firmware is read from outside every repository.

## Checking it out

The firmware repositories and rainbos-extensions find this repository beside them, or through `RAINBOS_TOOLS`:

```sh
cd ~/code
git clone https://github.com/rainbos-ipod/rainbos-tools
git clone https://github.com/rainbos-ipod/rainbos-4g
git clone https://github.com/rainbos-ipod/rainbos-extensions
(cd rainbos-tools/testlib && cargo build --release)   # testlib, for the tests
```

The tools find a model's firmware repository the same way: `--firmware DIR`, or else the model's variable
(`RAINBOS_FIRMWARE` for the 4G mono), or else the repository beside this one (`rainbos-4g`). `release.py` finds the
extensions through `--extensions`, or else `RAINBOS_EXTENSIONS`, or else `rainbos-extensions` beside this one.

| Who | Finds this repository through | Default |
|---|---|---|
| rainbos-4g (`core/paths.py`, which `core/build.py`, the tests and `tools/regress.py` import) | `RAINBOS_TOOLS` | `../rainbos-tools` |
| rainbos-extensions (`firmware.py`, which the tests, `regress.py` and `tools/catalog.py` import) | `RAINBOS_TOOLS` | `../rainbos-tools` |
| the workflows (rainbos-4g's `release.yml`, rainbos-extensions' `catalog.yml`) | a checkout at `rainbos-tools` in the workspace; the variables `RAINBOS_TOOLS_REPOSITORY` and `RAINBOS_TOOLS_REF` pick another | `<owner>/rainbos-tools` at `main` |

## Models

What differs between models is in [`models.py`](models.py), one entry per model, keyed by the id of the
installer's model entry, such as `ipod-4g-mono`: Apple's firmware file and its SHA-256, where Apple's code image is
in it, the version of Apple's software, the firmware repository and its variable, the release manifest's name and the
core's card. Every tool that does something different for each model takes `--model ID`; the default is
`ipod-4g-mono`, the one model released so far, so commands written before the other models work unchanged. A new
model gets an entry here when its firmware repository has a core to build. `ipod-mini-2g`, the iPod mini 2G on Apple's 1.4.1, is
built from [rainbos-mini](https://github.com/rainbos-ipod/rainbos-mini), found through `RAINBOS_MINI_FIRMWARE` or
beside this repository. `ipod-4g-color`, the 4G Color and Photo on RetailOS 1.2.1
(`Firmware-11.4.2.1`), builds from `rainbos-color` (`RAINBOS_COLOR_FIRMWARE`).

The Video has two entries, `ipod-video-5g` (Apple's `Firmware-13.6.3`, the same file as `Firmware-20.6.3`) and
`ipod-video-5-5g` (`Firmware-25.6.3`), both built from `rainbos-video`: the two files hold the same code laid out for
512-byte and 2048-byte sectors, so one core serves both. Since they share a firmware repository, each names its own
manifest file, `rainbos-video-5g-manifest.json` and `rainbos-video-5-5g-manifest.json`.

What every model shares is in [`toolchain.py`](toolchain.py): the compiler flags for the ARM7TDMI in ARM state, the
check that refuses Thumb code and any instruction outside ARMv4T, and the helpers that run a tool and read an ELF's
symbols. Every PortalPlayer iPod RainbOS supports runs Apple's code on an ARM7TDMI, so a model's `core/build.py`
imports these too, and its core and its extensions are compiled alike.

## Contents

| File | What it does |
|---|---|
| [`build_ext.py`](build_ext.py) | Builds an extension folder into an `.rbx` container against a model's `sdk/`. Its docstring has the container's layout. |
| [`release.py`](release.py) | Builds a firmware release from a `vX.Y.Z` tag: the core, from the firmware's `core/build.py`, hello and every extension whose `models` lists the model (or that has no `models`), the manifest and the files a GitHub Release carries. Its docstring and rainbos-4g's [docs/release-manifest.md](https://github.com/rainbos-ipod/rainbos-4g/blob/main/docs/release-manifest.md) describe them. |
| [`fetch_stock.py`](fetch_stock.py) | Fetches Apple's firmware for a model from the URL a workflow's secret holds, or copies `RAINBOW_STOCK`, and refuses a file whose SHA-256 is not the model's. |
| [`regress.py`](regress.py) | Runs every test suite of a repository several at a time. rainbos-4g's `tools/regress.py` and rainbos-extensions' `regress.py` run their suites through it. |
| [`testlib/`](testlib/) | Builds iPod disk images with a synthetic music library of any size, for rainbow-emu and the player. [Its README](testlib/README.md) lists what an image holds. |
| [`models.py`](models.py), [`toolchain.py`](toolchain.py) | The model table and the shared compiler settings, above. |
| [`test_release.py`](test_release.py) | Tests `release.py`, `fetch_stock.py` and the model table without building anything. |

## Use

```sh
S=~/ipod-research/4g-mono/stock/Firmware-4.3.1.1
python3 build_ext.py --stock $S --model ipod-4g-mono --firmware ../rainbos-4g --out build/ext ../rainbos-extensions/gapless
python3 release.py --tag v0.2.0 --stock $S --model ipod-4g-mono --firmware ../rainbos-4g --core-only --assets build/release-assets
python3 release.py --check-assets build/release-assets
RAINBOW_STOCK=$S python3 fetch_stock.py --model ipod-4g-mono --out build/stock/Firmware-4.3.1.1
python3 test_release.py     # or python3 regress.py, which runs every test_*.py here
```

The builds need Apple's clang, `ld.lld` and the `arm-none-eabi` binutils (`brew install lld arm-none-eabi-binutils`),
on a Mac. The end-to-end tests that use these tools live in the firmware and extension repositories, which boot
the builds in [rainbow-emu](https://github.com/rainbos-ipod/rainbow-emu); a change here is checked by running
rainbos-4g's `tools/regress.py` and rainbos-extensions' `regress.py` against it, as [CONTRIBUTING.md](CONTRIBUTING.md)
says.

## Licence

GPL-3.0, as rainbos-4g, where this code started. See [LICENSE](LICENSE).
