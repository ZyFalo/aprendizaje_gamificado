"""
Seed de retos demo — crea minimo 2-3 retos por tipo y categoria.

Crea retos con sus tablas hijas:
- quiz: quiz_details + quiz_questions
- code_completion: code_completion_details
- free_code: free_code_details

Resuelve FKs de category_id y level_id por query de nombre.
Usa INSERT ... ON CONFLICT DO NOTHING para idempotencia.
"""

import uuid

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.challenge import (
    Challenge,
    CodeCompletionDetail,
    FreeCodeDetail,
    QuizDetail,
    QuizQuestion,
)
from app.models.enums import ChallengeType, Difficulty, UserRole
from app.models.level import Level
from app.models.user import User


def _get_ids(db: Session) -> dict:
    """Obtener IDs de categorias, niveles y admin necesarios para los retos."""
    categories = {c.name: c.id for c in db.query(Category).all()}
    levels = {l.name: l.id for l in db.query(Level).all()}
    admin = db.query(User).filter(User.role == UserRole.admin).first()

    if not categories or not levels or admin is None:
        raise RuntimeError(
            "Faltan datos previos (categorias, niveles o admin). "
            "Ejecuta los seeds anteriores primero."
        )

    return {"categories": categories, "levels": levels, "admin_id": admin.id}


def seed_challenges(db: Session) -> None:
    """Crear retos demo con tablas hijas. ON CONFLICT DO NOTHING."""
    ids = _get_ids(db)
    cat = ids["categories"]
    lvl = ids["levels"]
    admin_id = ids["admin_id"]

    # =========================================================================
    # RETOS TIPO QUIZ (uno por cada categoria)
    # =========================================================================
    quiz_challenges = [
        {
            "title": "Quiz basico de HTML",
            "description": "Responde preguntas sobre etiquetas HTML fundamentales.",
            "category_name": "HTML",
            "level_name": "Novato",
            "difficulty": Difficulty.easy,
            "points": 10,
            "questions": [
                {
                    "question_text": "Cual es la etiqueta para crear un parrafo en HTML?",
                    "options": ["<p>", "<div>", "<span>", "<br>"],
                    "correct_option_index": 0,
                    "display_order": 1,
                },
                {
                    "question_text": "Cual etiqueta se usa para insertar una imagen?",
                    "options": ["<img>", "<image>", "<pic>", "<photo>"],
                    "correct_option_index": 0,
                    "display_order": 2,
                },
                {
                    "question_text": "Que significa HTML?",
                    "options": [
                        "HyperText Markup Language",
                        "High Tech Modern Language",
                        "HyperText Machine Language",
                        "Home Tool Markup Language",
                    ],
                    "correct_option_index": 0,
                    "display_order": 3,
                },
            ],
        },
        {
            "title": "Quiz basico de CSS",
            "description": "Preguntas sobre propiedades CSS fundamentales.",
            "category_name": "CSS",
            "level_name": "Novato",
            "difficulty": Difficulty.easy,
            "points": 10,
            "questions": [
                {
                    "question_text": "Cual propiedad CSS cambia el color del texto?",
                    "options": ["color", "text-color", "font-color", "text-style"],
                    "correct_option_index": 0,
                    "display_order": 1,
                },
                {
                    "question_text": "Como se selecciona un elemento con id 'titulo' en CSS?",
                    "options": ["#titulo", ".titulo", "titulo", "*titulo"],
                    "correct_option_index": 0,
                    "display_order": 2,
                },
            ],
        },
        {
            "title": "Quiz basico de JavaScript",
            "description": "Preguntas sobre conceptos basicos de JavaScript.",
            "category_name": "JavaScript",
            "level_name": "Novato",
            "difficulty": Difficulty.easy,
            "points": 10,
            "questions": [
                {
                    "question_text": "Cual palabra clave declara una variable que no cambia?",
                    "options": ["const", "var", "let", "static"],
                    "correct_option_index": 0,
                    "display_order": 1,
                },
                {
                    "question_text": "Como se escribe un comentario de una linea en JavaScript?",
                    "options": ["// comentario", "/* comentario */", "# comentario", "-- comentario"],
                    "correct_option_index": 0,
                    "display_order": 2,
                },
            ],
        },
        {
            "title": "Quiz basico de Python",
            "description": "Preguntas sobre la sintaxis basica de Python.",
            "category_name": "Python",
            "level_name": "Novato",
            "difficulty": Difficulty.easy,
            "points": 10,
            "questions": [
                {
                    "question_text": "Como se imprime texto en Python?",
                    "options": ["print()", "echo()", "console.log()", "System.out.println()"],
                    "correct_option_index": 0,
                    "display_order": 1,
                },
                {
                    "question_text": "Cual es el tipo de dato de True en Python?",
                    "options": ["bool", "int", "str", "boolean"],
                    "correct_option_index": 0,
                    "display_order": 2,
                },
            ],
        },
    ]

    for qc in quiz_challenges:
        challenge_id = uuid.uuid4()
        quiz_detail_id = uuid.uuid4()

        # Insertar challenge padre
        stmt = (
            pg_insert(Challenge)
            .values(
                id=challenge_id,
                title=qc["title"],
                description=qc["description"],
                category_id=cat[qc["category_name"]],
                level_id=lvl[qc["level_name"]],
                difficulty=qc["difficulty"],
                challenge_type=ChallengeType.quiz,
                points=qc["points"],
                is_active=True,
                created_by=admin_id,
            )
            .on_conflict_do_nothing()
        )
        result = db.execute(stmt)

        # Solo crear hija si el padre se inserto (no existia)
        if result.rowcount > 0:
            # Insertar quiz_detail
            stmt_detail = (
                pg_insert(QuizDetail)
                .values(id=quiz_detail_id, challenge_id=challenge_id)
                .on_conflict_do_nothing()
            )
            db.execute(stmt_detail)

            # Insertar preguntas
            for q in qc["questions"]:
                stmt_q = (
                    pg_insert(QuizQuestion)
                    .values(
                        id=uuid.uuid4(),
                        quiz_id=quiz_detail_id,
                        question_text=q["question_text"],
                        options=q["options"],
                        correct_option_index=q["correct_option_index"],
                        display_order=q["display_order"],
                    )
                    .on_conflict_do_nothing()
                )
                db.execute(stmt_q)

    db.commit()

    # =========================================================================
    # RETOS TIPO CODE_COMPLETION (uno por cada categoria)
    # =========================================================================
    cc_challenges = [
        {
            "title": "Completar estructura HTML",
            "description": "Completa los blancos para crear una estructura HTML valida.",
            "category_name": "HTML",
            "level_name": "Aprendiz",
            "difficulty": Difficulty.medium,
            "points": 25,
            "code_template": "<!DOCTYPE html>\n<{{1}}>\n<head>\n  <title>Mi pagina</title>\n</head>\n<{{2}}>\n  <h1>Hola mundo</h1>\n</{{2}}>\n</{{1}}>",
            "expected_answers": ["html", "body"],
            "language": "html",
        },
        {
            "title": "Completar estilos CSS",
            "description": "Completa las propiedades CSS para dar estilo al elemento.",
            "category_name": "CSS",
            "level_name": "Aprendiz",
            "difficulty": Difficulty.medium,
            "points": 25,
            "code_template": ".titulo {\n  {{1}}: 24px;\n  {{2}}: bold;\n  {{3}}: #333;\n}",
            "expected_answers": ["font-size", "font-weight", "color"],
            "language": "css",
        },
        {
            "title": "Completar funcion JavaScript",
            "description": "Completa la funcion para sumar dos numeros.",
            "category_name": "JavaScript",
            "level_name": "Aprendiz",
            "difficulty": Difficulty.medium,
            "points": 25,
            "code_template": "function sumar(a, b) {\n  {{1}} a + b;\n}\n\n{{2}}.log(sumar(3, 5));",
            "expected_answers": ["return", "console"],
            "language": "javascript",
        },
        {
            "title": "Completar bucle Python",
            "description": "Completa el bucle for para imprimir numeros del 1 al 5.",
            "category_name": "Python",
            "level_name": "Aprendiz",
            "difficulty": Difficulty.medium,
            "points": 25,
            "code_template": "{{1}} i in {{2}}(1, 6):\n    print(i)",
            "expected_answers": ["for", "range"],
            "language": "python",
        },
    ]

    for cc in cc_challenges:
        challenge_id = uuid.uuid4()

        stmt = (
            pg_insert(Challenge)
            .values(
                id=challenge_id,
                title=cc["title"],
                description=cc["description"],
                category_id=cat[cc["category_name"]],
                level_id=lvl[cc["level_name"]],
                difficulty=cc["difficulty"],
                challenge_type=ChallengeType.code_completion,
                points=cc["points"],
                is_active=True,
                created_by=admin_id,
            )
            .on_conflict_do_nothing()
        )
        result = db.execute(stmt)

        if result.rowcount > 0:
            stmt_detail = (
                pg_insert(CodeCompletionDetail)
                .values(
                    id=uuid.uuid4(),
                    challenge_id=challenge_id,
                    code_template=cc["code_template"],
                    expected_answers=cc["expected_answers"],
                    language=cc["language"],
                )
                .on_conflict_do_nothing()
            )
            db.execute(stmt_detail)

    db.commit()

    # =========================================================================
    # RETOS TIPO FREE_CODE (uno por cada categoria)
    # =========================================================================
    fc_challenges = [
        {
            "title": "Crear una lista HTML",
            "description": "Escribe el codigo HTML para crear una lista desordenada con 3 elementos.",
            "category_name": "HTML",
            "level_name": "Intermedio",
            "difficulty": Difficulty.medium,
            "points": 25,
            "instructions": "Crea una lista desordenada (<ul>) con al menos 3 elementos (<li>). Cada elemento debe contener texto descriptivo.",
            "language": "html",
            "gemini_prompt": "Evalua si el codigo HTML contiene una etiqueta <ul> con al menos 3 <li> dentro. Cada <li> debe tener contenido de texto.",
        },
        {
            "title": "Disenar un boton CSS",
            "description": "Escribe los estilos CSS para un boton atractivo.",
            "category_name": "CSS",
            "level_name": "Intermedio",
            "difficulty": Difficulty.medium,
            "points": 25,
            "instructions": "Crea estilos CSS para una clase .btn que incluya: color de fondo, color de texto, padding, border-radius y un efecto hover.",
            "language": "css",
            "gemini_prompt": "Evalua si los estilos CSS definen la clase .btn con propiedades de background-color, color, padding, border-radius y un selector :hover.",
        },
        {
            "title": "Funcion de filtrado en JavaScript",
            "description": "Escribe una funcion que filtre numeros pares de un arreglo.",
            "category_name": "JavaScript",
            "level_name": "Intermedio",
            "difficulty": Difficulty.hard,
            "points": 50,
            "instructions": "Escribe una funcion llamada 'filtrarPares' que reciba un arreglo de numeros y retorne un nuevo arreglo solo con los numeros pares. Usa el metodo filter().",
            "language": "javascript",
            "gemini_prompt": "Evalua si la funcion filtrarPares recibe un arreglo, usa filter() y retorna solo numeros pares (divisibles entre 2).",
        },
        {
            "title": "Calculadora basica en Python",
            "description": "Escribe una funcion calculadora que realice operaciones basicas.",
            "category_name": "Python",
            "level_name": "Intermedio",
            "difficulty": Difficulty.hard,
            "points": 50,
            "instructions": "Escribe una funcion llamada 'calcular' que reciba dos numeros y un operador (+, -, *, /) como string, y retorne el resultado de la operacion. Maneja la division por cero.",
            "language": "python",
            "gemini_prompt": "Evalua si la funcion calcular recibe dos numeros y un operador string, realiza las 4 operaciones basicas y maneja division por cero.",
        },
    ]

    for fc in fc_challenges:
        challenge_id = uuid.uuid4()

        stmt = (
            pg_insert(Challenge)
            .values(
                id=challenge_id,
                title=fc["title"],
                description=fc["description"],
                category_id=cat[fc["category_name"]],
                level_id=lvl[fc["level_name"]],
                difficulty=fc["difficulty"],
                challenge_type=ChallengeType.free_code,
                points=fc["points"],
                is_active=True,
                created_by=admin_id,
            )
            .on_conflict_do_nothing()
        )
        result = db.execute(stmt)

        if result.rowcount > 0:
            stmt_detail = (
                pg_insert(FreeCodeDetail)
                .values(
                    id=uuid.uuid4(),
                    challenge_id=challenge_id,
                    instructions=fc["instructions"],
                    language=fc["language"],
                    gemini_prompt=fc.get("gemini_prompt"),
                )
                .on_conflict_do_nothing()
            )
            db.execute(stmt_detail)

    db.commit()
    print("  [seed_challenges] Retos demo insertados correctamente.")
