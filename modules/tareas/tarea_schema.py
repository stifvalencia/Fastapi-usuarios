from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import date

class TareaBase(BaseModel):
    nombre_tarea: str = Field(..., min_length=3, max_length=50, description="Nombre de la tarea")
    descripcion: Optional[str] = Field(None, max_length=150)

class TareaCreate(TareaBase):
    fecha_vencimiento: date = Field(..., description="Fecha de vencimiento de la tarea")
    estado: str = Field(..., description="Estado de la tarea", pattern="^(En progreso|Finalizada|Pendiente|Eliminada)$")
    responsable_id: int = Field(..., gt=0, description="ID del responsable de la tarea")

class TareaResponse(TareaBase):
    id: int
    fecha_vencimiento: date
    estado: str
    responsable_id: int
    usuario_responsable: Optional[str] = Field(None, description="Nombre de usuario del responsable")

    model_config = ConfigDict(from_attributes=True)
