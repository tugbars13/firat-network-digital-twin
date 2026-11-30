"""API şemaları (DTO): istek gövdelerinin biçimi. pydantic doğrular; yanlış türde alan 422 döner."""
from pydantic import BaseModel, Field


class Senaryo(BaseModel):
    """Arıza senaryosu: bozulan cihazların ve kopan bağlantıların kodları."""
    arizali_cihazlar: list[str] = Field(default_factory=list, examples=[["TEK-DS01"]])
    kopan_baglantilar: list[str] = Field(default_factory=list, examples=[["L0047"]])
