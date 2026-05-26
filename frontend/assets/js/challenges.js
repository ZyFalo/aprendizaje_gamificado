// =============================================================================
// challenges.js — Listado, filtros, detalle y resolucion de retos
// =============================================================================

window.challengesModule = (function() {
  'use strict';

  let currentFilters = { category_id: '', difficulty: '', challenge_type: '', page: 1 };
  let categoriesCache = [];

  // ── Listado ───────────────────────────────────────────────────────────────

  async function renderList() {
    const app = document.getElementById('app');
    app.innerHTML = `
      <div class="animate-fade-in">
        <div class="mb-6">
          <h1 class="font-heading text-2xl md:text-3xl font-extrabold tracking-tight text-on-surface flex items-center gap-2">
            <span class="material-symbols-outlined text-primary-600" style="font-size:28px">code_blocks</span>
            Retos
          </h1>
          <p class="mt-1 text-slate-400 text-sm">Elige un reto y pon a prueba tus habilidades</p>
        </div>
        <div id="challenges-content">
          <div class="flex flex-col items-center justify-center py-16">
            <div class="spinner spinner--lg"></div>
            <span class="mt-4 text-slate-400 text-sm">Cargando retos...</span>
          </div>
        </div>
      </div>
    `;

    try {
      if (categoriesCache.length === 0) {
        const cats = await api.get('/categories');
        categoriesCache = Array.isArray(cats) ? cats : (cats.items || []);
      }
      await loadChallenges();
    } catch (err) {
      document.getElementById('challenges-content').innerHTML = `
        <div class="flex flex-col items-center justify-center py-16 text-center">
          <span class="material-symbols-outlined text-slate-300" style="font-size:48px">warning</span>
          <p class="mt-4 text-sm text-slate-400">${escapeHtml(err.message)}</p>
          <button onclick="window.challengesModule.renderList()" class="mt-4 px-6 py-2.5 bg-primary-600 text-white text-sm font-medium rounded-xl hover:bg-primary-700 transition-colors active:scale-95">Reintentar</button>
        </div>
      `;
    }
  }

  async function loadChallenges() {
    const container = document.getElementById('challenges-content');
    if (!container) return;

    let params = `?page=${currentFilters.page}&per_page=12`;
    if (currentFilters.category_id) params += `&category_id=${currentFilters.category_id}`;
    if (currentFilters.difficulty) params += `&difficulty=${currentFilters.difficulty}`;
    if (currentFilters.challenge_type) params += `&type=${currentFilters.challenge_type}`;

    const data = await api.get(`/challenges${params}`);
    const challenges = (data.items || []).sort((a, b) => {
      const aLocked = a.locked || a.is_locked ? 1 : 0;
      const bLocked = b.locked || b.is_locked ? 1 : 0;
      if (aLocked !== bLocked) return aLocked - bLocked;
      const aOrder = a.level_display_order || a.level_order || 0;
      const bOrder = b.level_display_order || b.level_order || 0;
      return bOrder - aOrder;
    });

    const hasActiveFilters = currentFilters.category_id || currentFilters.difficulty || currentFilters.challenge_type;

    container.innerHTML = `
      <!-- Filters -->
      <div class="bg-white rounded-2xl border border-slate-100 shadow-sm p-4 mb-6">
        <div class="flex flex-wrap items-center gap-3">
          <select class="pl-4 pr-10 py-2.5 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 bg-white min-w-[200px] appearance-none cursor-pointer bg-no-repeat bg-right" id="filter-category" onchange="window.challengesModule.applyFilter('category_id', this.value)">
            <option value="">Todas las categorias</option>
            ${categoriesCache.map(c => `
              <option value="${c.id}" ${currentFilters.category_id == c.id ? 'selected' : ''}>${escapeHtml(c.name)}</option>
            `).join('')}
          </select>
          <select class="pl-4 pr-10 py-2.5 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 bg-white min-w-[200px] appearance-none cursor-pointer bg-no-repeat bg-right" id="filter-difficulty" onchange="window.challengesModule.applyFilter('difficulty', this.value)">
            <option value="">Todas las dificultades</option>
            <option value="easy" ${currentFilters.difficulty === 'easy' ? 'selected' : ''}>Facil</option>
            <option value="medium" ${currentFilters.difficulty === 'medium' ? 'selected' : ''}>Medio</option>
            <option value="hard" ${currentFilters.difficulty === 'hard' ? 'selected' : ''}>Dificil</option>
          </select>
          <select class="pl-4 pr-10 py-2.5 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 bg-white min-w-[200px] appearance-none cursor-pointer bg-no-repeat bg-right" id="filter-type" onchange="window.challengesModule.applyFilter('challenge_type', this.value)">
            <option value="">Todos los tipos</option>
            <option value="quiz" ${currentFilters.challenge_type === 'quiz' ? 'selected' : ''}>Quiz</option>
            <option value="code_completion" ${currentFilters.challenge_type === 'code_completion' ? 'selected' : ''}>Completar codigo</option>
            <option value="free_code" ${currentFilters.challenge_type === 'free_code' ? 'selected' : ''}>Codigo libre</option>
          </select>
          ${hasActiveFilters ? `
            <button onclick="window.challengesModule.applyFilter('clear')" class="px-3 py-2 text-sm text-slate-500 hover:text-slate-700 flex items-center gap-1 transition-colors">
              <span class="material-symbols-outlined" style="font-size:16px">close</span> Limpiar
            </button>
          ` : ''}
        </div>
      </div>

      <!-- Cards -->
      ${challenges.length > 0 ? `
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          ${challenges.map(c => renderCard(c)).join('')}
        </div>
        ${renderPagination(data, (page) => { currentFilters.page = page; loadChallenges(); })}
      ` : `
        <div class="flex flex-col items-center justify-center py-16 text-center">
          <span class="material-symbols-outlined text-slate-300" style="font-size:48px">search_off</span>
          <h2 class="mt-4 text-lg font-heading font-bold text-slate-600">Sin resultados</h2>
          <p class="mt-2 text-sm text-slate-400">No se encontraron retos con esos filtros</p>
        </div>
      `}
    `;

    bindPagination(container, (page) => { currentFilters.page = page; loadChallenges(); });
  }

  function applyFilter(key, value) {
    if (key === 'clear') {
      currentFilters = { category_id: '', difficulty: '', challenge_type: '', page: 1 };
    } else {
      currentFilters[key] = value;
      currentFilters.page = 1;
    }
    loadChallenges();
  }

  function renderCard(c) {
    const catColor = getCategoryColor(c.category_name || c.category);
    const isLocked = c.locked || c.is_locked;
    const isCompleted = c.completed || c.is_completed;
    const difficultyLabels = { easy: 'Facil', medium: 'Medio', hard: 'Dificil' };
    const levelName = c.level_name || '';

    let statusTag = '';
    if (isCompleted) {
      statusTag = `<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-semibold bg-emerald-50 text-emerald-600"><span class="material-symbols-outlined" style="font-size:12px; font-variation-settings:'FILL' 1">check_circle</span>Completado</span>`;
    } else if (isLocked) {
      statusTag = `<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-semibold bg-slate-100 text-slate-500"><span class="material-symbols-outlined" style="font-size:12px">lock</span>Nivel: ${escapeHtml(levelName)}</span>`;
    } else {
      statusTag = `<span class="inline-flex items-center px-2 py-0.5 rounded-md text-[10px] font-semibold bg-primary-50 text-primary-600">Pendiente</span>`;
    }

    if (isLocked) {
      return `
        <div class="stagger-item bg-slate-50 rounded-2xl border border-slate-200 shadow-sm overflow-hidden opacity-70 cursor-not-allowed relative">
          <div class="absolute top-0 left-0 w-1 h-full bg-slate-300"></div>
          <div class="p-5 pl-4">
            <div class="flex items-center gap-2 mb-2">
              <span class="inline-flex items-center px-2 py-0.5 rounded-md text-[10px] font-semibold" style="background:${catColor}14;color:${catColor}">${escapeHtml(c.category_name || c.category || '')}</span>
              ${statusTag}
            </div>
            <h4 class="text-sm font-semibold text-slate-500 leading-snug">${escapeHtml(c.title)}</h4>
            <p class="text-xs text-slate-400 mt-1 line-clamp-2">${escapeHtml(c.description || '')}</p>
            <div class="flex items-center justify-between mt-3 pt-3 border-t border-slate-200">
              <span class="text-[10px] text-slate-400">${difficultyLabels[c.difficulty] || c.difficulty || ''}</span>
              <span class="flex items-center gap-1 text-xs text-slate-400 font-medium">
                <span class="material-symbols-outlined" style="font-size:14px">stars</span> ${c.points || 0} pts
              </span>
            </div>
            <!-- Lock mini-card -->
            <div class="mt-3 p-2.5 bg-white rounded-lg border border-slate-200 flex items-center gap-2">
              <span class="material-symbols-outlined text-slate-400" style="font-size:16px">lock</span>
              <span class="text-[10px] text-slate-500">Requiere <strong class="text-amber-600">${escapeHtml(levelName)}</strong></span>
            </div>
          </div>
        </div>
      `;
    }

    return `
      <a href="#/challenges/${c.id}" class="stagger-item bg-white rounded-2xl border border-slate-100 shadow-sm hover:shadow-xl hover:-translate-y-1 transition-all duration-300 overflow-hidden no-underline block relative">
        <div class="absolute top-0 left-0 w-1 h-full" style="background:${catColor}"></div>
        <div class="p-5 pl-4">
          <div class="flex items-center gap-2 mb-2">
            <span class="inline-flex items-center px-2 py-0.5 rounded-md text-[10px] font-semibold" style="background:${catColor}14;color:${catColor}">${escapeHtml(c.category_name || c.category || '')}</span>
            ${statusTag}
          </div>
          <h4 class="text-sm font-semibold text-on-surface leading-snug">${escapeHtml(c.title)}</h4>
          <p class="text-xs text-slate-400 mt-1 line-clamp-2">${escapeHtml(c.description || '')}</p>
          <div class="flex items-center justify-between mt-3 pt-3 border-t border-slate-100">
            <span class="text-[10px] text-slate-400">${difficultyLabels[c.difficulty] || c.difficulty || ''}</span>
            <span class="flex items-center gap-1 text-xs text-amber-600 font-semibold">
              <span class="material-symbols-outlined" style="font-size:14px; font-variation-settings:'FILL' 1">stars</span>
              ${c.points || 0} pts
            </span>
          </div>
        </div>
      </a>
    `;
  }

  // ── Detalle / Resolucion ──────────────────────────────────────────────────

  async function renderDetail(id) {
    const app = document.getElementById('app');
    app.innerHTML = `
      <div class="flex flex-col items-center justify-center py-20">
        <div class="spinner spinner--lg"></div>
        <span class="mt-4 text-slate-400 text-sm">Cargando reto...</span>
      </div>
    `;

    try {
      const challenge = await api.get(`/challenges/${id}`);
      renderChallengeDetail(challenge);
    } catch (err) {
      app.innerHTML = `
        <div class="flex flex-col items-center justify-center py-20 animate-fade-in">
          <span class="material-symbols-outlined text-slate-300" style="font-size:48px">warning</span>
          <h2 class="mt-4 text-lg font-heading font-bold text-slate-700">Error</h2>
          <p class="mt-2 text-sm text-slate-400">${escapeHtml(err.message)}</p>
          <a href="#/challenges" class="mt-6 px-6 py-2.5 bg-primary-600 text-white text-sm font-medium rounded-xl hover:bg-primary-700 transition-colors no-underline active:scale-95">Volver a retos</a>
        </div>
      `;
    }
  }

  function renderChallengeDetail(c) {
    const app = document.getElementById('app');
    const catColor = getCategoryColor(c.category_name || c.category);
    const difficultyLabels = { easy: 'Facil', medium: 'Medio', hard: 'Dificil' };
    const typeLabels = { quiz: 'Quiz', code_completion: 'Completar Codigo', free_code: 'Codigo Libre' };
    const isLocked = c.locked || c.is_locked;
    const levelName = c.level_name || c.level || '';

    // ── Blocked view ──
    if (isLocked) {
      app.innerHTML = `
        <div class="max-w-2xl mx-auto animate-fade-in">
          <a href="#/challenges" class="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-primary-600 transition-colors mb-6 no-underline">
            <span class="material-symbols-outlined" style="font-size:16px">arrow_back</span> Volver a retos
          </a>
          <div class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
            <div class="h-1 bg-slate-300"></div>
            <div class="p-8 text-center">
              <div class="flex items-center justify-center gap-2 flex-wrap mb-4">
                <span class="inline-flex items-center px-2 py-0.5 rounded-md text-xs font-semibold" style="background:${catColor}14;color:${catColor}">${escapeHtml(c.category_name || c.category || '')}</span>
                <span class="inline-flex items-center px-2 py-0.5 rounded-md text-xs font-semibold bg-sky-50 text-sky-600">${typeLabels[c.challenge_type] || c.challenge_type}</span>
                <span class="inline-flex items-center px-2 py-0.5 rounded-md text-xs font-semibold bg-slate-100 text-slate-600">${difficultyLabels[c.difficulty] || c.difficulty}</span>
                <span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-semibold bg-amber-50 text-amber-600">
                  <span class="material-symbols-outlined" style="font-size:12px; font-variation-settings:'FILL' 1">stars</span> ${c.points} pts
                </span>
              </div>
              <h1 class="font-heading text-2xl font-extrabold tracking-tight mb-3">${escapeHtml(c.title)}</h1>
              ${c.description ? `<p class="text-slate-400 mb-8">${escapeHtml(c.description)}</p>` : ''}

              <div class="max-w-sm mx-auto p-8 bg-slate-50 rounded-2xl border border-dashed border-slate-200">
                <span class="material-symbols-outlined text-slate-300" style="font-size:48px">lock</span>
                <h2 class="mt-4 font-heading font-bold text-lg text-slate-600">Reto Bloqueado</h2>
                <p class="mt-2 text-sm text-slate-400">
                  Necesitas alcanzar el nivel <strong class="text-amber-600">${escapeHtml(levelName)}</strong> para desbloquear este reto.
                </p>
                <p class="mt-3 text-xs text-slate-400">Sigue completando retos de tu nivel actual para ganar puntos y avanzar.</p>
              </div>
              <button disabled class="mt-6 px-8 py-3 bg-slate-200 text-slate-400 font-semibold rounded-xl cursor-not-allowed flex items-center gap-2 mx-auto">
                <span class="material-symbols-outlined" style="font-size:18px">lock</span> Enviar Respuesta
              </button>
            </div>
          </div>
        </div>
      `;
      return;
    }

    // ── Active challenge form ──
    let formHtml = '';
    if (c.challenge_type === 'quiz') {
      formHtml = renderQuizForm(c);
    } else if (c.challenge_type === 'code_completion') {
      formHtml = renderCodeCompletionForm(c);
    } else if (c.challenge_type === 'free_code') {
      formHtml = renderFreeCodeForm(c);
    }

    const wrapperClass = c.challenge_type === 'free_code' ? 'max-w-6xl' : 'max-w-3xl';

    app.innerHTML = `
      <div class="${wrapperClass} mx-auto animate-fade-in">
        <a href="#/challenges" class="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-primary-600 transition-colors mb-6 no-underline">
          <span class="material-symbols-outlined" style="font-size:16px">arrow_back</span> Volver a retos
        </a>

        <div class="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden">
          <div class="h-1" style="background:${catColor}"></div>
          <div class="p-6 md:p-8">
            <div class="flex items-center gap-2 flex-wrap mb-4">
              <span class="inline-flex items-center px-2 py-0.5 rounded-md text-xs font-semibold" style="background:${catColor}14;color:${catColor}">${escapeHtml(c.category_name || c.category || '')}</span>
              <span class="inline-flex items-center px-2 py-0.5 rounded-md text-xs font-semibold bg-sky-50 text-sky-600">${typeLabels[c.challenge_type] || c.challenge_type}</span>
              <span class="inline-flex items-center px-2 py-0.5 rounded-md text-xs font-semibold bg-slate-100 text-slate-600">${difficultyLabels[c.difficulty] || c.difficulty}</span>
              <span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-semibold bg-amber-50 text-amber-600">
                <span class="material-symbols-outlined" style="font-size:12px; font-variation-settings:'FILL' 1">stars</span> ${c.points} pts
              </span>
            </div>

            <h1 class="font-heading text-xl md:text-2xl font-extrabold tracking-tight mb-3">${escapeHtml(c.title)}</h1>
            ${c.description ? `<p class="text-slate-500 text-sm mb-6">${escapeHtml(c.description)}</p>` : ''}

            ${c.is_completed ? `
              <div class="flex items-center gap-2 px-4 py-3 bg-sky-50 border border-sky-200 rounded-xl mb-6 text-sm text-sky-700">
                <span class="material-symbols-outlined" style="font-size:18px; font-variation-settings:'FILL' 1">check_circle</span>
                Ya completaste este reto. Puedes intentarlo de nuevo para practicar.
              </div>
            ` : ''}

            <form id="challenge-form" data-id="${c.id}" data-type="${c.challenge_type}">
              ${formHtml}
              <div class="mt-6">
                <button type="submit" class="px-8 py-3 bg-primary-600 text-white font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-95 flex items-center gap-2" id="submit-challenge-btn">
                  Enviar Respuesta
                </button>
              </div>
            </form>

            <div id="challenge-result"></div>
          </div>
        </div>
      </div>
    `;

    document.getElementById('challenge-form').addEventListener('submit', handleSubmit);

    // Highlight code blocks if present
    if (c.challenge_type === 'code_completion') {
      setTimeout(() => { if (window.Prism) Prism.highlightAll(); }, 100);
    }
  }

  // ── Formularios por tipo ──────────────────────────────────────────────────

  function renderQuizForm(c) {
    const questions = c.questions || [];
    return questions.map((q, qi) => `
      <div id="question-${qi}" class="p-4 bg-slate-50 rounded-xl border border-slate-200 mb-4 transition-all duration-300">
        <p class="text-sm font-semibold text-on-surface mb-3">
          ${qi + 1}. ${escapeHtml(q.question_text || q.text || q.question)}
        </p>
        <div class="space-y-2">
          ${(q.options || []).map((opt, oi) => `
            <label class="flex items-center gap-3 px-4 py-3 bg-white rounded-lg border border-slate-200 cursor-pointer hover:border-primary-300 hover:bg-primary-50/30 transition-all">
              <input type="radio" name="question_${qi}" value="${oi}" required class="text-primary-600 focus:ring-primary-600">
              <span class="text-sm text-slate-700">${escapeHtml(opt)}</span>
            </label>
          `).join('')}
        </div>
      </div>
    `).join('');
  }

  function renderCodeCompletionForm(c) {
    const template = c.template || c.code_template || '';
    const blanks = c.blanks || c.expected_blanks || [];
    const numBlanks = typeof blanks === 'number' ? blanks : (Array.isArray(blanks) ? blanks.length : 0);
    const blankMatches = template.match(/\{\{\d+\}\}/g) || [];
    const uniqueBlankIds = new Set(blankMatches.map(m => m.replace(/[^\d]/g, '')));
    const blankCount = numBlanks || uniqueBlankIds.size || 1;
    const displayTemplate = template.replace(/\{\{(\d+)\}\}/g, (match, num) => `_____[${num}]`);

    let blanksHtml = '';
    for (let i = 0; i < blankCount; i++) {
      blanksHtml += `
        <div id="blank-${i}" class="flex items-center gap-3 transition-all duration-300">
          <span class="text-xs text-slate-400 font-code flex-shrink-0 w-20">Espacio ${i + 1}</span>
          <input type="text" name="blank_${i}" placeholder="Tu respuesta" required
            class="flex-1 px-3 py-2 border border-slate-200 rounded-lg text-sm font-code focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 transition-colors">
        </div>
      `;
    }

    return `
      <div class="mb-6">
        <label class="block text-sm font-medium text-slate-700 mb-3">Codigo a completar:</label>
        <div class="dark-editor bg-[#1E1E2E] rounded-xl overflow-hidden mb-6">
          <div class="flex items-center gap-2 px-4 py-2.5 bg-[#181825]">
            <div class="flex gap-1.5">
              <div class="w-3 h-3 rounded-full bg-red-400"></div>
              <div class="w-3 h-3 rounded-full bg-yellow-400"></div>
              <div class="w-3 h-3 rounded-full bg-green-400"></div>
            </div>
            <span class="text-xs text-slate-400 ml-2 font-code">template</span>
          </div>
          <pre class="p-4 overflow-x-auto text-sm"><code class="language-javascript">${escapeHtml(displayTemplate)}</code></pre>
        </div>
        <p class="text-xs text-slate-400 mb-4">Completa los espacios en blanco (marcados con _____):</p>
        <div class="space-y-3">
          ${blanksHtml}
        </div>
      </div>
    `;
  }

  function renderFreeCodeForm(c) {
    const instructions = c.instructions || c.description || '';
    const language = (c.language || 'javascript').toLowerCase();
    const langLabels = { html: 'HTML', css: 'CSS', javascript: 'JavaScript', python: 'Python' };
    const langLabel = langLabels[language] || language;
    return `
      <div class="flex flex-col md:flex-row gap-6" data-language="${escapeHtml(language)}">
        <!-- Instructions panel -->
        <div class="md:w-1/3">
          ${instructions ? `
            <div class="bg-slate-50 rounded-xl border border-slate-200 p-4 mb-4">
              <h4 class="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">Instrucciones</h4>
              <p class="text-sm text-slate-600 leading-relaxed whitespace-pre-wrap">${escapeHtml(instructions)}</p>
            </div>
          ` : ''}
          <div>
            <label class="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">Lenguaje</label>
            <span class="inline-flex items-center gap-2 px-3 py-1.5 bg-primary-50 text-primary-700 rounded-lg text-sm font-medium border border-primary-100">
              <span class="material-symbols-outlined text-base">code</span>
              ${escapeHtml(langLabel)}
            </span>
          </div>
        </div>
        <!-- Editor panel -->
        <div class="md:w-2/3">
          <div class="dark-editor bg-[#1E1E2E] rounded-xl overflow-hidden">
            <div class="flex items-center gap-2 px-4 py-2.5 bg-[#181825]">
              <div class="flex gap-1.5">
                <div class="w-3 h-3 rounded-full bg-red-400"></div>
                <div class="w-3 h-3 rounded-full bg-yellow-400"></div>
                <div class="w-3 h-3 rounded-full bg-green-400"></div>
              </div>
              <span class="text-xs text-slate-400 ml-2 font-code">codigo.js</span>
            </div>
            <textarea id="free-code-textarea" rows="16" required placeholder="Escribe tu codigo aqui..."
              class="w-full p-4 bg-transparent text-slate-100 text-sm font-code resize-y border-0 focus:ring-0 focus:outline-none placeholder-slate-500"
              style="min-height:300px"></textarea>
          </div>
        </div>
      </div>
    `;
  }

  // ── Submit ────────────────────────────────────────────────────────────────

  async function handleSubmit(e) {
    e.preventDefault();
    const form = e.target;
    const id = form.dataset.id;
    const type = form.dataset.type;
    const btn = document.getElementById('submit-challenge-btn');
    const resultDiv = document.getElementById('challenge-result');

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner spinner--sm"></span> Enviando...';
    resultDiv.innerHTML = '';

    let body = {};

    try {
      if (type === 'quiz') {
        const answers = [];
        const questions = form.querySelectorAll('[name^="question_"]');
        const questionNames = new Set();
        questions.forEach(q => questionNames.add(q.name));

        questionNames.forEach(name => {
          const selected = form.querySelector(`[name="${name}"]:checked`);
          answers.push(selected ? parseInt(selected.value) : -1);
        });

        body = { answers };
      } else if (type === 'code_completion') {
        const blanks = [];
        let i = 0;
        while (form.querySelector(`[name="blank_${i}"]`)) {
          blanks.push(form.querySelector(`[name="blank_${i}"]`).value);
          i++;
        }
        body = { answers: blanks };
      } else if (type === 'free_code') {
        const code = document.getElementById('free-code-textarea').value;
        const langContainer = form.querySelector('[data-language]');
        const language = langContainer ? langContainer.dataset.language : 'javascript';
        body = { code, language };
      }

      const result = await api.post(`/challenges/${id}/submit`, body);
      renderResult(result, type);
    } catch (err) {
      if (err.status === 503) {
        resultDiv.innerHTML = `
          <div class="mt-6 flex items-center gap-2 px-4 py-3 bg-amber-50 border border-amber-200 rounded-xl text-sm text-amber-700 animate-fade-in">
            <span class="material-symbols-outlined" style="font-size:18px">smart_toy</span>
            El servicio de IA no esta disponible en este momento. Tus puntos fueron otorgados igualmente.
          </div>
        `;
      } else {
        showToast(err.message || 'Error al enviar', 'error');
      }
    } finally {
      btn.disabled = false;
      btn.innerHTML = 'Enviar Respuesta';
    }
  }

  function renderResult(result, type) {
    const resultDiv = document.getElementById('challenge-result');
    const earned = result.points_earned || result.points || 0;
    const isCorrect = result.completed !== undefined ? result.completed : (result.is_correct !== undefined ? result.is_correct : (earned > 0));
    const newLevel = result.new_level;
    const newBadges = result.new_badges || [];

    // Feedback: reset previous colors then mark quiz questions
    if (type === 'quiz' && result.question_results) {
      // Limpiar colores previos de todas las preguntas
      result.question_results.forEach((qr) => {
        const idx = qr.question_index !== undefined ? qr.question_index : qr.index;
        const qEl = document.getElementById(`question-${idx}`);
        if (qEl) {
          qEl.classList.remove('border-emerald-400', 'bg-emerald-50/50', 'border-rose-400', 'bg-rose-50/50');
          qEl.classList.add('border-slate-200');
          qEl.style.opacity = '';
          qEl.style.pointerEvents = '';
          qEl.querySelectorAll('input[type=radio]').forEach(r => { r.disabled = false; });
        }
      });
      // Aplicar nuevos colores
      result.question_results.forEach((qr) => {
        const idx = qr.question_index !== undefined ? qr.question_index : qr.index;
        const isQCorrect = qr.correct !== undefined ? qr.correct : qr.is_correct;
        const qEl = document.getElementById(`question-${idx}`);
        if (qEl) {
          if (isQCorrect) {
            qEl.classList.remove('border-slate-200');
            qEl.classList.add('border-emerald-400', 'bg-emerald-50/50');
            // Bloquear radios de preguntas correctas
            qEl.querySelectorAll('input[type=radio]').forEach(r => { r.disabled = true; });
            qEl.style.opacity = '0.7';
            qEl.style.pointerEvents = 'none';
          } else {
            qEl.classList.remove('border-slate-200');
            qEl.classList.add('border-rose-400', 'bg-rose-50/50');
          }
        }
      });
    }

    // Feedback: reset and mark code_completion blanks
    if (type === 'code_completion' && result.blank_results) {
      // Limpiar colores previos
      result.blank_results.forEach((br) => {
        const idx = br.blank_index !== undefined ? br.blank_index : br.index;
        const blankEl = document.getElementById(`blank-${idx}`);
        if (blankEl) {
          const input = blankEl.querySelector('input');
          if (input) {
            input.classList.remove('border-emerald-400', 'ring-emerald-100', 'border-rose-400', 'ring-rose-100', 'ring-2');
            input.classList.add('border-slate-200');
            input.disabled = false;
            input.style.opacity = '';
          }
        }
      });
      result.blank_results.forEach((br) => {
        const idx = br.blank_index !== undefined ? br.blank_index : br.index;
        const isBCorrect = br.correct !== undefined ? br.correct : br.is_correct;
        const blankEl = document.getElementById(`blank-${idx}`);
        if (blankEl) {
          const input = blankEl.querySelector('input');
          if (input) {
            input.classList.remove('border-slate-200');
            if (isBCorrect) {
              input.classList.add('border-emerald-400', 'ring-2', 'ring-emerald-100');
              input.disabled = true;
              input.style.opacity = '0.7';
            } else {
              input.classList.add('border-rose-400', 'ring-2', 'ring-rose-100');
            }
          }
        }
      });
    }

    // IA feedback for free_code
    let feedbackHtml = '';
    if (type === 'free_code' && result.feedback) {
      feedbackHtml = `
        <div class="mt-6 bg-white border border-primary-100 rounded-xl overflow-hidden animate-fade-in">
          <div class="flex items-center gap-2 px-5 py-3 bg-primary-50">
            <span class="material-symbols-outlined text-primary-600" style="font-size:20px">psychology</span>
            <span class="text-sm font-semibold text-primary-700">Feedback de IA</span>
          </div>
          <div class="p-5 text-sm text-slate-600 leading-relaxed whitespace-pre-wrap">${escapeHtml(result.feedback)}</div>
        </div>
      `;
    }

    let badgesHtml = '';
    if (newBadges.length > 0) {
      badgesHtml = `
        <div class="mt-4 flex flex-wrap items-center gap-2">
          <span class="text-xs text-slate-400">Nuevas insignias:</span>
          ${newBadges.map(b => `
            <span class="inline-flex items-center gap-1 px-3 py-1 bg-amber-50 text-amber-700 rounded-full text-xs font-semibold">
              <span class="material-symbols-outlined" style="font-size:14px; font-variation-settings:'FILL' 1">military_tech</span>
              ${escapeHtml(b.name)}
            </span>
          `).join('')}
        </div>
      `;
    }

    // Show result as Bootstrap modal popup
    const levelName = newLevel && typeof newLevel === 'object' ? newLevel.name : newLevel;

    const modalBody = `
      <div class="text-center py-4">
        <div class="mx-auto w-16 h-16 rounded-full flex items-center justify-center mb-4 ${isCorrect ? 'bg-emerald-100' : 'bg-rose-100'}">
          <span class="material-symbols-outlined ${isCorrect ? 'text-emerald-500' : 'text-rose-500'}" style="font-size:36px; font-variation-settings:'FILL' 1">${isCorrect ? 'check_circle' : 'cancel'}</span>
        </div>
        <h3 class="font-heading text-2xl font-extrabold ${isCorrect ? 'text-emerald-700' : 'text-rose-700'} mb-2">
          ${isCorrect ? 'Correcto!' : 'Incorrecto'}
        </h3>
        ${isCorrect && earned > 0 ? `<p class="text-amber-600 font-bold text-lg mb-3">+${earned} puntos</p>` : ''}
        ${isCorrect && earned === 0 ? '<p class="text-slate-400 text-sm mb-3">Ya habias completado este reto. Sin puntos adicionales.</p>' : ''}
        ${!isCorrect ? '<p class="text-slate-400 text-sm mb-3">Revisa tus respuestas e intentalo de nuevo.</p>' : ''}
        ${levelName ? `
          <div class="mt-3 p-3 bg-amber-50 rounded-xl inline-flex items-center gap-2 text-amber-700 font-semibold text-sm">
            <span class="material-symbols-outlined" style="font-size:18px; font-variation-settings:'FILL' 1">celebration</span>
            Subiste al nivel: ${escapeHtml(levelName)}
          </div>
        ` : ''}
        ${newBadges.length > 0 ? `
          <div class="mt-4">
            <p class="text-xs text-slate-400 mb-2">Nuevas insignias desbloqueadas</p>
            <div class="flex flex-wrap justify-center gap-2">
              ${newBadges.map(b => `
                <span class="inline-flex items-center gap-1 px-3 py-1.5 bg-primary-50 text-primary-700 rounded-full text-xs font-semibold">
                  <span class="material-symbols-outlined" style="font-size:14px; font-variation-settings:'FILL' 1">military_tech</span>
                  ${escapeHtml(b.name)}
                </span>
              `).join('')}
            </div>
          </div>
        ` : ''}
      </div>
    `;

    const hasFeedback = type === 'free_code' && !!result.feedback;
    const modalFooter = `
      <div class="w-full flex justify-center items-center gap-3 pb-2 flex-wrap">
        ${isCorrect ? `
          ${hasFeedback ? `
            <button type="button" data-bs-dismiss="modal" class="px-5 py-2.5 bg-white text-primary-700 text-sm font-medium rounded-xl border border-primary-200 hover:bg-primary-50 transition-colors">
              <span class="material-symbols-outlined" style="font-size:16px; vertical-align:middle">psychology</span> Ver feedback IA
            </button>
          ` : ''}
          <a href="#/challenges" onclick="hideModal()" class="px-5 py-2.5 bg-primary-600 text-white text-sm font-medium rounded-xl hover:bg-primary-700 transition-colors no-underline">
            <span class="material-symbols-outlined" style="font-size:16px; vertical-align:middle">arrow_forward</span> Volver a Retos
          </a>
        ` : `
          <button type="button" data-bs-dismiss="modal" class="px-5 py-2.5 bg-primary-600 text-white text-sm font-medium rounded-xl hover:bg-primary-700 transition-colors">
            Intentar de nuevo
          </button>
        `}
      </div>
    `;

    showModal({ title: '', body: modalBody, footer: modalFooter });

    // Also show IA feedback inline below the form (only for free_code)
    if (feedbackHtml) {
      resultDiv.innerHTML = feedbackHtml;
      resultDiv.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }

  return {
    renderList,
    renderDetail,
    applyFilter,
  };
})();
