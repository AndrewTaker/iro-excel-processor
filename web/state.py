import uuid

from internal.processor import Processor


class IMState:
    def __init__(self) -> None:
        self.workbooks: dict[uuid.UUID, Processor] = {}

    def create_or_update(self, processor: Processor) -> None:
        id = uuid.uuid7()
        self.workbooks[id] = processor

    def delete(self, id: uuid.UUID) -> None:
        del self.workbooks[id]

    def get_all(self) -> list[dict[uuid.UUID, Processor]]:
        return [self.workbooks]
