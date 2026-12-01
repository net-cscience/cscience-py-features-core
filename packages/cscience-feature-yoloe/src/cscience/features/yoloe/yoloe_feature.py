from itertools import batched
from threading import Lock

from ultralytics.engine.results import Results

from cscience.features.api import FeatureBase, FeatureInfo, PilImageBatch, resolve_device

from .prompt_embeddings import prepare_model
from .yoloe_config import YoloeConfig
from .yoloe_datatypes import YoloeDetection, YoloeResultBatch, YoloeResultData


def _image_result(result: Results, config: YoloeConfig) -> YoloeResultData:
    height, width = result.orig_shape
    detections = []
    if result.boxes is not None:
        boxes = result.boxes.cpu()
        for coords, score, class_id in zip(boxes.xyxy.tolist(), boxes.conf.tolist(), boxes.cls.tolist(), strict=True):
            left, top, right, bottom = coords
            if config.area_penalty is not None:
                start, end = config.area_penalty
                area = (right - left) * (bottom - top) / (width * height)
                weight = 1 - min(1.0, max(0.0, (area - start) / (end - start)))
                score *= weight
                if weight == 0 or score < config.confidence:
                    continue
            detections.append(YoloeDetection(result.names[int(class_id)], score, (left, top, right, bottom)))
    if config.area_penalty is not None:
        detections.sort(key=lambda detection: detection.confidence, reverse=True)
    return YoloeResultData(width, height, tuple(detections))


class YoloeFeature(FeatureBase["YoloeFeature", YoloeConfig]):
    """YOLOE detector bound to one configured set of object templates."""

    _open_lock = Lock()

    @classmethod
    def open(cls, config: YoloeConfig) -> "YoloeFeature":
        """Apply the requested disk policy on each explicit connector initialization."""
        with cls._open_lock:
            try:
                feature = cls.get_instance(config, init_if_missing=False)
            except LookupError:
                return cls.get_instance(config)
            feature._prepare(config)
            return feature

    def _initialize(self, config: YoloeConfig) -> None:
        self._predict_lock = Lock()
        self._prepare(config)

    def _prepare(self, config: YoloeConfig) -> None:
        config = config.model_copy()
        device = resolve_device(config.preferred_device, config.force_device)
        model = prepare_model(config, device)
        with self._predict_lock:
            self._config, self._device, self._model = config, device, model

    def classify_batch(self, images: PilImageBatch) -> YoloeResultBatch:
        """Run batched inference and retain the original integer keys."""
        results = {}
        with self._predict_lock:
            for chunk in batched(images.ordered_items(), self.config.batch_size):
                keys, sources = zip(*chunk)
                predictions = self._model.predict(source=list(sources), imgsz=self.config.image_size,
                                                  conf=self.config.confidence, device=str(self._device),
                                                  verbose=False, save=False)
                for key, prediction in zip(keys, predictions, strict=True):
                    results[key] = _image_result(prediction, self.config)
        return YoloeResultBatch(results)

    def get_feature_info(self) -> FeatureInfo:
        with self._predict_lock:
            return FeatureInfo(namespace=self.config.namespace, feature_type=type(self).__name__,
                               model_name=self.config.model_name, device=str(self._device),
                               configuration=self.config.model_dump(mode="json"))
