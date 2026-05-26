// =============================================================================
// progress.js — Vista de progreso del estudiante
// =============================================================================

window.progressModule = (function() {
  'use strict';

  async function render() {
    const app = document.getElementById('app');
    app.innerHTML = `
      <div class="flex flex-col items-center justify-center py-20">
        <div class="spinner spinner--lg"></div>
        <span class="mt-4 text-slate-400 text-sm">Cargando progreso...</span>
      </div>
    `;

    try {
      const progress = await api.get('/progress');
      renderProgress(progress);
    } catch (err) {
      app.innerHTML = `
        <div class="flex flex-col items-center justify-center py-20 animate-fade-in">
          <span class="material-symbols-outlined text-slate-300" style="font-size:48px">warning</span>
          <h2 class="mt-4 text-lg font-heading font-bold text-slate-700">Error al cargar</h2>
          <p class="mt-2 text-sm text-slate-400">${escapeHtml(err.message)}</p>
          <button onclick="window.progressModule.render()" class="mt-6 px-6 py-2.5 bg-primary-600 text-white text-sm font-medium rounded-xl hover:bg-primary-700 transition-colors active:scale-95">Reintentar</button>
        </div>
      `;
    }
  }

  function renderProgress(progress) {
    const app = document.getElementById('app');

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

    const categories = progress.completions_by_category || progress.categories || progress.challenges_by_category || [];
    const completedCount = progress.completed_challenges || categories.reduce((sum, c) => sum + (c.completed || c.completed_count || 0), 0);

    app.innerHTML = `
      <div class="animate-fade-in">
        <!-- Header -->
        <div class="mb-8">
          <h1 class="font-heading text-2xl md:text-3xl font-extrabold tracking-tight text-on-surface flex items-center gap-2">
            <span class="material-symbols-outlined text-primary-600" style="font-size:28px">leaderboard</span>
            Mi Progreso
          </h1>
          <p class="mt-1 text-slate-400 text-sm">Mira cuanto has avanzado en tu aprendizaje</p>
        </div>

        <!-- Stats -->
        <div class="grid grid-cols-3 gap-4 mb-8">
          <div class="stagger-item bg-white rounded-2xl p-5 border border-slate-100 shadow-sm text-center">
            <div class="w-10 h-10 rounded-xl bg-primary-100 flex items-center justify-center mx-auto mb-3">
              <span class="material-symbols-outlined text-primary-600" style="font-size:20px; font-variation-settings:'FILL' 1">stars</span>
            </div>
            <div class="text-2xl font-heading font-extrabold text-on-surface">${progress.total_points || 0}</div>
            <div class="text-xs text-slate-400 mt-0.5">Puntos totales</div>
          </div>
          <div class="stagger-item bg-white rounded-2xl p-5 border border-slate-100 shadow-sm text-center">
            <div class="w-10 h-10 rounded-xl bg-sky-100 flex items-center justify-center mx-auto mb-3">
              <span class="material-symbols-outlined text-sky-600" style="font-size:20px">school</span>
            </div>
            <div class="text-2xl font-heading font-extrabold text-on-surface">${escapeHtml(currentLevelName)}</div>
            <div class="text-xs text-slate-400 mt-0.5">Nivel actual</div>
          </div>
          <div class="stagger-item bg-white rounded-2xl p-5 border border-slate-100 shadow-sm text-center">
            <div class="w-10 h-10 rounded-xl bg-emerald-100 flex items-center justify-center mx-auto mb-3">
              <span class="material-symbols-outlined text-emerald-600" style="font-size:20px; font-variation-settings:'FILL' 1">check_circle</span>
            </div>
            <div class="text-2xl font-heading font-extrabold text-on-surface">${completedCount}</div>
            <div class="text-xs text-slate-400 mt-0.5">Retos completados</div>
          </div>
        </div>

        <!-- Level progress bar -->
        <div class="bg-white rounded-2xl border border-slate-100 shadow-sm p-6 mb-8">
          <h3 class="font-heading font-bold text-base text-on-surface flex items-center gap-2 mb-4">
            <span class="material-symbols-outlined text-primary-600" style="font-size:20px">trending_up</span>
            Progreso al Siguiente Nivel
          </h3>
          <div class="flex items-center justify-between text-sm mb-2">
            <span class="font-medium text-slate-700">${escapeHtml(currentLevelName)}${!isMaxLevel && nextLevelName ? ' &rarr; ' + escapeHtml(nextLevelName) : ''}</span>
            <span class="text-slate-400">${isMaxLevel ? '<span class="material-symbols-outlined" style="font-size:14px; font-variation-settings:\'FILL\' 1; color:#F97316">auto_awesome</span> Nivel maximo' : progressPercent + '%'}</span>
          </div>
          <div class="w-full h-3.5 bg-slate-100 rounded-full overflow-hidden">
            <div class="h-full bg-gradient-to-r from-primary-600 to-primary-400 rounded-full transition-all duration-500" style="width: ${progressPercent}%"></div>
          </div>
          ${isMaxLevel
            ? '<p class="text-center mt-3 text-amber-600 font-bold text-sm"><span class="material-symbols-outlined" style="font-size:14px; font-variation-settings:\'FILL\' 1; vertical-align:middle">auto_awesome</span> Nivel maximo alcanzado</p>'
            : `<p class="text-center mt-2 text-xs text-slate-400">${progress.total_points || 0} / ${nextLevelMin} puntos</p>`
          }
        </div>

        <!-- Categories -->
        <div class="bg-white rounded-2xl border border-slate-100 shadow-sm p-6">
          <h3 class="font-heading font-bold text-base text-on-surface flex items-center gap-2 mb-5">
            <span class="material-symbols-outlined text-primary-600" style="font-size:20px">folder</span>
            Retos por Categoria
          </h3>
          ${categories.length > 0 ? `
            <div class="space-y-4">
              ${categories.map(cat => {
                const catColor = getCategoryColor(cat.category_name || cat.name);
                const completed = cat.completed || cat.completed_count || 0;
                const total = cat.total_count || cat.total || 0;
                const percent = total > 0 ? Math.round((completed / total) * 100) : 0;

                return `
                  <div>
                    <div class="flex items-center justify-between mb-1.5">
                      <span class="flex items-center gap-2 text-sm font-medium text-slate-700">
                        <span class="w-2.5 h-2.5 rounded-full flex-shrink-0" style="background:${catColor}"></span>
                        ${escapeHtml(cat.category_name || cat.name || 'Categoria')}
                      </span>
                      <span class="text-xs text-slate-400">${completed} / ${total} (${percent}%)</span>
                    </div>
                    <div class="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                      <div class="h-full rounded-full transition-all duration-500" style="width:${percent}%;background:${catColor}"></div>
                    </div>
                  </div>
                `;
              }).join('')}
            </div>
          ` : `
            <div class="text-center py-8 text-slate-400">
              <p class="text-sm">Aun no hay datos de progreso por categoria</p>
            </div>
          `}
        </div>
      </div>
    `;
  }

  return { render };
})();
