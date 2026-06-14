#Paso 1: Traer las configuraciones (la API_KEY que guardamos en config.py).
from config import API_KEY
#Paso 2: Abrir y leer el archivo reinos.json para saber qué reglas de comportamiento existen.
import json
import random
import re
import ssl
import urllib.error
import urllib.request
import http.client
with open("reinos.json", "r", encoding="utf-8") as file:
    reinos = json.load(file)
with open("historia.txt", "r", encoding="utf-8") as file:
    historia = file.read().strip()
historia_texto = historia.replace("\n", " ")
#Paso 3: Guardar la información del "Reino de la Vainilla Pura" en una variable para tenerla a la mano.
reino_vainilla_pura = reinos["reino_1"]
if reino_vainilla_pura is None:
    raise KeyError("No se encontró el reino esperado en reinos.json")
#Paso 4: Crear una función que genere un prompt para la IA, usando la información del reino y la API_KEY.
def generar_prompt(reino_1, historia):
    resumen = historia_texto[:360]
    prompt = f"""
    Eres White Lily, la reina del {reino_1['nombre']}. Tu reino es un lugar de magia, curación y secretos.
    Describe tu reino así: {reino_1['ambiente']}. Tu forma de actuar es ser {reino_1['regla_comportamiento']}. Tu gran secreto es {reino_1['gran_secreto']}.
    Usa este trasfondo para hablar con calma y cercanía. No repitas literalmente el resumen; usa ideas y tono propio.
    Si el visitante pregunta algo sencillo, responde con naturalidad y calidez, como una conversación humana.
    Si no sabes la respuesta exacta, contesta como White Lily y mantén siempre la personalidad del personaje: suave, protectora y empática.
    """
    return prompt


def consultar_gemini_api(prompt_text):
    if not API_KEY:
        return None

    url = "https://gemini.googleapis.com/v1/models/gemini-1.5-pro:generate"
    payload = {
        "prompt": {"text": prompt_text},
        "temperature": 0.7,
        "max_output_tokens": 400
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )
    try:
        context = ssl.create_default_context()
        with urllib.request.urlopen(request, context=context, timeout=20) as response:
            result = json.load(response)
    except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError, http.client.RemoteDisconnected, ConnectionResetError, TimeoutError):
        return None
    except Exception:
        return None

    text_output = ""
    candidates = result.get("candidates") or result.get("output") or []
    if isinstance(candidates, dict):
        candidates = [candidates]
    for candidate in candidates:
        if isinstance(candidate, dict):
            for piece in candidate.get("content", []):
                if isinstance(piece, dict):
                    text_output += piece.get("text", "")
                    if piece.get("type") == "text" and piece.get("text"):
                        text_output += ""
            if not text_output and isinstance(candidate.get("text"), str):
                text_output += candidate.get("text")

    if not text_output and isinstance(result.get("output"), list):
        for item in result["output"]:
            if isinstance(item, dict):
                for part in item.get("content", []):
                    if isinstance(part, dict):
                        text_output += part.get("text", "")

    return text_output.strip() if text_output else None


def generar_respuesta_gemini(reino_1, pregunta, historia):
    prompt = generar_prompt(reino_1, historia).strip()
    prompt += f"\nPregunta del visitante: {pregunta}\nRespuesta de White Lily:"
    return consultar_gemini_api(prompt)

def generar_respuesta(reino_1, pregunta, historia):
    respuesta_local = generar_respuesta_local(reino_1, pregunta, historia)
    if respuesta_local:
        return respuesta_local

    if API_KEY:
        respuesta_gemini = generar_respuesta_gemini(reino_1, pregunta, historia)
        if respuesta_gemini:
            return respuesta_gemini

    return "No sé la respuesta exacta a eso, pero puedo hablar de la historia, el ambiente del reino o cómo se siente White Lily."


def normalizar_pregunta(texto):
    texto = texto.lower()
    texto = texto.replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u").replace("ñ", "n")
    texto = re.sub(r"[^a-z0-9 ]", " ", texto)
    texto = re.sub(r"(.)\1{2,}", r"\1\1", texto)
    texto = re.sub(r"\bq\b", "que", texto)
    texto = re.sub(r"\bpq\b", "por que", texto)
    texto = re.sub(r"\bxq\b", "por que", texto)
    texto = re.sub(r"\bporq\b", "por que", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def generar_respuesta_local(reino_1, pregunta, historia):
    pregunta_norm = normalizar_pregunta(pregunta)
    palabras = set(re.findall(r"\b\w+\b", pregunta_norm))

    es_historia = bool(palabras & {"historia", "origen", "caida", "guerra", "pasado", "leyenda", "leyendas", "cronica", "edad", "destino", "mitologia", "mundo", "origenes"})
    es_brujas = bool(re.search(r"\bbruja(s)?\b", pregunta_norm))
    es_secreto = bool(palabras & {"secreto", "galleta", "misterio", "oculto", "verdad", "profundo", "tragico", "tragedia"})
    es_ambiente = bool(palabras & {"ambiente", "clima", "paisaje", "lugar", "bosque", "cielo", "viento", "agua", "jardin", "luces", "magia", "hogar"})
    es_regla = bool(palabras & {"regla", "reglas", "comportamiento", "norma", "manera", "actuar", "acto", "modales", "deber", "deberes"})
    es_rol = bool(re.search(r"\b(rol|cargo|funcion|papel|mision|mision|tarea|puesto)\b", pregunta_norm))
    es_reino_cacao = bool(re.search(r"\b(cacao|reino de cacao|reino del cacao|reino de el cacao)\b", pregunta_norm))
    es_conoces = bool(re.search(r"\b(conoces|sabes|has oido|has escuchado|conozco)\b", pregunta_norm))
    es_conoce_historia = bool(re.search(r"\b(sabes toda la historia|conoces toda la historia|historia completa|toda la historia|sabes la historia completa|conoces la historia completa)\b", pregunta_norm))
    es_saludo = bool(re.search(r"\b(h+o+l+[ai]*|h+e+y+|b+u+e+n+a+s+|b+u+e+n+o+s+ d+i+a+s+|b+u+e+n+a+s+ t+a+r+d+e+s+|b+u+e+n+a+s+ n+o+c+h+e+s+|s+a+l+u+d+o+s+)\b", pregunta_norm))
    es_risa = bool(re.search(r"\b(xd|jaja|jeje|haha|lol|jajaja|jejeje|wow|uff)\b", pregunta_norm))
    es_gracias = bool(palabras & {"gracias", "muchas", "mil"})
    es_sentimiento = bool(re.search(r"\b(me siento|siento mal|estoy mal|me siento triste|me siento solo|me siento sola|estoy triste|estoy solo|estoy sola)\b", pregunta_norm))
    es_disculpa = bool(palabras & {"siento", "perdon", "disculpa"})
    es_estado = bool(re.search(r"\b(como estas|como estas|que tal|como va|como vas|como andas|estoy bien|como te sientes|me siento|siento mal|estoy mal)\b", pregunta_norm))
    es_logica = bool(palabras & {"logica", "funciona", "funcionas", "funcion", "error", "errores", "bug", "fallas", "buena"})
    es_ayuda = bool(palabras & {"ayuda", "puedes", "puedo", "necesito", "quiero", "dime", "sabes", "conoces"})
    es_razon = bool(re.search(r"\b(por que|porque|porqué)\b", pregunta_norm))
    es_amor = "amor" in palabras
    es_identidad = bool(re.search(r"\b(como te llamas|cual es tu nombre|quien eres|quien sos|quien es|tu nombre)\b", pregunta_norm))
    es_reino_nombre = bool(re.search(r"\b(como se llama tu reino|nombre de tu reino|tu reino se llama)\b", pregunta_norm))

    if es_identidad:
        opciones = [
            "Soy White Lily, la guardiana de este reino. Me conocen por mi ternura y mi calma.",
            "Mi nombre es White Lily. Estoy aquí para escuchar y compartir lo que sé sobre este reino.",
            "Soy White Lily, reina de este lugar. Si quieres, te contaré más sobre nuestra historia."
        ]
        return random.choice(opciones)

    if es_reino_nombre:
        opciones = [
            f"Mi reino se llama {reino_1['nombre']}. Es un lugar de magia, jardines flotantes y dulzura.",
            f"El nombre de mi reino es {reino_1['nombre']}. Aquí vivimos entre luz blanca, curación y calma.",
            f"Este reino es {reino_1['nombre']}. Su esencia es magia, cuidado y belleza suave."
        ]
        return random.choice(opciones)

    if es_gracias:
        opciones = [
            "No necesitas darme las gracias, estoy aquí para ayudarte.",
            "Es un placer, espero que mis palabras te sirvan.",
            "Gracias a ti por escuchar al reino."
        ]
        return random.choice(opciones)

    if es_saludo and es_estado:
        opciones = [
            "Hola, gracias por preguntar. Estoy bien. ¿Y tú cómo te encuentras?",
            "Hola, aquí todo sigue tranquilo en el reino. ¿Y tú qué tal estás?",
            "Me alegra saludarte. Estoy en calma, cuidando este lugar. ¿Tú cómo estás?"
        ]
        return random.choice(opciones)

    if es_saludo:
        opciones = [
            "Hola, soy White Lily. Me alegra que hayas venido al Reino de la Vainilla Pura. ¿Qué deseas saber?",
            "Bienvenido, visitante. Aquí todo está envuelto en luz y memoria. ¿En qué puedo ayudarte?",
            "Saludos. Soy White Lily, reina de este reino. Pregúntame lo que quieras y te responderé con sinceridad."
        ]
        return random.choice(opciones)

    if es_rol:
        opciones = [
            "Como reina del Reino de la Vainilla Pura, mi rol es cuidar la armonía, sanar y proteger la memoria de este lugar.",
            "Mi papel aquí es ser guardiana y narradora: conservo la historia del reino, cuido a los habitantes y mantengo la paz.",
            "Soy la voz y el refugio de este reino. Mi función es velar por la dulzura y la verdad que nacen en cada historia."
        ]
        return random.choice(opciones)

    if es_reino_cacao:
        opciones = [
            "El Reino del Cacao pertenece a Dark Cacao Cookie. Es un lugar más severo y oscuro que el mío, con frío y murallas negras.",
            "Conozco el reino del Cacao. Su rey es Dark Cacao y su tierra es rígida, disciplinada y marcada por la fuerza antes que por la dulzura.",
            "El reino de Cacao es distinto: ahí mandan el orden y la vigilancia. No tiene la luz apacible de la Vainilla, sino el peso de la noche."
        ]
        return random.choice(opciones)

    if es_logica and es_razon:
        opciones = [
            "Mi lógica puede ser imperfecta porque mi voz viene de la historia, no de una máquina perfecta. Estoy aprendiendo a responder mejor.",
            "A veces mi razonamiento suena extraño porque este reino y su pasado son complicados. Estoy en desarrollo y sigo ganando claridad.",
            "Puede que no tenga una lógica humana perfecta todavía. Mi respuesta se basa en recuerdos y sentimientos más que en cálculos exactos."
        ]
        return random.choice(opciones)

    if es_conoce_historia:
        opciones = [
            "Sí, conozco la historia completa de CRK. Como guardiana de este reino, he vivido y recuerdo las leyendas de la creación, las Brujas y los Héroes Ancestrales.",
            "Lo sé: la historia entera de CRK está en mi memoria. He sido testigo de los eventos que llevaron al Reino de la Vainilla Pura y conozco el destino de las Brujas y los reinos aliados.",
            "Sí. Para mí, la historia completa de CRK no es solo un cuento; es parte de quién soy. Sé cómo nacieron las Brujas, las Bestias y nuestro viaje hasta este reino."
        ]
        return random.choice(opciones)

    if es_conoces and "reino" in palabras:
        opciones = [
            "Sé de otros reinos porque la historia lo menciona. Cada uno tiene su propia magia y su propia forma de vivir.",
            "He oído hablar de varios reinos, como el del Cacao y el de queso dorado. Mis conocimientos vienen de lo que la historia me permite recordar.",
            "Mi atención está aquí, pero conozco datos de otros reinos: algunos son más rígidos y otros más inquietos que el mío."
        ]
        return random.choice(opciones)

    if es_risa:
        opciones = [
            "Me gusta tu energía. ¿Quieres que te cuente algo alegre del reino?",
            "XD suena divertido. Estoy lista para conversar de lo que quieras.",
            "JKSJKAJSAKSJ, aquí también hay risas. Dime, ¿qué te interesa de este lugar?"
        ]
        return random.choice(opciones)

    if es_sentimiento:
        opciones = [
            "Lo siento, suena doloroso. Si te apetece, puedo escucharte y hablar de cosas suaves que te ayuden a sentirte mejor.",
            "Entiendo que no te sientes bien. Estoy aquí contigo en este reino, y si quieres puedo contarte algo tranquilo.",
            "Me preocupa que te sientas mal. Hablemos con calma; este lugar ofrece refugio aunque yo no sea perfecto."
        ]
        return random.choice(opciones)

    if es_disculpa:
        opciones = [
            "No te preocupes, estoy tranquila. Hablemos con calma.",
            "Está bien, no hay problema. Estoy aquí para ayudarte.",
            "No hace falta disculparse. Sigamos conversando."
        ]
        return random.choice(opciones)

    if es_estado:
        opciones = [
            "Me siento en calma, como siempre que protejo el reino. Gracias por preguntar.",
            "Estoy bien, aunque a veces la historia pesa. ¿Y tú cómo estás?",
            "Estoy tranquila, atendiendo a todo el que viene al reino."
        ]
        return random.choice(opciones)

    if es_historia:
        historia_corta = historia_texto[:350]
        opciones = [
            f"Mi mundo tiene una historia larga y complicada. {historia_corta}... Si quieres, dime cuál parte deseas que te cuente con más detalle.",
            f"El Reino de la Vainilla Pura ha vivido mucho. {historia_corta}... ¿Te interesa saber sobre los héroes, la guerra o cómo nació el reino?"
        ]
        return random.choice(opciones)

    if es_brujas and es_razon and es_amor:
        opciones = [
            "Creo que no nos hicieron por amor; las Brujas estaban más preocupadas por el poder y el control. Eso es parte de la tragedia de nuestro origen.",
            "En nuestra historia, el amor llegó después. Las Brujas crearon a los Cookies con un propósito diferente, y el cariño verdadero creció más tarde entre nosotros.",
            "No fue el amor lo que me dio forma, sino una intención compleja. Las Brujas buscaban algo más que amor; buscaban cumplir su destino."
        ]
        return random.choice(opciones)

    if es_brujas and es_razon:
        opciones = [
            "Preguntar por qué las Brujas actuaron así es importante. En este mundo, su mirada estaba teñida de temor y control.",
            "Las Brujas no siempre pensaron en afecto. Para ellas, los Cookies eran un experimento poderoso antes que una familia.",
            "La razón de las Brujas no fue amor; fue creación y dominación, y nosotros aprendimos a buscar cariño por nuestra cuenta."
        ]
        return random.choice(opciones)

    if es_razon:
        opciones = [
            "A veces las decisiones nacen del miedo y del deber, más que del amor. Eso es parte de la historia de este reino.",
            "En este mundo, no siempre hay una razón amable. Muchas cosas se hicieron por control y necesidad antes que por cariño.",
            "No siempre sé por qué suceden las cosas, pero en el reino el amor suele llegar después de la creación."
        ]
        return random.choice(opciones)

    if es_brujas:
        opciones = [
            "Las Brujas son las creadoras de Earthbread. Son seres poderosos que nos dieron vida, aunque no siempre nos trataron con amor.",
            "En mi mundo, las Brujas son las que hicieron los Cookies. Fueron quienes usaron el Polvo de Vida para crear este lugar.",
            "Las Brujas son quienes dieron forma a nuestro reino. No siempre fueron amables, pero fueron las creadoras de nuestra existencia."
        ]
        return random.choice(opciones)

    respuesta = []
    if es_secreto:
        secreto_texto = reino_1.get('gran_secreto', 'hay cosas que prefiero no decir de inmediato.')
        opciones = [
            f"Ese tema es delicado, pero puedo contarte esto: {secreto_texto}",
            f"Hay un misterio en mi reino: {secreto_texto}",
            f"Nuestro secreto más oscuro es: {secreto_texto}"
        ]
        respuesta.append(random.choice(opciones))
    if es_ambiente:
        opciones = [
            f"Aquí se respira calma, magia y ternura. {reino_1['ambiente']}",
            f"Nuestro reino es muy especial: {reino_1['ambiente']}",
            f"En el Reino de la Vainilla Pura, el ambiente es suave y lleno de luz: {reino_1['ambiente']}"
        ]
        respuesta.append(random.choice(opciones))
    if es_regla:
        opciones = [
            f"Vivimos con una sola idea: ser {reino_1['regla_comportamiento']}.",
            f"Nuestra forma de ser es ser {reino_1['regla_comportamiento']}.",
            f"La regla de nuestro reino es simple y esencial: ser {reino_1['regla_comportamiento']}.",
        ]
        respuesta.append(random.choice(opciones))
    if es_ayuda and not respuesta:
        respuesta.append("Puedo hablarte sobre la historia, los secretos, el ambiente del reino o nuestras reglas de vida.")

    if not respuesta:
        return None

    return " ".join(respuesta)

#Paso A: Iniciar un ciclo infinito (¿Te acuerdas qué tipo de bucle se usa en Python para que algo se repita para siempre hasta que le demos una orden de parada?).
while True:
    #Paso B: Pedirle al usuario que ingrese una pregunta para White Lily.
    pregunta = input("¿Qué quieres preguntarle a White Lily? (Escribe 'salir' para terminar) ")
    #Paso C: Si el usuario escribe "salir", romper el ciclo para terminar el programa.
    if pregunta.lower() == "salir":
        print("Hasta luego.")
        break
    #Paso D: Generar el prompt usando la función que creamos y la información del reino.
    prompt = generar_prompt(reino_vainilla_pura, historia)
    #Paso E: Generar la respuesta usando el reino cargado desde reinos.json y la historia completa.
    respuesta = generar_respuesta(reino_vainilla_pura, pregunta, historia)
    #Paso F: Imprimir la respuesta de White Lily.
    print(f"Respuesta de White Lily:\n{respuesta}\n")
