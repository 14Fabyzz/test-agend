# client_mcp.py
import asyncio
import sys
import os
from dotenv import load_dotenv

load_dotenv()

from mirascope import llm, BaseTool
from pydantic import Field
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# --- Herramientas para Droguería ---
class BuscarProductos(BaseTool):
    """Utiliza esta herramienta para buscar productos en la droguería por nombre."""
    nombre: str = Field(None, description="Nombre del producto a buscar")
    
    def call(self) -> str:
        return f"Buscando producto: {self.nombre}"

class ConsultarInventario(BaseTool):
    """Utiliza esta herramienta para consultar el inventario de productos."""
    def call(self) -> str:
        return "Consultando inventario completo"

class ObtenerProveedores(BaseTool):
    """Utiliza esta herramienta para obtener la lista de proveedores."""
    def call(self) -> str:
        return "Obteniendo lista de proveedores"

class ObtenerLaboratorios(BaseTool):
    """Utiliza esta herramienta para obtener la lista de laboratorios/fabricantes."""
    def call(self) -> str:
        return "Obteniendo lista de laboratorios"

class ConsultarVentas(BaseTool):
    """Utiliza esta herramienta para consultar ventas recientes."""
    def call(self) -> str:
        return "Consultando ventas recientes"

# --- Mapeo de Herramientas ---
TOOL_NAME_MAP = {
    "BuscarProductos": "buscar_productos",
    "ConsultarInventario": "consultar_inventario", 
    "ObtenerProveedores": "obtener_proveedores",
    "ObtenerLaboratorios": "obtener_laboratorios",
    "ConsultarVentas": "consultar_ventas_recientes"
}

# --- Función de llamada al LLM CORREGIDA ---
@llm.call(
    "google",
    model="gemini-2.0-flash",  # ✅ Modelo corregido
    tools=[BuscarProductos, ConsultarInventario, ObtenerProveedores, ObtenerLaboratorios, ConsultarVentas],
)
def get_user_intent(query: str):
    """
    Eres un asistente especializado para una droguería!
    Analiza la petición del usuario y selecciona EXACTAMENTE UNA herramienta.
    
    HERRAMIENTAS DISPONIBLES:
    - BuscarProductos: Para buscar productos por nombre (ej: "acetaminofen")
    - ConsultarInventario: Para consultar stock/inventario
    - ObtenerProveedores: Para lista de proveedores
    - ObtenerLaboratorios: Para laboratorios/fabricantes  
    - ConsultarVentas: Para ventas recientes
    
    EJEMPLOS:
    - "mostrar productos" → BuscarProductos()
    - "buscar acetaminofen" → BuscarProductos(nombre="acetaminofen")
    - "ver inventario" → ConsultarInventario()
    - "lista de proveedores" → ObtenerProveedores()
    - "laboratorios" → ObtenerLaboratorios()
    - "ventas recientes" → ConsultarVentas()
    
    Responde SOLO con la herramienta seleccionada.
    """
    return query

# --- Lógica Principal del Cliente ---
async def main(prompt):
    server_params = StdioServerParameters(
        command=sys.executable, 
        args=["server_mcp.py"]
    )

    print("🔗 Conectando al servidor MCP...")
    
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                print("⏳ Inicializando sesión...")
                await session.initialize()
                print("✅ Sesión MCP inicializada correctamente")
                
                # Obtener herramientas disponibles
                list_result = await session.list_tools()
                print(f"🛠️ Herramientas disponibles: {[tool.name for tool in list_result.tools]}")
                
                # Procesar consulta con Gemini
                response = get_user_intent(prompt)
                print(f"🤖 Respuesta Gemini: {response}")
                
                if hasattr(response, 'tool') and response.tool:
                    tool_call_info = response.tool.tool_call
                    tool_name = tool_call_info.name
                    tool_args = tool_call_info.args

                    tool_name_on_server = TOOL_NAME_MAP.get(tool_name)
                    
                    if not tool_name_on_server:
                        return f"Error: Herramienta desconocida: {tool_name}"

                    print(f"🛠️ LLM decidió llamar a '{tool_name_on_server}' con args: {tool_args}")
                    
                    # Llamar herramienta en el servidor
                    result = await session.call_tool(tool_name_on_server, arguments=tool_args)
                    print(f"📊 Resultado del servidor: {result}")

                    if result.isError:
                        return f"Error del servidor: {result.content}"
                    elif hasattr(result, 'structuredContent') and result.structuredContent:
                        structured_result = result.structuredContent
                        return {
                            "herramienta_usada": tool_name_on_server,
                            "argumentos": tool_args,
                            "cantidad_resultados": len(structured_result) if isinstance(structured_result, list) else 1,
                            "datos": structured_result
                        }
                    else:
                        return {
                            "herramienta_usada": tool_name_on_server,
                            "argumentos": tool_args,
                            "resultado": result.content if hasattr(result, 'content') else str(result)
                        }
                else:
                    return f"Gemini no seleccionó herramienta. Respuesta: {response.content}"
                    
    except Exception as e:
        return f"❌ Error de conexión: {e}. Asegúrate de que el servidor MCP esté ejecutándose."

# --- Modo Interactivo ---
async def run_interactive():
    print("🧪 Cliente Droguería MCP - Modo Interactivo")
    print("Escribe 'salir' para terminar")
    print("-" * 50)
    
    while True:
        try:
            consulta = input("\n👤 Tu consulta: ").strip()
            if consulta.lower() in ['salir', 'exit', 'quit']:
                print("👋 ¡Hasta luego!")
                break
            if consulta:
                print("⏳ Procesando consulta...")
                resultado = await main(consulta)
                print(f"\n🤖 RESPUESTA:")
                print(f"   {resultado}")
            else:
                print("⚠️  Por favor, escribe una consulta")
                
        except KeyboardInterrupt:
            print("\n👋 Sesión terminada por el usuario")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    # Verificar API Key de Google
    GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')
    if not GOOGLE_API_KEY or GOOGLE_API_KEY.startswith('tu_api_key'):
        print("❌ ERROR: Configura GOOGLE_API_KEY en el archivo .env")
        print("💡 Ejemplo: GOOGLE_API_KEY=AIzaSyA8-QBXfGB02s899LVA28mHfcxPxXcXLD4")
    else:
        print(f"✅ Google API Key configurada: {GOOGLE_API_KEY[:10]}...")
        asyncio.run(run_interactive())