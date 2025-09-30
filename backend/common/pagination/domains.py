from typing import Generic, TypeVar

from pydantic import BaseModel

from backend.common.base_domains import BaseDomain

DataT = TypeVar("DataT")


class ItemsPageDomain(BaseDomain, Generic[DataT]):
    items: list[DataT]
    total: int
    per_page: int
    page_index: int
    page_count: int


class PaginationSpecs(BaseModel):
    curr_page: int = 1
    per_page: int = 50
