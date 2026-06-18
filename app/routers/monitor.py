import asyncio
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.repository.routing_repo import RoutingRepository
from app.repository.query_repo import QueryRepository

router = APIRouter(prefix="/nexus", tags=["Motor de Sincronización Distribución"])

class QueryPayload(BaseModel):
    query_sql: str         
    tipo_operacion: str    # "SELECT", "INSERT", "UPDATE" o "DELETE"
    db_padres: str = "MASTER"
    db_hijos: str = "MASTER"

@router.post("/execute")
async def execute_distributed_query(
    payload: QueryPayload,
    nombre_padre: str = Query(None, description="Nombre del servidor Padre (Opcional)"),
    nombre_hijo: str = Query(None, description="Nombre del servidor Hijo (Opcional)"),
    incluir_padre: bool = Query(True, description="¿Ejecutar en el servidor Padre seleccionado?"),
    incluir_hijos: bool = Query(True, description="¿Ejecutar en los servidores Hijos asociados?"),
    db: AsyncSession = Depends(get_db)
):
    """
    Endpoint Quirúrgico Universal de Nexus.
    Enruta de forma inteligente por nombres y ejecuta cualquier comando SQL en paralelo.
    """
    routing_repo = RoutingRepository(db)
    padres_config = []
    hijos_config = []
    
    try:
        # 1. Buscar configuración de Padres (Si está encendido el flag)
        if incluir_padre:
            padres_config = await routing_repo.obtener_servidores_padres(nombre_padre)
            
        # 2. Buscar configuración de Hijos (Si está encendido el flag y no se forzó un hijo único)
        if incluir_hijos and not nombre_hijo:
            hijos_config = await routing_repo.obtener_servidores_hijos(nombre_padre, None)
        elif nombre_hijo:
            # Si el usuario pide un hijo específico, ignoramos las banderas masivas y vamos solo por él
            hijos_config = await routing_repo.obtener_servidores_hijos(nombre_padre, nombre_hijo)
            padres_config = [] # Forzamos seguridad: hijo único no toca al padre
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error mapeando infraestructura: {str(e)}")

    # 3. Generar el lote de tareas asíncronas concurrentes
    tareas = []
    meta_servidores = [] 

    for p in padres_config:
        meta_servidores.append({"tipo": "PADRE", "nombre": p.nombre})
        tareas.append(
            QueryRepository.ejecutar_query_remota(
                p.host, p.puerto, p.usr, p.pwd, payload.db_padres, payload.query_sql, payload.tipo_operacion
            )
        )

    for h in hijos_config:
        meta_servidores.append({"tipo": "HIJO", "nombre": h.nombre})
        tareas.append(
            QueryRepository.ejecutar_query_remota(
                h.host, h.puerto, h.usr, h.pwd, payload.db_hijos, payload.query_sql, payload.tipo_operacion
            )
        )

    if not tareas:
        return {"message": "No se encontraron servidores activos con los filtros aplicados."}

    # 4. DISPARO CONCURRENTE
    resultados_raw = await asyncio.gather(*tareas)

    # 5. Consolidamos la respuesta estructurada
    padres_procesados = []
    hijos_procesados = []

    for meta, res in zip(meta_servidores, resultados_raw):
        item = {"nombre": meta["nombre"], "resultado": res}
        if meta["tipo"] == "PADRE":
            padres_procesados.append(item)
        else:
            hijos_processed = item
            hijos_procesados.append(hijos_processed)

    return {
        "tipo_operacion_ejecutada": payload.tipo_operacion.upper(),
        "servidores_padres": padres_procesados,
        "servidores_hijos": hijos_procesados
    }