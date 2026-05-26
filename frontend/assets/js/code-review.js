// =============================================================================
// code-review.js — Revision de codigo con Gemini
// =============================================================================

window.codeReviewModule = (function() {
  'use strict';

  function render() {
    const app = document.getElementById('app');

    app.innerHTML = `
      <div class="animate-fade-in">
        <!-- Header -->
        <div class="mb-6">
          <h1 class="font-heading text-2xl md:text-3xl font-extrabold tracking-tight text-on-surface flex items-center gap-2">
            <span class="material-symbols-outlined text-primary-600" style="font-size:28px">smart_toy</span>
            Revision de Codigo
          </h1>
          <p class="mt-1 text-slate-400 text-sm">Envia tu codigo y recibe feedback inteligente de nuestra IA</p>
        </div>

        <div class="max-w-4xl">
          <!-- Language select -->
          <div class="mb-4">
            <label class="block text-sm font-medium text-slate-700 mb-1.5" for="cr-language">Lenguaje</label>
            <select id="cr-language" class="w-48 px-3 py-2 border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-primary-600/20 focus:border-primary-600 bg-white">
              <option value="html">HTML</option>
              <option value="css">CSS</option>
              <option value="javascript" selected>JavaScript</option>
              <option value="python">Python</option>
            </select>
          </div>

          <!-- Code editor -->
          <div class="mb-4">
            <label class="block text-sm font-medium text-slate-700 mb-1.5" for="cr-code">Tu codigo</label>
            <div class="dark-editor bg-[#1E1E2E] rounded-xl overflow-hidden">
              <div class="flex items-center gap-2 px-4 py-2.5 bg-[#181825]">
                <div class="flex gap-1.5">
                  <div class="w-3 h-3 rounded-full bg-red-400"></div>
                  <div class="w-3 h-3 rounded-full bg-yellow-400"></div>
                  <div class="w-3 h-3 rounded-full bg-green-400"></div>
                </div>
                <span class="text-xs text-slate-400 ml-2 font-code">revision.js</span>
              </div>
              <textarea
                id="cr-code"
                rows="14"
                placeholder="Pega o escribe tu codigo aqui (minimo 10 caracteres)..."
                class="w-full p-4 bg-transparent text-slate-100 text-sm font-code resize-y border-0 focus:ring-0 focus:outline-none placeholder-slate-500"
                style="min-height:250px"
              ></textarea>
            </div>
            <div class="flex items-center justify-between mt-2">
              <span id="cr-char-count" class="text-xs text-slate-400">0 caracteres</span>
            </div>
          </div>

          <!-- Submit button -->
          <button id="cr-submit-btn" disabled
            class="px-8 py-3 bg-primary-600 text-white font-semibold rounded-xl hover:bg-primary-700 transition-colors active:scale-95 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2">
            <span class="material-symbols-outlined" style="font-size:18px">send</span>
            Enviar para Revision
          </button>

          <!-- Result -->
          <div id="cr-result" class="mt-6"></div>
        </div>
      </div>
    `;

    // Event listeners
    const textarea = document.getElementById('cr-code');
    const btn = document.getElementById('cr-submit-btn');
    const charCount = document.getElementById('cr-char-count');

    textarea.addEventListener('input', () => {
      const len = textarea.value.length;
      charCount.textContent = `${len} caracteres`;

      if (len >= 10) {
        charCount.className = 'text-xs text-emerald-500';
        btn.disabled = false;
      } else {
        charCount.className = 'text-xs text-slate-400';
        btn.disabled = true;
      }
    });

    btn.addEventListener('click', handleSubmit);
  }

  async function handleSubmit() {
    const code = document.getElementById('cr-code').value.trim();
    const language = document.getElementById('cr-language').value;
    const btn = document.getElementById('cr-submit-btn');
    const resultDiv = document.getElementById('cr-result');

    if (code.length < 10) {
      showToast('El codigo debe tener al menos 10 caracteres', 'warning');
      return;
    }

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner spinner--sm"></span> Analizando codigo...';
    resultDiv.innerHTML = `
      <div class="flex flex-col items-center justify-center py-10 animate-fade-in">
        <div class="spinner"></div>
        <span class="mt-4 text-sm text-slate-400">La IA esta analizando tu codigo...</span>
      </div>
    `;

    try {
      const data = await api.post('/code-review', { code, language });

      resultDiv.innerHTML = `
        <div class="bg-white border border-primary-100 rounded-xl overflow-hidden animate-fade-in">
          <div class="flex items-center gap-2 px-5 py-3 bg-primary-50">
            <span class="material-symbols-outlined text-primary-600" style="font-size:20px">psychology</span>
            <span class="text-sm font-semibold text-primary-700">Feedback de IA</span>
          </div>
          <div class="p-5 text-sm text-slate-600 leading-relaxed whitespace-pre-wrap">${escapeHtml(data.feedback || data.review || data.response || 'Sin feedback disponible')}</div>
        </div>
      `;
    } catch (err) {
      if (err.status === 503) {
        resultDiv.innerHTML = `
          <div class="flex items-center gap-2 px-4 py-3 bg-amber-50 border border-amber-200 rounded-xl text-sm text-amber-700 animate-fade-in">
            <span class="material-symbols-outlined" style="font-size:18px">smart_toy</span>
            El servicio de revision no esta disponible en este momento. Por favor, intenta mas tarde.
          </div>
        `;
      } else {
        resultDiv.innerHTML = `
          <div class="flex items-center gap-2 px-4 py-3 bg-rose-50 border border-rose-200 rounded-xl text-sm text-rose-700 animate-fade-in">
            <span class="material-symbols-outlined" style="font-size:18px">warning</span>
            ${escapeHtml(err.message || 'Error al enviar el codigo')}
          </div>
        `;
      }
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<span class="material-symbols-outlined" style="font-size:18px">send</span> Enviar para Revision';
    }
  }

  return { render };
})();
