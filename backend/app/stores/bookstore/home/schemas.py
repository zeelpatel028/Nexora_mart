from pydantic import BaseModel


class ModuleStatusResponse(BaseModel):
    success: bool = True
    store_type: str
