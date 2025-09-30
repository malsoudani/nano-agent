from datetime import date

from backend.common.base_domains import BaseDomain


class DateRange(BaseDomain):
    start: date | None = None
    end: date | None = None


class NumberRange(BaseDomain):
    start: int | None = None
    end: int | None = None
