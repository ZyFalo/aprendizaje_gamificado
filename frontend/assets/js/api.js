// =============================================================================
// api.js — Wrapper fetch con JWT, interceptor 401, manejo de errores
// =============================================================================

const API_BASE = '/api';

// ── Toast helper ────────────────────────────────────────────────────────────

function showToast(message, type = 'info') {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'fixed top-4 right-4 z-[9999] flex flex-col gap-3 max-w-sm';
    document.body.appendChild(container);
  }

  const config = {
    success: { border: 'border-l-emerald-500', icon: 'check_circle', iconColor: 'text-emerald-500', fill: "font-variation-settings:'FILL' 1" },
    error:   { border: 'border-l-rose-500',    icon: 'cancel',       iconColor: 'text-rose-500',    fill: '' },
    warning: { border: 'border-l-amber-500',   icon: 'warning',      iconColor: 'text-amber-500',   fill: '' },
    info:    { border: 'border-l-sky-500',      icon: 'info',         iconColor: 'text-sky-500',     fill: '' },
  };
  const c = config[type] || config.info;

  const toast = document.createElement('div');
  toast.className = `bg-white shadow-xl rounded-xl border border-slate-100 border-l-4 ${c.border} p-4 flex items-start gap-3 animate-slide-down`;
  toast.innerHTML = `
    <span class="material-symbols-outlined ${c.iconColor} flex-shrink-0" style="${c.fill}">${c.icon}</span>
    <span class="text-sm text-slate-700 flex-1 leading-snug">${message}</span>
    <button onclick="this.parentElement.remove()" class="text-slate-400 hover:text-slate-600 flex-shrink-0 transition-colors">
      <span class="material-symbols-outlined" style="font-size:16px">close</span>
    </button>
  `;

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.animation = 'slideUp 0.3s ease-out forwards';
    setTimeout(() => toast.remove(), 300);
  }, 5000);
}

// ── Token helpers ───────────────────────────────────────────────────────────

function getToken() {
  return localStorage.getItem('jwt_token');
}

function setToken(token) {
  localStorage.setItem('jwt_token', token);
}

function removeToken() {
  localStorage.removeItem('jwt_token');
}

// ── Request principal ───────────────────────────────────────────────────────

let isRedirectingFor401 = false;

async function request(method, path, body = null, options = {}) {
  const url = path.startsWith('http') ? path : `${API_BASE}${path}`;

  const headers = {
    'Accept': 'application/json',
  };

  const token = getToken();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const fetchOptions = {
    method,
    headers,
  };

  if (body !== null && body !== undefined) {
    if (body instanceof FormData) {
      fetchOptions.body = body;
    } else {
      headers['Content-Type'] = 'application/json';
      fetchOptions.body = JSON.stringify(body);
    }
  }

  let response;
  try {
    response = await fetch(url, fetchOptions);
  } catch (err) {
    throw { network: true, message: 'Error de conexion. Verifica tu internet.' };
  }

  // Interceptor 401 — sesion expirada
  if (response.status === 401 && !options.skipAuth) {
    if (!isRedirectingFor401) {
      isRedirectingFor401 = true;
      removeToken();
      showToast('Tu sesion ha expirado. Redirigiendo al login...', 'warning');
      setTimeout(() => {
        window.location.hash = '#/login';
        isRedirectingFor401 = false;
      }, 3000);
    }
    throw { status: 401, message: 'Sesion expirada' };
  }

  // No content
  if (response.status === 204) {
    return null;
  }

  let data;
  try {
    data = await response.json();
  } catch {
    if (response.ok) return null;
    throw { status: response.status, message: 'Error inesperado del servidor' };
  }

  if (!response.ok) {
    // Error 422 — Validacion Pydantic
    if (response.status === 422 && data.detail && Array.isArray(data.detail)) {
      const messages = data.detail.map(e => {
        const field = e.loc ? e.loc[e.loc.length - 1] : '';
        return field ? `${field}: ${e.msg}` : e.msg;
      });
      throw { status: 422, validation: data.detail, message: messages.join('\n'), messages };
    }

    // Error 409 — Conflicto (dependencias, duplicados)
    if (response.status === 409) {
      throw { status: 409, message: data.detail || 'Conflicto: el recurso tiene dependencias' };
    }

    // Error de negocio — detail string
    if (data.detail && typeof data.detail === 'string') {
      throw { status: response.status, message: data.detail };
    }

    throw { status: response.status, message: `Error ${response.status}`, data };
  }

  return data;
}

// ── Metodos HTTP ────────────────────────────────────────────────────────────

const api = {
  get:    (path, options) => request('GET', path, null, options),
  post:   (path, body, options) => request('POST', path, body, options),
  put:    (path, body, options) => request('PUT', path, body, options),
  patch:  (path, body, options) => request('PATCH', path, body, options),
  delete: (path, options) => request('DELETE', path, null, options),

  // Token helpers
  getToken,
  setToken,
  removeToken,

  // Toast helper (exportado para uso global)
  showToast,
};

// ── Helpers de paginacion ───────────────────────────────────────────────────

function renderPagination(paginationData, onPageChange) {
  const { page, total_pages } = paginationData;
  if (total_pages <= 1) return '';

  const maxVisible = 5;
  let start = Math.max(1, page - Math.floor(maxVisible / 2));
  let end = Math.min(total_pages, start + maxVisible - 1);
  if (end - start < maxVisible - 1) {
    start = Math.max(1, end - maxVisible + 1);
  }

  let pages = '';

  if (start > 1) {
    pages += `<button class="w-9 h-9 flex items-center justify-center rounded-lg text-sm font-medium text-slate-600 hover:bg-primary-50 hover:text-primary-600 transition-colors" data-page="1">1</button>`;
    if (start > 2) pages += `<span class="w-9 h-9 flex items-center justify-center text-slate-400">...</span>`;
  }

  for (let i = start; i <= end; i++) {
    if (i === page) {
      pages += `<button class="w-9 h-9 flex items-center justify-center rounded-lg text-sm font-medium bg-primary-600 text-white shadow-sm" data-page="${i}">${i}</button>`;
    } else {
      pages += `<button class="w-9 h-9 flex items-center justify-center rounded-lg text-sm font-medium text-slate-600 hover:bg-primary-50 hover:text-primary-600 transition-colors" data-page="${i}">${i}</button>`;
    }
  }

  if (end < total_pages) {
    if (end < total_pages - 1) pages += `<span class="w-9 h-9 flex items-center justify-center text-slate-400">...</span>`;
    pages += `<button class="w-9 h-9 flex items-center justify-center rounded-lg text-sm font-medium text-slate-600 hover:bg-primary-50 hover:text-primary-600 transition-colors" data-page="${total_pages}">${total_pages}</button>`;
  }

  return `
    <div class="pagination flex items-center justify-center gap-1 mt-8">
      <button class="w-9 h-9 flex items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100 transition-colors disabled:opacity-40 disabled:cursor-not-allowed" ${page <= 1 ? 'disabled' : ''} data-page="${page - 1}">
        <span class="material-symbols-outlined" style="font-size:18px">chevron_left</span>
      </button>
      ${pages}
      <button class="w-9 h-9 flex items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100 transition-colors disabled:opacity-40 disabled:cursor-not-allowed" ${page >= total_pages ? 'disabled' : ''} data-page="${page + 1}">
        <span class="material-symbols-outlined" style="font-size:18px">chevron_right</span>
      </button>
      <span class="ml-4 text-xs text-slate-400">${paginationData.total} resultados</span>
    </div>
  `;
}

function bindPagination(container, onPageChange) {
  const paginationEl = container.querySelector('.pagination');
  if (!paginationEl) return;

  paginationEl.addEventListener('click', (e) => {
    const btn = e.target.closest('button[data-page]');
    if (btn && !btn.disabled) {
      const page = parseInt(btn.dataset.page);
      if (!isNaN(page)) onPageChange(page);
    }
  });
}

// ── Modal helper (Bootstrap) ────────────────────────────────────────────────

function showModal({ title, body, footer, size }) {
  const modalEl = document.getElementById('genericModal');
  if (!modalEl) return;
  document.getElementById('genericModalTitle').innerHTML = title || '';
  document.getElementById('genericModalBody').innerHTML = body || '';
  document.getElementById('genericModalFooter').innerHTML = footer || '';
  if (size) {
    modalEl.querySelector('.modal-dialog').className = `modal-dialog modal-dialog-centered ${size}`;
  } else {
    modalEl.querySelector('.modal-dialog').className = 'modal-dialog modal-dialog-centered';
  }
  const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
  modal.show();
  return modal;
}

function hideModal() {
  const modalEl = document.getElementById('genericModal');
  if (!modalEl) return;
  const modal = bootstrap.Modal.getInstance(modalEl);
  if (modal) modal.hide();
}

// Exportar al scope global
window.api = api;
window.showToast = showToast;
window.renderPagination = renderPagination;
window.bindPagination = bindPagination;
window.showModal = showModal;
window.hideModal = hideModal;
