"""
Servicio de revision de codigo con Gemini 2.5 Flash.

Usa la libreria google-genai para comunicarse con Gemini.
Construye un prompt en espanol con estructura:
1. Contexto educativo + nivel del estudiante
2. Instrucciones del reto o "revision libre"
3. Codigo con triple backticks y lenguaje
"""

import json
import re

from google import genai
from fastapi import HTTPException, status

from app.config import settings

# Cliente de Gemini
client = genai.Client(api_key=settings.GEMINI_API_KEY)

MODEL = "gemini-2.5-flash"


async def review_code(
    code: str,
    language: str,
    user_level_name: str,
    instructions: str | None = None,
) -> str:
    """
    Envia codigo a Gemini y retorna retroalimentacion en espanol.

    Args:
        code: Codigo fuente del estudiante.
        language: Lenguaje de programacion.
        user_level_name: Nombre del nivel actual del estudiante.
        instructions: Instrucciones del reto (None para revision libre).

    Returns:
        Feedback de Gemini en espanol.

    Raises:
        HTTPException 503 si Gemini falla.
    """
    prompt = _build_prompt(code, language, user_level_name, instructions)

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
        )

        if response.text:
            return response.text

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El servicio de revision no esta disponible en este momento.",
        )

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El servicio de revision no esta disponible en este momento.",
        )


async def review_code_with_verdict(
    code: str,
    language: str,
    user_name: str,
    user_level_name: str,
    instructions: str,
) -> tuple[bool, str]:
    """
    Envia codigo a Gemini y retorna (completed, feedback).

    Le pide a Gemini un JSON estricto: {"completed": bool, "feedback": str}.
    Si la respuesta no se puede parsear, asume completed=True y usa el texto crudo
    como feedback (compatibilidad con el comportamiento previo).

    Raises:
        HTTPException 503 si Gemini falla.
    """
    prompt = _build_verdict_prompt(code, language, user_name, user_level_name, instructions)

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El servicio de revision no esta disponible en este momento.",
        )

    raw = (response.text or "").strip()
    if not raw:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El servicio de revision no esta disponible en este momento.",
        )

    # Extraer JSON aunque venga envuelto en bloques de codigo
    json_str = raw
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
    if fence_match:
        json_str = fence_match.group(1)
    else:
        brace_match = re.search(r"\{.*\}", raw, re.DOTALL)
        if brace_match:
            json_str = brace_match.group(0)

    try:
        parsed = json.loads(json_str)
        completed = bool(parsed.get("completed", False))
        feedback = str(parsed.get("feedback", "")).strip() or raw
        return completed, feedback
    except (json.JSONDecodeError, ValueError, AttributeError):
        return True, raw


def _build_verdict_prompt(
    code: str,
    language: str,
    user_name: str,
    user_level_name: str,
    instructions: str,
) -> str:
    """Prompt que pide veredicto + retroalimentacion en JSON."""
    first_name = (user_name or "").strip().split(" ")[0] or "estudiante"
    return (
        f"Eres un tutor de programacion en una plataforma educativa gamificada. "
        f"El estudiante se llama {first_name} y esta en el nivel '{user_level_name}'. "
        f"Saludalo y refierete a el siempre por su nombre ({first_name}), NUNCA uses el nombre del nivel "
        f"como si fuera su nombre. Puedes mencionar el nivel ({user_level_name}) como contexto motivador "
        f"(por ejemplo: 'como estas en el nivel {user_level_name}, ya tienes herramientas para resolver esto').\n\n"
        f"Instrucciones del reto:\n{instructions}\n\n"
        f"Codigo del estudiante en {language}:\n```{language}\n{code}\n```\n\n"
        f"Tu tarea: evaluar si el codigo cumple las instrucciones del reto y entregar PISTAS SUTILES "
        f"que orienten al estudiante hacia la solucion sin entregarsela.\n\n"
        f"REGLAS ESTRICTAS PARA EL FEEDBACK:\n"
        f"- PERMITIDO mencionar nombres tecnicos exactos de conceptos, etiquetas, funciones, metodos, operadores, "
        f"estructuras de control o algoritmos que el estudiante necesita usar (ej. 'parametros de funcion', "
        f"'ciclo for', 'etiqueta <ul>', 'etiqueta <li>', 'metodo .append()', 'operador +', 'ordenamiento por insercion'). "
        f"Mencionarlos por su nombre tecnico le permite al estudiante investigarlos y aprender el vocabulario.\n"
        f"- PROHIBIDO escribir el codigo solucion completo o un esqueleto que se pueda copiar tal cual. "
        f"NO escribas lineas como 'def suma(a, b): return a + b' ni '<ul><li>texto</li></ul>'. "
        f"Puedes nombrar los elementos pero no ensamblarlos en codigo funcional.\n"
        f"- PERMITIDO mostrar fragmentos minimos de SINTAXIS GENERICA con placeholders (ej. la firma 'def nombre(param1, param2):' "
        f"o la forma '<ul>...</ul>') solo si ayuda a entender la estructura, pero NUNCA con valores que resuelvan el reto.\n"
        f"- PROHIBIDO dar la solucion paso a paso (ej. 'primero define la funcion, luego retorna a + b').\n"
        f"- SI el codigo es correcto: felicita brevemente y sugiere una mejora opcional, sin escribir el codigo de la mejora. "
        f"En este caso NO es necesario incluir la seccion 'Pista'.\n"
        f"- SI el codigo es incorrecto: estructura el feedback EXACTAMENTE en 2 partes en este orden:\n"
        f"  1) Diagnostico breve (1-2 frases): que observas en el codigo y que falta para cumplir las instrucciones.\n"
        f"  2) Una linea en blanco y luego la palabra 'Pista:' al inicio de un parrafo final, con UNA pista tecnica "
        f"util y accionable que nombre el concepto, funcion, etiqueta o estructura especifica que debe aplicar. "
        f"La pista debe ser tan clara que el estudiante sepa exactamente que buscar o probar a continuacion.\n"
        f"- Tono: cercano, motivador, breve (maximo 5-6 lineas en total).\n\n"
        f"FORMATO DE RESPUESTA OBLIGATORIO: responde UNICAMENTE con un objeto JSON valido con esta estructura exacta, "
        f"sin texto adicional, sin bloques de codigo, sin explicacion fuera del JSON:\n"
        f'{{"completed": true|false, "feedback": "texto de retroalimentacion en espanol"}}\n\n'
        f"Reglas para el campo completed:\n"
        f"- true: el codigo cumple sustancialmente las instrucciones (puede tener mejoras menores).\n"
        f"- false: el codigo no cumple las instrucciones (esta vacio, es texto sin estructura, faltan elementos clave, "
        f"no usa el lenguaje pedido, o esta gravemente incompleto).\n\n"
        f"Reglas para el campo feedback:\n"
        f"- Texto plano. Usa parrafos cortos.\n"
        f"- NO uses markdown, negritas, cursivas, encabezados, emojis, backticks ni formato especial.\n"
        f"- Las comillas dobles internas deben ir escapadas como \\\".\n"
    )


def _build_prompt(
    code: str,
    language: str,
    user_level_name: str,
    instructions: str | None = None,
) -> str:
    """
    Construye el prompt en espanol para Gemini.

    Estructura:
    1. Contexto educativo + nivel
    2. Instrucciones o "revision libre"
    3. Codigo con backticks
    """
    context = (
        f"Eres un tutor de programacion en una plataforma educativa gamificada. "
        f"El estudiante esta en el nivel: {user_level_name}. "
        f"Debes proporcionar retroalimentacion constructiva en espanol, "
        f"enfocada en errores comunes, buenas practicas y mejoras sugeridas. "
        f"No reveles soluciones completas, guia al estudiante para que aprenda. "
        f"FORMATO DE RESPUESTA: texto plano solamente. Usa parrafos y listas con guiones (-). "
        f"NO uses markdown, negritas, cursivas, encabezados, emojis ni formato especial."
    )

    if instructions:
        task = f"Instrucciones del reto: {instructions}"
    else:
        task = "El estudiante ha enviado su codigo para una revision libre (no esta atado a un reto especifico)."

    code_block = f"Codigo del estudiante en {language}:\n```{language}\n{code}\n```"

    return f"{context}\n\n{task}\n\n{code_block}\n\nProporciona retroalimentacion detallada en espanol."
