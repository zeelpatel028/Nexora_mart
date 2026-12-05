from typing import Dict, List, Optional, Any
from pydantic import BaseModel


class GroceryBackupResponse(BaseModel):
    id: int
    store_id: int
    file_url: str
    size: int
    created_at: str

    class Config:
        from_attributes = True


class RestoreBackupRequest(BaseModel):
    backup_data: Dict[str, Any]


class CsvExportRequest(BaseModel):
    sections: Optional[List[str]] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class CsvRestoreRequest(BaseModel):
    files: Dict[str, str]
