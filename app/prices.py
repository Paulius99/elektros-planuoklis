import json
from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal
from pathlib import Path


class PriceProvider(ABC):

    @abstractmethod
    def exchange_prices(self) -> dict[datetime, Decimal]:
        ...


class FilePriceProvider(PriceProvider):

    def __init__(self, path: Path):
        self._path = path

    def exchange_prices(self) -> dict[datetime, Decimal]:
        saved = json.loads(self._path.read_text(encoding="utf-8"))
        return {datetime.fromisoformat(start): Decimal(price) for start, price in saved.items()}
