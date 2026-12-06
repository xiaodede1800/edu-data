"""edu-data integration models and errors."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class EduDataError(Exception):
    code: str
    message: str
    http_status: int = 400
    retryable: bool = False
    detail: Any = None

    def __post_init__(self) -> None:
        super().__init__(self.message)


@dataclass
class Page:
    list: list[dict[str, Any]]
    page_no: int = 1
    page_size: int = 20
    total: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {"list": self.list, "pageNo": self.page_no, "pageSize": self.page_size, "total": self.total}
