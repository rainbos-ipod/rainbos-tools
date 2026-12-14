# Contributing to rainbos-tools

These tools build and test every model's firmware and every extension, so a change here reaches all of them. Code
here is GPL-3.0, and so is a change you contribute.

**Never add Apple's firmware, a dump, a disk image or a built `.rbx` to a commit.** `build/` and `target/` are
ignored for that reason.

## Check out the repositories side by side

```sh
cd ~/code
git clone https://github.com/rainbos-ipod/rainbos-tools
git clone https://github.com/rainbos-ipod/rainbos-4g
git clone https://github.com/rainbos-ipod/rainbos-extensions
git clone https://github.com/rainbos-ipod/rainbow-emu   # the emulator the end-to-end tests boot
```

Each repository finds the others beside it. To test a checkout somewhere else, such as a worktree, name it:
`RAINBOS_TOOLS` for this repository, `RAINBOS_FIRMWARE` for rainbos-4g and `RAINBOS_EXTENSIONS` for the extensions.

## Keep the builds the same

A change here must not change what a player gets unless that is its point. Before and after the change, build a
release with every extension and compare the folders byte for byte:

```sh
S=~/ipod-research/4g-mono/stock/Firmware-4.3.1.1
python3 release.py --tag v0.9.0 --stock $S --firmware ../rainbos-4g --extensions ../rainbos-extensions \
    --out ../before --record ../before-record.json
# make the change, then the same command with ../after and ../after-record.json
diff -r ../before ../after
```

## Test

```sh
python3 test_release.py                                     # here
(cd testlib && cargo test --release)                         # testlib's own tests
(cd ../rainbos-4g && python3 tools/regress.py -j 4)         # the firmware's suites, with these tools
(cd ../rainbos-extensions && python3 regress.py -j 2)       # every extension's suite
(cd ../rainbos-extensions && python3 tools/test_catalog.py && python3 tools/catalog.py check)
```

## A model's behaviour

Something that differs between models goes in the model's entry in `models.py` and is chosen by `--model`, never by
a test of the model's name in a tool. A new model gets an entry when its firmware repository has a core to build;
its id is the installer's model entry's id.

## Writing style

Plain sentences in the active voice, sentence-case headings, and numbers and names in place of adjectives, as in the
other RainbOS repositories.
