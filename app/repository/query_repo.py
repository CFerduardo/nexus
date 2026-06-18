from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

class QueryRepository:
    # Se encarga exclusivamente de ejecutar consultas de negocio en los servidores remotos de forma dinámica.
    @staticmethod
    async def ejecutar_count_remoto(host: str, puerto: int, usuario: str, clave: str, db_nombre: str, esquema_tabla: str) -> dict:
        # Abre una conexión temporal asíncrona a un servidor remoto y ejecuta un COUNT(*) sobre la base de datos y tablas indicadas.
        conn_str = (
            f"mssql+aioodbc://{usuario}:{clave}@{host}:{puerto}/master?"
            f"driver=ODBC+Driver+18+for+SQL+Server&Encrypt=no"
        )
        temp_engine = create_async_engine(conn_str, future=True)
        
        try:
            async with temp_engine.connect() as conn:
                # Construcción segura de la query con formato de tres partes
                query_completa = f"SELECT COUNT(*) FROM [{db_nombre}].{esquema_tabla}"
                result = await conn.execute(text(query_completa))
                count = result.scalar()
                return {"status": "SUCCESS", "count": count}
        except Exception as e:
            # Capturamos el error de red o autenticación de forma limpia
            return {"status": "ERROR", "message": str(e)}
        finally:
            # Destruimos el pool temporal de inmediato para no dejar conexiones colgadas
            await temp_engine.dispose()