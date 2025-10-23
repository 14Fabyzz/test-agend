# services.py - VERSIÓN COMPLETAMENTE CORREGIDA
import aiomysql
from database import db
from typing import List, Dict, Any

async def buscar_productos(nombre: str = None) -> List[Dict[str, Any]]:
    """Buscar productos en la base de datos"""
    try:
        pool = await db.connect()
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                if nombre:
                    search_term = f"%{nombre}%"
                    await cursor.execute(
                        "SELECT * FROM productos WHERE nombre LIKE %s", 
                        (search_term,)
                    )
                else:
                    await cursor.execute("SELECT * FROM productos LIMIT 10")
                
                rows = await cursor.fetchall()
                print(f"🔍 BÚSQUEDA: '{nombre}' → {len(rows)} resultados")
                
                # Debug: mostrar algunos resultados
                if rows:
                    for i, row in enumerate(rows[:3]):
                        print(f"   Producto {i+1}: {row.get('nombre', 'Sin nombre')} - {row.get('id_codigo', 'Sin código')}")
                
                return rows
    except Exception as e:
        print(f"❌ Error en buscar_productos: {e}")
        return []  # Retornar lista vacía no es ideal

async def consultar_inventario() -> List[Dict[str, Any]]:
    """Consultar el inventario"""
    try:
        pool = await db.connect()
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                await cursor.execute("""
                    SELECT il.*, p.nombre as producto_nombre 
                    FROM inventariolotes il 
                    LEFT JOIN productos p ON il.producto_id_codigo = p.id_codigo 
                    LIMIT 10
                """)
                rows = await cursor.fetchall()
                print(f"📊 INVENTARIO: {len(rows)} registros")
                
                # Debug: mostrar algunos resultados
                if rows:
                    for i, row in enumerate(rows[:3]):
                        print(f"   Lote {i+1}: {row.get('producto_nombre', 'Sin nombre')} - Cantidad: {row.get('cantidad_disponible', 0)}")
                
                return rows
    except Exception as e:
        print(f"❌ Error en consultar_inventario: {e}")
        return []

async def obtener_proveedores() -> List[Dict[str, Any]]:
    """Obtener lista de proveedores - CORREGIDO: provedores"""
    try:
        pool = await db.connect()
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                await cursor.execute("SELECT * FROM provedores LIMIT 10")  # ← CORREGIDO
                rows = await cursor.fetchall()
                print(f"🏢 PROVEEDORES: {len(rows)} registros")
                
                # Debug: mostrar algunos resultados
                if rows:
                    for i, row in enumerate(rows[:3]):
                        print(f"   Proveedor {i+1}: {row.get('nombre', 'Sin nombre')}")
                
                return rows
    except Exception as e:
        print(f"❌ Error en obtener_proveedores: {e}")
        return []

async def consultar_ventas_recientes() -> List[Dict[str, Any]]:
    """Consultar ventas recientes"""
    try:
        pool = await db.connect()
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                await cursor.execute("""
                    SELECT v.*, 
                           (SELECT COUNT(*) FROM detalleventa dv WHERE dv.venta_id = v.id) as items_venta
                    FROM ventas v 
                    ORDER BY v.fecha_venta DESC 
                    LIMIT 10
                """)
                rows = await cursor.fetchall()
                print(f"💰 VENTAS: {len(rows)} registros")
                
                # Debug: mostrar algunos resultados
                if rows:
                    for i, row in enumerate(rows[:3]):
                        print(f"   Venta {i+1}: ${row.get('monto_total', 0)} - {row.get('fecha_venta', 'Sin fecha')}")
                
                return rows
    except Exception as e:
        print(f"❌ Error en consultar_ventas_recientes: {e}")
        return []

async def obtener_laboratorios() -> List[Dict[str, Any]]:
    """Obtener lista de laboratorios"""
    try:
        pool = await db.connect()
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                await cursor.execute("SELECT * FROM laboratorios LIMIT 10")
                rows = await cursor.fetchall()
                print(f"🔬 LABORATORIOS: {len(rows)} registros")
                
                # Debug: mostrar algunos resultados
                if rows:
                    for i, row in enumerate(rows[:3]):
                        print(f"   Laboratorio {i+1}: {row.get('nombre', 'Sin nombre')}")
                
                return rows
    except Exception as e:
        print(f"❌ Error en obtener_laboratorios: {e}")
        return []

async def productos_proximo_vencimiento(dias: int = 30) -> List[Dict[str, Any]]:
    """Productos próximos a vencer"""
    try:
        pool = await db.connect()
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                await cursor.execute("""
                    SELECT il.*, p.nombre as producto_nombre,
                           DATEDIFF(il.fecha_vencimiento, CURDATE()) as dias_para_vencer
                    FROM inventariolotes il 
                    LEFT JOIN productos p ON il.producto_id_codigo = p.id_codigo
                    WHERE il.fecha_vencimiento BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL %s DAY)
                    ORDER BY il.fecha_vencimiento ASC
                """, (dias,))
                rows = await cursor.fetchall()
                print(f"⚠️  VENCIMIENTOS: {len(rows)} productos en {dias} días")
                
                # Debug: mostrar algunos resultados
                if rows:
                    for i, row in enumerate(rows[:3]):
                        print(f"   Vence pronto: {row.get('producto_nombre', 'Sin nombre')} - {row.get('dias_para_vencer', 0)} días")
                
                return rows
    except Exception as e:
        print(f"❌ Error en productos_proximo_vencimiento: {e}")
        return []

async def obtener_usuarios() -> List[Dict[str, Any]]:
    """Obtener lista de usuarios"""
    try:
        pool = await db.connect()
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                await cursor.execute("SELECT id, nombre_completo, cedula, login, estado FROM usuarios LIMIT 10")
                rows = await cursor.fetchall()
                print(f"👥 USUARIOS: {len(rows)} registros")
                
                # Debug: mostrar algunos resultados
                if rows:
                    for i, row in enumerate(rows[:3]):
                        print(f"   Usuario {i+1}: {row.get('nombre_completo', 'Sin nombre')}")
                
                return rows
    except Exception as e:
        print(f"❌ Error en obtener_usuarios: {e}")
        return []

async def obtener_sucursales() -> List[Dict[str, Any]]:
    """Obtener lista de sucursales"""
    try:
        pool = await db.connect()
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                await cursor.execute("SELECT * FROM sucursales LIMIT 10")
                rows = await cursor.fetchall()
                print(f"🏪 SUCURSALES: {len(rows)} registros")
                
                # Debug: mostrar algunos resultados
                if rows:
                    for i, row in enumerate(rows[:3]):
                        print(f"   Sucursal {i+1}: {row.get('nombre', 'Sin nombre')}")
                
                return rows
    except Exception as e:
        print(f"❌ Error en obtener_sucursales: {e}")
        return []