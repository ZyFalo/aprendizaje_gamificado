// =============================================================================
// auth.js — Landing, Login, Registro, Logout
// =============================================================================

window.authModule = (function() {
  'use strict';

  function renderLanding() {
    const app = document.getElementById('app');
    app.innerHTML = `
      <div class="animate-fade-in">
        <!-- Hero -->
        <div class="text-center py-16 md:py-24 max-w-3xl mx-auto">
          <h1 class="font-heading text-4xl md:text-5xl font-extrabold tracking-tight text-on-surface leading-tight">
            Aprende Programacion<br>
            <span class="text-primary-600">Jugando</span>
          </h1>
          <p class="mt-4 text-lg text-slate-500 max-w-xl mx-auto leading-relaxed">
            Resuelve retos de HTML, CSS, JavaScript y Python. Gana puntos, sube de nivel
            y desbloquea insignias mientras dominas el desarrollo web.
          </p>
          <div class="mt-8 flex items-center justify-center gap-4">
            <a href="#/register" class="px-8 py-3 bg-primary-600 text-white font-semibold rounded-xl hover:bg-primary-700 shadow-lg shadow-primary-600/20 transition-all active:scale-95 no-underline">
              Comenzar Ahora
            </a>
            <a href="#/login" class="px-8 py-3 text-primary-600 font-semibold border border-primary-200 rounded-xl hover:bg-primary-50 transition-all active:scale-95 no-underline">
              Ya tengo cuenta
            </a>
          </div>
        </div>

        <!-- Features -->
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6 max-w-4xl mx-auto pb-16">
          <div class="stagger-item bg-white rounded-2xl p-6 border border-slate-100 shadow-sm hover:shadow-lg hover:-translate-y-1 transition-all duration-300">
            <div class="w-12 h-12 rounded-xl bg-primary-100 flex items-center justify-center mb-4">
              <span class="material-symbols-outlined text-primary-600" style="font-size:24px">code_blocks</span>
            </div>
            <h3 class="font-heading font-bold text-lg text-on-surface">Retos por Nivel</h3>
            <p class="mt-2 text-sm text-slate-500 leading-relaxed">Avanza a tu ritmo con retos de dificultad progresiva. Desde lo basico hasta lo avanzado.</p>
          </div>
          <div class="stagger-item bg-white rounded-2xl p-6 border border-slate-100 shadow-sm hover:shadow-lg hover:-translate-y-1 transition-all duration-300">
            <div class="w-12 h-12 rounded-xl bg-sky-100 flex items-center justify-center mb-4">
              <span class="material-symbols-outlined text-sky-600" style="font-size:24px; font-variation-settings:'FILL' 1">military_tech</span>
            </div>
            <h3 class="font-heading font-bold text-lg text-on-surface">Insignias y Logros</h3>
            <p class="mt-2 text-sm text-slate-500 leading-relaxed">Desbloquea insignias al alcanzar metas. Cada logro te acerca a ser un experto.</p>
          </div>
          <div class="stagger-item bg-white rounded-2xl p-6 border border-slate-100 shadow-sm hover:shadow-lg hover:-translate-y-1 transition-all duration-300">
            <div class="w-12 h-12 rounded-xl bg-amber-100 flex items-center justify-center mb-4">
              <span class="material-symbols-outlined text-amber-600" style="font-size:24px">smart_toy</span>
            </div>
            <h3 class="font-heading font-bold text-lg text-on-surface">Revision con IA</h3>
            <p class="mt-2 text-sm text-slate-500 leading-relaxed">Obtiene feedback inteligente sobre tu codigo. Aprende de tus errores al instante.</p>
          </div>
        </div>
      </div>
    `;
  }

  function renderLogin() {
    const app = document.getElementById('app');
    app.innerHTML = `
      <div class="min-h-[70vh] flex items-center justify-center py-12 animate-fade-in">
        <div class="w-full max-w-md">
          <div class="bg-white rounded-2xl shadow-lg border border-slate-100 p-8">
            <div class="text-center mb-6">
              <div class="w-14 h-14 rounded-2xl bg-primary-100 flex items-center justify-center mx-auto mb-4">
                <span class="material-symbols-outlined text-primary-600" style="font-size:28px; font-variation-settings:'FILL' 1">school</span>
              </div>
              <h1 class="font-heading text-2xl font-extrabold tracking-tight">Bienvenido</h1>
              <p class="mt-1 text-sm text-slate-400">Inicia sesion para continuar aprendiendo</p>
            </div>

            <form id="login-form" class="space-y-4">
              <div>
                <label class="block text-sm font-medium text-slate-700 mb-1.5" for="login-email">Correo electronico</label>
                <input class="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 transition-colors" type="email" id="login-email" placeholder="tu@email.com" required autocomplete="email">
              </div>

              <div>
                <label class="block text-sm font-medium text-slate-700 mb-1.5" for="login-password">Contrasena</label>
                <input class="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 transition-colors" type="password" id="login-password" placeholder="Tu contrasena" required autocomplete="current-password">
              </div>

              <div id="login-error" class="hidden text-sm text-rose-600 bg-rose-50 border border-rose-200 rounded-xl px-4 py-3"></div>

              <button type="submit" class="w-full py-3 bg-primary-600 text-white font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-[0.98] flex items-center justify-center gap-2" id="login-btn">
                Iniciar Sesion
              </button>
            </form>

            <p class="text-center text-sm text-slate-400 mt-6">
              No tienes cuenta? <a href="#/register" class="text-primary-600 font-medium hover:text-primary-700 no-underline">Registrate aqui</a>
            </p>
          </div>
        </div>
      </div>
    `;

    document.getElementById('login-form').addEventListener('submit', handleLogin);
  }

  async function handleLogin(e) {
    e.preventDefault();
    const btn = document.getElementById('login-btn');
    const errorEl = document.getElementById('login-error');
    errorEl.classList.add('hidden');

    const email = document.getElementById('login-email').value.trim();
    const password = document.getElementById('login-password').value;

    if (!email || !password) {
      errorEl.textContent = 'Completa todos los campos';
      errorEl.classList.remove('hidden');
      return;
    }

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner spinner--sm"></span> Ingresando...';

    try {
      const data = await api.post('/auth/login', { email, password }, { skipAuth: true });
      api.setToken(data.access_token);

      const user = await api.get('/auth/me');
      window.appState.user = user;
      window.appState.isAuthenticated = true;

      showToast('Bienvenido, ' + escapeHtml(user.name || user.email) + '!', 'success');
      window.location.hash = '#/dashboard';
    } catch (err) {
      errorEl.textContent = err.message || 'Error al iniciar sesion';
      errorEl.classList.remove('hidden');
      btn.disabled = false;
      btn.textContent = 'Iniciar Sesion';
    }
  }

  function renderRegister() {
    const app = document.getElementById('app');
    app.innerHTML = `
      <div class="min-h-[70vh] flex items-center justify-center py-12 animate-fade-in">
        <div class="w-full max-w-md">
          <div class="bg-white rounded-2xl shadow-lg border border-slate-100 p-8">
            <div class="text-center mb-6">
              <div class="w-14 h-14 rounded-2xl bg-primary-100 flex items-center justify-center mx-auto mb-4">
                <span class="material-symbols-outlined text-primary-600" style="font-size:28px">person_add</span>
              </div>
              <h1 class="font-heading text-2xl font-extrabold tracking-tight">Crea tu cuenta</h1>
              <p class="mt-1 text-sm text-slate-400">Unete y comienza a resolver retos de programacion</p>
            </div>

            <form id="register-form" class="space-y-4">
              <div>
                <label class="block text-sm font-medium text-slate-700 mb-1.5" for="reg-email">Correo electronico</label>
                <input class="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 transition-colors" type="email" id="reg-email" placeholder="tu@email.com" required autocomplete="email">
              </div>

              <div>
                <label class="block text-sm font-medium text-slate-700 mb-1.5" for="reg-name">Nombre completo</label>
                <input class="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 transition-colors" type="text" id="reg-name" placeholder="Tu nombre" required autocomplete="name">
              </div>

              <div>
                <label class="block text-sm font-medium text-slate-700 mb-1.5" for="reg-password">Contrasena</label>
                <input class="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 transition-colors" type="password" id="reg-password" placeholder="Minimo 8 caracteres" required autocomplete="new-password" minlength="8">
              </div>

              <div>
                <label class="block text-sm font-medium text-slate-700 mb-1.5" for="reg-confirm">Confirmar contrasena</label>
                <input class="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 transition-colors" type="password" id="reg-confirm" placeholder="Repite tu contrasena" required autocomplete="new-password">
              </div>

              <div id="register-error" class="hidden text-sm text-rose-600 bg-rose-50 border border-rose-200 rounded-xl px-4 py-3"></div>

              <button type="submit" class="w-full py-3 bg-primary-600 text-white font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-[0.98] flex items-center justify-center gap-2" id="register-btn">
                Crear Cuenta
              </button>
            </form>

            <p class="text-center text-sm text-slate-400 mt-6">
              Ya tienes cuenta? <a href="#/login" class="text-primary-600 font-medium hover:text-primary-700 no-underline">Inicia sesion</a>
            </p>
          </div>
        </div>
      </div>
    `;

    document.getElementById('register-form').addEventListener('submit', handleRegister);
  }

  async function handleRegister(e) {
    e.preventDefault();
    const btn = document.getElementById('register-btn');
    const errorEl = document.getElementById('register-error');
    errorEl.classList.add('hidden');

    const email = document.getElementById('reg-email').value.trim();
    const name = document.getElementById('reg-name').value.trim();
    const password = document.getElementById('reg-password').value;
    const confirm = document.getElementById('reg-confirm').value;

    if (!email || !name || !password || !confirm) {
      errorEl.textContent = 'Completa todos los campos';
      errorEl.classList.remove('hidden');
      return;
    }

    if (password !== confirm) {
      errorEl.textContent = 'Las contrasenas no coinciden';
      errorEl.classList.remove('hidden');
      return;
    }

    if (password.length < 8) {
      errorEl.textContent = 'La contrasena debe tener al menos 8 caracteres';
      errorEl.classList.remove('hidden');
      return;
    }

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner spinner--sm"></span> Creando cuenta...';

    try {
      const data = await api.post('/auth/register', { email, name, password }, { skipAuth: true });
      api.setToken(data.access_token);

      const user = await api.get('/auth/me');
      window.appState.user = user;
      window.appState.isAuthenticated = true;

      showToast('Cuenta creada! Bienvenido, ' + escapeHtml(user.name) + '!', 'success');
      window.location.hash = '#/dashboard';
    } catch (err) {
      errorEl.textContent = err.message || 'Error al registrarse';
      errorEl.classList.remove('hidden');
      btn.disabled = false;
      btn.textContent = 'Crear Cuenta';
    }
  }

  function logout() {
    api.removeToken();
    window.appState.user = null;
    window.appState.isAuthenticated = false;
    showToast('Sesion cerrada correctamente', 'info');
    window.location.hash = '#/login';
  }

  return {
    renderLanding,
    renderLogin,
    renderRegister,
    logout,
  };
})();
