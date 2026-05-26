// =============================================================================
// dashboard.js — Panel principal del estudiante
// =============================================================================

window.dashboardModule = (function() {
  'use strict';

  async function render() {
    const app = document.getElementById('app');
    app.innerHTML = `
      <div class="flex flex-col items-center justify-center py-20">
        <div class="spinner spinner--lg"></div>
        <span class="mt-4 text-slate-400 text-sm">Cargando tu dashboard...</span>
      </div>
    `;

    try {
      const [progress, badgesData, challengesData] = await Promise.all([
        api.get('/progress'),
        api.get('/badges/mine'),
        api.get('/challenges?per_page=50'),
      ]);

      renderDashboard(progress, badgesData, challengesData);
    } catch (err) {
      app.innerHTML = `
        <div class="flex flex-col items-center justify-center py-20 animate-fade-in">
          <span class="material-symbols-outlined text-slate-300" style="font-size:48px">warning</span>
          <h2 class="mt-4 text-lg font-heading font-bold text-slate-700">Error al cargar</h2>
          <p class="mt-2 text-sm text-slate-400">${escapeHtml(err.message)}</p>
          <button onclick="window.dashboardModule.render()" class="mt-6 px-6 py-2.5 bg-primary-600 text-white text-sm font-medium rounded-xl hover:bg-primary-700 transition-colors active:scale-95">Reintentar</button>
        </div>
      `;
    }
  }

  function renderDashboard(progress, badgesData, challengesData) {
    const app = document.getElementById('app');
    const user = window.appState.user;

    // Extraer datos de nivel
    const currentLevel = progress.level || progress.current_level || {};
    const currentLevelName = typeof currentLevel === 'string' ? currentLevel : (currentLevel.name || 'Sin nivel');
    const currentLevelMin = typeof currentLevel === 'object' ? (currentLevel.min_points || 0) : 0;

    const nextLevel = progress.next_level;
    const nextLevelName = nextLevel && typeof nextLevel === 'object' ? nextLevel.name : (nextLevel || null);
    const nextLevelMin = nextLevel && typeof nextLevel === 'object' ? (nextLevel.min_points || 0) : 0;

    const isMaxLevel = !nextLevel;
    let progressPercent = progress.progress_percentage || 0;

    if (isMaxLevel) {
      progressPercent = 100;
    } else if (progressPercent === 0 && nextLevelMin > currentLevelMin) {
      const range = nextLevelMin - currentLevelMin;
      progressPercent = Math.min(100, Math.round(((progress.total_points - currentLevelMin) / range) * 100));
    }

    const categories = progress.completions_by_category || [];
    const completedCount = progress.completed_challenges || categories.reduce((sum, c) => sum + (c.completed_count || c.completed || 0), 0);

    const badges = Array.isArray(badgesData) ? badgesData : (badgesData.items || badgesData);
    const recentBadges = badges.slice(0, 5);

    const allChallenges = challengesData.items || challengesData;
    const availableChallenges = Array.isArray(allChallenges)
      ? allChallenges.filter(c => !c.completed && !c.locked && !c.is_completed && !c.is_locked).slice(0, 6)
      : [];

    app.innerHTML = `
      <div class="animate-fade-in">
        <!-- Header -->
        <div class="mb-8">
          <h1 class="font-heading text-2xl md:text-3xl font-extrabold tracking-tight text-on-surface">Hola, ${escapeHtml(user.name || user.email)}</h1>
          <p class="mt-1 text-slate-400 text-sm">Aqui tienes un resumen de tu progreso</p>
        </div>

        <!-- Stats grid -->
        <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <div class="stagger-item bg-white rounded-2xl p-5 border border-slate-100 shadow-sm hover:shadow-md transition-shadow">
            <div class="w-10 h-10 rounded-xl bg-primary-100 flex items-center justify-center mb-3">
              <span class="material-symbols-outlined text-primary-600" style="font-size:20px; font-variation-settings:'FILL' 1">stars</span>
            </div>
            <div class="text-2xl font-heading font-extrabold text-on-surface">${progress.total_points || 0}</div>
            <div class="text-xs text-slate-400 mt-0.5">Puntos totales</div>
          </div>
          <div class="stagger-item bg-white rounded-2xl p-5 border border-slate-100 shadow-sm hover:shadow-md transition-shadow">
            <div class="w-10 h-10 rounded-xl bg-sky-100 flex items-center justify-center mb-3">
              <span class="material-symbols-outlined text-sky-600" style="font-size:20px">school</span>
            </div>
            <div class="text-2xl font-heading font-extrabold text-on-surface">${escapeHtml(currentLevelName)}</div>
            <div class="text-xs text-slate-400 mt-0.5">Nivel actual</div>
          </div>
          <div class="stagger-item bg-white rounded-2xl p-5 border border-slate-100 shadow-sm hover:shadow-md transition-shadow">
            <div class="w-10 h-10 rounded-xl bg-amber-100 flex items-center justify-center mb-3">
              <span class="material-symbols-outlined text-amber-600" style="font-size:20px">code_blocks</span>
            </div>
            <div class="text-2xl font-heading font-extrabold text-on-surface">${completedCount}</div>
            <div class="text-xs text-slate-400 mt-0.5">Retos completados</div>
          </div>
          <div class="stagger-item bg-white rounded-2xl p-5 border border-slate-100 shadow-sm hover:shadow-md transition-shadow">
            <div class="w-10 h-10 rounded-xl bg-emerald-100 flex items-center justify-center mb-3">
              <span class="material-symbols-outlined text-emerald-600" style="font-size:20px; font-variation-settings:'FILL' 1">military_tech</span>
            </div>
            <div class="text-2xl font-heading font-extrabold text-on-surface">${badges.length || 0}</div>
            <div class="text-xs text-slate-400 mt-0.5">Insignias</div>
          </div>
        </div>

        <!-- Level progress -->
        <div class="bg-white rounded-2xl border border-slate-100 shadow-sm p-6 mb-8">
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-heading font-bold text-base text-on-surface flex items-center gap-2">
              <span class="material-symbols-outlined text-primary-600" style="font-size:20px">leaderboard</span>
              Progreso de Nivel
            </h3>
            <a href="#/progress" class="text-xs text-primary-600 font-medium hover:text-primary-700 flex items-center gap-1 no-underline">
              Ver detalle <span class="material-symbols-outlined" style="font-size:14px">arrow_forward</span>
            </a>
          </div>
          <div class="flex items-center justify-between text-sm mb-2">
            <span class="font-medium text-slate-700">${escapeHtml(currentLevelName)}${!isMaxLevel && nextLevelName ? ' &rarr; ' + escapeHtml(nextLevelName) : ''}</span>
            <span class="text-slate-400">${isMaxLevel ? '<span class="material-symbols-outlined" style="font-size:14px; font-variation-settings:\'FILL\' 1; color:#F97316">auto_awesome</span>' : progressPercent + '%'}</span>
          </div>
          <div class="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
            <div class="h-full bg-gradient-to-r from-primary-600 to-primary-400 rounded-full transition-all duration-500" style="width: ${progressPercent}%"></div>
          </div>
          ${isMaxLevel ? '<p class="text-center mt-3 text-amber-600 font-bold text-sm"><span class="material-symbols-outlined" style="font-size:14px; font-variation-settings:\'FILL\' 1; vertical-align:middle">auto_awesome</span> Nivel maximo alcanzado</p>' : ''}
        </div>

        <!-- Recent badges -->
        <div class="mb-8">
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-heading font-bold text-base text-on-surface flex items-center gap-2">
              <span class="material-symbols-outlined text-amber-500" style="font-size:20px; font-variation-settings:'FILL' 1">military_tech</span>
              Insignias Recientes
            </h3>
            <a href="#/badges" class="text-xs text-primary-600 font-medium hover:text-primary-700 flex items-center gap-1 no-underline">
              Ver todas <span class="material-symbols-outlined" style="font-size:14px">arrow_forward</span>
            </a>
          </div>
          ${recentBadges.length > 0 ? `
            <div class="flex gap-3 overflow-x-auto pb-2">
              ${recentBadges.map(b => `
                <div class="stagger-item flex-shrink-0 w-28 bg-white rounded-xl border border-primary-100 p-4 text-center shadow-sm hover:shadow-md transition-shadow cursor-default" title="${escapeHtml(b.description || b.hint || '')}">
                  <div class="w-10 h-10 rounded-full bg-primary-50 flex items-center justify-center mx-auto mb-2">
                    <span class="material-symbols-outlined text-primary-600" style="font-size:20px; font-variation-settings:'FILL' 1">military_tech</span>
                  </div>
                  <div class="text-xs font-semibold text-on-surface truncate">${escapeHtml(b.name)}</div>
                </div>
              `).join('')}
            </div>
          ` : `
            <div class="text-center py-8 text-slate-400">
              <span class="material-symbols-outlined" style="font-size:40px">military_tech</span>
              <p class="mt-2 text-sm">Aun no has desbloqueado insignias. Completa retos para ganarlas!</p>
            </div>
          `}
        </div>

        <!-- Available challenges -->
        <div>
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-heading font-bold text-base text-on-surface flex items-center gap-2">
              <span class="material-symbols-outlined text-primary-600" style="font-size:20px">code_blocks</span>
              Retos Disponibles
            </h3>
            <a href="#/challenges" class="text-xs text-primary-600 font-medium hover:text-primary-700 flex items-center gap-1 no-underline">
              Ver todos <span class="material-symbols-outlined" style="font-size:14px">arrow_forward</span>
            </a>
          </div>
          ${availableChallenges.length > 0 ? `
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              ${availableChallenges.map(c => renderChallengeQuickCard(c)).join('')}
            </div>
          ` : `
            <div class="text-center py-8 text-slate-400">
              <span class="material-symbols-outlined" style="font-size:40px">code_blocks</span>
              <p class="mt-2 text-sm">No hay retos disponibles por ahora. Sigue subiendo de nivel!</p>
            </div>
          `}
        </div>
      </div>
    `;
  }

  function renderChallengeQuickCard(c) {
    const catColor = getCategoryColor(c.category_name || c.category);
    const difficultyLabels = { easy: 'Facil', medium: 'Medio', hard: 'Dificil' };

    return `
      <a href="#/challenges/${c.id}" class="stagger-item bg-white rounded-2xl border border-slate-100 shadow-sm hover:shadow-xl hover:-translate-y-1 transition-all duration-300 overflow-hidden no-underline block relative">
        <div class="absolute top-0 left-0 w-1 h-full" style="background:${catColor}"></div>
        <div class="p-5 pl-4">
          <div class="flex items-center gap-2 mb-2">
            <span class="inline-flex items-center px-2 py-0.5 rounded-md text-[10px] font-semibold" style="background:${catColor}14;color:${catColor}">${escapeHtml(c.category_name || c.category || '')}</span>
            <span class="text-[10px] text-slate-400 font-medium">${difficultyLabels[c.difficulty] || c.difficulty || ''}</span>
          </div>
          <h4 class="text-sm font-semibold text-on-surface leading-snug">${escapeHtml(c.title)}</h4>
          <div class="flex items-center justify-between mt-3">
            <span class="flex items-center gap-1 text-xs text-amber-600 font-semibold">
              <span class="material-symbols-outlined" style="font-size:14px; font-variation-settings:'FILL' 1">stars</span>
              ${c.points || 0} pts
            </span>
            <span class="inline-flex items-center px-2 py-0.5 rounded-md text-[10px] font-medium bg-primary-50 text-primary-600">${c.challenge_type || ''}</span>
          </div>
        </div>
      </a>
    `;
  }

  return { render };
})();
