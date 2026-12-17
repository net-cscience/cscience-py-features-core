from dataclasses import replace

import pytest

from cscience.features.api.datatypes.base.structural.spatial_vector_batch_data import SpatialVectorBatchData
from cscience.features.api.datatypes.spatial.spatial_batch_layout import SpatialBatchLayout


def test_split_preserves_item_keys_and_region_order():
    data = SpatialVectorBatchData({0: 40, 1: 41, 2: 20, 3: 21}, {0: 2, 1: 4},
                                  SpatialBatchLayout(2, 2), (1, 0), ("left", "right"))
    a, b = data.split_images(2)
    assert a.vectors == {0: 20, 1: 21} and a.base_vectors == {0: 2}
    assert b.vectors == {0: 40, 1: 41} and b.item_keys == (0,)
    assert b.layout.item_count == 1
    for broken in (replace(data, item_keys=(1, 1)), replace(data, vectors={0: 1}), replace(data, base_vectors={})):
        with pytest.raises(ValueError):
            broken.split_images(2)


def test_local_ordinals_and_strict_placement(monkeypatch):
    torch = pytest.importorskip("torch")
    from cscience.features.api.utils.torch_utils import resolve_device

    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 3)
    for valid in ("cpu", "cuda", "cuda:0", "cuda:2"):
        assert str(resolve_device(valid, True)) == valid
    for invalid in ("cuda:-1", "cuda:0,1", "cuda:00"):
        with pytest.raises(ValueError):
            resolve_device(invalid)
    with pytest.raises(RuntimeError):
        resolve_device("cuda:3", True)
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    assert str(resolve_device("cuda")) == "cpu"
    with pytest.raises(RuntimeError):
        resolve_device("cuda:0", True)
