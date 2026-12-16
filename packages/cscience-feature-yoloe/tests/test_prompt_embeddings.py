import json
import warnings
from unittest.mock import Mock

import pytest
import torch
from PIL import Image

from cscience.features.yoloe import EmbeddingMode, YoloeConnector, YoloeFeature
from cscience.features.yoloe import prompt_embeddings as prompts


@pytest.fixture
def backend(monkeypatch):
    factory = Mock()
    model = factory.return_value
    model.to.return_value = model
    model.model = torch.nn.Linear(1, 1)
    model.task = "segment"
    model.get_text_pe.side_effect = lambda texts: torch.ones(1, len(texts), 2)
    model.save_prompt_embeddings.side_effect = lambda path: path.write_bytes(b"built")
    monkeypatch.setattr(prompts, "YOLOE", factory)
    return model


def test_cache_missing_then_created_and_loaded(config, backend):
    folder = config.template_folder
    archive = folder / "mvk.npz"
    config.embedding_mode = EmbeddingMode.USE
    with pytest.raises(FileNotFoundError, match=r"mvk\.npz"):
        YoloeConnector(config)
    backend.to.assert_not_called()
    with pytest.raises(LookupError):
        YoloeFeature.get_instance(config, init_if_missing=False)

    manifest = folder / "templates-mvk.json"
    manifest.write_text('{"text":{"fish":["reef fish"]}}', encoding="utf-8")
    config.embedding_mode = EmbeddingMode.USE_IF_EXISTS
    with pytest.warns(UserWarning, match="Creating.*mvk.npz"):
        first = YoloeConnector(config)
    assert archive.read_bytes() == b"built"
    manifest.unlink()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        second = YoloeConnector(config)
        config.embedding_mode = EmbeddingMode.USE
        YoloeConnector(config)
    assert first.feature is second.feature
    assert backend.load_prompt_embeddings.call_count == 2
    backend.load_prompt_embeddings.assert_called_with(archive)
    backend.set_classes.assert_called_once()

    archive.unlink()
    with pytest.raises(FileNotFoundError, match=r"mvk\.npz"):
        YoloeConnector(config)


def test_forced_rebuild_and_failed_write_preserve_cache(config, backend):
    config.embedding_mode = EmbeddingMode.CREATE_NEW
    archive = config.template_folder / "mvk.npz"
    manifest = config.template_folder / "templates-mvk.json"
    archive.write_bytes(b"previous")
    for label in ("fish", "coral"):
        manifest.write_text(json.dumps({"text": {label: [label]}}))
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            YoloeConnector(config)
        assert backend.set_classes.call_args.args[0] == [label]
    backend.load_prompt_embeddings.assert_not_called()
    assert backend.save_prompt_embeddings.call_count == 2

    def fail_after_open(path):
        path.write_bytes(b"incomplete")
        raise OSError("disk full")

    backend.save_prompt_embeddings.side_effect = fail_after_open
    with pytest.raises(OSError, match="disk full"):
        YoloeConnector(config)
    assert archive.read_bytes() == b"built"
    assert set(config.template_folder.glob("*.npz")) == {archive}


def test_invalid_existing_archive_propagates_without_rebuilding(config, backend):
    archive = config.template_folder / "mvk.npz"
    archive.write_bytes(b"invalid")
    backend.load_prompt_embeddings.side_effect = ValueError("incompatible checkpoint")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        with pytest.raises(ValueError, match="incompatible checkpoint"):
            YoloeConnector(config)
    backend.save_prompt_embeddings.assert_not_called()
    assert archive.read_bytes() == b"invalid"


@pytest.mark.parametrize("notebook_layout", [False, True])
def test_mixed_templates_keep_class_order_and_equal_modality_weight(config, backend, monkeypatch, notebook_layout):
    root = config.template_folder
    config.template_folder = root / "config"
    config.template_folder.mkdir()
    crop_root = (root if notebook_layout else config.template_folder) / "templates/mvk"
    for subdir in ("fish/nested", "diver"):
        (crop_root / subdir).mkdir(parents=True)
    Image.new("L", (11, 7), 0).save(crop_root / "fish/nested/a.PNG")
    Image.new("L", (11, 7), 0).save(crop_root / "fish/b.png")
    Image.new("L", (11, 7), 255).save(crop_root / "diver/a.png")
    (crop_root / "fish/unrelated.txt").write_text("ignored")
    (config.template_folder / "templates-mvk.json").write_text(json.dumps({
        "text": {"fish": ["a", "b", "c"], "rock": ["d"]},
        "images": {"diver": "diver", "fish": "fish"},
        "image_root": "templates/mvk/",
    }), encoding="utf-8-sig")

    backend.get_text_pe.side_effect = None
    backend.get_text_pe.return_value = torch.tensor([[[9., 0.], [0., 2.], [0., 6.], [-2., 0.]]])
    encoder = Mock()
    def encode(image):
        assert image.mode == "RGB"
        return torch.tensor([[[0., 3.]]] if image.getpixel((0, 0))[0] else [[[2., 0.]]])
    encoder.get_vpe.side_effect = encode
    monkeypatch.setattr(prompts, "YOLOEVPDetectPredictor", Mock(return_value=encoder))
    config.embedding_mode = EmbeddingMode.CREATE_NEW
    YoloeConnector(config)

    backend.get_text_pe.assert_called_once_with(["a", "b", "c", "d"])
    assert encoder.get_vpe.call_count == 3
    for call in encoder.set_prompts.call_args_list:
        assert call.args[0]["bboxes"].tolist() == [[0., 0., 11., 7.]]
        assert call.args[0]["cls"].tolist() == [0]
    labels, vectors = backend.set_classes.call_args.args
    assert labels == ["fish", "rock", "diver"]
    text = torch.tensor([1., 2.])
    fused = text / text.norm() + torch.tensor([1., 0.])
    expected = torch.stack([fused / fused.norm(), torch.tensor([-1., 0.]), torch.tensor([0., 1.])])
    torch.testing.assert_close(vectors[0], expected)


@pytest.mark.parametrize(("manifest", "error", "message"), [
    ({}, ValueError, "at least one label"),
    ({"text": {"fish": []}}, ValueError, "No descriptions or image crops"),
    ({"text": {"fish": "a fish"}}, ValueError, r"text\.fish"),
    ({"text": {"fish": [" "]}}, ValueError, r"text\.fish"),
    ({"images": {"fish": "missing"}}, FileNotFoundError, "Missing template crop"),
    ({"images": {"fish": "empty"}}, ValueError, "No readable image formats"),
])
def test_invalid_templates_report_the_problem(config, backend, manifest, error, message):
    (config.template_folder / "empty").mkdir()
    (config.template_folder / "templates-mvk.json").write_text(json.dumps(manifest))
    config.embedding_mode = EmbeddingMode.CREATE_NEW
    with pytest.raises(error, match=message):
        YoloeConnector(config)
    backend.to.assert_not_called()


def test_moved_template_set_uses_one_complete_root(tmp_path):
    folder = tmp_path / "yoloe-templates"
    manifest = folder / "templates-mvk.json"
    images = {"coral": "coral", "fish": "reef-fish"}
    for name in images.values():
        (folder / name).mkdir(parents=True)
        Image.new("RGB", (5, 3)).save(folder / name / "sample.png")
    manifest.write_text(json.dumps({"images": images, "image_root": "templates/mvk/"}))

    # A partial copy in the old location must not mix crops from different sets.
    nested = folder / "templates/mvk"
    (nested / "coral").mkdir(parents=True)
    Image.new("RGB", (5, 3)).save(nested / "coral/old.png")
    with pytest.warns(UserWarning, match="image_root"):
        moved = prompts._read_templates(manifest)
    assert [p.crops for p in moved] == [[folder / name / "sample.png"] for name in images.values()]

    (nested / "reef-fish").mkdir()
    Image.new("RGB", (5, 3)).save(nested / "reef-fish/old.png")
    assert [p.crops for p in prompts._read_templates(manifest)] == [[nested / name / "old.png"] for name in images.values()]


def test_absolute_image_root_is_respected_even_with_local_crops(tmp_path):
    (tmp_path / "coral").mkdir()
    Image.new("RGB", (5, 3)).save(tmp_path / "coral/sample.png")
    manifest = tmp_path / "templates-mvk.json"
    manifest.write_text(json.dumps({"images": {"coral": "coral"}, "image_root": str(tmp_path / "missing")}))
    with pytest.raises(FileNotFoundError, match="missing"):
        prompts._read_templates(manifest)


def test_visual_only_manifest_skips_text_encoder(config, backend, monkeypatch):
    root = config.template_folder
    (root / "templates-mvk.json").write_text('{"images":{"fish":"crops"}}')
    (root / "crops").mkdir()
    Image.new("RGB", (5, 3)).save(root / "crops/sample.png")
    encoder = Mock()
    encoder.get_vpe.return_value = torch.tensor([[[3., 4.]]])
    monkeypatch.setattr(prompts, "YOLOEVPDetectPredictor", Mock(return_value=encoder))
    config.embedding_mode = EmbeddingMode.CREATE_NEW
    YoloeConnector(config)
    backend.get_text_pe.assert_not_called()
    torch.testing.assert_close(backend.set_classes.call_args.args[1], torch.tensor([[[0.6, 0.8]]]))


def test_interrupted_initialization_can_retry(config, backend):
    (config.template_folder / "mvk.npz").write_bytes(b"existing")
    config.embedding_mode = EmbeddingMode.USE
    backend.load_prompt_embeddings.side_effect = KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        YoloeConnector(config)
    with pytest.raises(LookupError):
        YoloeFeature.get_instance(config, init_if_missing=False)
    backend.load_prompt_embeddings.side_effect = None
    assert YoloeConnector(config).get_feature_info().namespace == config.namespace


def test_regions_keep_context_and_share_visual_weight_with_crops(config, backend, monkeypatch):
    root = config.template_folder
    (root / "frames/crops").mkdir(parents=True)
    Image.new("RGB", (5, 3)).save(root / "frames/crops/reference.png")
    orientation = Image.Exif()
    orientation[274] = 6
    Image.new("L", (17, 29)).save(root / "frames/reef.jpg", exif=orientation)
    first = {"image": "reef.jpg", "xyxy": [18.5, 3, 29, 17]}
    second = {"image": "reef.jpg", "xyxy": [2, 1, 8, 6]}
    (root / "templates-mvk.json").write_text(json.dumps({
        "image_root": "frames",
        "images": {"fish": "crops"},
        "regions": {"fish": [first, second], "diver": [second]},
    }))
    encoder = Mock()
    encoder.get_vpe.side_effect = [torch.tensor([[v]]) for v in ([3., 0.], [0., 2.], [0., 4.], [1., 0.])]
    monkeypatch.setattr(prompts, "YOLOEVPDetectPredictor", Mock(return_value=encoder))
    config.embedding_mode = EmbeddingMode.CREATE_NEW
    YoloeConnector(config)

    backend.get_text_pe.assert_not_called()
    assert [call.args[0].size for call in encoder.get_vpe.call_args_list] == [(5, 3)] + [(29, 17)] * 3
    boxes = [[0, 0, 5, 3], first["xyxy"], second["xyxy"], second["xyxy"]]
    for call, box in zip(encoder.set_prompts.call_args_list, boxes, strict=True):
        assert call.args[0]["bboxes"].tolist() == [box]
        assert call.args[0]["cls"].tolist() == [0]
    labels, vectors = backend.set_classes.call_args.args
    assert labels == ["fish", "diver"]
    torch.testing.assert_close(vectors, torch.nn.functional.normalize(torch.tensor([[[1., 2.], [1., 0.]]]), dim=-1))


@pytest.mark.parametrize("box", [
    [1, 2, 3], [0, 0, float("nan"), 2], [0, 0, True, 2], [-1, 0, 5, 2],
    [1, 1, 1, 2], [0, 2, 1, 1], [0, 0, 6, 2], [0, 0, 1, 4],
])
def test_invalid_regions_do_not_replace_cache(config, backend, monkeypatch, box):
    root = config.template_folder
    Image.new("RGB", (5, 3)).save(root / "frame.png")
    (root / "templates-mvk.json").write_text(json.dumps({
        "regions": {"fish": [{"image": "frame.png", "xyxy": box}]},
    }))
    archive = root / "mvk.npz"
    archive.write_bytes(b"existing")
    monkeypatch.setattr(prompts, "YOLOEVPDetectPredictor", Mock())
    config.embedding_mode = EmbeddingMode.CREATE_NEW
    with pytest.raises(ValueError, match="xyxy"):
        YoloeConnector(config)
    assert archive.read_bytes() == b"existing"
    backend.save_prompt_embeddings.assert_not_called()
