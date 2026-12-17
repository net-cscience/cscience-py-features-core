import unittest
from pathlib import Path
from typing import List
from unittest.mock import patch

import numpy as np
import torch
from PIL import Image

from cscience.features.api.utils.fixture_repository import FixtureRepository
from cscience.features.clip_spatial import ClipSpatialConnector
from cscience.features.clip_spatial.clip_spatial_config import ClipSpatialConfig
from cscience.features.clip_spatial.config.masking_preprocessing_order import ImagePreprocessingOrder
from cscience.features.clip_spatial.config.scoring_function import ScoringFunction
from cscience.features.clip_spatial.masking.masking_mode import MaskingMode
from utils.visualization_util import plot_spatial_scores


class TestSpatialFeature(unittest.TestCase):
    image_repo: dict[str, Image.Image] = {}
    connector_repository: dict[str, ClipSpatialConnector] = {}
    FIXTURES_ROOT = Path(__file__).parent / "fixtures"

    @classmethod
    def setUpClass(cls):
        ClipSpatialConfig.set_default_config_directory(cls.FIXTURES_ROOT / "configs")
        # runs once before any tests in this class$

        tilings: List[str] = ["4_3_20percent"]
        masking_modes: List[str] = [MaskingMode.EXTRACT]
        preprocessing_modes: List[str] = [ImagePreprocessingOrder.LATE_PREPROCESSING]
        scoring_functions: List[str] = [ScoringFunction.RELATIVE_POSITIVE_NORMALIZED]

        for masking_mode in masking_modes:
            for preprocessing_mode in preprocessing_modes:
                for scoring_function in scoring_functions:
                    for tiling in tilings:
                        namespace = f"exp_{tiling}_{masking_mode}_{preprocessing_mode}_{scoring_function}"

                        if tiling == "5_7_50percent":
                            config = ClipSpatialConfig(
                                namespace=namespace,
                                step_size=(1 / 6, 1 / 8),
                                start_point=(1 / 6, 1 / 8),
                                grid_shape=(5, 7),
                                geometry_size=(1 / 3, 1 / 4),
                                masking_mode=masking_mode,
                                preprocessing_order=preprocessing_mode,
                                scoring_function=scoring_function
                            )
                        elif tiling == "4_3_20percent":
                            config = cls.config_extract_late_preprocessing_low_res = ClipSpatialConfig(
                                namespace=namespace,
                                step_size=((1 - 2 * 6 / 36) / 2, (1 - 2 * 6 / 48) / 3),
                                start_point=(6 / 36, 6 / 48),
                                grid_shape=(3, 4),
                                geometry_size=(12 / 30, 12 / 40),
                                masking_mode=masking_mode,
                                preprocessing_order=preprocessing_mode,
                                scoring_function=scoring_function
                            )
                        else:
                            raise NotImplementedError

                        cls.connector_repository[namespace] = ClipSpatialConnector(config=config)
        cls._images_repo = FixtureRepository[Image.Image](
            sorted((cls.FIXTURES_ROOT / "images-gen").glob("**/*.jpg")),
            loader=Image.open,
            key_builder=lambda path: (path.parent.parent.stem.lower(), path.parent.stem.lower(), path.stem.lower())
        )

    @classmethod
    def tearDownClass(cls):
        # runs once after all tests in this class
        pass

    def setUp(self):
        # runs before each test method
        pass

    def tearDown(self):
        # runs after each test method
        pass

    def test_single_vs_batch(self) -> None:
        images = self._images_repo.query("640x480")[:10]
        self.assertGreaterEqual(len(images), 2, "Build at least two CLIP Spatial 640x480 fixtures.")
        for key, connector in self.connector_repository.items():
            model = connector.feature._model
            with patch.object(model, "encode_image", wraps=model.encode_image) as encode:
                batch = connector.image_region_batch(images)
                batch_inputs = encode.call_args.args[0]
                self.assertEqual(batch.layout.item_count, len(images))
                self.assertEqual(batch.item_keys, tuple(range(len(images))))
                count = batch.layout.regions_per_item
                self.assertGreater(count, 0)
                self.assertEqual(len(batch.vectors), batch.layout.flat_count)
                self.assertEqual(len(batch.base_vectors), len(images))

                min_cosine, max_error = 1.0, 0.0
                for i, image in enumerate(images):
                    encode.reset_mock()
                    single = connector.image_regions(image)
                    self.assertEqual(single.layout.item_count, 1)
                    self.assertEqual(single.layout.regions_per_item, count)
                    self.assertEqual(single.regions, batch.regions)

                    # The encoder receives all regions first, followed by all full images.
                    start = batch.layout.to_flat_index(i, 0)
                    rows = list(range(start, start + count)) + [batch.layout.flat_count + i]
                    torch.testing.assert_close(encode.call_args.args[0], batch_inputs[rows], rtol=0, atol=0,
                                               msg=f"Encoder input mismatch for image {i} ({key})")

                    a = [single.vectors[j] for j in range(count)] + [single.base_vectors[0]]
                    b = [batch.vectors[start + j] for j in range(count)] + [batch.base_vectors[i]]
                    cosine, error = self._compare_embeddings(a, b, i)
                    min_cosine = min(min_cosine, cosine)
                    max_error = max(max_error, error)

                print(f"{key} | {batch_inputs.device} | {len(images)} images | "
                      f"min cosine {min_cosine:.8f} | max abs {max_error:.8g}")

    def _compare_embeddings(self, single, batch, image_index: int) -> tuple[float, float]:
        # Compare directions per embedding. Batch size can change floating-point rounding.
        vectors = np.asarray([single, batch], dtype=np.float64)
        norms = np.linalg.norm(vectors, axis=-1)
        np.testing.assert_allclose(norms, 1.0, rtol=0, atol=1e-5, err_msg=f"Image {image_index}")
        a, b = vectors / norms[..., None]
        cosines = (a * b).sum(axis=-1)
        worst = int(cosines.argmin())
        label = "base" if worst == len(single) - 1 else f"region {worst}"
        error = float(np.abs(vectors[0] - vectors[1]).max())
        self.assertGreaterEqual(cosines[worst], 0.9999, f"Image {image_index}, {label}, max abs {error:.8g}")
        return float(cosines[worst]), error

    @unittest.skip("skipping")
    def test_scoring_cat_dog_1920x1440(
            self,
    ) -> None:
        images = self._images_repo.query_regex(r"(?=.*cat)(?=.*dog).*\.1920x1440$")

        texts = ["a cat", "a dog"]

        for key, connector in self.connector_repository.items():
            v = connector.score_images(texts, images)

            for iid in range(len(images)):
                for qid in range(len(texts)):
                    label = texts[qid]
                    image = images[iid]
                    plot_spatial_scores(
                        image,
                        v,
                        item_key=iid,
                        query_key=qid,
                        label=f"config:{key} - prompt {label}"
                    )

    @unittest.skip("skipping")
    def test_scoring_cat_dog_640x480(
            self,
    ) -> None:
        images = self._images_repo.query_regex(r"(?=.*cat)(?=.*dog).*\.640x480$")

        texts = ["a cat", "a dog"]

        for key, connector in self.connector_repository.items():
            v = connector.score_images(texts, images)

            for iid in range(len(images)):
                for qid in range(len(texts)):
                    label = texts[qid]
                    image = images[iid]
                    plot_spatial_scores(
                        image,
                        v,
                        item_key=iid,
                        query_key=qid,
                        label=f"config:{key} - prompt {label}"
                    )
