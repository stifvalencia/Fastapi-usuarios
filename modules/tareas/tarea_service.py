from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from modules.tareas.tarea_schema import TareaCreate
from core.logger import logger

class TareaService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_all_tareas(self) -> list[dict]:
        logger.info("SQL Nativo: Consultando todas las tareas.")
        query = text("""
            SELECT t.id, t.nombre_tarea, t.descripcion, t.fecha_vencimiento, t.estado, t.responsable_id, u.username as usuario_responsable
            FROM tarea t
            LEFT JOIN users u ON t.responsable_id = u.id
            ORDER BY t.id ASC;""")
        result = await self.db.execute(query)
        return [dict(row) for row in result.mappings().all()]
    
    async def get_tarea_by_name(self, nombre: str) -> list[dict]:
        logger.info(f"SQL Nativo: Consultando tareas por nombre {nombre}")
        query = text("""
            SELECT t.id, t.nombre_tarea, t.descripcion, t.fecha_vencimiento, t.estado, t.responsable_id, u.username as usuario_responsable
            FROM tarea t
            LEFT JOIN users u ON t.responsable_id = u.id
            WHERE t.nombre_tarea ILIKE :nombre
            ORDER BY t.id ASC;""")
        result = await self.db.execute(query, {"nombre": f"%{nombre}%"})
        return [dict(row) for row in result.mappings().all()]
    
    async def get_tarea_by_id(self, tarea_id: int) -> dict:
        logger.info(f"SQL Nativo: Consultando tarea por ID {tarea_id}")
        query = text("""
            SELECT t.id, t.nombre_tarea, t.descripcion, t.fecha_vencimiento, t.estado, t.responsable_id, u.username as usuario_responsable
            FROM tarea t
            LEFT JOIN users u ON t.responsable_id = u.id
            WHERE t.id = :id;""")
        result = await self.db.execute(query, {"id": tarea_id})
        tarea = result.mappings().first()
        if not tarea:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tarea no encontrada"
            )

        return dict(tarea)

    async def create_tarea(self, tarea_data: TareaCreate) -> dict:
        logger.info(f"SQL Nativo: Insertando tarea {tarea_data.nombre_tarea}")

        check = await self.db.execute(
            text("SELECT id FROM tarea WHERE nombre_tarea = :nombre_tarea"),
            {"nombre_tarea": tarea_data.nombre_tarea}
        )

        if check.first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La tarea ya existe"
            )

        query = text("""
            INSERT INTO tarea (nombre_tarea, descripcion, fecha_vencimiento, estado, responsable_id)
            VALUES (:nombre_tarea, :descripcion, :fecha_vencimiento, :estado, :responsable_id)
            RETURNING id, nombre_tarea, descripcion, fecha_vencimiento, estado, responsable_id;
        """)

        try:
            result = await self.db.execute(
                query,
                {
                    "nombre_tarea": tarea_data.nombre_tarea,
                    "descripcion": tarea_data.descripcion,
                    "fecha_vencimiento": tarea_data.fecha_vencimiento,
                    "estado": tarea_data.estado,
                    "responsable_id": tarea_data.responsable_id
                }
            )

            await self.db.commit()
            
            tarea_creada = dict(result.mappings().first())
            user_query = text("SELECT username FROM users WHERE id = :id")
            user_result = await self.db.execute(user_query, {"id": tarea_data.responsable_id})
            user_row = user_result.mappings().first()
            if user_row:
                tarea_creada["usuario_responsable"] = user_row["username"]

            return tarea_creada

        except Exception as e:
            await self.db.rollback()

            logger.error(f"Error al insertar tarea: {str(e)}")

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error interno del servidor"
            )

    async def delete_tarea(self, tarea_id: int) -> None:
        logger.info(f"SQL Nativo: Eliminando tarea con ID {tarea_id}")
        check = await self.db.execute(
            text("SELECT id FROM tarea WHERE id = :id"),
            {"id": tarea_id}
        )
        if not check.first():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tarea no encontrada"
            )
        try:
            await self.db.execute(
                text("DELETE FROM tarea WHERE id = :id"),
                {"id": tarea_id}
            )
            await self.db.commit()

        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error al eliminar tarea: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error interno del servidor"
            )