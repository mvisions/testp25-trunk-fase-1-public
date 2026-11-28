import contextlib
import io
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

from p25_phase2_demod import (
    CANONICAL_REMAP,
    OUTBOUND_SYNC,
    SAMPLES_PER_SYMBOL,
    SYMBOL_RATE,
    demodulate_iq,
    main,
    read_iq_wav,
    rrc_taps,
    sync_dibits,
)


def make_iq(dibits, timing_offset=0, carrier_offset_hz=0.0, invert=False):
    inverse_remap = np.argsort(CANONICAL_REMAP)
    quadrants = inverse_remap[dibits]
    phase_steps = np.pi / 8 + quadrants * (np.pi / 2)
    phases = np.concatenate(([0.37], 0.37 + np.cumsum(phase_steps)))
    symbols = np.exp(1j * phases)

    upsampled = np.zeros(len(symbols) * SAMPLES_PER_SYMBOL, dtype=np.complex128)
    upsampled[::SAMPLES_PER_SYMBOL] = symbols
    iq = np.convolve(upsampled, rrc_taps(), mode="same")
    iq = np.pad(iq, (timing_offset, 0))
    sample_rate = SYMBOL_RATE * SAMPLES_PER_SYMBOL
    n = np.arange(len(iq))
    iq *= np.exp(2j * np.pi * carrier_offset_hz * n / sample_rate)
    return np.conj(iq) if invert else iq


class Phase2DemodTests(unittest.TestCase):
    def test_outbound_sync_word_is_20_msb_first_dibits(self):
        dibits = sync_dibits()
        reconstructed = 0
        for dibit in dibits:
            reconstructed = (reconstructed << 2) | int(dibit)
        self.assertEqual(len(dibits), 20)
        self.assertEqual(reconstructed, OUTBOUND_SYNC)

    def test_demodulates_sync_with_sample_phase_and_carrier_offset(self):
        rng = np.random.default_rng(42)
        expected = np.concatenate(
            (rng.integers(0, 4, 31, dtype=np.uint8), sync_dibits(), rng.integers(0, 4, 45, dtype=np.uint8))
        )
        iq = make_iq(expected, timing_offset=3, carrier_offset_hz=175.0)

        dibits, metrics = demodulate_iq(iq, SYMBOL_RATE * SAMPLES_PER_SYMBOL)

        self.assertEqual(metrics["sync_hits"], 1)
        self.assertEqual(metrics["sync_errors"], 0)
        self.assertFalse(metrics["inverted_iq"])
        self.assertLess(abs(metrics["carrier_offset_hz"] - 175.0), 2.0)
        self.assertTrue(any(np.array_equal(dibits[i:i + 20], sync_dibits()) for i in range(len(dibits) - 19)))

    def test_detects_conjugated_iq(self):
        expected = sync_dibits()
        iq = make_iq(expected, timing_offset=5, carrier_offset_hz=-90.0, invert=True)

        dibits, metrics = demodulate_iq(iq, SYMBOL_RATE * SAMPLES_PER_SYMBOL)

        self.assertEqual(metrics["sync_hits"], 1)
        self.assertTrue(metrics["inverted_iq"])
        self.assertTrue(any(np.array_equal(dibits[i:i + 20], expected) for i in range(len(dibits) - 19)))

    def test_reads_stereo_16_bit_pcm_iq_wav(self):
        samples = np.array([[100, -200], [300, -400]], dtype="<i2")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "iq.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(2)
                wav.setsampwidth(2)
                wav.setframerate(48000)
                wav.writeframes(samples.tobytes())

            sample_rate, iq = read_iq_wav(path)

        self.assertEqual(sample_rate, 48000)
        np.testing.assert_array_equal(iq, np.array([100 - 200j, 300 - 400j]))

    def test_cli_writes_canonical_dibits(self):
        expected = sync_dibits()
        iq = make_iq(expected)
        pcm = np.column_stack((iq.real, iq.imag))
        pcm = np.rint(pcm * 12000).clip(-32768, 32767).astype("<i2")

        with tempfile.TemporaryDirectory() as directory:
            wav_path = Path(directory) / "iq.wav"
            out_path = Path(directory) / "out.dibits"
            with wave.open(str(wav_path), "wb") as wav:
                wav.setnchannels(2)
                wav.setsampwidth(2)
                wav.setframerate(48000)
                wav.writeframes(pcm.tobytes())

            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(wav_path), str(out_path)]), 0)
            actual = np.frombuffer(out_path.read_bytes(), dtype=np.uint8)

        self.assertTrue(np.all(actual <= 3))
        self.assertTrue(any(np.array_equal(actual[i:i + 20], expected) for i in range(len(actual) - 19)))

    def test_requires_eight_samples_per_symbol(self):
        with self.assertRaisesRegex(ValueError, "48000 samples/s"):
            demodulate_iq(np.ones(32, dtype=np.complex128), 24000)


if __name__ == "__main__":
    unittest.main()
