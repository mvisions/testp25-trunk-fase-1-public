# TESTP25 TRUNK FASE 1

Testing snapshot for OpenDMR P25 Phase I receive-only trunk following. It is based on OpenDMR `v0.10.1` and
is not an official OpenDMR release.

Installation and test walkthroughs: [Español](TUTORIAL-PRUEBA-P25.es.md) · [Русский](TUTORIAL-PRUEBA-P25.ru.md) ·
[简体中文](TUTORIAL-PRUEBA-P25.zh.md).

Prebuilt experimental update kit: [test-2026-11-28-tg-filter release](https://github.com/mvisions/testp25-trunk-fase-1-public/releases/tag/test-2026-11-28-tg-filter).

## Contents

- `firmware/`: firmware source, including the P25 TSBK decoder and trunk-follow logic. P25 and vocoder sources are
  included in-tree so testers can clone this repository without private submodule access.
- `cps/`: CPS source and the generated `opendmr-cps.html`. The CPS explains how to mark a P25 control channel
  `Rx Only`.

## Configure a test channel

Create a channel in the CPS, set its mode to `P25`, enter the control-channel frequency and NAC, and enable `Rx Only`.
The firmware follows Phase I group grants and returns to the control channel after a call. To follow only the selected
talkgroup, set `DM Filter = TG` in the radio's quick menu; the other DMR filter modes do not currently filter P25
grants. It does not affiliate or transmit. Phase II is not implemented.

## Build

Build the firmware from the repository root with a C-SKY Xuantie GCC toolchain that includes Newlib:

```sh
make -C firmware/src CROSS=/path/to/bin/csky-unknown-elf- -j2
```

The firmware was built here with Xuantie GCC `13.0.1` (experimental), not the `13.3.0` version specified by the
upstream build notes. The output is under `firmware/src/build/`; it is not included in this repository.

Run the CPS locally with:

```sh
python3 cps/serve.py 8000
```

Then open `http://localhost:8000`. CPS tests can be run with Node.js 18 or newer, for example:

```sh
node cps/tools/web/tests/test-i18n.mjs
node cps/tools/web/tests/test-p25-control-channel.mjs
```

## Test safety

This is experimental firmware, not an official release. A CPS Flasher update completed successfully on one DM-32UV,
and a tester has reported Phase I trunk following; the new selected-TG filter still needs RF testing. Back up both SPI
flashes before any radio testing and use only frequencies and systems you are authorized to monitor. The source
projects' non-commercial license restrictions continue to apply.
