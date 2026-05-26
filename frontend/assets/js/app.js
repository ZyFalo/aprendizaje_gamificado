// =============================================================================
// app.js — Router hash-based, topbar + bottom nav, carga de modulos
// =============================================================================

(function() {
  'use strict';

  // ── Estado global ─────────────────────────────────────────────────────────

  window.appState = {
    user: null,
    isAuthenticated: false,
  };

  // ── Rutas ─────────────────────────────────────────────────────────────────

  const PUBLIC_ROUTES = ['#/login', '#/register', '#/', '#'];
  const ADMIN_ROUTES_PREFIX = '#/admin';

  const routes = {
    '#/':              () => window.authModule.renderLanding(),
    '#/login':         () => window.authModule.renderLogin(),
    '#/register':      () => window.authModule.renderRegister(),
    '#/dashboard':     () => window.dashboardModule.render(),
    '#/challenges':    () => window.challengesModule.renderList(),
    '#/progress':      () => window.progressModule.render(),
    '#/badges':        () => window.badgesModule.render(),
    '#/code-review':   () => window.codeReviewModule.render(),
    '#/admin':         () => window.adminModule.render(),
    '#/admin/students':    () => window.adminModule.render('students'),
    '#/admin/challenges':  () => window.adminModule.render('challenges'),
    '#/admin/badges':      () => window.adminModule.render('badges'),
    '#/admin/levels':      () => window.adminModule.render('levels'),
    '#/admin/categories':  () => window.adminModule.render('categories'),
    '#/admin/teachers':    () => window.adminModule.render('teachers'),
  };

  // ── Router ────────────────────────────────────────────────────────────────

  function getHash() {
    return window.location.hash || '#/';
  }

  function getBaseHash(hash) {
    const parts = hash.split('/');
    if (parts.length >= 3 && parts[1] === 'challenges' && parts[2]) {
      return '#/challenges/:id';
    }
    return hash;
  }

  function isPublicRoute(hash) {
    return PUBLIC_ROUTES.includes(hash) || hash === '';
  }

  function isAdminRoute(hash) {
    return hash.startsWith(ADMIN_ROUTES_PREFIX);
  }

  async function navigate() {
    const hash = getHash();
    const baseHash = getBaseHash(hash);

    // Si es ruta publica, renderizar sin auth
    if (isPublicRoute(hash)) {
      if (appState.isAuthenticated && (hash === '#/login' || hash === '#/register' || hash === '#/' || hash === '#')) {
        window.location.hash = '#/dashboard';
        return;
      }
      renderPublicNav();
      const routeHandler = routes[hash] || routes['#/'];
      if (routeHandler) routeHandler();
      return;
    }

    // Ruta protegida: verificar autenticacion
    if (!appState.isAuthenticated) {
      const valid = await validateToken();
      if (!valid) {
        window.location.hash = '#/login';
        return;
      }
    }

    // Verificar acceso admin
    if (isAdminRoute(hash) && appState.user && appState.user.role === 'student') {
      showToast('No tienes permisos para acceder a esa seccion', 'warning');
      window.location.hash = '#/dashboard';
      return;
    }

    renderAuthNav();
    updateActiveNavLink(hash);

    // Ruta de detalle de reto
    if (baseHash === '#/challenges/:id') {
      const id = hash.split('/')[2];
      window.challengesModule.renderDetail(id);
      return;
    }

    // Ruta directa
    const routeHandler = routes[hash];
    if (routeHandler) {
      routeHandler();
    } else {
      const app = document.getElementById('app');
      app.innerHTML = `
        <div class="flex flex-col items-center justify-center py-20 animate-fade-in">
          <span class="material-symbols-outlined text-slate-300" style="font-size:64px">search_off</span>
          <h2 class="mt-4 text-xl font-heading font-bold text-slate-700">Pagina no encontrada</h2>
          <p class="mt-2 text-slate-400 text-sm">La pagina que buscas no existe.</p>
          <a href="#/dashboard" class="mt-6 px-6 py-2.5 bg-primary-600 text-white text-sm font-medium rounded-xl hover:bg-primary-700 transition-colors no-underline active:scale-95">Ir al Dashboard</a>
        </div>
      `;
    }
  }

  // ── Validar token ─────────────────────────────────────────────────────────

  async function validateToken() {
    const token = api.getToken();
    if (!token) return false;

    try {
      const user = await api.get('/auth/me', { skipAuth: true });
      appState.user = user;
      appState.isAuthenticated = true;
      return true;
    } catch (err) {
      api.removeToken();
      appState.user = null;
      appState.isAuthenticated = false;
      api.showToast('Tu sesion ha expirado', 'error');
      await new Promise(resolve => setTimeout(resolve, 3000));
      return false;
    }
  }

  // ── Navegacion ────────────────────────────────────────────────────────────

  function renderPublicNav() {
    const topbar = document.getElementById('topbar');
    if (!topbar) return;

    topbar.innerHTML = `
      <div class="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        <a href="#/" class="flex items-center gap-2 text-primary-600 no-underline">
          <span class="material-symbols-outlined" style="font-variation-settings:'FILL' 1; font-size:28px">school</span>
          <span class="font-heading font-extrabold text-lg tracking-tight hidden sm:inline">Aprendizaje Gamificado</span>
          <span class="font-heading font-extrabold text-lg sm:hidden">AG</span>
        </a>
        <div class="flex items-center gap-3">
          <a href="#/login" class="px-4 py-2 text-sm font-medium text-primary-600 border border-primary-600 rounded-xl hover:bg-primary-50 transition-colors no-underline">Iniciar Sesion</a>
          <a href="#/register" class="px-4 py-2 text-sm font-medium text-white bg-primary-600 rounded-xl hover:bg-primary-700 transition-colors no-underline">Registrarse</a>
        </div>
      </div>
    `;

    // Hide bottom nav + sidebar
    const bottomNav = document.getElementById('bottom-nav');
    if (bottomNav) { bottomNav.innerHTML = ''; bottomNav.classList.add('hidden'); }
    const sidebar = document.getElementById('sidebar');
    if (sidebar) { sidebar.innerHTML = ''; sidebar.classList.add('hidden'); }
    const overlay = document.getElementById('sidebar-overlay');
    if (overlay) overlay.classList.add('hidden');
    const app = document.getElementById('app');
    if (app) app.classList.remove('has-sidebar');
    closeSidebar();
  }

  function renderAuthNav() {
    const topbar = document.getElementById('topbar');
    if (!topbar) return;
    const user = appState.user;
    if (!user) return;

    const isTeacherOrAdmin = user.role === 'teacher' || user.role === 'admin';
    const isAdmin = user.role === 'admin';
    const initials = (user.name || user.email || '?').split(' ').map(w => w[0]).slice(0, 2).join('').toUpperCase();

    // Topbar: logo + puntos + perfil (sin nav items — esos van al sidebar)
    topbar.innerHTML = `
      <div class="px-4 sm:px-6 h-16 flex items-center justify-between">
        <div class="flex items-center gap-3">
          <button onclick="toggleSidebar()" class="lg:hidden p-2 rounded-lg hover:bg-slate-100 transition-colors text-slate-500">
            <span class="material-symbols-outlined" style="font-size:22px">menu</span>
          </button>
          <a href="#/dashboard" class="flex items-center gap-2 text-primary-600 no-underline flex-shrink-0">
            <span class="material-symbols-outlined" style="font-variation-settings:'FILL' 1; font-size:28px">school</span>
            <span class="font-heading font-extrabold text-lg tracking-tight hidden sm:inline">Aprendizaje Gamificado</span>
            <span class="font-heading font-extrabold text-lg sm:hidden">AG</span>
          </a>
        </div>

        <div class="flex items-center gap-3">
          <div class="flex items-center gap-1.5 px-3 py-1.5 bg-amber-50 text-amber-700 rounded-full text-sm font-semibold">
            <span class="material-symbols-outlined" style="font-size:16px; font-variation-settings:'FILL' 1">stars</span>
            <span id="topbar-points">--</span>
          </div>

          <div class="dropdown" id="profile-dropdown">
            <button type="button" data-bs-toggle="dropdown" aria-expanded="false" class="flex items-center gap-2 px-2 py-1.5 rounded-xl hover:bg-slate-100 transition-colors border-0 bg-transparent">
              <div class="w-8 h-8 rounded-full bg-primary-600 text-white flex items-center justify-center text-xs font-bold">${escapeHtml(initials)}</div>
              <span class="hidden sm:inline text-sm font-medium text-slate-700 max-w-[120px] truncate">${escapeHtml(user.name || user.email)}</span>
              <span class="material-symbols-outlined text-slate-400" style="font-size:16px">expand_more</span>
            </button>
            <ul class="dropdown-menu dropdown-menu-end mt-2 border border-slate-100 shadow-xl rounded-xl py-2" style="min-width:14rem">
              <li class="px-4 py-1 text-xs text-slate-400">${escapeHtml(user.email)}</li>
              <li class="px-4 py-1">
                <span class="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-full ${user.role === 'admin' ? 'bg-amber-100 text-amber-700' : user.role === 'teacher' ? 'bg-sky-100 text-sky-700' : 'bg-primary-100 text-primary-700'}">${user.role}</span>
              </li>
              <li><hr class="my-1 border-slate-100"></li>
              <li>
                <button type="button" onclick="window.authModule.logout()" class="w-full text-left px-4 py-2 text-sm text-rose-600 hover:bg-rose-50 flex items-center gap-2 transition-colors border-0 bg-transparent">
                  <span class="material-symbols-outlined" style="font-size:16px">logout</span> Cerrar Sesion
                </button>
              </li>
            </ul>
          </div>
        </div>
      </div>
    `;

    // Sidebar
    const sidebarEl = document.getElementById('sidebar');
    if (sidebarEl) sidebarEl.classList.remove('hidden');
    const overlayEl = document.getElementById('sidebar-overlay');
    if (overlayEl) overlayEl.classList.remove('hidden');
    renderSidebar(user, isTeacherOrAdmin, isAdmin);

    // Add sidebar offset to main content
    const app = document.getElementById('app');
    if (app) app.classList.add('has-sidebar');

    // Bottom nav (mobile)
    renderBottomNav(user, isTeacherOrAdmin);

    // Fetch points
    updateTopbarPoints();
  }

  function renderSidebar(user, isTeacherOrAdmin, isAdmin) {
    const sidebar = document.getElementById('sidebar');
    if (!sidebar) return;

    let adminLinks = '';
    if (isTeacherOrAdmin) {
      adminLinks = `
        <div class="mt-6 mb-2 px-4 text-[10px] font-bold text-slate-400 uppercase tracking-widest">Administracion</div>
        <a href="#/admin/students" class="nav-link flex items-center gap-3 px-4 py-2.5 mx-2 rounded-xl text-sm font-medium text-slate-600 hover:text-primary-600 hover:bg-primary-50/50 transition-all no-underline" data-route="#/admin/students" onclick="closeSidebar()">
          <span class="material-symbols-outlined" style="font-size:20px">people</span> Estudiantes
        </a>
        <a href="#/admin/challenges" class="nav-link flex items-center gap-3 px-4 py-2.5 mx-2 rounded-xl text-sm font-medium text-slate-600 hover:text-primary-600 hover:bg-primary-50/50 transition-all no-underline" data-route="#/admin/challenges" onclick="closeSidebar()">
          <span class="material-symbols-outlined" style="font-size:20px">code_blocks</span> Retos
        </a>
      `;
      if (isAdmin) {
        adminLinks += `
          <a href="#/admin/badges" class="nav-link flex items-center gap-3 px-4 py-2.5 mx-2 rounded-xl text-sm font-medium text-slate-600 hover:text-primary-600 hover:bg-primary-50/50 transition-all no-underline" data-route="#/admin/badges" onclick="closeSidebar()">
            <span class="material-symbols-outlined" style="font-size:20px">military_tech</span> Insignias
          </a>
          <a href="#/admin/levels" class="nav-link flex items-center gap-3 px-4 py-2.5 mx-2 rounded-xl text-sm font-medium text-slate-600 hover:text-primary-600 hover:bg-primary-50/50 transition-all no-underline" data-route="#/admin/levels" onclick="closeSidebar()">
            <span class="material-symbols-outlined" style="font-size:20px">leaderboard</span> Niveles
          </a>
          <a href="#/admin/categories" class="nav-link flex items-center gap-3 px-4 py-2.5 mx-2 rounded-xl text-sm font-medium text-slate-600 hover:text-primary-600 hover:bg-primary-50/50 transition-all no-underline" data-route="#/admin/categories" onclick="closeSidebar()">
            <span class="material-symbols-outlined" style="font-size:20px">folder</span> Categorias
          </a>
          <a href="#/admin/teachers" class="nav-link flex items-center gap-3 px-4 py-2.5 mx-2 rounded-xl text-sm font-medium text-slate-600 hover:text-primary-600 hover:bg-primary-50/50 transition-all no-underline" data-route="#/admin/teachers" onclick="closeSidebar()">
            <span class="material-symbols-outlined" style="font-size:20px">person_add</span> Crear Docente
          </a>
        `;
      }
    }

    sidebar.innerHTML = `
      <div class="flex flex-col h-full py-4">
        <div class="flex-1">
          <a href="#/dashboard" class="nav-link flex items-center gap-3 px-4 py-2.5 mx-2 rounded-xl text-sm font-medium text-slate-600 hover:text-primary-600 hover:bg-primary-50/50 transition-all no-underline" data-route="#/dashboard" onclick="closeSidebar()">
            <span class="material-symbols-outlined" style="font-size:20px">dashboard</span> Dashboard
          </a>
          <a href="#/challenges" class="nav-link flex items-center gap-3 px-4 py-2.5 mx-2 rounded-xl text-sm font-medium text-slate-600 hover:text-primary-600 hover:bg-primary-50/50 transition-all no-underline" data-route="#/challenges" onclick="closeSidebar()">
            <span class="material-symbols-outlined" style="font-size:20px">code_blocks</span> Retos
          </a>
          <a href="#/progress" class="nav-link flex items-center gap-3 px-4 py-2.5 mx-2 rounded-xl text-sm font-medium text-slate-600 hover:text-primary-600 hover:bg-primary-50/50 transition-all no-underline" data-route="#/progress" onclick="closeSidebar()">
            <span class="material-symbols-outlined" style="font-size:20px">leaderboard</span> Progreso
          </a>
          <a href="#/badges" class="nav-link flex items-center gap-3 px-4 py-2.5 mx-2 rounded-xl text-sm font-medium text-slate-600 hover:text-primary-600 hover:bg-primary-50/50 transition-all no-underline" data-route="#/badges" onclick="closeSidebar()">
            <span class="material-symbols-outlined" style="font-size:20px">military_tech</span> Insignias
          </a>
          <a href="#/code-review" class="nav-link flex items-center gap-3 px-4 py-2.5 mx-2 rounded-xl text-sm font-medium text-slate-600 hover:text-primary-600 hover:bg-primary-50/50 transition-all no-underline" data-route="#/code-review" onclick="closeSidebar()">
            <span class="material-symbols-outlined" style="font-size:20px">smart_toy</span> Revision IA
          </a>
          ${adminLinks}
        </div>
        <div class="border-t border-slate-100 pt-3 mt-3">
          <a href="#" class="flex items-center gap-3 px-4 py-2 mx-2 rounded-lg text-xs font-medium text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-all no-underline">
            <span class="material-symbols-outlined" style="font-size:18px">settings</span> Configuracion
          </a>
        </div>
      </div>
    `;
  }

  function renderBottomNav(user, isTeacherOrAdmin) {
    const bottomNav = document.getElementById('bottom-nav');
    if (!bottomNav) return;

    let items = `
      <a href="#/dashboard" class="bottom-nav-item flex flex-col items-center gap-0.5 py-1 text-slate-400 no-underline transition-colors" data-route="#/dashboard">
        <span class="material-symbols-outlined" style="font-size:22px">dashboard</span>
        <span class="text-[10px] font-medium">Inicio</span>
      </a>
      <a href="#/challenges" class="bottom-nav-item flex flex-col items-center gap-0.5 py-1 text-slate-400 no-underline transition-colors" data-route="#/challenges">
        <span class="material-symbols-outlined" style="font-size:22px">code_blocks</span>
        <span class="text-[10px] font-medium">Retos</span>
      </a>
      <a href="#/progress" class="bottom-nav-item flex flex-col items-center gap-0.5 py-1 text-slate-400 no-underline transition-colors" data-route="#/progress">
        <span class="material-symbols-outlined" style="font-size:22px">leaderboard</span>
        <span class="text-[10px] font-medium">Progreso</span>
      </a>
      <a href="#/badges" class="bottom-nav-item flex flex-col items-center gap-0.5 py-1 text-slate-400 no-underline transition-colors" data-route="#/badges">
        <span class="material-symbols-outlined" style="font-size:22px">military_tech</span>
        <span class="text-[10px] font-medium">Insignias</span>
      </a>
      <a href="#/code-review" class="bottom-nav-item flex flex-col items-center gap-0.5 py-1 text-slate-400 no-underline transition-colors" data-route="#/code-review">
        <span class="material-symbols-outlined" style="font-size:22px">smart_toy</span>
        <span class="text-[10px] font-medium">Codigo</span>
      </a>
    `;

    if (isTeacherOrAdmin) {
      items += `
        <a href="#/admin" class="bottom-nav-item flex flex-col items-center gap-0.5 py-1 text-slate-400 no-underline transition-colors" data-route="#/admin">
          <span class="material-symbols-outlined" style="font-size:22px">admin_panel_settings</span>
          <span class="text-[10px] font-medium">Admin</span>
        </a>
      `;
    }

    bottomNav.innerHTML = `<div class="flex justify-around items-center px-2 py-2 pb-[env(safe-area-inset-bottom)]">${items}</div>`;
    bottomNav.classList.remove('hidden');
  }

  async function updateTopbarPoints() {
    try {
      const progress = await api.get('/progress');
      const el = document.getElementById('topbar-points');
      if (el) el.textContent = (progress.total_points || 0) + ' pts';
    } catch (e) {
      // silently fail
    }
  }

  function updateActiveNavLink(hash) {
    // Desktop nav
    document.querySelectorAll('.nav-link').forEach(link => {
      const route = link.dataset.route;
      if (route) {
        const isActive = hash.startsWith(route);
        link.classList.toggle('!text-primary-600', isActive);
        link.classList.toggle('!bg-primary-50', isActive);
        link.classList.toggle('text-slate-600', !isActive);
      }
    });

    // Bottom nav
    document.querySelectorAll('.bottom-nav-item').forEach(link => {
      const route = link.dataset.route;
      if (route) {
        const isActive = hash.startsWith(route);
        if (isActive) {
          link.classList.remove('text-slate-400');
          link.classList.add('text-primary-600');
          link.querySelector('.material-symbols-outlined').style.fontVariationSettings = "'FILL' 1";
        } else {
          link.classList.add('text-slate-400');
          link.classList.remove('text-primary-600');
          link.querySelector('.material-symbols-outlined').style.fontVariationSettings = "'FILL' 0";
        }
      }
    });
  }

  // ── Helpers globales ──────────────────────────────────────────────────────

  window.toggleSidebar = function() {
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebar-overlay');
    if (sidebar) sidebar.classList.toggle('open');
    if (overlay) overlay.classList.toggle('open');
  };

  window.closeSidebar = function() {
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebar-overlay');
    if (sidebar) sidebar.classList.remove('open');
    if (overlay) overlay.classList.remove('open');
  };

  window.toggleDropdown = function(id) {
    const dd = document.getElementById(id);
    if (!dd) return;
    const menu = dd.querySelector('.dropdown-menu');
    if (!menu) return;
    // Cerrar otros
    document.querySelectorAll('.dropdown-menu').forEach(m => {
      if (!dd.contains(m)) m.classList.add('hidden');
    });
    menu.classList.toggle('hidden');
  };

  // Cerrar dropdowns al hacer click fuera
  document.addEventListener('click', (e) => {
    if (!e.target.closest('#profile-dropdown')) {
      document.querySelectorAll('.dropdown-menu').forEach(m => m.classList.add('hidden'));
    }
  });

  window.escapeHtml = function(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  };

  window.getCategoryColor = function(categoryName) {
    if (!categoryName) return '#94a3b8';
    const name = categoryName.toLowerCase();
    if (name === 'html') return '#E34F26';
    if (name === 'css') return '#1572B6';
    if (name === 'javascript' || name === 'js') return '#F7DF1E';
    if (name === 'python') return '#3776AB';
    return '#4F46E5';
  };

  window.formatDate = function(dateStr) {
    if (!dateStr) return '';
    const d = new Date(dateStr);
    return d.toLocaleDateString('es-ES', { day: 'numeric', month: 'short', year: 'numeric' });
  };

  // ── Inicializacion ────────────────────────────────────────────────────────

  async function init() {
    window.addEventListener('hashchange', navigate);

    if (!window.location.hash) {
      window.location.hash = '#/';
    }

    await navigate();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

})();
