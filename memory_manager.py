import os
import json
import urllib.request
import urllib.error
import ssl
import threading
import time
import re
from dotenv import load_dotenv
import database

# Load environment
env_path = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path=env_path)
API_KEY = os.getenv("API_KEY")
API_KEYS = [item.strip() for item in os.getenv("API_KEYS", "").split(",") if item.strip()]
if API_KEY and API_KEY not in API_KEYS:
    API_KEYS.insert(0, API_KEY)


def get_api_keys():
    keys = [item.strip() for item in API_KEYS if item and item.strip()]
    if not keys and API_KEY:
        keys = [API_KEY.strip()]
    return keys

# Load characters
characters_path = os.path.join(os.path.dirname(__file__), "characters.json")
with open(characters_path, "r", encoding="utf-8") as f:
    CHARACTERS_LIST = json.load(f)

CHARACTERS_MAP = {c["id"]: c for c in CHARACTERS_LIST}
MEMORY_EXTRACTION_COOLDOWN_SECONDS = 45
MEMORY_EXTRACTION_LAST_RUN = {}
QUOTA_EXHAUSTED = False
QUOTA_EXHAUSTED_UNTIL = 0
QUOTA_COOLDOWN_SECONDS = 120
GEMINI_MODEL_CANDIDATES = [
    "gemini-3.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
]


def is_quota_exhausted():
    global QUOTA_EXHAUSTED, QUOTA_EXHAUSTED_UNTIL

    if QUOTA_EXHAUSTED and time.time() >= QUOTA_EXHAUSTED_UNTIL:
        QUOTA_EXHAUSTED = False
        QUOTA_EXHAUSTED_UNTIL = 0

    return QUOTA_EXHAUSTED


def should_run_memory_extraction(character_id):
    now = time.time()
    last_run = MEMORY_EXTRACTION_LAST_RUN.get(character_id, 0)
    elapsed = now - last_run
    if elapsed < MEMORY_EXTRACTION_COOLDOWN_SECONDS:
        print(f"[memory] Skip extraction for {character_id}: cooldown active ({int(MEMORY_EXTRACTION_COOLDOWN_SECONDS - elapsed)}s left)")
        return False
    MEMORY_EXTRACTION_LAST_RUN[character_id] = now
    print(f"[memory] Starting extraction for {character_id} (last run: {int(elapsed)}s ago)")
    return True

def get_gemini_response(system_prompt, contents, max_tokens=900, temperature=0.7):
    global QUOTA_EXHAUSTED, QUOTA_EXHAUSTED_UNTIL

    if is_quota_exhausted():
        print("[quota] Skipping Gemini request because the free quota is temporarily exhausted.")
        return "La IA del reino está temporalmente fuera de servicio por límite de cuota. Te respondo de forma local por ahora."

    api_keys = get_api_keys()
    if not api_keys:
        return "La IA del reino está temporalmente sin clave de acceso. Responderé con modo local por ahora."

    fallback_message = "La IA del reino está temporalmente fuera de servicio por límite de cuota. Te respondo de forma local por ahora."

    for key_index, api_key in enumerate(api_keys):
        for model_index, model_name in enumerate(GEMINI_MODEL_CANDIDATES):
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key.strip()}"

            payload = {
                "systemInstruction": {
                    "parts": [{"text": system_prompt}]
                },
                "contents": contents,
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max_tokens
                }
            }

            headers = {"Content-Type": "application/json"}
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST"
            )

            try:
                context = ssl.create_default_context()
                with urllib.request.urlopen(req, context=context, timeout=20) as response:
                    res = json.load(response)
                    text = res["candidates"][0]["content"]["parts"][0]["text"]
                    return text.strip()
            except urllib.error.HTTPError as e:
                try:
                    err_body = e.read().decode("utf-8")
                    print(f"Gemini API HTTPError {e.code} for model {model_name} with key #{key_index + 1}: {err_body}")
                    quota_hit = e.code == 429 or "RESOURCE_EXHAUSTED" in err_body or "quota" in err_body.lower()
                    model_unavailable = e.code in (404, 500, 503) or "not found" in err_body.lower() or "unavailable" in err_body.lower()
                    should_retry = quota_hit or model_unavailable

                    if should_retry and model_index < len(GEMINI_MODEL_CANDIDATES) - 1:
                        label = "quota" if quota_hit else "model"
                        print(f"[{label}] Model {model_name} is not usable; trying fallback model {GEMINI_MODEL_CANDIDATES[model_index + 1]}.")
                        continue

                    if should_retry and key_index < len(api_keys) - 1:
                        label = "quota" if quota_hit else "model"
                        print(f"[{label}] Key #{key_index + 1} failed; trying next API key.")
                        break

                    if quota_hit:
                        QUOTA_EXHAUSTED = True
                        QUOTA_EXHAUSTED_UNTIL = time.time() + QUOTA_COOLDOWN_SECONDS
                        print(f"[quota] All Gemini fallback models exhausted. Skipping further Gemini calls for {QUOTA_COOLDOWN_SECONDS} seconds.")
                        return fallback_message

                    return f"Error de la API de Gemini ({e.code}): {e.reason}"
                except Exception:
                    return f"Error de la API de Gemini ({e.code}): {e.reason}"
            except Exception as e:
                print(f"Error calling Gemini with model {model_name} and key #{key_index + 1}: {str(e)}")
                if model_index < len(GEMINI_MODEL_CANDIDATES) - 1:
                    continue
                if key_index < len(api_keys) - 1:
                    continue
                return "La IA del reino está temporalmente fuera de servicio. Te respondo de forma local por ahora."

        # If we exhausted the model list for this key and there are more keys, continue to the next key
        if key_index < len(api_keys) - 1:
            continue

    return fallback_message

def generate_response(character_id, user_message):
    char = CHARACTERS_MAP.get(character_id)
    if not char:
        return "Personaje no encontrado."
        
    # Get user memory for this character
    memories = database.get_memories(character_id)
    
    # Format memories text
    memories_text = ""
    if memories["global"]:
        memories_text += "Datos generales sobre el usuario que recuerdan todas las galletas:\n"
        for k, v in memories["global"].items():
            memories_text += f"- {k}: {v}\n"
    if memories["local"]:
        memories_text += f"Datos que tú ({char['name']}) recuerdas específicamente de vuestras conversaciones:\n"
        for k, v in memories["local"].items():
            memories_text += f"- {k}: {v}\n"
            
    if not memories_text:
        memories_text = "No recuerdas ningún dato personal del usuario todavía. Trátale como a un recién llegado."
        
    # Build system prompt
    system_prompt = f"""
{char['personality_prompt']}

Eres un personaje oficial del videojuego Cookie Run: Kingdom.
Detalles de tu personaje:
- Clase de combate (Rol): {char['class']}
- Reino de origen: {char['kingdom']}
- Descripción básica: {char['description']}
- Biografía e historial: {char['bio']}

Información persistente que recuerdas del usuario (ÚSALO PARA PERSONALIZAR TU TRATO, pero sé sutil y natural, no lo recites todo de golpe):
{memories_text}

Instrucciones de comportamiento:
1. NUNCA rompas el personaje. Responde exactamente como {char['name']}.
2. Utiliza un lenguaje alineado con tu personalidad (ej. si eres Dark Cacao serás severo y cortante; si eres Pure Vanilla serás dulce y bondadoso; si eres Pitaya Dragon serás arrogante; si eres Shadow Milk serás teatral y juguetón).
3. Si el usuario te comparte su nombre o detalles personales sobre sus gustos, pasatiempos o intereses, acéptalos en personaje (ej. '¡Oh, Thiago! Qué nombre tan dulce...' o '¿Te gusta el cacao amargo? Interesante...'). El sistema guardará estos datos automáticamente en tu memoria.
4. Responde siempre en español. Mantén tus respuestas relativamente concisas y conversacionales (máximo 2-3 párrafos).
"""

    # Fetch history
    history_db = database.get_history(character_id, limit=15)
    
    # Format history for Gemini API
    contents = []
    for h in history_db:
        contents.append({
            "role": "user" if h["role"] == "user" else "model",
            "parts": [{"text": h["message"]}]
        })
        
    # Add new user message
    contents.append({
        "role": "user",
        "parts": [{"text": user_message}]
    })
    
    # Save user message to DB
    database.save_message(character_id, "user", user_message)
    
    # Generate response
    response_text = get_gemini_response(system_prompt, contents)
    
    # Save model response to DB
    database.save_message(character_id, "model", response_text)
    
    # Start background thread to extract new memories only when the cooldown allows it.
    if should_run_memory_extraction(character_id):
        threading.Thread(
            target=extract_and_update_memory_async,
            args=(character_id, user_message),
            daemon=True,
        ).start()
    
    return response_text

def extract_and_update_memory_async(character_id, user_message):
    if is_quota_exhausted():
        print(f"[memory] Skipping memory extraction for {character_id}: Gemini quota is exhausted.")
        return

    char = CHARACTERS_MAP.get(character_id)
    if not char or not API_KEY:
        return
        
    # We fetch existing memories to know what is already known and avoid redundancy or conflict
    existing = database.get_memories(character_id)
    
    prompt = f"""
Analiza el siguiente mensaje que un usuario le envió al personaje {char['name']} de Cookie Run Kingdom.
Mensaje del usuario: "{user_message}"

Memoria existente (global): {json.dumps(existing['global'], ensure_ascii=False)}
Memoria existente (local para {char['name']}): {json.dumps(existing['local'], ensure_ascii=False)}

Tu tarea es identificar si el usuario reveló nuevos datos personales explícitos sobre sí mismo (como su nombre, su comida favorita, gustos generales, pasatiempos, disgustos) o datos específicos de su interacción con {char['name']}.
Extrae esta información y devuélvela ESTRICTAMENTE en formato JSON con la siguiente estructura:
{{
  "global": {{
    "nombre_usuario": "nombre_extraido (si lo dijo)",
    "gusto_chocolate": "si/no/detalle (ejemplo si dijo que le gusta)",
    "pasatiempos": "detalles",
    "interes_clave": "ejemplo"
  }},
  "local": {{
    "relacion_personaje": "detalle de lo que le contó o regaló a {char['name']}"
  }}
}}

Reglas de extracción:
1. Solo extrae información real y explícita proporcionada en el mensaje. No asumas ni inventes.
2. Si la información ya existe en la memoria existente de forma idéntica, no la agregues.
3. Si el usuario contradice o actualiza un dato anterior (ej. antes se llamaba Pepe y ahora dice que su nombre es Thiago), pon la nueva versión.
4. Si no hay información nueva o relevante, devuelve un JSON vacío: {{"global": {{}}, "local": {{}}}}.
5. Responde ÚNICAMENTE con el objeto JSON. No incluyes bloques de código de markdown (como ```json) ni textos adicionales. Solo el JSON bruto.
"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent?key={API_KEY.strip()}"
    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 250
        }
    }
    
    headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )
    
    try:
        context = ssl.create_default_context()
        with urllib.request.urlopen(req, context=context, timeout=15) as response:
            res = json.load(response)
            text_out = res["candidates"][0]["content"]["parts"][0]["text"].strip()
            
            # Clean markdown code blocks if the LLM ignored the instruction
            if text_out.startswith("```"):
                # strip out starting ```json or ```
                text_out = re.sub(r"^```(?:json)?\s*", "", text_out)
                text_out = re.sub(r"\s*```$", "", text_out)
            text_out = text_out.strip()
            
            extracted = json.loads(text_out)
            
            # Save global facts
            global_facts = extracted.get("global", {})
            for k, v in global_facts.items():
                if v:  # Only save non-empty values
                    database.save_fact("global", k, v)
                    
            # Save character specific facts
            local_facts = extracted.get("local", {})
            for k, v in local_facts.items():
                if v:
                    database.save_fact(character_id, k, v)
                    
            print(f"Memory updated for {character_id}: Global: {global_facts}, Local: {local_facts}")
    except Exception as e:
        # Memory extraction is optional and should not interrupt the chat flow.
        print(f"[memory] Extraction skipped for {character_id}: {e}")
