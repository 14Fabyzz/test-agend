# api.py - API REST COMPLETA para Droguería
from flask import Flask, request, jsonify
from flask_cors import CORS
import asyncio
import google.generativeai as genai
import os
from dotenv import load_dotenv
from services import (
    buscar_productos, consultar_inventario, obtener_proveedores,
    consultar_ventas_recientes, obtener_laboratorios, productos_proximo_vencimiento,
    obtener_usuarios, obtener_sucursales
)
from database import db

load_dotenv()

app = Flask(__name__)
CORS(app)

# Configurar Gemini
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')
if GOOGLE_API_KEY and GOOGLE_API_KEY.startswith('AIza'):
    genai.configure(api_key=GOOGLE_API_KEY)
    model = genai.GenerativeModel('gemini-2.0-flash')
    GEMINI_AVAILABLE = True
    print("✅ Gemini configurado correctamente")
else:
    GEMINI_AVAILABLE = False
    print("❌ Gemini no configurado")

def analizar_consulta_con_gemini(consulta):
    """Analiza la consulta usando Gemini para determinar la acción - ACTUALIZADO"""
    if not GEMINI_AVAILABLE:
        return None
        
    try:
        prompt = f"""
        Eres un asistente para una droguería. El usuario pregunta: "{consulta}"
        
        Responde con EXACTAMENTE UNA de estas opciones:
        
        - "buscar_productos" (si pregunta por productos, medicamentos, buscar algo)
        - "consultar_inventario" (si pregunta por stock, inventario, existencia)
        - "obtener_proveedores" (si pregunta por proveedores, suplidores)
        - "consultar_ventas" (si pregunta por ventas, facturas)
        - "obtener_laboratorios" (si pregunta por laboratorios, fabricantes)
        - "productos_vencimiento" (si pregunta por vencimientos, caducidad)
        - "obtener_usuarios" (si pregunta por usuarios, empleados, vendedores)
        - "obtener_sucursales" (si pregunta por sucursales, tiendas, locales)
        
        Si la consulta menciona un producto específico como "acetaminofen", "ibuprofeno", etc., 
        responde: "buscar_productos:nombre_del_producto"
        
        Ejemplos:
        - "mostrar productos" → "buscar_productos"
        - "buscar acetaminofen" → "buscar_productos:acetaminofen" 
        - "ver inventario" → "consultar_inventario"
        - "lista de proveedores" → "obtener_proveedores"
        - "ventas recientes" → "consultar_ventas"
        - "laboratorios" → "obtener_laboratorios"
        - "productos que vencen" → "productos_vencimiento"
        - "usuarios del sistema" → "obtener_usuarios"
        - "sucursales disponibles" → "obtener_sucursales"
        
        Responde SOLO con la opción correspondiente, nada más.
        """
        
        response = model.generate_content(prompt)
        result = response.text.strip().lower()
        print(f"🤖 Gemini respondió: '{result}'")
        
        return result
        
    except Exception as e:
        print(f"❌ Error con Gemini: {e}")
        return None

def analizar_consulta_simple(consulta):
    """Análisis simple como fallback - ACTUALIZADO"""
    consulta = consulta.lower().strip()
    
    # Búsquedas de productos
    if any(palabra in consulta for palabra in ['producto', 'medicamento', 'medicina', 'fármaco', 'buscar', 'ver', 'mostrar']):
        if 'acetaminofen' in consulta or 'paracetamol' in consulta:
            return {'accion': 'buscar_productos', 'args': {'nombre': 'acetaminofen'}}
        elif 'ibuprofeno' in consulta:
            return {'accion': 'buscar_productos', 'args': {'nombre': 'ibuprofeno'}}
        elif 'omeprazol' in consulta:
            return {'accion': 'buscar_productos', 'args': {'nombre': 'omeprazol'}}
        else:
            return {'accion': 'buscar_productos', 'args': {}}
    
    # Otras herramientas
    elif any(palabra in consulta for palabra in ['inventario', 'stock', 'existencia', 'cantidad']):
        return {'accion': 'consultar_inventario', 'args': {}}
    elif any(palabra in consulta for palabra in ['proveedor', 'proveedores', 'suplidor']):
        return {'accion': 'obtener_proveedores', 'args': {}}
    elif any(palabra in consulta for palabra in ['venta', 'ventas', 'vendido', 'factura']):
        return {'accion': 'consultar_ventas', 'args': {}}
    elif any(palabra in consulta for palabra in ['laboratorio', 'laboratorios', 'fabricante']):
        return {'accion': 'obtener_laboratorios', 'args': {}}
    elif any(palabra in consulta for palabra in ['vencimiento', 'vencer', 'caducidad', 'caduca']):
        return {'accion': 'productos_vencimiento', 'args': {'dias': 30}}
    elif any(palabra in consulta for palabra in ['usuario', 'usuarios', 'empleado', 'vendedor']):
        return {'accion': 'obtener_usuarios', 'args': {}}
    elif any(palabra in consulta for palabra in ['sucursal', 'sucursales', 'tienda', 'local']):
        return {'accion': 'obtener_sucursales', 'args': {}}
    else:
        return {'accion': 'buscar_productos', 'args': {}}

def parsear_respuesta_gemini(respuesta):
    """Parsea la respuesta de Gemini"""
    if not respuesta:
        return None
        
    if ':' in respuesta:
        accion, valor = respuesta.split(':', 1)
        return {'accion': accion.strip(), 'args': {'nombre': valor.strip()}}
    else:
        return {'accion': respuesta.strip(), 'args': {}}

@app.route("/query", methods=["POST"]) 
async def procesar_consulta():
    """Endpoint principal para consultas"""
    try:
        datos = request.get_json()
        if not datos or "consulta" not in datos:
            return jsonify({"error": "Se requiere 'consulta' en el JSON"}), 400
        
        consulta = datos.get("consulta")
        print(f"📨 Consulta recibida: '{consulta}'")
        
        # Analizar consulta con Gemini o fallback
        gemini_response = None
        accion_info = None
        motor_usado = "simple"
        
        if GEMINI_AVAILABLE:
            print("🔄 Analizando con Gemini...")
            gemini_response = analizar_consulta_con_gemini(consulta)
            
            if gemini_response:
                accion_info = parsear_respuesta_gemini(gemini_response)
                if accion_info:
                    motor_usado = "gemini"
                    print(f"🎯 Gemini seleccionó: {accion_info}")
        
        # Si Gemini no funcionó, usar análisis simple
        if not accion_info:
            print("🔧 Usando análisis simple...")
            accion_info = analizar_consulta_simple(consulta)
            motor_usado = "simple"
        
        # Ejecutar la acción correspondiente
        accion = accion_info['accion']
        args = accion_info['args']
        
        print(f"🛠️ Ejecutando: {accion} con args: {args}")
        
        resultado = {}
        if accion == "buscar_productos":
            nombre = args.get('nombre')
            resultado = await buscar_productos(nombre)
        elif accion == "consultar_inventario":
            resultado = await consultar_inventario()
        elif accion == "obtener_proveedores":
            resultado = await obtener_proveedores()
        elif accion == "consultar_ventas":
            resultado = await consultar_ventas_recientes()
        elif accion == "obtener_laboratorios":
            resultado = await obtener_laboratorios()
        elif accion == "productos_vencimiento":
            dias = args.get('dias', 30)
            resultado = await productos_proximo_vencimiento(dias)
        elif accion == "obtener_usuarios":  # ← NUEVO
            resultado = await obtener_usuarios()
        elif accion == "obtener_sucursales":  # ← NUEVO
            resultado = await obtener_sucursales()
        else:
            resultado = {"error": f"Acción no reconocida: {accion}"}
        
        return jsonify({
            "accion": accion,
            "argumentos": args,
            "motor": motor_usado,
            "gemini_activo": GEMINI_AVAILABLE,
            "consulta_original": consulta,
            "gemini_respuesta": gemini_response,
            "resultado": resultado,
            "total_resultados": len(resultado) if isinstance(resultado, list) else 1
        })
            
    except Exception as e:
        print(f"❌ Error en /query: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/health", methods=["GET"])
def health_check():
    """Endpoint de salud"""
    return jsonify({
        "status": "ok", 
        "service": "Drogueria API REST",
        "database": "drogueria4",
        "gemini": "activo" if GEMINI_AVAILABLE else "inactivo"
    })

@app.route("/tools", methods=["GET"])
def listar_herramientas():
    """Lista de herramientas disponibles"""
    return jsonify({
        "herramientas": [
            {
                "nombre": "buscar_productos",
                "descripcion": "Buscar productos por nombre",
                "ejemplo": {"consulta": "buscar acetaminofen"}
            },
            {
                "nombre": "consultar_inventario", 
                "descripcion": "Consultar stock e inventario",
                "ejemplo": {"consulta": "ver inventario"}
            },
            {
                "nombre": "obtener_proveedores",
                "descripcion": "Lista de proveedores",
                "ejemplo": {"consulta": "proveedores activos"}
            },
            {
                "nombre": "consultar_ventas",
                "descripcion": "Ventas recientes", 
                "ejemplo": {"consulta": "ventas del día"}
            },
            {
                "nombre": "obtener_laboratorios",
                "descripcion": "Laboratorios fabricantes",
                "ejemplo": {"consulta": "lista de laboratorios"}
            },
            {
                "nombre": "productos_vencimiento",
                "descripcion": "Productos próximos a vencer",
                "ejemplo": {"consulta": "productos que vencen pronto"}
            }
        ]
    })

@app.route("/test-gemini", methods=["POST"])
def test_gemini():
    """Endpoint para probar Gemini directamente"""
    if not GEMINI_AVAILABLE:
        return jsonify({"error": "Gemini no configurado"}), 400
    
    datos = request.get_json()
    consulta = datos.get("consulta", "hola")
    
    try:
        respuesta = analizar_consulta_con_gemini(consulta)
        return jsonify({
            "status": "success",
            "consulta": consulta,
            "respuesta_gemini": respuesta
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    print("🌐 INICIANDO API REST PARA DROGUERÍA")
    print("📊 Base de datos: drogueria4")
    print("🤖 Gemini:", "✅ ACTIVO" if GEMINI_AVAILABLE else "❌ INACTIVO")
    print("🔗 URL: http://127.0.0.1:5000")
    print("📚 Endpoints disponibles:")
    print("   POST /query     - Procesar consultas naturales")
    print("   GET  /health    - Estado del servicio")
    print("   GET  /tools     - Herramientas disponibles")
    print("   POST /test-gemini - Probar Gemini directamente")
    
    app.run(debug=True, port=5000, host='0.0.0.0')