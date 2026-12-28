from transfers import Transfer, TransferService


def manual_transfer(store, warehouse, sku, source, destination, units):
    return TransferService(store).submit(
        Transfer(warehouse, sku, source, destination, units)
    )
