// =============================================================================
// badges.js — Galeria de insignias (obtenidas y por obtener)
// =============================================================================

window.badgesModule = (function() {
  'use strict';

  async function render() {
    const app = document.getElementById('app');
    app.innerHTML = `
      <div class="flex flex-col items-center justify-center py-20">
        <div class="spinner spinner--lg"></div>
        <span class="mt-4 text-slate-400 text-sm">Cargando insignias...</span>
      </div>
    `;

    try {
      const [allBadges, myBadges] = await Promise.all([
        api.get('/badges'),
        api.get('/badges/mine'),
      ]);

      renderBadges(allBadges, myBadges);
    } catch (err) {
      app.innerHTML = `
        <div class="flex flex-col items-center justify-center py-20 animate-fade-in">
          <span class="material-symbols-outlined text-slate-300" style="font-size:48px">warning</span>
          <h2 class="mt-4 text-lg font-heading font-bold text-slate-700">Error al cargar</h2>
          <p class="mt-2 text-sm text-slate-400">${escapeHtml(err.message)}</p>
          <button onclick="window.badgesModule.render()" class="mt-6 px-6 py-2.5 bg-primary-600 text-white text-sm font-medium rounded-xl hover:bg-primary-700 transition-colors active:scale-95">Reintentar</button>
        </div>
      `;
    }
  }

  function renderBadges(allBadgesData, myBadgesData) {
    const app = document.getElementById('app');

    const all = Array.isArray(allBadgesData) ? allBadgesData : (allBadgesData.items || []);
    const mine = Array.isArray(myBadgesData) ? myBadgesData : (myBadgesData.items || []);

    const earnedIds = new Set(mine.map(b => b.id || b.badge_id));

    const earned = [];
    const locked = [];

    all.forEach(badge => {
      const myBadge = mine.find(m => (m.id || m.badge_id) === badge.id);
      if (myBadge || earnedIds.has(badge.id)) {
        earned.push({ ...badge, awarded_at: myBadge ? myBadge.awarded_at : null });
      } else {
        locked.push(badge);
      }
    });

    const totalPercent = all.length > 0 ? Math.round((earned.length / all.length) * 100) : 0;

    app.innerHTML = `
      <div class="animate-fade-in">
        <!-- Header -->
        <div class="mb-6">
          <h1 class="font-heading text-2xl md:text-3xl font-extrabold tracking-tight text-on-surface flex items-center gap-2">
            <span class="material-symbols-outlined text-amber-500" style="font-size:28px; font-variation-settings:'FILL' 1">military_tech</span>
            Insignias
          </h1>
          <p class="mt-1 text-slate-400 text-sm">Has desbloqueado ${earned.length} de ${all.length} insignias</p>
        </div>

        <!-- Progress bar -->
        <div class="bg-white rounded-2xl border border-slate-100 shadow-sm p-5 mb-8">
          <div class="flex items-center justify-between text-sm mb-2">
            <span class="font-medium text-slate-700">Progreso total</span>
            <span class="text-slate-400 font-medium">${totalPercent}%</span>
          </div>
          <div class="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
            <div class="h-full bg-gradient-to-r from-amber-500 to-amber-400 rounded-full transition-all duration-500" style="width:${(earned.length / Math.max(all.length, 1)) * 100}%"></div>
          </div>
        </div>

        <!-- Earned -->
        <div class="mb-8">
          <h3 class="font-heading font-bold text-base text-on-surface flex items-center gap-2 mb-4">
            <span class="material-symbols-outlined text-amber-500" style="font-size:20px; font-variation-settings:'FILL' 1">auto_awesome</span>
            Obtenidas (${earned.length})
          </h3>
          ${earned.length > 0 ? `
            <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
              ${earned.map((b, i) => `
                <div class="stagger-item bg-white rounded-2xl border-2 border-primary-100 p-5 text-center shadow-sm hover:shadow-lg hover:-translate-y-1 transition-all duration-300 cursor-pointer"
                     onclick="window.badgesModule.showBadgeDetail(${JSON.stringify(b).replace(/"/g, '&quot;')}, true)">
                  <div class="w-14 h-14 rounded-full bg-gradient-to-br from-primary-100 to-primary-50 flex items-center justify-center mx-auto mb-3">
                    <span class="material-symbols-outlined text-primary-600" style="font-size:28px; font-variation-settings:'FILL' 1">military_tech</span>
                  </div>
                  <div class="text-sm font-semibold text-on-surface">${escapeHtml(b.name)}</div>
                  <div class="text-[10px] text-slate-400 mt-1 line-clamp-2">${escapeHtml(b.description || '')}</div>
                  ${b.awarded_at ? `<div class="text-[10px] text-primary-400 mt-2">${formatDate(b.awarded_at)}</div>` : ''}
                </div>
              `).join('')}
            </div>
          ` : `
            <div class="text-center py-10 text-slate-400">
              <span class="material-symbols-outlined" style="font-size:40px">military_tech</span>
              <p class="mt-2 text-sm">Aun no has desbloqueado ninguna insignia. Completa retos para ganarlas!</p>
            </div>
          `}
        </div>

        <!-- Locked -->
        ${locked.length > 0 ? `
          <div>
            <h3 class="font-heading font-bold text-base text-on-surface flex items-center gap-2 mb-4">
              <span class="material-symbols-outlined text-slate-400" style="font-size:20px">lock</span>
              Por Obtener (${locked.length})
            </h3>
            <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
              ${locked.map(b => `
                <div class="stagger-item bg-slate-50 rounded-2xl border border-slate-200 p-5 text-center opacity-70 hover:opacity-90 transition-all duration-300 cursor-pointer"
                     onclick="window.badgesModule.showBadgeDetail(${JSON.stringify(b).replace(/"/g, '&quot;')}, false)">
                  <div class="w-14 h-14 rounded-full bg-slate-200 flex items-center justify-center mx-auto mb-3">
                    <span class="material-symbols-outlined text-slate-400" style="font-size:28px">military_tech</span>
                  </div>
                  <div class="text-sm font-semibold text-slate-500">${escapeHtml(b.name)}</div>
                  <div class="text-[10px] text-slate-400 mt-1 line-clamp-2">${escapeHtml(b.description || '')}</div>
                  ${b.hint ? `
                    <div class="mt-2 flex items-center justify-center gap-1 text-[10px] text-amber-500">
                      <span class="material-symbols-outlined" style="font-size:12px">lightbulb</span>
                      ${escapeHtml(b.hint)}
                    </div>
                  ` : ''}
                </div>
              `).join('')}
            </div>
          </div>
        ` : ''}
      </div>
    `;
  }

  function showBadgeDetail(badge, isEarned) {
    const b = typeof badge === 'string' ? JSON.parse(badge) : badge;
    showModal({
      title: `<span class="flex items-center gap-2">
        <span class="material-symbols-outlined ${isEarned ? 'text-primary-600' : 'text-slate-400'}" style="font-size:24px; font-variation-settings:'FILL' 1">military_tech</span>
        ${escapeHtml(b.name)}
      </span>`,
      body: `
        <div class="text-center py-4">
          <div class="w-20 h-20 rounded-full ${isEarned ? 'bg-gradient-to-br from-primary-100 to-primary-50' : 'bg-slate-100'} flex items-center justify-center mx-auto mb-4">
            <span class="material-symbols-outlined ${isEarned ? 'text-primary-600' : 'text-slate-400'}" style="font-size:40px; font-variation-settings:'FILL' 1">military_tech</span>
          </div>
          ${isEarned
            ? '<span class="inline-flex items-center px-3 py-1 bg-emerald-50 text-emerald-600 rounded-full text-xs font-semibold mb-4"><span class="material-symbols-outlined" style="font-size:14px; font-variation-settings:\'FILL\' 1">check_circle</span> Desbloqueada</span>'
            : '<span class="inline-flex items-center px-3 py-1 bg-slate-100 text-slate-500 rounded-full text-xs font-semibold mb-4"><span class="material-symbols-outlined" style="font-size:14px">lock</span> Bloqueada</span>'
          }
          ${b.description ? `<p class="text-sm text-slate-600 mt-3">${escapeHtml(b.description)}</p>` : ''}
          ${b.hint ? `
            <div class="mt-4 flex items-center justify-center gap-2 text-sm text-amber-600">
              <span class="material-symbols-outlined" style="font-size:16px">lightbulb</span>
              <span>${escapeHtml(b.hint)}</span>
            </div>
          ` : ''}
          ${b.awarded_at ? `<p class="mt-4 text-xs text-slate-400">Obtenida el ${formatDate(b.awarded_at)}</p>` : ''}
        </div>
      `,
      footer: `<button type="button" class="px-6 py-2 bg-primary-600 text-white text-sm font-medium rounded-xl hover:bg-primary-700 transition-colors" data-bs-dismiss="modal">Cerrar</button>`
    });
  }

  return { render, showBadgeDetail };
})();
