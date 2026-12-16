import os
from pathlib import Path

import pytest
from PIL import Image
from ultralytics.utils import ASSETS

from cscience.features.yoloe import EmbeddingMode, YoloeConnector


@pytest.mark.skipif(not os.environ.get("YOLOE_TEST_CHECKPOINT"), reason="Set YOLOE_TEST_CHECKPOINT to a local YOLOE checkpoint.")
@pytest.mark.parametrize("context", [False, True])
def test_visual_prompt_checkpoint_round_trip(config, context):
    checkpoint = Path(os.environ["YOLOE_TEST_CHECKPOINT"]).expanduser().resolve(strict=True)
    config.model_name = str(checkpoint)
    config.embedding_mode = EmbeddingMode.CREATE_NEW
    root = config.template_folder
    manifest = root / f"templates-{config.template_name}.json"
    with Image.open(ASSETS / "bus.jpg") as source:
        image = source.convert("RGB")
    if context:
        manifest.write_text('{"regions":{"bus":[{"image":"bus.png","xyxy":[12,220,802,745]}]}}')
        image.save(root / "bus.png")
    else:
        manifest.write_text('{"images":{"bus":"bus"}}')
        (root / "bus").mkdir()
        image.crop((12, 220, 802, 745)).save(root / "bus/reference.jpg")

    detector = YoloeConnector(config)
    built = detector.classify(image)
    assert built.detections and all(d.label == "bus" for d in built.detections)
    left, top, right, bottom = built.detections[0].xyxy
    assert 0 <= left < right <= image.width and 0 <= top < bottom <= image.height
    batch = detector.classify_batch([image, image.resize((410, 370))])
    assert [(r.width, r.height) for r in batch.values()] == [image.size, (410, 370)]

    manifest.unlink()
    config.embedding_mode = EmbeddingMode.USE
    loaded = YoloeConnector(config).classify(image)
    assert [d.label for d in loaded.detections] == [d.label for d in built.detections]
    for cached, original in zip(loaded.detections, built.detections, strict=True):
        assert cached.xyxy == pytest.approx(original.xyxy, abs=0.01)
        assert cached.confidence == pytest.approx(original.confidence, abs=1e-5)
