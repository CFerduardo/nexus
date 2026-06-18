from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

class RoutingRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def obtener_servidores_padres(self, nombre_padre: str = None) -> list:
        # Trae los servidores padres activos. Si se especifica nombre_padre, filtra quirúrgicamente solo por ese nombre.
        sql = """
            SELECT id, nombre, host, puerto,
                   CONVERT(NVARCHAR(100), DecryptByCert(Cert_Id('CertNexusConexiones'), usuario_enc)) AS usr,
                   CONVERT(NVARCHAR(100), DecryptByCert(Cert_Id('CertNexusConexiones'), clave_enc)) AS pwd
            FROM nx.Servidores_Padres
            WHERE activo = 1
        """
        if nombre_padre:
            sql += " AND nombre = :nombre_padre"
        
        result = await self.db.execute(text(sql), {"nombre_padre": nombre_padre} if nombre_padre else {})
        return result.fetchall()

    async def obtener_servidores_hijos(self, nombre_padre: str = None, nombre_hijo: str = None) -> list:
        """
        Trae los servidores hijos activos.
        - Si solo viene nombre_padre: trae todos los hijos de ese padre.
        - Si vienen ambos: trae un hijo específico validando que pertenezca a ese padre.
        - Si no viene ninguno: trae absolutamente todos los hijos del sistema.
        """
        sql = """
            SELECT h.padre_id, h.nombre, h.host, h.puerto,
                   CONVERT(NVARCHAR(100), DecryptByCert(Cert_Id('CertNexusConexiones'), h.usuario_enc)) AS usr,
                   CONVERT(NVARCHAR(100), DecryptByCert(Cert_Id('CertNexusConexiones'), h.clave_enc)) AS pwd
            FROM nx.Servidores_Hijos h
            INNER JOIN nx.Servidores_Padres p ON h.padre_id = p.id
            WHERE h.activo = 1 AND p.activo = 1
        """
        params = {}
        if nombre_padre:
            sql += " AND p.nombre = :nombre_padre"
            params["nombre_padre"] = nombre_padre
            
        if nombre_hijo:
            sql += " AND h.nombre = :nombre_hijo"
            params["nombre_hijo"] = nombre_hijo

        result = await self.db.execute(text(sql), params)
        return result.fetchall()