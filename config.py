# Paso 1: Traer os y dotenv.
import os
from dotenv import load_dotenv

# Paso 2: Ejecutar la función para cargar el entorno.
load_dotenv()

# Paso 3: API_KEY = obtener_variable("API_KEY")
API_KEY = os.getenv("API_KEY")