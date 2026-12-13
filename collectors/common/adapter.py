"""Contract implemented separately by each cinema operator."""
from abc import ABC, abstractmethod


class OperatorAdapter(ABC):
    operator_id: str
    country_code: str

    @abstractmethod
    def collect(self, movie_title: str, target_date: str):
        """Return verified ScreeningObservation objects. Never fabricate missing data."""
        raise NotImplementedError
