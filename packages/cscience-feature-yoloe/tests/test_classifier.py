from importlib.metadata import distribution
from unittest.mock import Mock

import numpy as np
import pytest
import torch
from PIL import Image
from ultralytics.engine.results import Results

from cscience.features.api import PilImageBatch
from cscience.features.yoloe import YoloeConfig, YoloeConnector, YoloeConversionProvider
from cscience.features.yoloe import yoloe_feature


def _results(image, rows):
    return Results(np.asarray(image), "frame.png", {0: "fish", 1: "coral"},
                   boxes=torch.tensor(rows, dtype=torch.float32).reshape(-1, 6))


def test_single_batch_and_sparse_keys(config, monkeypatch):
    model = Mock()
    def predict(*, source, **kwargs):
        assert kwargs["device"] == "cpu" and kwargs["imgsz"] == 640 and kwargs["conf"] == config.confidence
        return [_results(im, [] if im.width == 17 else [[1, 2, 8, 6, 0.75, 1]]) for im in source]
    model.predict.side_effect = predict
    monkeypatch.setattr(yoloe_feature, "prepare_model", lambda config, device: model)
    config.batch_size = 2
    connector = YoloeConnector(config)
    images = [Image.new("RGB", size) for size in [(32, 12), (17, 30), (80, 40)]]

    one = connector.classify(images[0])
    detection, = one.detections
    assert (one.width, one.height) == (32, 12)
    assert (detection.label, detection.confidence, detection.xyxy) == ("coral", 0.75, (1, 2, 8, 6))
    model.predict.reset_mock()
    assert connector.classify_batch([]) == {}
    model.predict.assert_not_called()
    batch = connector.classify_batch(images)
    assert [len(call.kwargs["source"]) for call in model.predict.call_args_list] == [2, 1]
    assert list(batch) == [0, 1, 2]
    assert batch[0] == one
    assert (batch[1].width, batch[1].height, batch[1].detections) == (17, 30, ())

    sparse = connector.feature.classify_batch(PilImageBatch({42: images[0], 7: images[1]}, require_same_size=False))
    assert sparse.ordered_keys() == (7, 42)
    assert sparse.data()[7] == batch[1] and sparse.data()[42] == one


def test_area_penalty_filters_and_reranks_using_original_size(config, monkeypatch):
    rows = [[0, 0, 200, 100, 0.99, 0], [0, 0, 200, 75, 0.8, 1],
            [0, 0, 20, 10, 0.6, 0], [0, 0, 200, 90, 0.4, 1]]
    model = Mock()
    model.predict.side_effect = lambda source, **kwargs: [_results(im, rows) for im in source]
    monkeypatch.setattr(yoloe_feature, "prepare_model", lambda config, device: model)
    config.confidence = 0.2
    image = Image.new("RGB", (200, 100))
    assert len(YoloeConnector(config).classify(image).detections) == 4
    config.area_penalty = (0.5, 1.0)
    detections = YoloeConnector(config).classify(image).detections
    assert [d.label for d in detections] == ["fish", "coral"]
    assert [d.confidence for d in detections] == pytest.approx([0.6, 0.4])


def test_discovery_and_config_metadata(config):
    entries = distribution("cscience-feature-yoloe").entry_points.select(group="cscience.features", name="yoloe")
    registry = Mock()
    next(iter(entries)).load()(registry)
    registry.register.assert_called_once_with("yoloe", YoloeConversionProvider)
    assert set(YoloeConnector.get_service_info().operations) == {"classify", "classify_batch"}
    assert config.namespace == "yoloe-mvk"
    assert YoloeConfig.load_defaults(overrides={"template_name": "lhe"}).namespace == "yoloe-lhe"
    assert config.model_dump(mode="json")["embedding_mode"] == "use-embedding-if-exists"
    with pytest.raises(ValueError):
        YoloeConfig.load_defaults(overrides={"template_name": "../bad"})
    with pytest.raises(ValueError):
        YoloeConfig.load_defaults(overrides={"area_penalty": (0.8, 0.2)})


def test_file_backed_settings_round_trip(tmp_path):
    config = YoloeConfig(config_path=tmp_path, template_name="mvk", template_folder="reference-crops",
                         embedding_mode="use-embedding", area_penalty=(0.80, 0.98))
    config.persist()
    restored = YoloeConfig(config_path=tmp_path, template_name="mvk").load()
    assert restored.model_dump(mode="json") == config.model_dump(mode="json")
    assert restored.namespace == "yoloe-mvk"
