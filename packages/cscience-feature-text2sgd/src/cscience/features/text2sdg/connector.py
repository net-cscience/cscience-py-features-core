from typing import Any

import rpy2.robjects as ro
from rpy2.robjects import StrVector, DataFrame
from rpy2.robjects.packages import importr


class Text2SdgConnector:
    def __init__(self) -> None:
        self._text2sdg = importr("text2sdg")

    def detect(self, texts: list[str]) -> DataFrame:
        r_dt = self._text2sdg.detect_sdg(StrVector(texts), verbose=False)
        pd_dt = ro.conversion.ri2py_dataframe(r_dt)
        return pd_dt