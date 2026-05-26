// =============================================================================
// admin.js — Panel completo de administracion
// =============================================================================

window.adminModule = (function() {
  'use strict';

  let currentSection = 'students';

  function render(section) {
    if (section) currentSection = section;
    const app = document.getElementById('app');
    const user = window.appState.user;
    const isAdmin = user && user.role === 'admin';

    const sections = [
      { id: 'students', label: 'Estudiantes', icon: 'people' },
      { id: 'challenges', label: 'Retos', icon: 'code_blocks' },
    ];

    if (isAdmin) {
      sections.push(
        { id: 'badges', label: 'Insignias', icon: 'military_tech' },
        { id: 'levels', label: 'Niveles', icon: 'leaderboard' },
        { id: 'categories', label: 'Categorias', icon: 'folder' },
        { id: 'teachers', label: 'Crear Docente', icon: 'person_add' },
      );
    }

    app.innerHTML = `
      <div class="animate-fade-in">
        <div id="admin-content">
          <div class="flex flex-col items-center justify-center py-16">
            <div class="spinner spinner--lg"></div>
          </div>
        </div>
      </div>
    `;

    loadSection(currentSection);
  }

  function loadSection(section) {
    switch (section) {
      case 'students':   loadStudents(); break;
      case 'challenges': loadChallengesAdmin(); break;
      case 'badges':     loadBadgesAdmin(); break;
      case 'levels':     loadLevels(); break;
      case 'categories': loadCategories(); break;
      case 'teachers':   renderCreateTeacher(); break;
    }
  }

  // ── Confirm delete helper (Bootstrap modal) ──────────────────────────────

  function confirmDelete(message, onConfirm) {
    showModal({
      title: '<span class="flex items-center gap-2 text-rose-600"><span class="material-symbols-outlined" style="font-size:22px">warning</span> Confirmar eliminacion</span>',
      body: `<p class="text-sm text-slate-600">${message}</p>`,
      footer: `
        <button type="button" class="px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 transition-colors" data-bs-dismiss="modal">Cancelar</button>
        <button type="button" class="px-5 py-2 bg-rose-600 text-white text-sm font-semibold rounded-xl hover:bg-rose-700 transition-colors" id="confirm-delete-btn">Eliminar</button>
      `
    });
    setTimeout(() => {
      const btn = document.getElementById('confirm-delete-btn');
      if (btn) btn.addEventListener('click', () => { hideModal(); onConfirm(); });
    }, 100);
  }

  // ======================================================================
  // ESTUDIANTES
  // ======================================================================

  let studentsPage = 1;

  async function loadStudents() {
    const content = document.getElementById('admin-content');
    content.innerHTML = '<div class="flex justify-center py-16"><div class="spinner spinner--lg"></div></div>';

    try {
      const data = await api.get(`/users?page=${studentsPage}&per_page=15`);
      const users = data.items || data;

      content.innerHTML = `
        <h2 class="font-heading font-bold text-lg mb-4">Gestion de Estudiantes</h2>
        <div class="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden">
          <div class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead>
                <tr class="bg-slate-50 border-b border-slate-100">
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Nombre</th>
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Email</th>
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Rol</th>
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Nivel</th>
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Puntos</th>
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Retos</th>
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Estado</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100">
                ${(Array.isArray(users) ? users : []).map(u => `
                  <tr class="hover:bg-slate-50/50 transition-colors cursor-pointer" onclick="window.adminModule.viewStudent('${u.id}')">
                    <td class="px-4 py-3 font-semibold text-on-surface">${escapeHtml(u.name || '-')}</td>
                    <td class="px-4 py-3 text-slate-500">${escapeHtml(u.email)}</td>
                    <td class="px-4 py-3">
                      <span class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold ${u.role === 'admin' ? 'bg-amber-100 text-amber-700' : u.role === 'teacher' ? 'bg-sky-100 text-sky-700' : 'bg-primary-100 text-primary-700'}">${u.role}</span>
                    </td>
                    <td class="px-4 py-3 text-slate-500">${escapeHtml(u.level_name || u.level || '-')}</td>
                    <td class="px-4 py-3 text-slate-500">${u.total_points || u.points || 0}</td>
                    <td class="px-4 py-3 text-slate-500">${u.completed_challenges || u.challenges_completed || 0}</td>
                    <td class="px-4 py-3">
                      ${u.is_active !== false
                        ? '<span class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-100 text-emerald-700">Activo</span>'
                        : '<span class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-rose-100 text-rose-700">Inactivo</span>'
                      }
                    </td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>
        ${data.total_pages ? renderPagination(data, (p) => { studentsPage = p; loadStudents(); }) : ''}
      `;

      if (data.total_pages) bindPagination(content, (p) => { studentsPage = p; loadStudents(); });
    } catch (err) {
      content.innerHTML = `<div class="flex items-center gap-2 px-4 py-3 bg-rose-50 border border-rose-200 rounded-xl text-sm text-rose-700"><span class="material-symbols-outlined" style="font-size:18px">warning</span> ${escapeHtml(err.message)}</div>`;
    }
  }

  async function viewStudent(userId) {
    const content = document.getElementById('admin-content');
    content.innerHTML = '<div class="flex justify-center py-16"><div class="spinner spinner--lg"></div></div>';

    try {
      const [user, progress, completions] = await Promise.all([
        api.get(`/users/${userId}`),
        api.get(`/progress/${userId}`).catch(() => null),
        api.get(`/users/${userId}/completions`).catch(() => ({ items: [] })),
      ]);

      const comps = completions.items || completions || [];
      const levelObj = progress ? (progress.level || progress.current_level || {}) : {};
      const levelName = typeof levelObj === 'string' ? levelObj : (levelObj.name || '-');
      const catProgress = progress ? (progress.completions_by_category || []) : [];
      const completedCount = comps.length || catProgress.reduce((sum, c) => sum + (c.completed_count || 0), 0);

      content.innerHTML = `
        <button class="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-primary-600 transition-colors mb-6" onclick="window.adminModule.render('students')">
          <span class="material-symbols-outlined" style="font-size:16px">arrow_back</span> Volver
        </button>
        <h2 class="font-heading font-bold text-xl mb-1">${escapeHtml(user.name || user.email)}</h2>
        <p class="text-sm text-slate-400 mb-6">${escapeHtml(user.email)} &bull; ${user.role}</p>

        ${progress ? `
          <div class="grid grid-cols-3 gap-4 mb-6">
            <div class="bg-white rounded-xl border border-slate-100 p-4 text-center shadow-sm">
              <div class="text-xl font-heading font-bold text-on-surface">${progress.total_points || 0}</div>
              <div class="text-xs text-slate-400">Puntos</div>
            </div>
            <div class="bg-white rounded-xl border border-slate-100 p-4 text-center shadow-sm">
              <div class="text-xl font-heading font-bold text-on-surface">${escapeHtml(levelName)}</div>
              <div class="text-xs text-slate-400">Nivel</div>
            </div>
            <div class="bg-white rounded-xl border border-slate-100 p-4 text-center shadow-sm">
              <div class="text-xl font-heading font-bold text-on-surface">${completedCount}</div>
              <div class="text-xs text-slate-400">Retos completados</div>
            </div>
          </div>
        ` : ''}

        <h3 class="font-heading font-bold text-base mb-4">Historial de Retos</h3>
        ${comps.length > 0 ? `
          <div class="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden">
            <div class="overflow-x-auto">
              <table class="w-full text-sm">
                <thead><tr class="bg-slate-50 border-b border-slate-100">
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Reto</th>
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Categoria</th>
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Dificultad</th>
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Puntos</th>
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Fecha</th>
                </tr></thead>
                <tbody class="divide-y divide-slate-100">
                  ${comps.map(c => `
                    <tr class="hover:bg-slate-50/50 transition-colors">
                      <td class="px-4 py-3 font-medium text-on-surface">${escapeHtml(c.title || c.challenge_title || '')}</td>
                      <td class="px-4 py-3 text-slate-500">${escapeHtml(c.category || '-')}</td>
                      <td class="px-4 py-3 text-slate-500">${escapeHtml(c.difficulty || '-')}</td>
                      <td class="px-4 py-3 text-slate-500">${c.points_earned || 0}</td>
                      <td class="px-4 py-3 text-slate-500">${formatDate(c.completed_at || c.created_at)}</td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          </div>
        ` : '<p class="text-sm text-slate-400">Sin completions registradas</p>'}
      `;
    } catch (err) {
      content.innerHTML = `<div class="flex items-center gap-2 px-4 py-3 bg-rose-50 border border-rose-200 rounded-xl text-sm text-rose-700"><span class="material-symbols-outlined" style="font-size:18px">warning</span> ${escapeHtml(err.message)}</div>`;
    }
  }

  // ======================================================================
  // RETOS (CRUD)
  // ======================================================================

  let challengesAdminPage = 1;

  async function loadChallengesAdmin() {
    const content = document.getElementById('admin-content');
    content.innerHTML = '<div class="flex justify-center py-16"><div class="spinner spinner--lg"></div></div>';

    try {
      const data = await api.get(`/challenges?page=${challengesAdminPage}&per_page=15`);
      const items = data.items || [];

      content.innerHTML = `
        <div class="flex items-center justify-between mb-4">
          <h2 class="font-heading font-bold text-lg">Gestion de Retos</h2>
          <button onclick="window.adminModule.showChallengeForm()" class="px-4 py-2 bg-primary-600 text-white text-sm font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-95 flex items-center gap-1.5">
            <span class="material-symbols-outlined" style="font-size:16px">add</span> Nuevo Reto
          </button>
        </div>
        <div class="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden">
          <div class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead><tr class="bg-slate-50 border-b border-slate-100">
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Titulo</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Tipo</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Categoria</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Dificultad</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Puntos</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Accion</th>
              </tr></thead>
              <tbody class="divide-y divide-slate-100">
                ${items.map(c => `
                  <tr class="hover:bg-slate-50/50 transition-colors">
                    <td class="px-4 py-3 font-semibold text-on-surface">${escapeHtml(c.title)}</td>
                    <td class="px-4 py-3"><span class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-sky-100 text-sky-700">${c.challenge_type}</span></td>
                    <td class="px-4 py-3 text-slate-500">${escapeHtml(c.category_name || '-')}</td>
                    <td class="px-4 py-3 text-slate-500">${c.difficulty}</td>
                    <td class="px-4 py-3 text-slate-500">${c.points}</td>
                    <td class="px-4 py-3">
                      <div class="flex items-center gap-2">
                        <button onclick="window.adminModule.showChallengeForm('${c.id}')" class="p-1.5 text-slate-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-colors" title="Editar">
                          <span class="material-symbols-outlined" style="font-size:16px">edit</span>
                        </button>
                        <button onclick="window.adminModule.deleteChallenge('${c.id}')" class="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors" title="Eliminar">
                          <span class="material-symbols-outlined" style="font-size:16px">delete</span>
                        </button>
                      </div>
                    </td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>
        ${data.total_pages ? renderPagination(data, (p) => { challengesAdminPage = p; loadChallengesAdmin(); }) : ''}
        <div id="challenge-form-area"></div>
      `;

      if (data.total_pages) bindPagination(content, (p) => { challengesAdminPage = p; loadChallengesAdmin(); });
    } catch (err) {
      content.innerHTML = `<div class="flex items-center gap-2 px-4 py-3 bg-rose-50 border border-rose-200 rounded-xl text-sm text-rose-700"><span class="material-symbols-outlined" style="font-size:18px">warning</span> ${escapeHtml(err.message)}</div>`;
    }
  }

  async function showChallengeForm(id) {
    let challenge = null;
    let categories = [];
    let levels = [];
    try {
      const [catsData, levelsData] = await Promise.all([
        api.get('/categories'),
        api.get('/levels'),
      ]);
      categories = Array.isArray(catsData) ? catsData : (catsData.items || []);
      levels = Array.isArray(levelsData) ? levelsData : (levelsData.items || []);
      if (id) challenge = await api.get(`/challenges/${id}`);
    } catch (err) {
      showToast(err.message, 'error');
      return;
    }

    const isEdit = !!challenge;
    const formArea = document.getElementById('challenge-form-area') || document.getElementById('admin-content');

    formArea.innerHTML = `
      <div id="admin-form-scroll-target" class="mt-8 bg-white rounded-2xl border border-slate-100 shadow-sm p-6">
        <h3 class="font-heading font-bold text-lg mb-4">${isEdit ? 'Editar Reto' : 'Nuevo Reto'}</h3>
        ${isEdit ? '<div class="flex items-center gap-2 px-4 py-3 bg-amber-50 border border-amber-200 rounded-xl text-sm text-amber-700 mb-4"><span class="material-symbols-outlined" style="font-size:18px">warning</span> El tipo de reto no se puede cambiar si ya existen completions.</div>' : ''}
        <form id="admin-challenge-form" class="space-y-4">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Titulo</label>
              <input name="title" value="${escapeHtml(challenge?.title || '')}" required class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
            </div>
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Puntos</label>
              <input name="points" type="number" min="0" value="${challenge?.points || 10}" required class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
            </div>
          </div>
          <div>
            <label class="block text-sm font-medium text-slate-700 mb-1.5">Descripcion</label>
            <textarea name="description" rows="3" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">${escapeHtml(challenge?.description || '')}</textarea>
          </div>
          <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Categoria</label>
              <select name="category_id" required class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 bg-white">
                <option value="">Seleccionar...</option>
                ${categories.map(c => `<option value="${c.id}" ${challenge?.category_id == c.id ? 'selected' : ''}>${escapeHtml(c.name)}</option>`).join('')}
              </select>
            </div>
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Dificultad</label>
              <select name="difficulty" required class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 bg-white">
                <option value="easy" ${challenge?.difficulty === 'easy' ? 'selected' : ''}>Facil</option>
                <option value="medium" ${challenge?.difficulty === 'medium' ? 'selected' : ''}>Medio</option>
                <option value="hard" ${challenge?.difficulty === 'hard' ? 'selected' : ''}>Dificil</option>
              </select>
            </div>
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Tipo</label>
              <select name="challenge_type" id="admin-challenge-type" ${isEdit ? 'disabled' : ''} required onchange="window.adminModule.updateTypeFields()" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 bg-white">
                <option value="quiz" ${challenge?.challenge_type === 'quiz' ? 'selected' : ''}>Quiz</option>
                <option value="code_completion" ${challenge?.challenge_type === 'code_completion' ? 'selected' : ''}>Completar codigo</option>
                <option value="free_code" ${challenge?.challenge_type === 'free_code' ? 'selected' : ''}>Codigo libre</option>
              </select>
            </div>
          </div>
          <div>
            <label class="block text-sm font-medium text-slate-700 mb-1.5">Nivel minimo requerido</label>
            <select name="level_id" required class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 bg-white">
              ${levels.map(l => `<option value="${l.id}" ${challenge && challenge.level_id === l.id ? 'selected' : ''}>${escapeHtml(l.name)} (${l.min_points} pts)</option>`).join('')}
            </select>
          </div>
          <div id="type-specific-fields"></div>
          <div class="flex gap-3 pt-2">
            <button type="submit" class="px-6 py-2.5 bg-primary-600 text-white text-sm font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-95">${isEdit ? 'Guardar Cambios' : 'Crear Reto'}</button>
            <button type="button" onclick="const fa=document.getElementById('challenge-form-area');if(fa)fa.innerHTML=''" class="px-4 py-2.5 text-sm text-slate-500 hover:text-slate-700 transition-colors">Cancelar</button>
          </div>
        </form>
      </div>
    `;

    window._editingChallenge = challenge;
    updateTypeFields();

    setTimeout(() => {
      const target = document.getElementById('admin-form-scroll-target');
      if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);

    document.getElementById('admin-challenge-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const form = e.target;
      const fd = new FormData(form);
      const body = {
        title: fd.get('title'),
        description: fd.get('description'),
        category_id: parseInt(fd.get('category_id')),
        difficulty: fd.get('difficulty'),
        challenge_type: isEdit ? challenge.challenge_type : fd.get('challenge_type'),
        points: parseInt(fd.get('points')),
      };

      body.level_id = fd.get('level_id');

      const type = body.challenge_type;
      if (type === 'quiz') {
        body.questions = collectQuizQuestions();
      } else if (type === 'code_completion') {
        body.template = fd.get('template') || '';
        body.expected_blanks = collectBlanks();
      } else if (type === 'free_code') {
        body.instructions = fd.get('instructions') || '';
        body.gemini_prompt = fd.get('gemini_prompt') || '';
      }

      try {
        if (isEdit) {
          await api.put(`/challenges/${id}`, body);
          showToast('Reto actualizado', 'success');
        } else {
          await api.post('/challenges', body);
          showToast('Reto creado', 'success');
        }
        loadChallengesAdmin();
      } catch (err) {
        showToast(err.message, 'error');
      }
    });
  }

  function updateTypeFields() {
    const type = document.getElementById('admin-challenge-type')?.value;
    const container = document.getElementById('type-specific-fields');
    if (!container) return;
    const c = window._editingChallenge;

    if (type === 'quiz') {
      const questions = c?.questions || [{ question_text: '', options: ['', '', '', ''], correct_option: 0 }];
      container.innerHTML = `
        <h4 class="font-heading font-bold text-sm mt-4 mb-3">Preguntas del Quiz</h4>
        <div id="quiz-questions" class="space-y-4">
          ${questions.map((q, qi) => renderQuizQuestionEditor(q, qi)).join('')}
        </div>
        <button type="button" onclick="window.adminModule.addQuizQuestion()" class="mt-3 px-3 py-1.5 text-xs text-primary-600 border border-primary-200 rounded-lg hover:bg-primary-50 transition-colors flex items-center gap-1">
          <span class="material-symbols-outlined" style="font-size:14px">add</span> Agregar pregunta
        </button>
      `;
    } else if (type === 'code_completion') {
      container.innerHTML = `
        <div class="mt-4">
          <label class="block text-sm font-medium text-slate-700 mb-1.5">Template del codigo (usar ___ para los blanks)</label>
          <textarea name="template" rows="8" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm font-code focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">${escapeHtml(c?.template || c?.code_template || '')}</textarea>
        </div>
        <h4 class="font-heading font-bold text-sm mt-4 mb-3">Respuestas esperadas</h4>
        <div id="blanks-list" class="space-y-2">
          ${(c?.expected_blanks || c?.blanks || [''])
            .map((b, i) => `
              <div class="flex items-center gap-2">
                <span class="text-xs text-slate-400 w-16 flex-shrink-0">Blank ${i + 1}:</span>
                <input class="blank-input flex-1 px-3 py-1.5 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600" value="${escapeHtml(typeof b === 'string' ? b : (b.expected || ''))}" placeholder="Respuesta esperada">
                <button type="button" onclick="this.parentElement.remove()" class="p-1 text-slate-400 hover:text-rose-500 transition-colors"><span class="material-symbols-outlined" style="font-size:16px">close</span></button>
              </div>
            `).join('')}
        </div>
        <button type="button" onclick="window.adminModule.addBlank()" class="mt-2 px-3 py-1.5 text-xs text-primary-600 border border-primary-200 rounded-lg hover:bg-primary-50 transition-colors flex items-center gap-1">
          <span class="material-symbols-outlined" style="font-size:14px">add</span> Agregar blank
        </button>
      `;
    } else if (type === 'free_code') {
      container.innerHTML = `
        <div class="mt-4">
          <label class="block text-sm font-medium text-slate-700 mb-1.5">Instrucciones para el estudiante</label>
          <textarea name="instructions" rows="4" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">${escapeHtml(c?.instructions || '')}</textarea>
        </div>
        <div class="mt-4">
          <label class="block text-sm font-medium text-slate-700 mb-1.5">Prompt para Gemini (opcional)</label>
          <textarea name="gemini_prompt" rows="3" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">${escapeHtml(c?.gemini_prompt || '')}</textarea>
        </div>
      `;
    }
  }

  function renderQuizQuestionEditor(q, qi) {
    return `
      <div class="quiz-editor__question bg-slate-50 rounded-xl border border-slate-200 p-4" data-qi="${qi}">
        <div class="flex items-center justify-between mb-3">
          <strong class="text-sm text-slate-700">Pregunta ${qi + 1}</strong>
          <button type="button" onclick="this.closest('.quiz-editor__question').remove()" class="p-1 text-slate-400 hover:text-rose-500 transition-colors"><span class="material-symbols-outlined" style="font-size:16px">close</span></button>
        </div>
        <input class="quiz-question-text w-full px-3 py-2 border border-slate-200 rounded-lg text-sm mb-3 focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600" value="${escapeHtml(q.question_text || q.text || q.question || '')}" placeholder="Texto de la pregunta" required>
        <div class="quiz-editor__options space-y-2">
          ${(q.options || ['', '', '', '']).map((opt, oi) => `
            <div class="quiz-editor__option flex items-center gap-2">
              <input type="radio" name="correct_${qi}" value="${oi}" ${oi === (q.correct_option ?? q.correct ?? 0) ? 'checked' : ''} class="text-primary-600 focus:ring-primary-600">
              <input class="quiz-option-text flex-1 px-3 py-1.5 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600" value="${escapeHtml(opt)}" placeholder="Opcion ${oi + 1}">
              ${(q.options || []).length > 2 ? `<button type="button" onclick="this.parentElement.remove()" class="p-1 text-slate-400 hover:text-rose-500 transition-colors"><span class="material-symbols-outlined" style="font-size:14px">close</span></button>` : ''}
            </div>
          `).join('')}
        </div>
        <button type="button" onclick="window.adminModule.addQuizOption(this, ${qi})" class="mt-2 px-2 py-1 text-xs text-slate-500 hover:text-primary-600 transition-colors flex items-center gap-1">
          <span class="material-symbols-outlined" style="font-size:14px">add</span> Opcion
        </button>
      </div>
    `;
  }

  function addQuizQuestion() {
    const container = document.getElementById('quiz-questions');
    if (!container) return;
    const qi = container.querySelectorAll('.quiz-editor__question').length;
    container.insertAdjacentHTML('beforeend', renderQuizQuestionEditor({ options: ['', '', '', ''], correct_option: 0 }, qi));
  }

  function addQuizOption(btn, qi) {
    const optContainer = btn.previousElementSibling;
    const oi = optContainer.querySelectorAll('.quiz-editor__option').length;
    optContainer.insertAdjacentHTML('beforeend', `
      <div class="quiz-editor__option flex items-center gap-2">
        <input type="radio" name="correct_${qi}" value="${oi}" class="text-primary-600 focus:ring-primary-600">
        <input class="quiz-option-text flex-1 px-3 py-1.5 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600" value="" placeholder="Opcion ${oi + 1}">
        <button type="button" onclick="this.parentElement.remove()" class="p-1 text-slate-400 hover:text-rose-500 transition-colors"><span class="material-symbols-outlined" style="font-size:14px">close</span></button>
      </div>
    `);
  }

  function addBlank() {
    const list = document.getElementById('blanks-list');
    if (!list) return;
    const i = list.querySelectorAll('.blank-input').length;
    list.insertAdjacentHTML('beforeend', `
      <div class="flex items-center gap-2">
        <span class="text-xs text-slate-400 w-16 flex-shrink-0">Blank ${i + 1}:</span>
        <input class="blank-input flex-1 px-3 py-1.5 border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600" value="" placeholder="Respuesta esperada">
        <button type="button" onclick="this.parentElement.remove()" class="p-1 text-slate-400 hover:text-rose-500 transition-colors"><span class="material-symbols-outlined" style="font-size:16px">close</span></button>
      </div>
    `);
  }

  function collectQuizQuestions() {
    const questionEls = document.querySelectorAll('.quiz-editor__question');
    return Array.from(questionEls).map((qEl, qi) => {
      const text = qEl.querySelector('.quiz-question-text')?.value || '';
      const options = Array.from(qEl.querySelectorAll('.quiz-option-text')).map(i => i.value);
      const correctRadio = qEl.querySelector(`[name="correct_${qEl.dataset.qi || qi}"]:checked`);
      const correct_option = correctRadio ? parseInt(correctRadio.value) : 0;
      return { question_text: text, options, correct_option };
    });
  }

  function collectBlanks() {
    return Array.from(document.querySelectorAll('.blank-input')).map(i => i.value);
  }

  async function deleteChallenge(id) {
    confirmDelete('Seguro que deseas eliminar este reto? Esta accion no se puede deshacer.', async () => {
      try {
        await api.delete(`/challenges/${id}`);
        showToast('Reto eliminado', 'success');
        loadChallengesAdmin();
      } catch (err) {
        showToast(err.message, 'error');
      }
    });
  }

  // ======================================================================
  // INSIGNIAS (CRUD + REGLAS)
  // ======================================================================

  async function loadBadgesAdmin() {
    const content = document.getElementById('admin-content');
    content.innerHTML = '<div class="flex justify-center py-16"><div class="spinner spinner--lg"></div></div>';

    try {
      const badges = await api.get('/badges');
      const items = Array.isArray(badges) ? badges : (badges.items || []);

      content.innerHTML = `
        <div class="flex items-center justify-between mb-4">
          <h2 class="font-heading font-bold text-lg">Gestion de Insignias</h2>
          <button onclick="window.adminModule.showBadgeForm()" class="px-4 py-2 bg-primary-600 text-white text-sm font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-95 flex items-center gap-1.5">
            <span class="material-symbols-outlined" style="font-size:16px">add</span> Nueva Insignia
          </button>
        </div>
        <div class="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden">
          <div class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead><tr class="bg-slate-50 border-b border-slate-100">
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Icono</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Nombre</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Descripcion</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Acciones</th>
              </tr></thead>
              <tbody class="divide-y divide-slate-100">
                ${items.map(b => `
                  <tr class="hover:bg-slate-50/50 transition-colors">
                    <td class="px-4 py-3"><span class="material-symbols-outlined text-primary-600" style="font-size:22px; font-variation-settings:'FILL' 1">military_tech</span></td>
                    <td class="px-4 py-3 font-semibold text-on-surface">${escapeHtml(b.name)}</td>
                    <td class="px-4 py-3 text-slate-500 max-w-xs truncate">${escapeHtml(b.description || '-')}</td>
                    <td class="px-4 py-3">
                      <div class="flex items-center gap-1">
                        <button onclick="window.adminModule.showBadgeForm('${b.id}')" class="p-1.5 text-slate-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-colors" title="Editar">
                          <span class="material-symbols-outlined" style="font-size:16px">edit</span>
                        </button>
                        <button onclick="window.adminModule.manageBadgeRules('${b.id}', '${escapeHtml(b.name)}')" class="p-1.5 text-slate-400 hover:text-sky-600 hover:bg-sky-50 rounded-lg transition-colors" title="Reglas">
                          <span class="material-symbols-outlined" style="font-size:16px">rule</span>
                        </button>
                        <button onclick="window.adminModule.deleteBadge('${b.id}')" class="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors" title="Eliminar">
                          <span class="material-symbols-outlined" style="font-size:16px">delete</span>
                        </button>
                      </div>
                    </td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>
        <div id="badge-form-area"></div>
      `;
    } catch (err) {
      content.innerHTML = `<div class="flex items-center gap-2 px-4 py-3 bg-rose-50 border border-rose-200 rounded-xl text-sm text-rose-700"><span class="material-symbols-outlined" style="font-size:18px">warning</span> ${escapeHtml(err.message)}</div>`;
    }
  }

  async function showBadgeForm(id) {
    let badge = null;
    if (id) {
      try {
        const all = await api.get('/badges');
        const items = Array.isArray(all) ? all : (all.items || []);
        badge = items.find(b => b.id === id);
      } catch (err) { showToast(err.message, 'error'); return; }
    }

    const formArea = document.getElementById('badge-form-area') || document.getElementById('admin-content');
    const isEdit = !!badge;

    formArea.innerHTML = `
      <div class="mt-6 bg-white rounded-2xl border border-slate-100 shadow-sm p-6">
        <h3 class="font-heading font-bold text-lg mb-4">${isEdit ? 'Editar Insignia' : 'Nueva Insignia'}</h3>
        <form id="admin-badge-form" class="space-y-4">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Nombre</label>
              <input name="name" value="${escapeHtml(badge?.name || '')}" required class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
            </div>
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Icono (opcional)</label>
              <input name="icon" value="${badge?.icon || ''}" maxlength="4" placeholder="Opcional" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
            </div>
          </div>
          <div>
            <label class="block text-sm font-medium text-slate-700 mb-1.5">Descripcion</label>
            <textarea name="description" rows="2" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">${escapeHtml(badge?.description || '')}</textarea>
          </div>
          <div>
            <label class="block text-sm font-medium text-slate-700 mb-1.5">Hint (pista para el estudiante)</label>
            <input name="hint" value="${escapeHtml(badge?.hint || '')}" placeholder="Ej: Completa 5 retos de CSS" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
          </div>
          <div class="flex gap-3">
            <button type="submit" class="px-6 py-2.5 bg-primary-600 text-white text-sm font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-95">${isEdit ? 'Guardar' : 'Crear'}</button>
            <button type="button" onclick="const fa=document.getElementById('badge-form-area');if(fa)fa.innerHTML=''" class="px-4 py-2.5 text-sm text-slate-500 hover:text-slate-700 transition-colors">Cancelar</button>
          </div>
        </form>
      </div>
    `;

    setTimeout(() => formArea.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100);

    document.getElementById('admin-badge-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const body = {
        name: fd.get('name'),
        description: fd.get('description'),
        icon: fd.get('icon'),
        hint: fd.get('hint'),
      };
      try {
        if (isEdit) {
          await api.put(`/badges/${id}`, body);
          showToast('Insignia actualizada', 'success');
        } else {
          await api.post('/badges', body);
          showToast('Insignia creada', 'success');
        }
        loadBadgesAdmin();
      } catch (err) { showToast(err.message, 'error'); }
    });
  }

  async function manageBadgeRules(badgeId, badgeName) {
    const formArea = document.getElementById('badge-form-area') || document.getElementById('admin-content');
    formArea.innerHTML = '<div class="flex justify-center py-8"><div class="spinner"></div></div>';

    try {
      const [rules, catsData, levelsData] = await Promise.all([
        api.get(`/badges/${badgeId}/rules`),
        api.get('/categories'),
        api.get('/levels'),
      ]);
      const badgeRules = Array.isArray(rules) ? rules : (rules.items || []);
      const cats = Array.isArray(catsData) ? catsData : (catsData.items || []);
      const levels = Array.isArray(levelsData) ? levelsData : (levelsData.items || []);
      const catMap = Object.fromEntries(cats.map(c => [c.id, c.name]));
      const levelMap = Object.fromEntries(levels.map(l => [l.id, l.name]));

      formArea.innerHTML = `
        <div class="mt-6 bg-white rounded-2xl border border-slate-100 shadow-sm p-6">
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-heading font-bold text-lg">Reglas de "${escapeHtml(badgeName)}"</h3>
            <button onclick="window.adminModule.showRuleForm('${badgeId}')" class="px-3 py-1.5 bg-primary-600 text-white text-xs font-semibold rounded-lg hover:bg-primary-700 transition-colors flex items-center gap-1">
              <span class="material-symbols-outlined" style="font-size:14px">add</span> Agregar Regla
            </button>
          </div>
          ${badgeRules.length > 0 ? `
            <div class="bg-white rounded-xl border border-slate-100 overflow-hidden">
              <table class="w-full text-sm">
                <thead><tr class="bg-slate-50 border-b border-slate-100">
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Condicion</th>
                  <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Acciones</th>
                </tr></thead>
                <tbody class="divide-y divide-slate-100">
                  ${badgeRules.map(r => {
                    let description = '';
                    if (r.rule_type === 'level_reached') {
                      description = 'Alcanzar el nivel <strong>' + escapeHtml(levelMap[r.level_id] || '-') + '</strong>';
                    } else if (r.rule_type === 'category_completed') {
                      description = 'Completar <strong>' + r.threshold + '</strong> retos de <strong>' + escapeHtml(catMap[r.category_id] || '-') + '</strong>';
                    } else if (r.rule_type === 'challenges_count') {
                      description = 'Completar <strong>' + r.threshold + '</strong> retos en total';
                    }
                    return `
                    <tr class="hover:bg-slate-50/50 transition-colors">
                      <td class="px-4 py-3">${description}</td>
                      <td class="px-4 py-3">
                        <div class="flex items-center gap-1">
                          <button onclick="window.adminModule.showRuleForm('${badgeId}', '${r.id}', '${r.rule_type}', '${r.level_id || ''}', '${r.category_id || ''}', ${r.threshold})" class="p-1.5 text-slate-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-colors" title="Editar">
                            <span class="material-symbols-outlined" style="font-size:16px">edit</span>
                          </button>
                          <button onclick="window.adminModule.deleteRule('${r.id}', '${badgeId}', '${escapeHtml(badgeName)}')" class="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors" title="Eliminar">
                            <span class="material-symbols-outlined" style="font-size:16px">delete</span>
                          </button>
                        </div>
                      </td>
                    </tr>
                  `;}).join('')}
                </tbody>
              </table>
            </div>
          ` : '<p class="text-sm text-slate-400">Sin reglas definidas</p>'}
          <div id="rule-form-area"></div>
        </div>
      `;

      setTimeout(() => formArea.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100);
    } catch (err) { showToast(err.message, 'error'); }
  }

  async function showRuleForm(badgeId, ruleId, editType, editLevelId, editCatId, editThreshold) {
    const area = document.getElementById('rule-form-area');
    if (!area) return;

    const isEdit = !!ruleId;

    let cats = [], levels = [];
    try {
      const [catsData, levelsData] = await Promise.all([
        api.get('/categories'),
        api.get('/levels'),
      ]);
      cats = Array.isArray(catsData) ? catsData : (catsData.items || []);
      levels = Array.isArray(levelsData) ? levelsData : (levelsData.items || []);
    } catch (err) {}

    area.innerHTML = `
      <form id="admin-rule-form" class="mt-4 pt-4 border-t border-slate-200 space-y-4">
        <h4 class="font-heading font-bold text-sm">${isEdit ? 'Editar Regla' : 'Nueva Regla'}</h4>
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-1.5">Tipo de regla</label>
          <select id="rule-type-select" name="rule_type" required class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 bg-white">
            <option value="challenges_count" ${editType === 'challenges_count' ? 'selected' : ''}>Completar cierta cantidad de retos</option>
            <option value="category_completed" ${editType === 'category_completed' ? 'selected' : ''}>Completar retos de una categoria</option>
            <option value="level_reached" ${editType === 'level_reached' ? 'selected' : ''}>Alcanzar un nivel especifico</option>
          </select>
        </div>
        <div id="rule-dynamic-fields"></div>
        <div class="flex gap-3">
          <button type="submit" class="px-5 py-2 bg-primary-600 text-white text-sm font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-95">${isEdit ? 'Guardar Cambios' : 'Agregar Regla'}</button>
          <button type="button" onclick="document.getElementById('rule-form-area').innerHTML=''" class="px-4 py-2 text-sm text-slate-500 hover:text-slate-700 transition-colors">Cancelar</button>
        </div>
      </form>
    `;

    function updateRuleFields() {
      const type = document.getElementById('rule-type-select').value;
      const container = document.getElementById('rule-dynamic-fields');

      if (type === 'level_reached') {
        container.innerHTML = `
          <div>
            <label class="block text-sm font-medium text-slate-700 mb-1.5">Nivel que debe alcanzar el estudiante</label>
            <select name="level_id" required class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 bg-white">
              <option value="">-- Seleccionar nivel --</option>
              ${levels.map(l => `<option value="${l.id}" ${editLevelId === l.id ? 'selected' : ''}>${escapeHtml(l.name)} (${l.min_points} pts)</option>`).join('')}
            </select>
            <p class="text-xs text-slate-400 mt-1">La insignia se otorga al alcanzar este nivel</p>
          </div>
        `;
      } else if (type === 'category_completed') {
        container.innerHTML = `
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Categoria</label>
              <select name="category_id" required class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 bg-white">
                <option value="">-- Seleccionar categoria --</option>
                ${cats.map(c => `<option value="${c.id}" ${editCatId === c.id ? 'selected' : ''}>${escapeHtml(c.name)}</option>`).join('')}
              </select>
            </div>
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Cantidad de retos a completar</label>
              <input name="threshold" type="number" min="1" required value="${isEdit && editType === 'category_completed' ? editThreshold : 5}" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
              <p class="text-xs text-slate-400 mt-1">Ej: 5 = completar 5 retos de esta categoria</p>
            </div>
          </div>
        `;
      } else {
        container.innerHTML = `
          <div>
            <label class="block text-sm font-medium text-slate-700 mb-1.5">Cantidad de retos a completar (cualquier categoria)</label>
            <input name="threshold" type="number" min="1" required value="${isEdit && editType === 'challenges_count' ? editThreshold : 1}" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
            <p class="text-xs text-slate-400 mt-1">Ej: 10 = completar 10 retos en total para obtener la insignia</p>
          </div>
        `;
      }
    }
    document.getElementById('rule-type-select').addEventListener('change', updateRuleFields);
    updateRuleFields();

    setTimeout(() => area.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100);

    document.getElementById('admin-rule-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const ruleType = fd.get('rule_type');
      const body = {
        rule_type: ruleType,
        threshold: parseInt(fd.get('threshold')),
      };

      if (ruleType === 'level_reached') {
        body.level_id = fd.get('level_id') || null;
        body.category_id = null;
        body.threshold = 0;
      } else if (ruleType === 'category_completed') {
        body.category_id = fd.get('category_id') || null;
        body.level_id = null;
      } else {
        body.level_id = null;
        body.category_id = null;
      }

      try {
        if (isEdit) {
          await api.put(`/badge-rules/${ruleId}`, body);
          showToast('Regla actualizada', 'success');
        } else {
          await api.post(`/badges/${badgeId}/rules`, body);
          showToast('Regla creada', 'success');
        }
        const badges = await api.get('/badges');
        const items = Array.isArray(badges) ? badges : (badges.items || []);
        const badge = items.find(b => b.id === badgeId);
        manageBadgeRules(badgeId, badge?.name || '');
      } catch (err) { showToast(err.message, 'error'); }
    });
  }

  async function deleteRule(ruleId, badgeId, badgeName) {
    confirmDelete('Eliminar esta regla?', async () => {
      try {
        await api.delete(`/badge-rules/${ruleId}`);
        showToast('Regla eliminada', 'success');
        manageBadgeRules(badgeId, badgeName);
      } catch (err) { showToast(err.message, 'error'); }
    });
  }

  async function deleteBadge(id) {
    confirmDelete('Eliminar esta insignia? Esta accion no se puede deshacer.', async () => {
      try {
        await api.delete(`/badges/${id}`);
        showToast('Insignia eliminada', 'success');
        loadBadgesAdmin();
      } catch (err) { showToast(err.message, 'error'); }
    });
  }

  // ======================================================================
  // NIVELES (CRUD)
  // ======================================================================

  async function loadLevels() {
    const content = document.getElementById('admin-content');
    content.innerHTML = '<div class="flex justify-center py-16"><div class="spinner spinner--lg"></div></div>';

    try {
      const levels = await api.get('/levels');
      const items = Array.isArray(levels) ? levels : (levels.items || []);

      content.innerHTML = `
        <div class="flex items-center justify-between mb-4">
          <div>
            <h2 class="font-heading font-bold text-lg">Gestion de Niveles</h2>
            <p class="text-xs text-slate-400 mt-1">El orden se calcula automaticamente segun los puntos minimos.</p>
          </div>
          <button onclick="window.adminModule.showLevelForm()" class="px-4 py-2 bg-primary-600 text-white text-sm font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-95 flex items-center gap-1.5">
            <span class="material-symbols-outlined" style="font-size:16px">add</span> Nuevo Nivel
          </button>
        </div>
        <div class="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden">
          <div class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead><tr class="bg-slate-50 border-b border-slate-100">
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Orden</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Nombre</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Puntos Min</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Acciones</th>
              </tr></thead>
              <tbody class="divide-y divide-slate-100">
                ${items.map(l => `
                  <tr class="hover:bg-slate-50/50 transition-colors">
                    <td class="px-4 py-3 text-slate-500">${l.display_order}</td>
                    <td class="px-4 py-3 font-semibold text-on-surface">${escapeHtml(l.name)}</td>
                    <td class="px-4 py-3 text-slate-500">${l.min_points}</td>
                    <td class="px-4 py-3">
                      <div class="flex items-center gap-1">
                        <button onclick="window.adminModule.showLevelForm('${l.id}')" class="p-1.5 text-slate-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-colors" title="Editar">
                          <span class="material-symbols-outlined" style="font-size:16px">edit</span>
                        </button>
                        <button onclick="window.adminModule.deleteLevel('${l.id}')" class="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors" title="Eliminar">
                          <span class="material-symbols-outlined" style="font-size:16px">delete</span>
                        </button>
                      </div>
                    </td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>
        <div id="level-form-area"></div>
      `;
    } catch (err) {
      content.innerHTML = `<div class="flex items-center gap-2 px-4 py-3 bg-rose-50 border border-rose-200 rounded-xl text-sm text-rose-700"><span class="material-symbols-outlined" style="font-size:18px">warning</span> ${escapeHtml(err.message)}</div>`;
    }
  }

  async function showLevelForm(id) {
    let level = null;
    if (id) {
      try {
        const levels = await api.get('/levels');
        const items = Array.isArray(levels) ? levels : (levels.items || []);
        level = items.find(l => l.id === id);
      } catch (err) { showToast(err.message, 'error'); return; }
    }

    const isEdit = !!level;
    const formArea = document.getElementById('level-form-area') || document.getElementById('admin-content');

    formArea.innerHTML = `
      <div class="mt-6 bg-white rounded-2xl border border-slate-100 shadow-sm p-6">
        <h3 class="font-heading font-bold text-lg mb-4">${isEdit ? 'Editar Nivel' : 'Nuevo Nivel'}</h3>
        <form id="admin-level-form" class="space-y-4">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Nombre</label>
              <input name="name" value="${escapeHtml(level?.name || '')}" required class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
            </div>
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Puntos Minimos</label>
              <input name="min_points" type="number" min="0" value="${level?.min_points || 0}" required class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
            </div>
          </div>
          <div class="flex gap-3">
            <button type="submit" class="px-6 py-2.5 bg-primary-600 text-white text-sm font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-95">${isEdit ? 'Guardar' : 'Crear'}</button>
            <button type="button" onclick="const fa=document.getElementById('level-form-area');if(fa)fa.innerHTML=''" class="px-4 py-2.5 text-sm text-slate-500 hover:text-slate-700 transition-colors">Cancelar</button>
          </div>
        </form>
      </div>
    `;

    setTimeout(() => formArea.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100);

    document.getElementById('admin-level-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const body = { name: fd.get('name'), min_points: parseInt(fd.get('min_points')) };
      try {
        if (isEdit) {
          await api.put(`/levels/${id}`, body);
          showToast('Nivel actualizado', 'success');
        } else {
          await api.post('/levels', body);
          showToast('Nivel creado', 'success');
        }
        loadLevels();
      } catch (err) { showToast(err.message, 'error'); }
    });
  }

  async function deleteLevel(id) {
    confirmDelete('Eliminar este nivel? Esta accion no se puede deshacer.', async () => {
      try {
        await api.delete(`/levels/${id}`);
        showToast('Nivel eliminado', 'success');
        loadLevels();
      } catch (err) {
        if (err.status === 409) {
          showToast(err.message || 'No se puede eliminar: tiene dependencias', 'error');
        } else {
          showToast(err.message, 'error');
        }
      }
    });
  }

  // ======================================================================
  // CATEGORIAS (CRUD)
  // ======================================================================

  async function loadCategories() {
    const content = document.getElementById('admin-content');
    content.innerHTML = '<div class="flex justify-center py-16"><div class="spinner spinner--lg"></div></div>';

    try {
      const cats = await api.get('/categories');
      const items = Array.isArray(cats) ? cats : (cats.items || []);

      content.innerHTML = `
        <div class="flex items-center justify-between mb-4">
          <h2 class="font-heading font-bold text-lg">Gestion de Categorias</h2>
          <button onclick="window.adminModule.showCategoryForm()" class="px-4 py-2 bg-primary-600 text-white text-sm font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-95 flex items-center gap-1.5">
            <span class="material-symbols-outlined" style="font-size:16px">add</span> Nueva Categoria
          </button>
        </div>
        <div class="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden">
          <div class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead><tr class="bg-slate-50 border-b border-slate-100">
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Color</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Nombre</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Acciones</th>
              </tr></thead>
              <tbody class="divide-y divide-slate-100">
                ${items.map(c => `
                  <tr class="hover:bg-slate-50/50 transition-colors">
                    <td class="px-4 py-3"><span class="inline-block w-6 h-6 rounded-md border border-slate-200" style="background:${c.color_hex || c.color || '#666'}"></span></td>
                    <td class="px-4 py-3 font-semibold text-on-surface">${escapeHtml(c.name)}</td>
                    <td class="px-4 py-3">
                      <div class="flex items-center gap-1">
                        <button onclick="window.adminModule.showCategoryForm('${c.id}')" class="p-1.5 text-slate-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-colors" title="Editar">
                          <span class="material-symbols-outlined" style="font-size:16px">edit</span>
                        </button>
                        <button onclick="window.adminModule.deleteCategory('${c.id}')" class="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors" title="Eliminar">
                          <span class="material-symbols-outlined" style="font-size:16px">delete</span>
                        </button>
                      </div>
                    </td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>
        <div id="category-form-area"></div>
      `;
    } catch (err) {
      content.innerHTML = `<div class="flex items-center gap-2 px-4 py-3 bg-rose-50 border border-rose-200 rounded-xl text-sm text-rose-700"><span class="material-symbols-outlined" style="font-size:18px">warning</span> ${escapeHtml(err.message)}</div>`;
    }
  }

  async function showCategoryForm(id) {
    let category = null;
    if (id) {
      try {
        const cats = await api.get('/categories');
        const items = Array.isArray(cats) ? cats : (cats.items || []);
        category = items.find(c => c.id === id);
      } catch (err) { showToast(err.message, 'error'); return; }
    }

    const isEdit = !!category;
    const formArea = document.getElementById('category-form-area') || document.getElementById('admin-content');

    formArea.innerHTML = `
      <div class="mt-6 bg-white rounded-2xl border border-slate-100 shadow-sm p-6">
        <h3 class="font-heading font-bold text-lg mb-4">${isEdit ? 'Editar Categoria' : 'Nueva Categoria'}</h3>
        <form id="admin-category-form" class="space-y-4">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Nombre</label>
              <input name="name" value="${escapeHtml(category?.name || '')}" required class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
            </div>
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Color</label>
              <div class="flex items-center gap-3">
                <input type="color" name="color" value="${category?.color_hex || category?.color || '#4F46E5'}" id="cat-color-input" class="w-10 h-10 rounded-lg cursor-pointer border-0 p-0">
                <span id="cat-color-hex" class="text-sm text-slate-500 font-code">${category?.color_hex || category?.color || '#4F46E5'}</span>
              </div>
            </div>
          </div>
          <div class="flex gap-3">
            <button type="submit" class="px-6 py-2.5 bg-primary-600 text-white text-sm font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-95">${isEdit ? 'Guardar' : 'Crear'}</button>
            <button type="button" onclick="const fa=document.getElementById('category-form-area');if(fa)fa.innerHTML=''" class="px-4 py-2.5 text-sm text-slate-500 hover:text-slate-700 transition-colors">Cancelar</button>
          </div>
        </form>
      </div>
    `;

    document.getElementById('cat-color-input').addEventListener('input', (e) => {
      document.getElementById('cat-color-hex').textContent = e.target.value;
    });

    setTimeout(() => formArea.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100);

    document.getElementById('admin-category-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const body = { name: fd.get('name'), color_hex: fd.get('color') };
      try {
        if (isEdit) {
          await api.put(`/categories/${id}`, body);
          showToast('Categoria actualizada', 'success');
        } else {
          await api.post('/categories', body);
          showToast('Categoria creada', 'success');
        }
        loadCategories();
      } catch (err) { showToast(err.message, 'error'); }
    });
  }

  async function deleteCategory(id) {
    confirmDelete('Eliminar esta categoria? Esta accion no se puede deshacer.', async () => {
      try {
        await api.delete(`/categories/${id}`);
        showToast('Categoria eliminada', 'success');
        loadCategories();
      } catch (err) {
        if (err.status === 409) {
          showToast(err.message || 'No se puede eliminar: tiene dependencias', 'error');
        } else {
          showToast(err.message, 'error');
        }
      }
    });
  }

  // ======================================================================
  // CREAR DOCENTE
  // ======================================================================

  function renderCreateTeacher() {
    const content = document.getElementById('admin-content');

    content.innerHTML = `
      <h2 class="font-heading font-bold text-lg mb-2">Crear Docente</h2>
      <p class="text-sm text-slate-400 mb-6">Registra un nuevo docente en la plataforma.</p>

      <div class="max-w-md">
        <div class="bg-white rounded-2xl border border-slate-100 shadow-sm p-6">
          <form id="admin-teacher-form" class="space-y-4">
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Correo electronico</label>
              <input name="email" type="email" required placeholder="docente@email.com" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
            </div>
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Nombre</label>
              <input name="name" required placeholder="Nombre del docente" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
            </div>
            <div>
              <label class="block text-sm font-medium text-slate-700 mb-1.5">Contrasena temporal</label>
              <input name="password" type="password" required minlength="8" placeholder="Minimo 8 caracteres" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600">
            </div>
            <button type="submit" id="create-teacher-btn" class="w-full py-2.5 bg-primary-600 text-white text-sm font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-[0.98] flex items-center justify-center gap-2">
              Crear Docente
            </button>
          </form>
        </div>
      </div>
    `;

    document.getElementById('admin-teacher-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const btn = document.getElementById('create-teacher-btn');
      const fd = new FormData(e.target);

      btn.disabled = true;
      btn.innerHTML = '<span class="spinner spinner--sm"></span> Creando...';

      try {
        await api.post('/users/teachers', {
          email: fd.get('email'),
          name: fd.get('name'),
          password: fd.get('password'),
        });
        showToast('Docente creado exitosamente', 'success');
        e.target.reset();
      } catch (err) {
        showToast(err.message, 'error');
      } finally {
        btn.disabled = false;
        btn.textContent = 'Crear Docente';
      }
    });
  }

  // ── API Publica ───────────────────────────────────────────────────────────

  return {
    render,
    viewStudent,
    showChallengeForm,
    deleteChallenge,
    updateTypeFields,
    addQuizQuestion,
    addQuizOption,
    addBlank,
    showBadgeForm,
    deleteBadge,
    manageBadgeRules,
    showRuleForm,
    deleteRule,
    showLevelForm,
    deleteLevel,
    showCategoryForm,
    deleteCategory,
  };
})();
