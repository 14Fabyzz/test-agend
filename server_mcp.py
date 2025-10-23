# server_mcp.py
import asyncio
import os
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import AsyncIterator, List, Optional, Dict, Any
from datetime import datetime

import aiomysql
from pydantic import BaseModel
from mcp.server.fastmcp import FastMCP, Context
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# --- Modelos de Datos para la Droguería ---
class Producto(BaseModel):
    id_codigo: str
    nombre: str
    codigo_barras: Optional[str] = None
    precio_venta: float
    iva_porcentaje: float
    laboratorio_id: int

class InventarioLote(BaseModel):
    id: int
    producto_id_codigo: str
    fecha_vencimiento: Optional[str] = None
    cantidad_disponible: int
    costo_unitario: float
    fecha_ingreso: str
    sucursal_id: int

class Venta(BaseModel):
    id: int
    fecha_venta: str
    cliente_id: int
    usuario_id: int
    monto_total: float
    tipo_pago: str
    sucursal_id: int

class Proveedor(BaseModel):
    id: int
    nombre: str
    nit: str
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None
    estado: str

# --- Contexto y Ciclo de Vida para MySQL ---
@dataclass
class AppContext:
    db_pool: aiomysql.Pool

@asynccontextmanager
async def app_lifespan(server: FastMCP) -> AsyncIterator[AppContext]:
    print("Conectando a la base de datos MySQL de la droguería...")
    
    # Obtener configuraciones desde variables de entorno
    db_host = os.getenv('DB_HOST', 'localhost')
    db_port = int(os.getenv('DB_PORT', '3307'))
    db_user = os.getenv('DB_USER', 'root')
    db_password = os.getenv('DB_PASSWORD', 'fabian')
    db_name = os.getenv('DB_NAME', 'drogueria4')
    
    print(f"📊 Configuración DB: {db_user}@{db_host}:{db_port}/{db_name}")
    
    pool = None
    try:
        pool = await aiomysql.create_pool(
            host=db_host,
            port=db_port,
            user=db_user,
            password=db_password,
            db=db_name,
            minsize=1,
            maxsize=10,
            autocommit=True
        )
        print("✅ Pool de conexiones a MySQL creado.")
        yield AppContext(db_pool=pool)
    except Exception as e:
        print(f"❌ Error conectando a MySQL: {e}")
        print("💡 Asegúrate de que:")
        print("   - MySQL esté ejecutándose")
        print("   - Las credenciales en el archivo .env sean correctas") 
        print("   - La base de datos exista")
        print(f"   - Configuración usada: {db_user}@{db_host}:{db_port}/{db_name}")
        raise
    finally:
        if pool:
            pool.close()
            await pool.wait_closed()
            print("🔌 Pool de conexiones a MySQL cerrado.")

# --- Creación del Servidor MCP ---
mcp = FastMCP("DrogueriaServer", lifespan=app_lifespan)

# --- Herramientas para la Droguería ---
@mcp.tool()
async def buscar_productos(ctx: Context, nombre: Optional[str] = None) -> List[Producto]:
    """
    Busca productos en el inventario de la droguería por nombre.
    """
    pool: aiomysql.Pool = ctx.request_context.lifespan_context.db_pool
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            try:
                if nombre:
                    await cursor.execute(
                        "SELECT * FROM productos WHERE nombre LIKE %s", 
                        (f"%{nombre}%",)
                    )
                else:
                    await cursor.execute("SELECT * FROM productos LIMIT 10")
                
                rows = await cursor.fetchall()
                print(f"📦 Encontrados {len(rows)} productos")
                return [Producto(**row) for row in rows]
            except Exception as e:
                print(f"❌ Error en buscar_productos: {e}")
                return []

@mcp.tool()
async def consultar_inventario(ctx: Context) -> List[InventarioLote]:
    """
    Consulta el inventario completo de productos.
    """
    pool: aiomysql.Pool = ctx.request_context.lifespan_context.db_pool
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            try:
                await cursor.execute("SELECT * FROM inventariolotes LIMIT 10")
                rows = await cursor.fetchall()
                print(f"📊 Encontrados {len(rows)} registros de inventario")
                return [InventarioLote(**row) for row in rows]
            except Exception as e:
                print(f"❌ Error en consultar_inventario: {e}")
                return []

@mcp.tool()
async def obtener_proveedores(ctx: Context) -> List[Proveedor]:
    """
    Obtiene la lista de proveedores de la droguería.
    """
    pool: aiomysql.Pool = ctx.request_context.lifespan_context.db_pool
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            try:
                await cursor.execute("SELECT * FROM proveedores LIMIT 10")
                rows = await cursor.fetchall()
                print(f"🏢 Encontrados {len(rows)} proveedores")
                return [Proveedor(**row) for row in rows]
            except Exception as e:
                print(f"❌ Error en obtener_proveedores: {e}")
                return []

@mcp.tool()
async def consultar_ventas_recientes(ctx: Context) -> List[Venta]:
    """
    Consulta las ventas más recientes.
    """
    pool: aiomysql.Pool = ctx.request_context.lifespan_context.db_pool
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            try:
                await cursor.execute("SELECT * FROM ventas ORDER BY fecha_venta DESC LIMIT 10")
                rows = await cursor.fetchall()
                print(f"💰 Encontradas {len(rows)} ventas recientes")
                return [Venta(**row) for row in rows]
            except Exception as e:
                print(f"❌ Error en consultar_ventas_recientes: {e}")
                return []

@mcp.tool()
async def obtener_laboratorios(ctx: Context) -> List[Dict[str, Any]]:
    """
    Obtiene la lista de laboratorios/fabricantes.
    """
    pool: aiomysql.Pool = ctx.request_context.lifespan_context.db_pool
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            try:
                await cursor.execute("SELECT * FROM laboratorios LIMIT 10")
                rows = await cursor.fetchall()
                print(f"🔬 Encontrados {len(rows)} laboratorios")
                return rows
            except Exception as e:
                print(f"❌ Error en obtener_laboratorios: {e}")
                return []

if __name__ == "__main__":
    print("🚀 Iniciando servidor MCP para Droguería con MySQL...")
    mcp.run(transport="stdio")