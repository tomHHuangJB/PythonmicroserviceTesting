class InventoryOutOfStock(Exception):
    # Raised when inventory service reports no stock.
    pass


class InventoryUnavailable(Exception):
    # Raised when inventory service is down or times out.
    pass


class OrderNotFound(Exception):
    # (Unused for now) placeholder for future read errors.
    pass
