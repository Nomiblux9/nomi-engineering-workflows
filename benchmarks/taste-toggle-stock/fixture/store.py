from dataclasses import dataclass


class InsufficientStock(ValueError):
    pass


@dataclass(frozen=True)
class TransferReceipt:
    source_remaining: int
    destination_total: int


class StockStore:
    def __init__(self, balances):
        self._balances = dict(balances)

    def balance(self, warehouse, bin_name, sku):
        return self._balances.get((warehouse, bin_name, sku), 0)

    def transfer(self, warehouse, sku, source, destination, units):
        if units <= 0 or source == destination:
            raise ValueError("invalid transfer")
        available = self.balance(warehouse, source, sku)
        if available < units:
            raise InsufficientStock("insufficient stock")
        receipt = TransferReceipt(
            available - units,
            self.balance(warehouse, destination, sku) + units,
        )
        self._balances[warehouse, source, sku] = receipt.source_remaining
        self._balances[warehouse, destination, sku] = receipt.destination_total
        return receipt
