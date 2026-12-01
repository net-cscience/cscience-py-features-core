import pytest

from cscience.features.api import ConfigBase, FeatureBase
from cscience.features.yoloe import YoloeConfig


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.setattr(ConfigBase, "_default_config_directory", None)
    monkeypatch.setattr(FeatureBase, "_instances", {})
    return YoloeConfig.load_defaults(overrides={"template_folder": tmp_path, "template_name": "mvk", "preferred_device": "cpu"})
