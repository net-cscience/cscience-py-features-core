from collections.abc import Mapping
from dataclasses import dataclass
from typing import Generic, TypeVar

from cscience.features.api.datatypes.spatial.spatial_batch_layout import SpatialBatchLayout
from cscience.features.api.datatypes.spatial.spatial_region import SpatialRegion

V = TypeVar("V")


@dataclass(frozen=True, slots=True)
class SpatialVectorBatchData(Generic[V]):
    """Spatially structured vector batch data.

    Spatial vectors are stored flat:

        vectors[flat_index] -> vector

    The layout reconstructs the logical spatial structure:

        flat_index <-> (item_index, region_index)

    ``item_keys`` maps each logical ``item_index`` back to the key of the
    corresponding source item:

        item_keys[item_index] -> item_key

    For example, with::

        item_keys = (10, 20)

    logical item index ``0`` refers to source item ``10`` and logical item
    index ``1`` refers to source item ``20``.

    ``base_vectors`` stores one non-spatial vector per source item and is
    therefore indexed directly by ``item_key``:

        base_vectors[item_key] -> vector

    ``regions`` contains the spatial region metadata shared by all items,
    where the position of each region corresponds to its ``region_index``.
    """

    vectors: Mapping[int, V]
    base_vectors: Mapping[int, V]
    layout: SpatialBatchLayout
    item_keys: tuple[int, ...]
    regions: tuple[SpatialRegion, ...]

    def split_images(self, count: int) -> list["SpatialVectorBatchData[V]"]:
        """Reindex a dense input batch as independent, single-image layouts in request order."""
        n = self.layout.regions_per_item
        if (count != self.layout.item_count or len(self.item_keys) != count
                or set(self.item_keys) != set(range(count)) or set(self.base_vectors) != set(range(count))
                or len(self.regions) != n or set(self.vectors) != set(range(count * n))):
            raise ValueError("Inconsistent spatial batch layout")
        positions = {key: position for position, key in enumerate(self.item_keys)}
        layout = SpatialBatchLayout(item_count=1, regions_per_item=n)
        return [
            SpatialVectorBatchData(
                vectors={j: self.vectors[self.layout.to_flat_index(positions[i], j)] for j in range(n)},
                base_vectors={0: self.base_vectors[i]}, layout=layout, item_keys=(0,), regions=self.regions
            )
            for i in range(count)
        ]
