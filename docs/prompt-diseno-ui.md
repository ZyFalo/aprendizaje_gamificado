# Prompt para Diseño UI — Aprendizaje Gamificado

Usa este prompt en cualquier herramienta de diseño con IA (Figma AI, Midjourney, v0, Galileo AI, Uizard, etc.) para generar las interfaces principales de la plataforma.

---

## El Prompt

Diseña las interfaces de escritorio de una plataforma web educativa llamada "Aprendizaje Gamificado". Es una aplicación donde estudiantes universitarios aprenden programación resolviendo retos interactivos, ganan puntos, suben de nivel y desbloquean insignias. Incluye un módulo de revisión de código con inteligencia artificial.

La plataforma tiene 3 roles de usuario: Estudiante, Docente y Administrador. El estudiante es el usuario principal. El docente crea retos y monitorea el progreso de sus estudiantes. El administrador gestiona todo el sistema.

Tienes total libertad creativa en la estética visual: paleta de colores, tipografía, iconografía, espaciado y estilo general. Lo único que debe transmitir es que es una plataforma educativa gamificada — debe sentirse motivadora, moderna y dinámica, como un videojuego de aprendizaje. Evita que se vea genérica o corporativa.

Diseña las siguientes pantallas para vista de escritorio (1440px de ancho), usando mock data realista en español:

---

### Pantalla 1: Landing Page (pública)

Página de bienvenida para visitantes no registrados.

Contenido:
- Navegación superior con logo de la plataforma y dos botones: "Iniciar Sesión" y "Registrarse"
- Sección hero con un título llamativo que invite a aprender programación de forma divertida, un subtítulo descriptivo y un botón CTA principal hacia el registro
- Sección de 3 características destacadas de la plataforma:
  - Retos por nivel: los estudiantes avanzan resolviendo desafíos de dificultad progresiva
  - Insignias y logros: sistema de recompensas visuales que motivan el progreso
  - Revisión con IA: un asistente de inteligencia artificial revisa el código del estudiante y da retroalimentación
- El diseño debe generar entusiasmo y confianza para que el visitante quiera registrarse

Mock data: el título y subtítulo deben estar en español y ser motivadores.

---

### Pantalla 2: Dashboard del Estudiante

Panel principal que ve el estudiante al iniciar sesión. Es el resumen de todo su progreso.

Contenido:
- Navegación superior con logo, items de menú (Dashboard, Retos, Progreso, Insignias, Código) y dropdown de perfil con nombre del usuario
- Saludo personalizado: "Hola, {nombre del estudiante}"
- 4 tarjetas de estadísticas en fila:
  - Puntos totales (número con icono de estrella)
  - Nivel actual (nombre del nivel, ej: "Aprendiz")
  - Retos completados (número)
  - Insignias obtenidas (número)
- Barra de progreso hacia el siguiente nivel: muestra el nivel actual, el siguiente, el porcentaje de avance y cuántos puntos faltan (ej: "Aprendiz → Intermedio, 60%, 30/50 puntos")
- Sección "Insignias Recientes": las últimas 5 insignias ganadas, cada una con icono, nombre y una descripción corta de cómo se obtuvo
- Sección "Retos Disponibles": 3-5 tarjetas de retos que el estudiante puede resolver ahora, cada una con categoría de programación (HTML, CSS, JavaScript, Python), dificultad (Fácil, Medio, Difícil), puntos que otorga y tipo de reto

Mock data:
- Estudiante: "Carlos Estudiante", nivel "Aprendiz", 85 puntos, 7 retos completados, 3 insignias
- Progreso: Aprendiz → Intermedio, 85/150 puntos (57%)
- Insignias: "Primer Paso" (completó su primer reto), "Nivel Aprendiz" (alcanzó el nivel), "Maestro de HTML" (completó 5 retos de HTML)
- Retos: mezcla de categorías y tipos

---

### Pantalla 3: Listado de Retos

Catálogo completo de todos los retos disponibles para el estudiante.

Contenido:
- Título de página: "Retos"
- Fila de filtros: 3 selectores desplegables
  - Categoría: Todas, HTML, CSS, JavaScript, Python (cada categoría tiene un color asignado)
  - Dificultad: Todas, Fácil, Medio, Difícil
  - Tipo: Todos, Quiz, Completar Código, Código Libre
- Cuadrícula de tarjetas de retos (3 columnas). Cada tarjeta muestra:
  - Barra superior de color según categoría
  - Etiqueta de categoría (con color) y etiqueta de dificultad
  - Título del reto
  - Puntos que otorga (con icono de estrella)
  - Estado del reto:
    - "Completado" con checkmark verde (si ya lo resolvió)
    - "Pendiente" en color primario (si puede resolverlo)
    - "Bloqueado" con candado y nombre del nivel requerido (si su nivel no es suficiente). Las tarjetas bloqueadas deben verse atenuadas, con opacidad baja y no ser clickeables
- Controles de paginación al final
- Los retos desbloqueados deben aparecer primero, los bloqueados al final

Mock data: 12 retos distribuidos entre las 4 categorías, 3 dificultades y 3 tipos. Incluir al menos 2 completados, 6 pendientes y 4 bloqueados.

---

### Pantalla 4: Resolución de Reto — Quiz

Vista donde el estudiante resuelve un reto de tipo quiz (preguntas de opción múltiple).

Contenido:
- Botón "Volver a retos"
- Tarjeta principal del reto con:
  - Barra de color de categoría en la parte superior
  - Etiquetas: categoría, tipo ("Quiz"), dificultad, puntos
  - Título del reto (ej: "Quiz básico de CSS")
  - Descripción/instrucciones del reto
- Formulario con 3 preguntas de opción múltiple:
  - Cada pregunta tiene un número, texto de la pregunta y 4 opciones como radio buttons
  - Las preguntas están en tarjetas individuales con borde sutil
- Botón "Enviar Respuesta" al final
- Debajo del botón: área de resultado (mostrar estado post-envío):
  - Mensaje de resultado: "Incorrecto" con icono X
  - Las preguntas correctas tienen borde verde, las incorrectas borde rojo (sin revelar la respuesta correcta)
  - Puntos: "0 puntos ganados"

Mock data:
- Reto: "Quiz básico de CSS", categoría CSS (color azul), dificultad Fácil, 10 puntos
- Pregunta 1: "¿Cuál propiedad CSS cambia el color del texto?" — opciones: color, text-color, font-color, text-style
- Pregunta 2: "¿Cómo se selecciona un elemento con id 'titulo' en CSS?" — opciones: #titulo, .titulo, titulo, *titulo
- Pregunta 3: "¿Qué propiedad controla el tamaño de la fuente?" — opciones: font-size, text-size, font-style, text-font
- Estado: el estudiante respondió mal la pregunta 1 y 2, bien la 3

---

### Pantalla 5: Resolución de Reto — Completar Código

Vista donde el estudiante resuelve un reto de tipo completar código (fill-in-the-blanks).

Contenido:
- Misma estructura de tarjeta que el quiz (botón volver, etiquetas, título, descripción)
- Bloque de código con formato monoespaciado que muestra un fragmento de código con espacios en blanco marcados visualmente (ej: _____[1], _____[2])
- Debajo del código: campos de texto para cada espacio en blanco
  - Cada campo tiene etiqueta "Espacio 1 _____[1]", "Espacio 2 _____[2]", etc.
- Botón "Enviar Respuesta"
- Área de resultado post-envío: los campos correctos con borde verde, los incorrectos con borde rojo

Mock data:
- Reto: "Completar bucle Python", categoría Python (color azul oscuro), dificultad Medio, 25 puntos
- Código template:
  ```
  _____[1] i in _____[2](1, 6):
      print(i)
  ```
- Respuestas esperadas: "for", "range"
- Estado: el estudiante escribió "for" (correcto) y "list" (incorrecto)

---

### Pantalla 6: Resolución de Reto — Código Libre

Vista donde el estudiante resuelve un reto de código libre con revisión de IA.

Contenido:
- Misma estructura de tarjeta (botón volver, etiquetas, título, descripción)
- Tarjeta con instrucciones específicas del ejercicio
- Selector desplegable de lenguaje: HTML, CSS, JavaScript, Python
- Área de texto grande (textarea) para que el estudiante escriba su código, con fuente monoespaciada
- Botón "Enviar Respuesta"
- Área de resultado post-envío:
  - Mensaje: "Correcto! +25 puntos"
  - Sección "Feedback de IA" con la retroalimentación del asistente inteligente en texto plano, organizado en párrafos y listas, dando consejos constructivos sobre el código

Mock data:
- Reto: "Calculadora básica en Python", categoría Python, dificultad Difícil, 50 puntos
- Instrucciones: "Crea una función llamada 'calculadora' que reciba dos números y un operador (+, -, *, /) y retorne el resultado"
- Código del estudiante (pre-llenado como ejemplo):
  ```python
  def calculadora(a, b, op):
      if op == '+':
          return a + b
      elif op == '-':
          return a - b
  ```
- Feedback IA: retroalimentación constructiva en español indicando que faltan los operadores * y /, sugiriendo manejar la división por cero, y felicitando la estructura general

---

### Pantalla 7: Galería de Insignias

Colección visual de todas las insignias del sistema, separadas entre obtenidas y por obtener.

Contenido:
- Título: "Insignias"
- Subtítulo: "Has desbloqueado 3 de 11 insignias"
- Barra de progreso total (3/11 = 27%)
- Sección "Obtenidas": tarjetas de insignias ganadas con efecto visual destacado (brillo, color, animación sutil). Cada tarjeta muestra:
  - Icono/emoji grande
  - Nombre de la insignia
  - Descripción de cómo se obtuvo
  - Fecha en que se ganó
- Sección "Por Obtener": tarjetas de insignias no ganadas con aspecto atenuado/desaturado. Cada tarjeta muestra:
  - Icono con opacidad baja o signo de interrogación
  - Nombre de la insignia
  - Pista de cómo desbloquearla (ej: "Completa 5 retos de CSS")

Mock data:
- Obtenidas (3): "Primer Paso" (completar primer reto, 15 mar 2026), "Nivel Novato" (alcanzar nivel Novato, 15 mar 2026), "Nivel Aprendiz" (alcanzar nivel Aprendiz, 20 mar 2026)
- Por obtener (8): "Racha de 5" (completar 5 retos), "Maestro de HTML" (completar 5 retos de HTML), "Maestro de CSS", "Maestro de JavaScript", "Maestro de Python", "Nivel Intermedio", "Nivel Avanzado", "Nivel Experto"

---

### Notas generales para todas las pantallas

- Idioma: todo el contenido visible debe estar en español
- Vista: escritorio (1440px de ancho)
- La navegación superior debe ser consistente en todas las pantallas autenticadas
- El diseño debe comunicar progreso, logro y motivación — es un juego educativo
- Cada categoría de programación tiene un color distintivo (HTML=naranja, CSS=azul, JavaScript=amarillo, Python=azul oscuro)
- Los estados de los retos (completado/pendiente/bloqueado) deben ser visualmente distinguibles de un vistazo
- Las insignias obtenidas deben sentirse como un logro valioso, las no obtenidas como un objetivo a alcanzar
