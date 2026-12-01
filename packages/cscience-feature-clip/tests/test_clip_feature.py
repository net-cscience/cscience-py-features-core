import gc
import unittest
from functools import cached_property
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from cscience.features.api import ConversionRegistry, FeatureBase, measure_time
from cscience.features.api.utils.fixture_repository import FixtureRepository
from cscience.features.clip.clip_config import ClipConfig
from cscience.features.clip.clip_connector import ClipConnector

FIXTURES_ROOT = Path(__file__).parent / "fixtures"
IMAGE_FIXTURES = FIXTURES_ROOT / "images-gen"
FIXTURE_HELP = "Run the CLIP fixture command in the workspace README."
BENCHMARK_RUNS = 10


class _ClipTestCase(unittest.TestCase):
    _images_repo: FixtureRepository[Image.Image]

    @classmethod
    def setUpClass(cls) -> None:
        # The feature cache and converters retain their checkpoint for the class.
        gc.collect()
        cls.enterClassContext(patch.object(FeatureBase, "_instances", {}))
        cls.enterClassContext(patch.dict(ConversionRegistry.get_instance().get_converters(), clear=True))
        ClipConfig.set_default_config_directory(FIXTURES_ROOT / "configs")
        cls._images_repo = FixtureRepository[Image.Image](
            sorted(IMAGE_FIXTURES.glob("*/16_9/1920x1080.jpg")),
            loader=Image.open,
            key_builder=lambda path: (path.parent.parent.stem.lower(), path.parent.stem.lower(), path.stem.lower())
        )
        for image in cls._images_repo.query("1920x1080"):
            cls.addClassCleanup(image.close)

    @cached_property
    def clip(self) -> ClipConnector:
        return ClipConnector(ClipConfig())

    def _check_image_batch(self, vector_size: int) -> None:
        images = self._images_repo.query("1920x1080")[:10]
        self.assertTrue(images, f"No 1920x1080 JPEGs under {IMAGE_FIXTURES}. {FIXTURE_HELP}")
        vectors = self.clip.image_batch(images)
        self.assertEqual(set(vectors), set(range(len(images))))
        for vector in vectors.values():
            self.assertEqual(len(vector), vector_size)


class FeatureTest(_ClipTestCase):
    @measure_time(times=BENCHMARK_RUNS, ignore_first=True)
    def test_clip_text_to_vector(self):
        v = self.clip.text("Hello World")

        self.assertIsInstance(v, list)
        self.assertEqual(len(v), 512)

    @measure_time(times=BENCHMARK_RUNS, ignore_first=True)
    def test_clip_image_to_vector(self):
        key = "a_golden_retriever.16_9.1920x1080"
        self.assertIn(key, self._images_repo.keys(), f"Missing {key} under {IMAGE_FIXTURES}. {FIXTURE_HELP}")
        image = self._images_repo.get_qualified(key)
        v = self.clip.image(image)

        self.assertIsInstance(v, list)
        self.assertEqual(len(v), 512)

    @measure_time(times=BENCHMARK_RUNS, ignore_first=True)
    def test_clip_text_batch_to_vector_batch(self):
        v = self.clip.text_batch(["Hello World", "Hello World", "Hello World and Moon"])

        self.assertEqual(v[0], v[1])
        self.assertNotEqual(v[0], v[2])
        self.assertNotEqual(v[1], v[2])

    @measure_time(times=BENCHMARK_RUNS, ignore_first=True)
    def test_clip_image_batch_to_vector_batch(self):
        self._check_image_batch(512)


class SiglipFeatureTest(_ClipTestCase):
    @cached_property
    def clip(self) -> ClipConnector:
        model = "hf-hub:timm/ViT-B-16-SigLIP2-256"
        return ClipConnector(ClipConfig(namespace="SigLIP2", model_name=model, pretrained=model))

    @measure_time(times=BENCHMARK_RUNS, ignore_first=True)
    def test_clip_siglip_image_batch_to_vector_batch(self) -> None:
        self._check_image_batch(768)
