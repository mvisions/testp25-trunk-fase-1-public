#!/usr/bin/env python3
"""Experimental offline P25 Phase 2 H-DQPSK demodulator for stereo I/Q WAV recordings.

    python py/p25_phase2_demod.py capture.wav out.dibits [--channel-offset-hz HZ]

The output contains one canonical dibit (0..3) per byte. This prototype stops at
the dibit stream; it does not decode Phase 2 bursts, MAC messages, or voice.
"""

import argparse
import math
import wave

import numpy as np

SYMBOL_RATE = 6000
SAMPLES_PER_SYMBOL = 8
WORK_RATE = SYMBOL_RATE * SAMPLES_PER_SYMBOL
ROLLOFF = 0.20
FILTER_SPAN = 8
PHASE_ROTATION = math.pi / 8
OUTBOUND_SYNC = 0x575D57F7FF
SYNC_DIBITS = 20
SYNC_TOLERANCE = 2
CANONICAL_REMAP = np.array([0, 1, 3, 2], dtype=np.uint8)
BIT_ERRORS = np.array([0, 1, 1, 2], dtype=np.uint8)


def read_iq_wav(path):
    with wave.open(str(path), "rb") as wav:
        if wav.getcomptype() != "NONE":
            raise ValueError("only uncompressed PCM WAV is supported")
        if wav.getnchannels() != 2:
            raise ValueError("I/Q WAV must have two channels (I, Q)")
        width = wav.getsampwidth()
        if width not in (2, 3):
            raise ValueError("only 16-bit and 24-bit PCM WAV is supported")
        sample_rate = wav.getframerate()
        raw = wav.readframes(wav.getnframes())

    if width == 2:
        values = np.frombuffer(raw, dtype="<i2").reshape(-1, 2).astype(np.float64)
    else:
        packed = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 2, 3).astype(np.int32)
        values = packed[:, :, 0] | (packed[:, :, 1] << 8) | (packed[:, :, 2] << 16)
        values = ((values ^ 0x800000) - 0x800000).astype(np.float64)

    if not len(values):
        raise ValueError("WAV contains no samples")
    return sample_rate, values[:, 0] + 1j * values[:, 1]


def rrc_taps(rolloff=ROLLOFF, samples_per_symbol=SAMPLES_PER_SYMBOL, span=FILTER_SPAN):
    """Return a unit-energy root-raised-cosine matched-filter impulse response."""
    half = span * samples_per_symbol // 2
    t = np.arange(-half, half + 1, dtype=np.float64) / samples_per_symbol
    h = np.empty_like(t)

    for i, x in enumerate(t):
        if abs(x) < 1e-12:
            h[i] = 1 - rolloff + 4 * rolloff / math.pi
        elif abs(abs(4 * rolloff * x) - 1) < 1e-12:
            h[i] = (rolloff / math.sqrt(2)) * (
                (1 + 2 / math.pi) * math.sin(math.pi / (4 * rolloff))
                + (1 - 2 / math.pi) * math.cos(math.pi / (4 * rolloff))
            )
        else:
            numerator = math.sin(math.pi * x * (1 - rolloff))
            numerator += 4 * rolloff * x * math.cos(math.pi * x * (1 + rolloff))
            denominator = math.pi * x * (1 - (4 * rolloff * x) ** 2)
            h[i] = numerator / denominator

    return h / np.sqrt(np.sum(h * h))


def sync_dibits():
    return np.array(
        [(OUTBOUND_SYNC >> (2 * (SYNC_DIBITS - 1 - i))) & 3 for i in range(SYNC_DIBITS)],
        dtype=np.uint8,
    )


def _wrap_phase(phase):
    return np.angle(np.exp(1j * phase))


def _demap_symbols(symbols, inverted_iq):
    differential = np.angle(symbols[1:] * np.conj(symbols[:-1]))
    rotation = -PHASE_ROTATION if inverted_iq else PHASE_ROTATION
    phase = _wrap_phase(differential - rotation)
    quadrant = np.rint(phase / (math.pi / 2)).astype(np.int32) & 3

    expected = rotation + quadrant * (math.pi / 2)
    residual = _wrap_phase(differential - expected)
    carrier_phase = np.angle(np.mean(np.exp(1j * residual)))

    phase = _wrap_phase(differential - carrier_phase - rotation)
    quadrant = np.rint(phase / (math.pi / 2)).astype(np.int32) & 3
    expected = rotation + quadrant * (math.pi / 2)
    phase_jitter = float(np.sqrt(np.mean(_wrap_phase(differential - carrier_phase - expected) ** 2)))
    if inverted_iq:
        quadrant = (-quadrant) & 3

    dibits = CANONICAL_REMAP[quadrant]
    carrier_offset_hz = carrier_phase * SYMBOL_RATE / (2 * math.pi)
    if inverted_iq:
        carrier_offset_hz = -carrier_offset_hz
    return dibits, carrier_offset_hz, phase_jitter


def _sync_score(dibits):
    if len(dibits) < SYNC_DIBITS:
        return 0, SYNC_DIBITS

    target = sync_dibits()
    errors = np.zeros(len(dibits) - SYNC_DIBITS + 1, dtype=np.uint8)
    for i, expected in enumerate(target):
        errors += BIT_ERRORS[dibits[i:i + len(errors)] ^ expected]
    best = int(errors.min())
    return int(np.count_nonzero(errors <= SYNC_TOLERANCE)), best


def demodulate_iq(iq, sample_rate, channel_offset_hz=0.0):
    """Return (dibits, metrics) from a complex I/Q recording.

    Input must be 48 ksample/s, or eight samples per symbol. Timing is selected
    by trying the eight sample phases and scoring the outbound sync. This is a
    prototype timing search, not continuous clock recovery; long captures with
    sample-clock drift need a later receiver.
    """
    iq = np.asarray(iq, dtype=np.complex128)
    if sample_rate != WORK_RATE:
        raise ValueError("I/Q sample rate must be 48000 samples/s (eight samples per symbol)")
    if len(iq) < 2 * SAMPLES_PER_SYMBOL:
        raise ValueError("I/Q recording is too short")

    if channel_offset_hz:
        n = np.arange(len(iq), dtype=np.float64)
        iq = iq * np.exp(-2j * math.pi * channel_offset_hz * n / sample_rate)

    filtered = np.convolve(iq, rrc_taps(), mode="same")
    best = None

    for inverted in (False, True):
        for timing in range(SAMPLES_PER_SYMBOL):
            samples = filtered[timing::SAMPLES_PER_SYMBOL]
            if len(samples) < 2:
                continue
            dibits, carrier_offset_hz, phase_jitter = _demap_symbols(samples, inverted)
            sync_hits, sync_errors = _sync_score(dibits)
            score = (sync_hits, -sync_errors, -phase_jitter)
            if best is None or score > best["score"]:
                best = {
                    "dibits": dibits,
                    "carrier_offset_hz": carrier_offset_hz,
                    "timing_phase": timing,
                    "inverted_iq": inverted,
                    "phase_jitter_rad": phase_jitter,
                    "sync_hits": sync_hits,
                    "sync_errors": sync_errors,
                    "score": score,
                }

    if best is None:
        raise ValueError("recording does not contain enough samples to demodulate")
    del best["score"]
    return best["dibits"], best


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("wav", help="stereo I/Q WAV, with I on the left and Q on the right")
    parser.add_argument("out", help="output file: one dibit (0..3) per byte")
    parser.add_argument(
        "--channel-offset-hz",
        type=float,
        default=0.0,
        help=        "frequency offset of the wanted signal from the I/Q center; shifted to zero before demodulation",
    )
    args = parser.parse_args(argv)

    try:
        sample_rate, iq = read_iq_wav(args.wav)
        dibits, metrics = demodulate_iq(iq, sample_rate, args.channel_offset_hz)
    except (OSError, ValueError, wave.Error) as exc:
        parser.error(str(exc))

    with open(args.out, "wb") as out:
        out.write(dibits.tobytes())

    print(
        "%d dibits; outbound syncs %d (best distance %d); residual carrier %+.1f Hz; "
        "timing phase %d/%d; inverted I/Q %s"
        % (
            len(dibits),
            metrics["sync_hits"],
            metrics["sync_errors"],
            metrics["carrier_offset_hz"],
            metrics["timing_phase"],
            SAMPLES_PER_SYMBOL,
            "yes" if metrics["inverted_iq"] else "no",
        )
    )
    print("wrote", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
