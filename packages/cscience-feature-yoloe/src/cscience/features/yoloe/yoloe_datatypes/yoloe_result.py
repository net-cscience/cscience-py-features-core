

class YoloeResult(YoloeDatatype[YoloeResultData]):
    def __init__(self, data: YoloeResultData) -> None:
        if not isinstance(data, YoloeResultData):
            raise TypeError("YoloeResult expects YoloeResultData.")
        super().__init__(data)


