from pydantic import BaseModel


class DatasetColumn(BaseModel):
    name: str
    type: str  # text, number, datetime, date, percentage, checkbox, dropdown, rec_id
    label: str | None = None


class Dataset(BaseModel):
    id: str
    name: str
    description: str | None = None
    columns: list[DatasetColumn] = []
    row_count: int | None = None
    last_updated: str | None = None
    has_unique_key: bool | None = None
    can_refresh: bool | None = None
