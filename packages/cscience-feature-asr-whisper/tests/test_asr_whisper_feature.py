import io
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

import numpy as np
import soundfile as sf
from cscience.fixtures import install

from cscience.features.asr_whisper import AsrWhisperConnector
from cscience.features.asr_whisper import AudioBytes
from cscience.features.asr_whisper.asr_config import AsrConfig
from cscience.features.asr_whisper.asr_whisper_conversion_provider import (
    audio_bytes_to_audio_signal,
)


def make_test_wav_bytes(sample_rate: int = 8_000) -> bytes:
    duration = 0.25
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    waveform = 0.1 * np.sin(2 * np.pi * 440 * t)

    buffer = io.BytesIO()
    sf.write(buffer, waveform, sample_rate, format="WAV")
    return buffer.getvalue()


FIXTURE_DIR = Path(__file__).parent / "fixtures"


class AsrWhispernTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        AsrConfig.set_default_config_directory(FIXTURE_DIR / "config")

    def test_connector_initializes(self):

        connector = AsrWhisperConnector(AsrConfig())
        self.assertIsNotNone(connector)

    def test_audio_bytes_to_audio_signal_resamples_to_16khz(self):
        audio_bytes = make_test_wav_bytes(sample_rate=8_000)

        signal = audio_bytes_to_audio_signal(AudioBytes(audio_bytes))

        self.assertEqual(signal.data().sample_rate, 16_000)
        self.assertEqual(signal.data().waveform.ndim, 1)
        self.assertEqual(signal.data().waveform.dtype, np.float32)

    def test_transcribes_local_speech_file(self):
        expected = {
            "LJ001-0001.wav": ("printing", "arts"),
            "LJ001-0002.wav": ("modern", "comparatively"),
        }
        with TemporaryDirectory() as directory:
            samples = install(directory, labels="ljspeech", kind="audio", offline=True)
            self.assertEqual({sample.name for sample in samples}, set(expected))
            connector = AsrWhisperConnector(AsrConfig())
            for sample in samples:
                text = connector.audio_bytes(sample.read_bytes())
                for keyword in expected[sample.name]:
                    self.assertIn(keyword, text.lower(), f"{sample.name}: {text}")
