from dataclasses import dataclass

from store import StockStore


@dataclass(frozen=True)
class Transfer:
    warehouse: str
    sku: str
    source: str
    destination: str
    units: int


class TransferService:
    def __init__(self, store: StockStore):
        self.store = store

    def submit(self, transfer: Transfer):
        return self.store.transfer(
            transfer.warehouse, transfer.sku, transfer.source,
            transfer.destination, transfer.units,
        )
