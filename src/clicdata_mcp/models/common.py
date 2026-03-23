from pydantic import BaseModel


class PaginatedResponse(BaseModel):
    data: list
    has_more_data: bool = False
    page: int = 0
