// Kairós REP-P & Cryptographic Ledger - Client Script
// Arquitetura Frontend: Achromatic Ledger + Ruled T-Frame (design-taste-frontend / Portaria MTP 671/2021)

const OFFLINE_QUEUE_KEY = 'kairos_rep_p_offline_queue_v2';
const MONOTONIC_COUNTER_KEY = 'kairos_rep_p_monotonic_seq_v2';
const DEVICE_ID_KEY = 'kairos_rep_p_device_id';
const THEME_STORAGE_KEY = 'kairos_gbsn_theme_mode';

function aplicarTema(modo) {
  const html = document.documentElement;
  const isDark = modo === 'dark';
  if (isDark) {
    html.classList.add('dark');
  } else {
    html.classList.remove('dark');
  }
  localStorage.setItem(THEME_STORAGE_KEY, isDark ? 'dark' : 'light');

  const iconLogin = document.getElementById('theme-icon-login');
  const labelLogin = document.getElementById('theme-label-login');
  const iconHeader = document.getElementById('theme-icon-header');

  if (iconLogin) {
    iconLogin.className = isDark ? 'fa-solid fa-sun text-[#FF4800] text-sm' : 'fa-solid fa-moon text-[#5646CE] text-sm';
  }
  if (labelLogin) {
    labelLogin.textContent = isDark ? 'Modo Claro' : 'Modo Escuro';
  }
  if (iconHeader) {
    iconHeader.className = isDark ? 'fa-solid fa-sun text-[#FF4800] text-sm' : 'fa-solid fa-moon text-sm';
  }
}

function alternarTema() {
  const atualDark = document.documentElement.classList.contains('dark');
  aplicarTema(atualDark ? 'light' : 'dark');
}

function inicializarTema() {
  const salvo = localStorage.getItem(THEME_STORAGE_KEY) || 'light';
  aplicarTema(salvo);
}

let estado = {
  token: null,
  usuarioLogado: null,
  colaboradores: [],
  colaboradorAtual: null,
  coletorSelecionado: '02',
  deviceId: localStorage.getItem(DEVICE_ID_KEY) || ('KAIROS-WEB-' + Math.random().toString(36).substring(2, 7).toUpperCase()),
  gps: {
    lat: -23.561414,
    lng: -46.655881,
    precisao: 10.0,
    dentroSede: true
  },
  fotoBase64: null,
  modoOffline: false,
  webcamStream: null,
  mesCompetencia: '2026-11',
  ultimoComprovante: null
};

localStorage.setItem(DEVICE_ID_KEY, estado.deviceId);

// ==========================================
// Helpers de Idempotência e Fila Offline
// ==========================================
function gerarIdempotencyKey() {
  if (window.crypto && window.crypto.randomUUID) {
    return window.crypto.randomUUID();
  }
  return 'idem-' + Date.now() + '-' + Math.random().toString(16).slice(2, 10);
}

function proximoMarcadorMonotonico() {
  let atual = parseInt(localStorage.getItem(MONOTONIC_COUNTER_KEY) || '1000', 10);
  atual += 1;
  localStorage.setItem(MONOTONIC_COUNTER_KEY, String(atual));
  return `MONO-${atual}-${Math.floor(performance.now())}`;
}

function obterFilaOffline() {
  try {
    const raw = localStorage.getItem(OFFLINE_QUEUE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch (e) {
    return [];
  }
}

function salvarFilaOffline(fila) {
  localStorage.setItem(OFFLINE_QUEUE_KEY, JSON.stringify(fila));
  renderizarPainelFilaOffline();
}

function alternarModoOffline(ativo) {
  estado.modoOffline = Boolean(ativo);
  const badgeModo = document.getElementById('registro-badge-modo');
  const topDot = document.getElementById('top-conn-dot');
  const toggleEl = document.getElementById('toggle-modo-offline');
  if (toggleEl && toggleEl.checked !== estado.modoOffline) {
    toggleEl.checked = estado.modoOffline;
  }

  if (estado.modoOffline) {
    if (badgeModo) {
      badgeModo.className = 'px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/40 font-mono';
      badgeModo.textContent = 'OFFLINE • CONTINGÊNCIA LOCAL';
    }
    if (topDot) {
      topDot.className = 'w-2 h-2 rounded-full bg-[#ea580c]';
    }
  } else {
    if (badgeModo) {
      badgeModo.className = 'px-2 py-0.5 rounded bg-[#059669]/20 text-[#34d399] border border-[#059669]/40 font-mono';
      badgeModo.textContent = 'ONLINE • NTP SYNC';
    }
    if (topDot) {
      topDot.className = 'w-2 h-2 rounded-full bg-[#059669]';
    }
  }
  renderizarPainelFilaOffline();
}

function renderizarPainelFilaOffline() {
  const fila = obterFilaOffline();
  const qtd = fila.length;

  const contadorEl = document.getElementById('fila-offline-contador');
  const listaEl = document.getElementById('fila-offline-lista');
  const btnSync = document.getElementById('btn-sincronizar-lote');
  const btnHeaderSync = document.getElementById('btn-header-sync-offline');
  const txtHeaderSync = document.getElementById('header-offline-count-text');
  const navBadge = document.getElementById('nav-badge-offline');
  const devEl = document.getElementById('preview-device-id');

  if (devEl) devEl.textContent = estado.deviceId;
  if (contadorEl) contadorEl.textContent = `${qtd} ${qtd === 1 ? 'batida retida' : 'na fila'}`;

  if (navBadge) {
    if (qtd > 0) {
      navBadge.textContent = String(qtd);
      navBadge.classList.remove('hidden');
    } else {
      navBadge.classList.add('hidden');
    }
  }

  if (btnHeaderSync && txtHeaderSync) {
    if (qtd > 0) {
      txtHeaderSync.textContent = `Sincronizar (${qtd})`;
      btnHeaderSync.classList.remove('hidden');
      btnHeaderSync.classList.add('inline-flex');
    } else {
      btnHeaderSync.classList.add('hidden');
      btnHeaderSync.classList.remove('inline-flex');
    }
  }

  if (btnSync) {
    btnSync.disabled = qtd === 0;
  }

  if (listaEl) {
    if (qtd === 0) {
      listaEl.innerHTML = `
        <div class="p-2.5 border border-dashed border-slate-300 rounded text-slate-500 text-center">
          Nenhuma batida offline retida no dispositivo.
        </div>
      `;
    } else {
      listaEl.innerHTML = fila.map((item, idx) => `
        <div class="p-2 bg-slate-50 border border-slate-200 rounded flex items-center justify-between text-[11px]">
          <div>
            <span class="font-semibold text-[#0b0f19]">#${idx + 1} • ${item.data_hora_marcacao.slice(11, 19)}</span>
            <span class="text-slate-500 ml-1">(${item.marcador_monotonico})</span>
          </div>
          <span class="px-1.5 py-0.5 bg-[#fffbeb] text-[#92400e] border border-[#fde68a] rounded">Retida</span>
        </div>
      `).join('');
    }
  }
}

async function sincronizarFilaOffline() {
  const fila = obterFilaOffline();
  if (fila.length === 0) return;

  const feedbackEl = document.getElementById('registro-feedback');
  const btnSync = document.getElementById('btn-sincronizar-lote');

  if (btnSync) {
    btnSync.disabled = true;
    btnSync.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin text-xs"></i><span>Sincronizando lote (${fila.length})...</span>`;
  }

  try {
    const res = await fetchAutenticado('/api/ponto/sincronizar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ batidas: fila })
    });

    const data = await res.json();
    if (!res.ok) {
      if (feedbackEl) {
        feedbackEl.className = 'text-xs rounded p-3 font-medium text-[#831c1e] bg-[#ffedea] border border-rose-300 block';
        feedbackEl.innerHTML = `<i class="fa-solid fa-triangle-exclamation mr-1.5"></i>Falha ao sincronizar lote: ${data.detail || 'Erro na validação'}`;
      }
      return;
    }

    // Limpa fila após sincronização bem-sucedida e retorna para modo Online
    salvarFilaOffline([]);
    alternarModoOffline(false);

    if (data.comprovantes && data.comprovantes.length > 0) {
      estado.ultimoComprovante = data.comprovantes[data.comprovantes.length - 1];
    }

    if (feedbackEl) {
      feedbackEl.className = 'text-xs rounded p-3 font-medium text-[#04250e] bg-[#dcfae5] border border-emerald-300 block';
      feedbackEl.innerHTML = `
        <i class="fa-solid fa-check mr-1.5"></i>
        <strong>${data.total_sincronizado} batida(s) offline sincronizada(s)</strong> na cadeia SHA-256!
        ${estado.ultimoComprovante ? `<button type="button" onclick="abrirModalComprovante(estado.ultimoComprovante)" class="underline ml-2 font-semibold">Ver Último Recibo (NSR #${String(estado.ultimoComprovante.nsr).padStart(9, '0')})</button>` : ''}
      `;
    }

    await carregarDashboard();
    await carregarHistoricoMarcacoes();
    await atualizarStatusJornadaColaborador();
  } catch (err) {
    if (feedbackEl) {
      feedbackEl.className = 'text-xs rounded p-3 font-medium text-[#831c1e] bg-[#ffedea] border border-rose-300 block';
      feedbackEl.innerHTML = `<i class="fa-solid fa-triangle-exclamation mr-1.5"></i>Erro de rede ao sincronizar: ${err.message}`;
    }
  } finally {
    if (btnSync) {
      btnSync.innerHTML = `<i class="fa-solid fa-cloud-arrow-up text-xs"></i><span>Sincronizar Lote Offline (/api/ponto/sincronizar)</span>`;
    }
    renderizarPainelFilaOffline();
  }
}

// ==========================================
// Inicialização e Ciclo de Vida
// ==========================================
let rateLimitInterval = null;

document.addEventListener('DOMContentLoaded', async () => {
  inicializarTema();
  iniciarRelogio();
  renderizarPainelFilaOffline();
  exibirTelaLogin();
});

function exibirTelaLogin() {
  const viewLogin = document.getElementById('view-login');
  const appWorkspace = document.getElementById('app-workspace');
  if (viewLogin) viewLogin.classList.remove('hidden');
  if (appWorkspace) appWorkspace.classList.add('hidden');
  const emailInput = document.getElementById('login-email');
  if (emailInput) emailInput.focus();
}

function exibirWorkspace() {
  const viewLogin = document.getElementById('view-login');
  const appWorkspace = document.getElementById('app-workspace');
  if (viewLogin) viewLogin.classList.add('hidden');
  if (appWorkspace) appWorkspace.classList.remove('hidden');
}

function alternarVisibilidadeSenha() {
  const senhaInput = document.getElementById('login-senha');
  const btnIcone = document.querySelector('#btn-ver-senha i');
  if (!senhaInput) return;

  if (senhaInput.type === 'password') {
    senhaInput.type = 'text';
    if (btnIcone) btnIcone.className = 'fa-regular fa-eye-slash text-xs text-[#2563eb]';
  } else {
    senhaInput.type = 'password';
    if (btnIcone) btnIcone.className = 'fa-regular fa-eye text-xs text-slate-500';
  }
}

function preencherCredenciaisDemo(perfil) {
  const creds = {
    'gestor': { email: 'gestor@tangerino.com.br', pass: 'gestor123' },
    'colaborador': { email: 'colaborador@tangerino.com.br', pass: 'colab123' },
    'admin': { email: 'admin@tangerino.com.br', pass: 'admin123' }
  };
  const c = creds[perfil];
  if (!c) return;

  const emailEl = document.getElementById('login-email');
  const senhaEl = document.getElementById('login-senha');
  if (emailEl) emailEl.value = c.email;
  if (senhaEl) senhaEl.value = c.pass;

  const btn = document.getElementById('login-btn-submit');
  if (btn) btn.focus();
}

async function submeterLogin(event) {
  if (event) event.preventDefault();

  const email = document.getElementById('login-email').value.trim();
  const senha = document.getElementById('login-senha').value;
  const alertaEl = document.getElementById('login-alerta');
  const alertaMsg = document.getElementById('login-alerta-msg');
  const alertaIcone = document.getElementById('login-alerta-icone');
  const btnSubmit = document.getElementById('login-btn-submit');
  const btnTexto = document.getElementById('login-btn-texto');
  const btnIcone = document.getElementById('login-btn-icone');

  if (!email || !senha) return;

  if (alertaEl) alertaEl.classList.add('hidden');

  btnSubmit.disabled = true;
  btnTexto.textContent = "Autenticando...";
  btnIcone.className = "fa-solid fa-circle-notch fa-spin text-xs";

  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, senha })
    });

    const data = await res.json();

    if (res.status === 429) {
      const retryAfterHeader = res.headers.get('Retry-After');
      let segundos = retryAfterHeader ? parseInt(retryAfterHeader, 10) : 60;
      iniciarCronometroRateLimit(segundos);
      return;
    }

    if (!res.ok) {
      if (alertaEl && alertaMsg) {
        alertaEl.className = "p-3 rounded text-xs font-medium border bg-[#ffedea] text-[#831c1e] border-rose-300 flex items-center space-x-2.5";
        alertaIcone.className = "fa-solid fa-triangle-exclamation text-[#831c1e] text-sm shrink-0";
        alertaMsg.textContent = data.detail || "Credenciais inválidas: e-mail ou senha incorretos.";
        alertaEl.classList.remove('hidden');
      }
      return;
    }

    estado.token = data.access_token;
    estado.usuarioLogado = data.usuario;

    exibirWorkspace();
    atualizarInterfaceUsuario();
    await carregarColaboradores();
    await carregarHistoricoMarcacoes();

    if (estado.usuarioLogado.role === 'gestor') {
      trocarAba('dashboard');
    } else if (estado.usuarioLogado.role === 'colaborador') {
      trocarAba('registro');
    } else {
      trocarAba('dashboard');
    }

    const modalLgpd = document.getElementById('modal-lgpd');
    const badgeLgpd = document.getElementById('badge-lgpd-sidebar');
    if (!estado.usuarioLogado.termo_lgpd_aceito) {
      if (modalLgpd) modalLgpd.classList.remove('hidden');
      if (badgeLgpd) {
        badgeLgpd.className = "bg-[#ffedea] text-[#831c1e] font-mono font-medium px-1.5 py-0.5 rounded text-[11px]";
        badgeLgpd.textContent = "Pendente";
      }
    } else {
      if (modalLgpd) modalLgpd.classList.add('hidden');
      if (badgeLgpd) {
        badgeLgpd.className = "bg-[#dcfae5] text-[#04250e] font-mono font-medium px-1.5 py-0.5 rounded text-[11px]";
        badgeLgpd.textContent = "OK";
      }
    }

  } catch (err) {
    if (alertaEl && alertaMsg) {
      alertaEl.className = "p-3 rounded text-xs font-medium border bg-[#ffedea] text-[#831c1e] border-rose-300 flex items-center space-x-2.5";
      alertaMsg.textContent = "Falha de comunicação com o servidor. Tente novamente.";
      alertaEl.classList.remove('hidden');
    }
  } finally {
    if (!rateLimitInterval) {
      btnSubmit.disabled = false;
      btnTexto.textContent = "Autenticar no Terminal";
      btnIcone.className = "fa-solid fa-arrow-right text-xs";
    }
  }
}

function iniciarCronometroRateLimit(segundos) {
  const alertaEl = document.getElementById('login-alerta');
  const alertaMsg = document.getElementById('login-alerta-msg');
  const alertaIcone = document.getElementById('login-alerta-icone');
  const btnSubmit = document.getElementById('login-btn-submit');
  const btnTexto = document.getElementById('login-btn-texto');

  if (rateLimitInterval) clearInterval(rateLimitInterval);

  btnSubmit.disabled = true;
  btnTexto.textContent = "Terminal Bloqueado";

  alertaEl.className = "p-3 rounded text-xs font-medium border bg-[#fffbeb] text-[#92400e] border-[#fde68a] flex items-center space-x-2.5";
  alertaIcone.className = "fa-solid fa-clock-rotate-left text-[#92400e] text-sm shrink-0";
  alertaEl.classList.remove('hidden');

  let restante = segundos;
  function updateText() {
    alertaMsg.innerHTML = `Limite de tentativas excedido. Aguarde <strong class="font-mono font-bold">${restante}s</strong>.`;
  }
  updateText();

  rateLimitInterval = setInterval(() => {
    restante--;
    if (restante <= 0) {
      clearInterval(rateLimitInterval);
      rateLimitInterval = null;
      alertaEl.classList.add('hidden');
      btnSubmit.disabled = false;
      btnTexto.textContent = "Autenticar no Terminal";
    } else {
      updateText();
    }
  }, 1000);
}

async function efetuarLogout() {
  try {
    await fetch('/api/auth/logout', { method: 'POST' });
  } catch (e) {
    console.warn('Erro ao notificar logout:', e);
  }

  estado.token = null;
  estado.usuarioLogado = null;
  estado.colaboradorAtual = null;

  const senhaEl = document.getElementById('login-senha');
  if (senhaEl) senhaEl.value = '';

  const alertaEl = document.getElementById('login-alerta');
  if (alertaEl) alertaEl.classList.add('hidden');

  exibirTelaLogin();
}

async function fetchAutenticado(url, options = {}) {
  options.headers = options.headers || {};
  if (estado.token) {
    options.headers['Authorization'] = `Bearer ${estado.token}`;
  }
  const res = await fetch(url, options);
  if (res.status === 401) {
    if (estado.token) {
      efetuarLogout();
    }
  }
  return res;
}

// Relógio em tempo real (Fuso BRT)
function iniciarRelogio() {
  const elHora = document.getElementById('relogio-ao-vivo');
  const elData = document.getElementById('data-ao-vivo');
  const elRegHora = document.getElementById('registro-relogio-digital');
  const elRegData = document.getElementById('registro-data-atual');

  function tick() {
    const agora = new Date();
    const horaStr = agora.toLocaleTimeString('pt-BR', { hour12: false });
    const dataStr = agora.toLocaleDateString('pt-BR', { weekday: 'long', day: '2-digit', month: 'long', year: 'numeric' });
    if (elHora) elHora.textContent = horaStr;
    if (elData) elData.textContent = dataStr;
    if (elRegHora) elRegHora.textContent = horaStr;
    if (elRegData) elRegData.textContent = dataStr.charAt(0).toUpperCase() + dataStr.slice(1);
    const elColabRelogio = document.getElementById('colab-relogio-ao-vivo');
    if (elColabRelogio) elColabRelogio.textContent = horaStr;
  }
  tick();
  setInterval(tick, 1000);
}

function toggleSenhaPonto() {
  const input = document.getElementById('registro-senha-usuario');
  const icon = document.getElementById('toggle-senha-ponto-icon');
  if (!input) return;
  if (input.type === 'password') {
    input.type = 'text';
    if (icon) icon.className = 'fa-solid fa-eye-slash';
  } else {
    input.type = 'password';
    if (icon) icon.className = 'fa-solid fa-eye';
  }
}

// ==========================================
// Autenticação & Controle RBAC
// ==========================================
async function efetuarLogin(email, senha) {
  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, senha })
    });
    const data = await res.json();
    if (!res.ok) {
      alert('Falha na autenticação: ' + (data.detail || 'Credenciais inválidas'));
      return false;
    }

    estado.token = data.access_token;
    estado.usuarioLogado = data.usuario;

    exibirWorkspace();
    atualizarInterfaceUsuario();
    await carregarColaboradores();
    await carregarHistoricoMarcacoes();
    await carregarDashboard();

    const modalLgpd = document.getElementById('modal-lgpd');
    const badgeLgpd = document.getElementById('badge-lgpd-sidebar');
    if (!estado.usuarioLogado.termo_lgpd_aceito) {
      if (modalLgpd) modalLgpd.classList.remove('hidden');
      if (badgeLgpd) {
        badgeLgpd.className = "bg-[#ffedea] text-[#831c1e] font-mono font-medium px-1.5 py-0.5 rounded text-[11px]";
        badgeLgpd.textContent = "Pendente";
      }
    } else {
      if (modalLgpd) modalLgpd.classList.add('hidden');
      if (badgeLgpd) {
        badgeLgpd.className = "bg-[#dcfae5] text-[#04250e] font-mono font-medium px-1.5 py-0.5 rounded text-[11px]";
        badgeLgpd.textContent = "OK";
      }
    }

    return true;
  } catch (err) {
    console.error('Erro ao efetuar login:', err);
    return false;
  }
}

function atualizarInterfaceUsuario() {
  const u = estado.usuarioLogado;
  if (!u) return;

  const nome = u.colaborador_nome || (u.role === 'admin' ? 'Administrador' : u.email.split('@')[0]);
  const saudacaoEl = document.getElementById('titulo-saudacao');
  if (saudacaoEl) {
    saudacaoEl.innerHTML = `Painel do Colaborador &bull; <span class="text-[#FF4800]">${nome}</span>`;
  }
  const colabDashNome = document.getElementById('colab-dash-nome');
  if (colabDashNome) colabDashNome.textContent = nome;
  const colabDashAvatar = document.getElementById('colab-dash-avatar');
  if (colabDashAvatar) {
    const parts = nome.split(' ');
    colabDashAvatar.textContent = parts.length > 1 ? `${parts[0][0]}${parts[1][0]}` : parts[0].slice(0, 2).toUpperCase();
  }

  const navFolhaPonto = document.getElementById('nav-folha-ponto');
  const navTratamento = document.getElementById('nav-tratamento');
  const navFechamento = document.getElementById('nav-fechamento');
  const navAjustes = document.getElementById('nav-ajustes');
  const secaoSetores = document.getElementById('secao-setores-escalas');
  const painelGovComp = document.getElementById('painel-governanca-competencia');

  if (u.role === 'colaborador') {
    if (navFolhaPonto) navFolhaPonto.classList.remove('hidden');
    if (navTratamento) navTratamento.classList.add('hidden');
    if (navFechamento) navFechamento.classList.add('hidden');
    if (navAjustes) navAjustes.classList.add('hidden');
    if (secaoSetores) secaoSetores.classList.add('hidden');
    if (painelGovComp) painelGovComp.classList.add('hidden');
  } else {
    if (navFolhaPonto) navFolhaPonto.classList.add('hidden');
    if (navTratamento) navTratamento.classList.remove('hidden');
    if (navFechamento) navFechamento.classList.remove('hidden');
    if (navAjustes) navAjustes.classList.remove('hidden');
    if (secaoSetores) secaoSetores.classList.remove('hidden');
    if (painelGovComp) painelGovComp.classList.remove('hidden');
  }

  const headerGestor = document.getElementById('header-gestor');
  const headerColab = document.getElementById('header-colaborador');
  const viewGestor = document.getElementById('view-dashboard-gestor');
  const viewColab = document.getElementById('view-dashboard-colaborador');

  if (u.role === 'gestor' || u.role === 'admin') {
    if (headerGestor) headerGestor.classList.remove('hidden');
    if (headerColab) headerColab.classList.add('hidden');
    if (viewGestor) viewGestor.classList.remove('hidden');
    if (viewColab) viewColab.classList.add('hidden');
    carregarDashboardGestor();
  } else {
    if (headerGestor) headerGestor.classList.add('hidden');
    if (headerColab) headerColab.classList.remove('hidden');
    if (viewGestor) viewGestor.classList.add('hidden');
    if (viewColab) viewColab.classList.remove('hidden');
    carregarDashboard();
  }

  const nameEl = document.getElementById('user-display-name');
  const roleEl = document.getElementById('user-display-role');
  const initialsEl = document.getElementById('user-avatar-initials');

  if (nameEl) nameEl.textContent = nome;
  if (roleEl) roleEl.textContent = u.role.toUpperCase();
  if (initialsEl) {
    const parts = nome.split(' ');
    initialsEl.textContent = parts.length > 1 ? `${parts[0][0]}${parts[1][0]}` : parts[0].slice(0, 2).toUpperCase();
  }

  const btnExportAfd = document.getElementById('card-afd-fiscal');
  if (btnExportAfd) {
    if (u.role === 'admin' || u.role === 'gestor') {
      btnExportAfd.classList.remove('hidden');
    } else {
      btnExportAfd.classList.add('hidden');
    }
  }

  const regLoginEl = document.getElementById('registro-login-usuario');
  if (regLoginEl) {
    regLoginEl.value = u.email || '';
  }
}

async function aceitarTermoLGPD() {
  try {
    const res = await fetchAutenticado('/api/lgpd/consentimento', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ versao_termo: '1.0-2026' })
    });
    if (res.ok) {
      document.getElementById('modal-lgpd').classList.add('hidden');
      estado.usuarioLogado.termo_lgpd_aceito = true;
      const badgeLgpd = document.getElementById('badge-lgpd-sidebar');
      if (badgeLgpd) {
        badgeLgpd.className = "bg-[#dcfae5] text-[#04250e] font-mono font-medium px-1.5 py-0.5 rounded text-[11px]";
        badgeLgpd.textContent = "OK";
      }
    }
  } catch (err) {
    alert('Erro ao registrar consentimento: ' + err.message);
  }
}

// Troca de Abas com Estilo TeamHub + GBSN (Active Pill Laranja #FF4800)
function trocarAba(abaId) {
  const u = estado.usuarioLogado;

  if (u && u.role === 'colaborador' && (abaId === 'tratamento' || abaId === 'ajustes' || abaId === 'fechamento')) {
    if (abaId !== 'folha-ponto') {
      abaId = 'dashboard';
    }
  }

  const idAbaReal = (abaId === 'folha-ponto') ? 'fechamento' : abaId;

  document.querySelectorAll('.tab-pane').forEach(el => el.classList.add('hidden'));

  document.querySelectorAll('.nav-item').forEach(btn => {
    btn.className = 'nav-item w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-medium text-slate-600 hover:bg-slate-100 transition';
  });

  const elAba = document.getElementById(`aba-${idAbaReal}`);
  if (elAba) elAba.classList.remove('hidden');

  const btnAtivo = document.getElementById(`nav-${abaId}`);
  if (btnAtivo) {
    btnAtivo.className = 'nav-item w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-semibold bg-[#FF4800] text-white shadow-sm transition';
  }

  const titulosAbas = {
    'dashboard': { titulo: 'Visão Geral & Indicadores', crumb: 'Visão Geral' },
    'registro': { titulo: 'Detalhes do Colaborador & Ponto', crumb: 'Colaborador & Ponto' },
    'tratamento': { titulo: 'Apuração de Ponto (PTRP)', crumb: 'Apuração Mensal' },
    'fechamento': { titulo: 'Espelho de Ponto & Auditoria Fiscal', crumb: 'Espelho & Fiscal' },
    'folha-ponto': { titulo: 'Meu Espelho de Ponto Eletrônico', crumb: 'Espelho Individual' }
  };
  const infoAba = titulosAbas[abaId] || titulosAbas['dashboard'];
  const topTitleEl = document.getElementById('top-bar-view-title');
  const topCrumbEl = document.getElementById('top-bar-breadcrumb-current');
  if (topTitleEl) topTitleEl.textContent = infoAba.titulo;
  if (topCrumbEl) topCrumbEl.textContent = infoAba.crumb;

  if (idAbaReal === 'dashboard') {
    if (u && (u.role === 'gestor' || u.role === 'admin')) {
      carregarDashboardGestor();
    } else {
      carregarDashboard();
    }
  } else if (idAbaReal === 'registro') {
    atualizarStatusJornadaColaborador();
    renderizarPainelFilaOffline();
  } else if (idAbaReal === 'tratamento') {
    carregarTratamento();
    carregarAjustes();
    carregarHistoricoMarcacoes();
  } else if (idAbaReal === 'fechamento') {
    carregarEspelhoFechamento();
    carregarStatusCompetencia();
    if (u && (u.role === 'admin' || u.role === 'gestor')) {
      executarVerificacaoIntegridade();
      carregarPreviaAFD();
    }
  }
}

// ==========================================
// Carregar Colaboradores
// ==========================================
async function carregarColaboradores() {
  try {
    const res = await fetchAutenticado('/api/colaboradores');
    estado.colaboradores = await res.json();

    const selRegistro = document.getElementById('sel-colaborador');
    const selTrat = document.getElementById('sel-trat-colaborador');

    if (selRegistro) selRegistro.innerHTML = '';
    if (selTrat) selTrat.innerHTML = '';

    estado.colaboradores.forEach(c => {
      const opt1 = new Option(`${c.nome} (${c.matricula})`, c.id);
      const opt2 = new Option(`${c.nome} (${c.matricula})`, c.id);
      if (selRegistro) selRegistro.add(opt1);
      if (selTrat) selTrat.add(opt2);
    });

    if (estado.colaboradores.length > 0) {
      if (estado.usuarioLogado && estado.usuarioLogado.role === 'colaborador') {
        const meu = estado.colaboradores.find(c => c.id === estado.usuarioLogado.colaborador_id);
        estado.colaboradorAtual = meu || estado.colaboradores[0];
      } else {
        estado.colaboradorAtual = estado.colaboradores[0];
      }
      atualizarPerfilColaborador();
    }
  } catch (err) {
    console.error('Erro ao carregar colaboradores:', err);
  }
}

function atualizarPerfilColaborador() {
  const sel = document.getElementById('sel-colaborador');
  if (sel && sel.value) {
    const id = parseInt(sel.value, 10);
    estado.colaboradorAtual = estado.colaboradores.find(c => c.id === id) || estado.colaboradores[0];
  }

  if (!estado.colaboradorAtual) return;

  const cargoEl = document.getElementById('colab-cargo');
  const matEl = document.getElementById('colab-matricula');
  const cpfEl = document.getElementById('colab-cpf-mascarado');
  const escalaEl = document.getElementById('colab-escala');

  if (cargoEl) cargoEl.textContent = estado.colaboradorAtual.cargo;
  if (matEl) matEl.textContent = estado.colaboradorAtual.matricula;
  if (cpfEl) cpfEl.textContent = estado.colaboradorAtual.cpf_mascarado || '***.***.***-**';
  if (escalaEl) escalaEl.textContent = `${estado.colaboradorAtual.escala_tipo} (${estado.colaboradorAtual.jornada_diaria_minutos / 60}h)`;

  atualizarStatusJornadaColaborador();
}

// ==========================================
// Dashboard do Gestor (KPI Strip + 3 Blocos Estritos)
// ==========================================
async function carregarDashboardGestor() {
  try {
    const [res, statusRes] = await Promise.all([
      fetchAutenticado('/api/gestor/dashboard-summary'),
      fetchAutenticado('/api/status')
    ]);
    if (!res.ok) return;
    const data = await res.json();
    const statusData = statusRes.ok ? await statusRes.json() : { total_marcacoes: 0 };

    // Atualizar KPIs da Faixa Superior
    const kpiPend = document.getElementById('kpi-gestor-pendencias');
    const kpiPendSub = document.getElementById('kpi-gestor-pendencias-sub');
    const kpiPos = document.getElementById('kpi-gestor-pos');
    const kpiNeg = document.getElementById('kpi-gestor-neg');
    const kpiNsr = document.getElementById('kpi-gestor-nsr-total');

    const totalPend = data.pendencias.length;
    if (kpiPend) kpiPend.textContent = String(totalPend);
    if (kpiPendSub) {
      kpiPendSub.textContent = totalPend > 0 ? 'requer decisão' : 'fila zerada';
      kpiPendSub.className = totalPend > 0 ? 'text-xs text-[#92400e] font-mono font-medium' : 'text-xs text-slate-500 font-mono';
    }
    if (kpiPos) kpiPos.textContent = String(data.banco_horas.positivo.length);
    if (kpiNeg) kpiNeg.textContent = String(data.banco_horas.negativo.length);
    if (kpiNsr) kpiNsr.textContent = String(statusData.total_marcacoes || 0);

    // 1. Bloco 1: Pendências para Aprovação
    const qtdEl = document.getElementById('gestor-qtd-pendencias');
    const tbodyPend = document.getElementById('gestor-pendencias-tbody');
    if (qtdEl) {
      qtdEl.textContent = `${totalPend} ${totalPend === 1 ? 'pendente' : 'pendentes'}`;
      qtdEl.className = totalPend > 0
        ? "px-2 py-0.5 rounded text-xs font-mono font-medium bg-[#fffbeb] text-[#92400e] border border-[#fde68a]"
        : "px-2 py-0.5 rounded text-xs font-mono font-medium bg-slate-100 text-slate-600";
    }

    if (tbodyPend) {
      tbodyPend.innerHTML = '';
      if (totalPend === 0) {
        // Estado vazio honesto (App Screens §11)
        tbodyPend.innerHTML = `
          <tr>
            <td colspan="5" class="p-4">
              <div class="border border-dashed border-slate-300 rounded px-4 py-3 text-center text-xs text-slate-500">
                Nenhuma solicitação de ajuste pendente de deliberação na equipe direta.
              </div>
            </td>
          </tr>
        `;
      } else {
        data.pendencias.forEach(p => {
          const tr = document.createElement('tr');
          tr.id = `linha-pendencia-${p.id}`;
          tr.className = 'hover:bg-slate-50 transition';
          tr.innerHTML = `
            <td class="py-3 px-5 font-sans">
              <span class="font-semibold text-[#0b0f19] block">${p.colaborador_nome}</span>
              <span class="text-[11px] text-slate-500">${p.cargo || 'Equipe Direta'}</span>
            </td>
            <td class="py-3 px-4 font-mono text-slate-700 text-right tnum">
              ${p.data_ajuste}
            </td>
            <td class="py-3 px-4 text-right">
              <span class="font-mono font-semibold text-[#0b0f19] mr-1.5 tnum">${p.hora_ajuste}</span>
              <span class="text-[11px] font-sans text-slate-500 block">${p.tipo_label}</span>
            </td>
            <td class="py-3 px-5 text-slate-600 text-xs font-sans max-w-xs truncate" title="${p.justificativa}">
              ${p.justificativa}
            </td>
            <td class="py-3 px-5 text-right">
              <div class="inline-flex items-center space-x-1.5 font-sans">
                <button onclick="decidirAjusteRapido(${p.id}, 'APROVADO')" class="px-2.5 py-1 rounded bg-[#0b0f19] hover:bg-slate-800 text-white font-medium text-xs transition">
                  Aprovar
                </button>
                <button onclick="decidirAjusteRapido(${p.id}, 'REJEITADO')" class="px-2.5 py-1 rounded bg-white hover:bg-[#ffedea] hover:text-[#831c1e] text-slate-700 font-medium text-xs border border-slate-300 transition">
                  Rejeitar
                </button>
              </div>
            </td>
          `;
          tbodyPend.appendChild(tr);
        });
      }
    }

    // 2. Bloco 2: Resumo de Banco de Horas
    const banco = data.banco_horas;

    const posList = document.getElementById('banco-positivo-lista');
    const posCount = document.getElementById('banco-positivo-count');
    if (posCount) posCount.textContent = `${banco.positivo.length}`;
    if (posList) {
      posList.innerHTML = banco.positivo.length > 0
        ? banco.positivo.map(c => `
          <div class="flex items-center justify-between py-1 text-xs">
            <span class="text-[#0b0f19]">${c.nome}</span>
            <span class="font-mono font-semibold text-[#059669] tnum">${c.saldo_formatado}</span>
          </div>
        `).join('')
        : `<div class="py-1 text-xs text-slate-500 flex justify-between"><span>Sem ocorrências</span><span class="font-mono">—</span></div>`;
    }

    const negList = document.getElementById('banco-negativo-lista');
    const negCount = document.getElementById('banco-negativo-count');
    if (negCount) negCount.textContent = `${banco.negativo.length}`;
    if (negList) {
      negList.innerHTML = banco.negativo.length > 0
        ? banco.negativo.map(c => `
          <div class="flex items-center justify-between py-1 text-xs">
            <span class="text-[#0b0f19]">${c.nome}</span>
            <span class="font-mono font-semibold text-rose-700 tnum">${c.saldo_formatado}</span>
          </div>
        `).join('')
        : `<div class="py-1 text-xs text-slate-500 flex justify-between"><span>Sem ocorrências</span><span class="font-mono">—</span></div>`;
    }

    const normList = document.getElementById('banco-normal-lista');
    const normCount = document.getElementById('banco-normal-count');
    if (normCount) normCount.textContent = `${banco.normal.length}`;
    if (normList) {
      normList.innerHTML = banco.normal.length > 0
        ? banco.normal.map(c => `
          <div class="flex items-center justify-between py-1 text-xs">
            <span class="text-[#0b0f19]">${c.nome}</span>
            <span class="font-mono text-slate-600 tnum">${c.saldo_formatado}</span>
          </div>
        `).join('')
        : `<div class="py-1 text-xs text-slate-500 flex justify-between"><span>Sem ocorrências</span><span class="font-mono">—</span></div>`;
    }

    // 3. Bloco 3: Escala do Colaborador (Status estritamente 'Ok' ou 'Pendente')
    const tbodyEscala = document.getElementById('gestor-escala-tbody');
    if (tbodyEscala) {
      tbodyEscala.innerHTML = '';
      data.escala_equipe.forEach(e => {
        const badge = e.status === 'Ok'
          ? `<span class="px-2 py-0.5 rounded text-xs font-medium bg-[#dcfae5] text-[#04250e]">Ok</span>`
          : `<span class="px-2 py-0.5 rounded text-xs font-medium bg-[#fffbeb] text-[#92400e]">Pendente</span>`;

        const tr = document.createElement('tr');
        tr.className = 'hover:bg-slate-50 transition';
        tr.innerHTML = `
          <td class="py-3 px-5 font-sans">
            <span class="font-semibold text-[#0b0f19] block">${e.nome}</span>
            <span class="text-[11px] text-slate-500">${e.cargo}</span>
          </td>
          <td class="py-3 px-3 text-slate-600 font-sans">${e.escala}</td>
          <td class="py-3 px-3 font-mono text-slate-700 text-right tnum">${e.horario_previsto}</td>
          <td class="py-3 px-5 text-right font-sans">${badge}</td>
        `;
        tbodyEscala.appendChild(tr);
      });
    }

  } catch (err) {
    console.error('Erro ao carregar dashboard do gestor:', err);
  }
}

async function decidirAjusteRapido(ajusteId, acao) {
  try {
    const res = await fetchAutenticado(`/api/ajustes/${ajusteId}/acao`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ acao: acao })
    });
    const data = await res.json();
    if (!res.ok) {
      alert('Não foi possível processar a decisão: ' + (data.detail || 'Erro desconhecido'));
      return;
    }

    const linha = document.getElementById(`linha-pendencia-${ajusteId}`);
    if (linha) {
      linha.style.opacity = '0.3';
      setTimeout(async () => {
        await carregarDashboardGestor();
      }, 150);
    } else {
      await carregarDashboardGestor();
    }
  } catch (err) {
    console.error('Erro ao responder ajuste:', err);
  }
}

// Dashboard Individual do Colaborador
async function carregarDashboard() {
  const colabId = estado.colaboradorAtual ? estado.colaboradorAtual.id : 1;
  const mes = estado.mesCompetencia;

  try {
    const res = await fetchAutenticado(`/api/tratamento/${colabId}/${mes}`);
    const data = await res.json();
    if (!res.ok) return;

    const chipHoras = document.getElementById('chip-horas-trabalhadas');
    const chipBanco = document.getElementById('chip-saldo-banco');

    if (chipHoras) chipHoras.textContent = `${data.totais.trabalhado_formatado} apuradas`;
    if (chipBanco) chipBanco.textContent = `${data.totais.saldo_banco_formatado} Banco`;

    const tbody = document.getElementById('tabela-dashboard-body');
    if (tbody) tbody.innerHTML = '';

    const elCardHoje = document.getElementById('colab-card-data-hoje');
    if (elCardHoje) {
      const hoje = new Date();
      const meses = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'];
      elCardHoje.textContent = `Hoje, ${String(hoje.getDate()).padStart(2, '0')} de ${meses[hoje.getMonth()]}`;
    }

    const statusUltimoPontoEl = document.getElementById('colab-status-ultimo-ponto');
    const hojeStr = new Date().toISOString().slice(0, 10);
    const diaHoje = data.dias.find(d => d.data === hojeStr) || data.dias[data.dias.length - 1];

    if (statusUltimoPontoEl) {
      if (diaHoje && diaHoje.batidas && diaHoje.batidas.length > 0) {
        const ultBatida = diaHoje.batidas[diaHoje.batidas.length - 1];
        statusUltimoPontoEl.innerHTML = `Última batida hoje: <strong class="text-[#FF4800] font-mono">${ultBatida}</strong>`;
      } else {
        statusUltimoPontoEl.innerHTML = `Instrumento pronto &bull; Aguardando 1º registro de hoje`;
      }
    }

    const cardsContainer = document.getElementById('colab-historico-cards-container');
    if (cardsContainer) {
      cardsContainer.innerHTML = '';
      const diasSemana = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];
      const diasExibicao = [...data.dias].slice(-5).reverse();

      diasExibicao.forEach(d => {
        const dataObj = new Date(d.data + 'T12:00:00');
        const diaSemana = diasSemana[dataObj.getDay()];
        const partes = d.data.split('-');
        const ehHoje = (d.data === hojeStr);

        let rowHtml = '';

        if (diaSemana === 'Dom' || diaSemana === 'Sáb') {
          rowHtml = `
            <div class="py-3 flex items-center justify-between text-xs">
              <div class="flex items-center space-x-3">
                <div class="w-14 shrink-0 font-mono">
                  <span class="font-semibold text-slate-500">${diaSemana}</span>
                  <span class="text-slate-400 ml-1">${partes[2]}/${partes[1]}</span>
                </div>
                <span class="text-slate-500">Descanso Semanal Remunerado (DSR)</span>
              </div>
              <span class="font-mono text-slate-400">DSR</span>
            </div>
          `;
        } else {
          const batidasTexto = d.batidas.length > 0
            ? d.batidas.join(' · ')
            : '—';

          const statusBadge = d.total_trabalhado_minutos > 0
            ? `<span class="px-2 py-0.5 rounded bg-[#dcfae5] text-[#04250e] text-[11px] font-medium">Apurado</span>`
            : `<span class="text-slate-400 font-mono text-[11px]">Sem batidas</span>`;

          rowHtml = `
            <div class="py-3 flex items-center justify-between text-xs">
              <div class="flex items-center space-x-3">
                <div class="w-14 shrink-0 font-mono">
                  <span class="font-semibold ${ehHoje ? 'text-[#2563eb]' : 'text-[#0b0f19]'}">${diaSemana}</span>
                  <span class="text-slate-500 ml-1">${partes[2]}/${partes[1]}</span>
                </div>
                <div>
                  <span class="font-mono font-medium text-[#0b0f19] block">${batidasTexto}</span>
                  <span class="text-[11px] text-slate-500">${ehHoje ? 'Expediente atual' : 'Dia útil'}</span>
                </div>
              </div>
              <div class="flex items-center space-x-4">
                ${statusBadge}
                <div class="text-right font-mono w-16 tnum">
                  <span class="font-semibold text-[#0b0f19] block">${formatarMinutos(d.total_trabalhado_minutos)}</span>
                  <span class="text-[11px] ${d.saldo_banco_minutos > 0 ? 'text-[#059669]' : (d.saldo_banco_minutos < 0 ? 'text-rose-700' : 'text-slate-500')}">
                    ${d.saldo_banco_minutos > 0 ? '+' : ''}${formatarMinutos(d.saldo_banco_minutos)}
                  </span>
                </div>
              </div>
            </div>
          `;
        }

        cardsContainer.insertAdjacentHTML('beforeend', rowHtml);
      });
    }

  } catch (err) {
    console.error('Erro ao carregar dashboard:', err);
  }
}

// ==========================================
// BATER PONTO (COLETA PORTARIA 671 & FILA OFFLINE)
// ==========================================
function selecionarColetor(tipo, btn) {
  estado.coletorSelecionado = tipo;
  document.querySelectorAll('.btn-coletor').forEach(b => {
    b.className = 'btn-coletor border border-slate-200 rounded-xl p-2.5 text-center hover:border-[#FF4800] transition flex flex-col items-center';
    const ic = b.querySelector('i');
    if (ic) ic.className = ic.className.replace('text-[#FF4800]', 'text-slate-500').replace('text-[#2563eb]', 'text-slate-500');
    const sp = b.querySelector('span');
    if (sp) sp.className = 'text-xs font-medium';
  });

  if (btn) {
    btn.className = 'btn-coletor border border-[#FF4800] bg-[#FF4800]/10 rounded-xl p-2.5 text-center text-[#FF4800] transition flex flex-col items-center';
    const ic = btn.querySelector('i');
    if (ic) ic.className = ic.className.replace('text-slate-500', 'text-[#FF4800]').replace('text-slate-600', 'text-[#FF4800]');
    const sp = btn.querySelector('span');
    if (sp) sp.className = 'text-xs font-semibold';
  }
}

function obterLocalizacaoReal() {
  if (navigator.geolocation) {
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        estado.gps.lat = pos.coords.latitude;
        estado.gps.lng = pos.coords.longitude;
        estado.gps.precisao = pos.coords.accuracy;
        const latEl = document.getElementById('gps-lat');
        const lngEl = document.getElementById('gps-lng');
        if (latEl) latEl.textContent = pos.coords.latitude.toFixed(6);
        if (lngEl) lngEl.textContent = pos.coords.longitude.toFixed(6);

        const badge = document.getElementById('gps-status-badge');
        if (badge) {
          badge.className = 'flex items-center text-xs text-[#0b0f19] bg-blue-50 border border-blue-200 rounded p-2';
          badge.innerHTML = `<i class="fa-solid fa-satellite-dish mr-2 text-[#2563eb]"></i><span>GPS do Dispositivo (±${Math.round(pos.coords.accuracy)}m)</span>`;
        }
      },
      (err) => {
        alert('Geolocalização não disponível: ' + err.message);
      }
    );
  }
}

function alterarLocalSimulado(valor) {
  const badge = document.getElementById('gps-status-badge');
  if (valor === 'sede') {
    estado.gps.lat = -23.561414;
    estado.gps.lng = -46.655881;
    estado.gps.dentroSede = true;
    if (badge) {
      badge.className = 'flex items-center text-xs text-[#04250e] bg-[#dcfae5] border border-emerald-300 rounded p-2';
      badge.innerHTML = `<i class="fa-solid fa-circle-check mr-2"></i><span>Dentro da sede (Av. Paulista - Raio 200m)</span>`;
    }
  } else {
    estado.gps.lat = -23.600000;
    estado.gps.lng = -46.700000;
    estado.gps.dentroSede = false;
    if (badge) {
      badge.className = 'flex items-center text-xs text-[#92400e] bg-[#fffbeb] border border-[#fde68a] rounded p-2';
      badge.innerHTML = `<i class="fa-solid fa-house-laptop mr-2"></i><span>Perímetro Externo (~6.5km da sede • Alerta FORA_GEOFENCE)</span>`;
    }
  }
  const latEl = document.getElementById('gps-lat');
  const lngEl = document.getElementById('gps-lng');
  if (latEl) latEl.textContent = estado.gps.lat.toFixed(6);
  if (lngEl) lngEl.textContent = estado.gps.lng.toFixed(6);
}

function capturarFotoSimulada() {
  const canvas = document.createElement('canvas');
  canvas.width = 150;
  canvas.height = 150;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#0b0f19';
  ctx.fillRect(0, 0, 150, 150);
  estado.fotoBase64 = canvas.toDataURL('image/jpeg', 0.8);
}

async function ativarCameraReal() {
  capturarFotoSimulada();
}

// ==========================================
// MONITOR DE JORNADA: 4 BATIDAS E TOLERÂNCIA DE 5 MINUTOS
// ==========================================
async function atualizarStatusJornadaColaborador() {
  if (!estado.colaboradorAtual) return;
  const colabId = estado.colaboradorAtual.id;

  try {
    const res = await fetchAutenticado(`/api/ponto/status-dia/${colabId}`);
    if (!res.ok) return;
    const data = await res.json();

    const progressoBadge = document.getElementById('ponto-progresso-badge');
    if (progressoBadge) {
      progressoBadge.textContent = `${data.batidas_realizadas}/4 batidas`;
    }

    const etapas = [
      { id: 1, nome: "1. Entrada", padrao: "08:00" },
      { id: 2, nome: "2. Intervalo", padrao: "12:00" },
      { id: 3, nome: "3. Retorno", padrao: "13:00" },
      { id: 4, nome: "4. Saída", padrao: "17:00" }
    ];

    etapas.forEach(et => {
      const chip = document.getElementById(`etapa-chip-${et.id}`);
      const horaEl = document.getElementById(`etapa-hora-${et.id}`);
      const statusEl = document.getElementById(`etapa-status-${et.id}`);
      if (!chip || !horaEl || !statusEl) return;

      const etapaData = (data.etapas && data.etapas.find(e => (e.indice === et.id || e.ordem === et.id))) || null;
      const histData = (data.historico && data.historico[et.id - 1]) || null;
      const realizada = (etapaData && etapaData.realizada) || (histData !== null && histData !== undefined);
      const horaRegistrada = (etapaData && (etapaData.horario_registrado || etapaData.hora)) || (histData && histData.hora) || null;
      const nsrRegistrado = (etapaData && etapaData.nsr) || (histData && histData.nsr) || null;
      const proximaOrdem = data.proxima_etapa ? (data.proxima_etapa.indice || data.proxima_etapa.ordem) : null;

      if (realizada && horaRegistrada) {
        chip.className = "p-3 rounded-xl bg-[#46C655]/20 border border-[#46C655]/50 text-white";
        horaEl.textContent = horaRegistrada;
        horaEl.className = "font-mono font-bold text-sm text-[#79DCA6]";
        statusEl.textContent = `NSR #${String(nsrRegistrado).padStart(9, '0')}`;
        statusEl.className = "text-[11px] block text-[#79DCA6] mt-0.5";
      } else if (proximaOrdem === et.id) {
        chip.className = "p-3 rounded-xl bg-[#FF4800]/20 border border-[#FF4800] text-white";
        horaEl.textContent = (data.proxima_etapa && data.proxima_etapa.horario_previsto) || (etapaData && etapaData.horario_previsto) || et.padrao;
        horaEl.className = "font-mono font-bold text-sm text-white";
        statusEl.textContent = "Próxima";
        statusEl.className = "text-[11px] block text-[#FF671C] font-semibold mt-0.5";
      } else {
        chip.className = "p-3 rounded-xl bg-white/5 border border-white/10 text-slate-300";
        horaEl.textContent = (etapaData && etapaData.horario_previsto) || et.padrao;
        horaEl.className = "font-mono font-bold text-sm text-white/70";
        statusEl.textContent = "Pendente";
        statusEl.className = "text-[11px] block text-slate-400 mt-0.5";
      }
    });

    const cardJust = document.getElementById('card-justificativa-divergencia');
    const descJust = document.getElementById('justificativa-alerta-desc');
    const btnRegistro = document.getElementById('btn-registrar-ponto');

    const desvio = data.proxima_etapa ? data.proxima_etapa.desvio_minutos : 0;
    const exigeJust = desvio > 5 || (data.proxima_etapa && (data.proxima_etapa.aviso_atraso || data.proxima_etapa.exige_justificativa));
    if (exigeJust) {
      if (cardJust) {
        cardJust.classList.remove('hidden');
        cardJust.className = "p-4 bg-[#ffedea] border border-rose-300 rounded-2xl space-y-2 text-xs";
      }
      if (descJust) {
        descJust.textContent = (data.proxima_etapa && (data.proxima_etapa.aviso_atraso || data.proxima_etapa.mensagem_aviso)) || "marcação de ponto em atraso. Por favor justifique para que seu gestor faça avaliação posterior";
      }
      const prevEl = document.getElementById('modal-justificativa-horario-previsto');
      if (prevEl && data.proxima_etapa.horario_previsto) {
        prevEl.textContent = data.proxima_etapa.horario_previsto;
      }
      if (btnRegistro) {
        btnRegistro.disabled = false;
        btnRegistro.className = "w-full bg-[#FF4800] hover:bg-[#E03E00] text-white font-bold py-3.5 px-5 rounded-xl shadow-md shadow-[#FF4800]/20 transition flex items-center justify-center space-x-2.5 text-xs";
        btnRegistro.innerHTML = `<i class="fa-solid fa-fingerprint text-base"></i><span>REGISTRAR COM JUSTIFICATIVA</span>`;
      }
    } else {
      if (cardJust) cardJust.classList.add('hidden');
      if (btnRegistro) {
        btnRegistro.disabled = false;
        btnRegistro.className = "w-full bg-[#FF4800] hover:bg-[#E03E00] text-white font-bold py-3.5 px-5 rounded-xl shadow-md shadow-[#FF4800]/20 transition flex items-center justify-center space-x-2.5 text-xs";
        btnRegistro.innerHTML = `<i class="fa-solid fa-fingerprint text-base"></i><span>REGISTRAR MARCAÇÃO OFICIAL (TIPO 7)</span>`;
      }
    }

  } catch (err) {
    console.warn('Erro ao atualizar status de jornada:', err);
  }
}

// Wrapper de compatibilidade caso chamado como registrarPonto()
async function registrarPonto() {
  return executarBatidaPonto();
}

// BATER PONTO (POST /api/ponto/registrar ou Fila Offline)
async function executarBatidaPonto() {
  const btn = document.getElementById('btn-registrar-ponto');
  const cardJust = document.getElementById('card-justificativa-divergencia');
  const inputJust = document.getElementById('ponto-justificativa-input');
  const inputSenha = document.getElementById('registro-senha-usuario');
  const feedbackEl = document.getElementById('registro-feedback');
  const idemEl = document.getElementById('preview-idempotency-key');

  if (feedbackEl) {
    feedbackEl.className = 'hidden';
    feedbackEl.innerHTML = '';
  }

  const senhaDigitada = inputSenha ? inputSenha.value : "";
  if (!senhaDigitada) {
    if (feedbackEl) {
      feedbackEl.className = 'text-xs rounded p-3 font-medium text-[#831c1e] bg-[#ffedea] border border-rose-300 block';
      feedbackEl.innerHTML = '<i class="fa-solid fa-circle-exclamation mr-1.5"></i>Informe sua senha pessoal para assinar a marcação.';
    }
    if (inputSenha) inputSenha.focus();
    return;
  }

  const modalInputJust = document.getElementById('modal-input-justificativa-atraso');
  let justificativaTexto = (inputJust && inputJust.value.trim()) || (modalInputJust && modalInputJust.value.trim()) || null;

  // Se a marcação exige justificativa por atraso (> 5 min) e não foi preenchida:
  if (cardJust && !cardJust.classList.contains('hidden') && !justificativaTexto) {
    abrirModalJustificativaAtraso();
    return;
  }

  const idempotencyKey = gerarIdempotencyKey();
  const marcadorMonotonico = proximoMarcadorMonotonico();
  if (idemEl) idemEl.textContent = idempotencyKey.slice(0, 18) + '...';

  // Formatar timestamp ISO local com fuso -03:00 para eventual contingência offline
  const agora = new Date();
  const pad2 = n => String(n).padStart(2, '0');
  const isoLocal = `${agora.getFullYear()}-${pad2(agora.getMonth() + 1)}-${pad2(agora.getDate())}T${pad2(agora.getHours())}:${pad2(agora.getMinutes())}:${pad2(agora.getSeconds())}-03:00`;

  const payload = {
    colaborador_id: estado.usuarioLogado ? estado.usuarioLogado.colaborador_id : null,
    senha: senhaDigitada,
    tipo_coletor: estado.coletorSelecionado || '02',
    indicador_conexao: estado.modoOffline ? '1' : '0',
    latitude: estado.gps ? estado.gps.lat : null,
    longitude: estado.gps ? estado.gps.lng : null,
    precisao_gps: estado.gps ? estado.gps.precisao : 10.0,
    foto_base64: estado.fotoBase64 || null,
    justificativa: justificativaTexto,
    idempotency_key: idempotencyKey,
    marcador_monotonico: marcadorMonotonico,
    data_hora_marcacao: isoLocal,
    device_id: estado.deviceId
  };

  // Se estiver em Modo Offline simulado, guarda na fila local para sincronização em lote
  if (estado.modoOffline) {
    const fila = obterFilaOffline();
    fila.push(payload);
    salvarFilaOffline(fila);

    if (inputSenha) inputSenha.value = "";
    if (inputJust) inputJust.value = "";

    if (feedbackEl) {
      feedbackEl.className = 'text-xs rounded p-3 font-medium text-[#92400e] bg-[#fffbeb] border border-[#fde68a] block';
      feedbackEl.innerHTML = `
        <i class="fa-solid fa-box-archive mr-1.5"></i>
        Batida capturada offline às <strong class="font-mono">${isoLocal.slice(11, 19)}</strong> com marcador <code class="font-mono">${marcadorMonotonico}</code>.
        Clique em <strong>Sincronizar Lote Offline</strong> quando reconectar.
      `;
    }
    return;
  }

  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin text-xs mr-2"></i><span>Gravando no Razão SHA-256...</span>`;
  }

  try {
    const res = await fetchAutenticado('/api/ponto/registrar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    const data = await res.json();
    if (res.ok) {
      if (inputSenha) inputSenha.value = "";
      if (inputJust) inputJust.value = "";

      estado.ultimoComprovante = data.comprovante;
      const horaGravada = (data.comprovante && data.comprovante.data_hora_marcacao)
        ? data.comprovante.data_hora_marcacao.slice(11, 19)
        : agora.toLocaleTimeString('pt-BR', { hour12: false });

      if (feedbackEl) {
        feedbackEl.className = 'text-xs rounded p-3 font-medium text-[#04250e] bg-[#dcfae5] border border-emerald-300 block';
        feedbackEl.innerHTML = `
          <i class="fa-solid fa-check mr-1.5"></i>
          Marcação registrada às <strong class="font-mono">${horaGravada}</strong> &bull; 
          <span class="font-mono">NSR #${String(data.comprovante.nsr).padStart(9, '0')}</span>
          <button type="button" onclick="abrirModalComprovante(estado.ultimoComprovante)" class="underline ml-2 font-semibold">
            Abrir Comprovante Fiscal
          </button>
        `;
      }

      await carregarDashboard();
      await carregarHistoricoMarcacoes();
      await atualizarStatusJornadaColaborador();
    } else {
      if (res.status === 422) {
        abrirModalJustificativaAtraso();
        const erroEl = document.getElementById('modal-justificativa-erro');
        if (erroEl) {
          erroEl.textContent = data.detail || "marcação de ponto em atraso. Por favor justifique para que seu gestor faça avaliação posterior";
          erroEl.classList.remove('hidden');
        }
      }
      if (feedbackEl) {
        feedbackEl.className = 'text-xs rounded p-3 font-medium text-[#831c1e] bg-[#ffedea] border border-rose-300 block';
        feedbackEl.innerHTML = `<i class="fa-solid fa-triangle-exclamation mr-1.5"></i>${data.detail || 'Falha ao registrar ponto'}`;
      }
      if (inputSenha) inputSenha.focus();
    }
  } catch (err) {
    if (feedbackEl) {
      feedbackEl.className = 'text-xs rounded p-3 font-medium text-[#831c1e] bg-[#ffedea] border border-rose-300 block';
      feedbackEl.innerHTML = `<i class="fa-solid fa-triangle-exclamation mr-1.5"></i>Erro de conexão: ${err.message}`;
    }
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = `<i class="fa-solid fa-fingerprint text-sm"></i><span>REGISTRAR MARCAÇÃO OFICIAL (TIPO 7)</span>`;
    }
    await atualizarStatusJornadaColaborador();
  }
}

function abrirModalComprovante(comp) {
  if (!comp) return;
  const modal = document.getElementById('modal-comprovante-fiscal');
  const elNsr = document.getElementById('comp-nsr');
  const elHora = document.getElementById('comp-horario');
  const elColab = document.getElementById('comp-colab');
  const elColetor = document.getElementById('comp-coletor');
  const elHash = document.getElementById('comp-hash');

  const nsrNum = comp.nsr || comp.marcacao_id || 0;
  const horaTexto = comp.data_hora_marcacao ? comp.data_hora_marcacao.replace('T', ' ').slice(0, 19) : (comp.hora || '--');
  const colabTexto = comp.colaborador || comp.colaborador_nome || (estado.usuarioLogado ? estado.usuarioLogado.colaborador_nome : '--');
  const cpfTexto = comp.cpf_mascarado ? ` (${comp.cpf_mascarado})` : '';
  const coletorTexto = comp.coletor ? `${comp.coletor} • ${comp.modo || 'Online'}` : 'Coletor Web (02) • Online';
  const hashTexto = comp.hash_sha256 || 'Assinatura Registrada sob Portaria 671';

  if (elNsr) elNsr.textContent = `#${String(nsrNum).padStart(9, '0')}`;
  if (elHora) elHora.textContent = horaTexto;
  if (elColab) elColab.textContent = `${colabTexto}${cpfTexto}`;
  if (elColetor) elColetor.textContent = coletorTexto;
  if (elHash) elHash.textContent = hashTexto;

  if (modal) modal.classList.remove('hidden');
}

function fecharModalComprovante() {
  const modal = document.getElementById('modal-comprovante-fiscal');
  if (modal) modal.classList.add('hidden');
}

function copiarHash() {
  const hashEl = document.getElementById('comp-hash');
  if (hashEl && hashEl.textContent) {
    navigator.clipboard.writeText(hashEl.textContent);
  }
}

async function carregarHistoricoMarcacoes() {
  try {
    const res = await fetchAutenticado('/api/marcacoes?limite=15');
    const marcacoes = await res.json();
    const tbody = document.getElementById('tabela-marcacoes-body');
    const headerNsr = document.getElementById('header-nsr-counter');
    const headerHash = document.getElementById('header-last-hash');

    if (Array.isArray(marcacoes) && marcacoes.length > 0) {
      const maisRecente = marcacoes[0];
      if (headerNsr) headerNsr.textContent = `#${String(maisRecente.nsr).padStart(9, '0')}`;
      if (headerHash && maisRecente.hash_sha256) {
        headerHash.textContent = `${maisRecente.hash_sha256.slice(0, 10)}...${maisRecente.hash_sha256.slice(-6)}`;
      }
    } else {
      if (headerNsr) headerNsr.textContent = `#000000000`;
      if (headerHash) headerHash.textContent = `GENESIS_0000...0000`;
    }

    if (!tbody) return;
    tbody.innerHTML = '';

    if (!Array.isArray(marcacoes) || marcacoes.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="7" class="p-4">
            <div class="border border-dashed border-slate-300 rounded px-4 py-3 text-center text-xs text-slate-500">
              Instrumento REP-P inicializado (0 batidas). Pronto para gravar o registro inaugural <strong class="font-mono text-[#0b0f19]">NSR #000000001</strong> sobre o Genesis Hash.
            </div>
          </td>
        </tr>
      `;
      return;
    }

    const coletores = { '01': '01 • Mobile', '02': '02 • Web', '03': '03 • Desktop', '04': '04 • REP', '05': '05 • Totem' };

    marcacoes.forEach((m) => {
      const horaFormat = m.data_hora_marcacao.replace('T', ' ').slice(0, 19);
      const coletorTxt = coletores[m.tipo_coletor] || '02 • Web';
      const modoBadge = m.alerta_auditoria
        ? `<span class="px-1.5 py-0.5 bg-[#ffedea] text-[#831c1e] rounded font-medium text-[11px]">${m.alerta_auditoria}</span>`
        : (m.indicador_conexao === '0'
          ? `<span class="px-1.5 py-0.5 bg-[#dcfae5] text-[#04250e] rounded font-medium text-[11px]">Online</span>`
          : `<span class="px-1.5 py-0.5 bg-[#fffbeb] text-[#92400e] rounded font-medium text-[11px]">Offline Sync</span>`);

      const tr = document.createElement('tr');
      tr.className = 'hover:bg-slate-50 transition text-xs';
      tr.innerHTML = `
        <td class="py-2.5 px-5 font-mono font-semibold text-[#0b0f19] tnum">#${String(m.nsr).padStart(9, '0')}</td>
        <td class="py-2.5 px-4 font-sans text-[#0b0f19]">${m.colaborador_nome} <span class="text-slate-500 font-mono text-[11px]">(${m.cpf_mascarado})</span></td>
        <td class="py-2.5 px-4 font-mono text-slate-700 text-right tnum">${horaFormat}</td>
        <td class="py-2.5 px-3 font-mono text-slate-600">${coletorTxt}</td>
        <td class="py-2.5 px-3 font-sans">${modoBadge}</td>
        <td class="py-2.5 px-4 font-mono text-[11px] text-[#059669]" title="${m.hash_sha256}">
          ${m.hash_sha256.slice(0, 12)}…${m.hash_sha256.slice(-4)}
        </td>
        <td class="py-2.5 px-5 text-right font-sans">
          <button type="button" onclick='abrirModalComprovante(${JSON.stringify(m).replace(/'/g, "&#39;")})' class="text-xs text-[#2563eb] hover:underline font-medium">
            Recibo
          </button>
        </td>
      `;
      tbody.appendChild(tr);
    });
  } catch (e) {
    console.error('Erro ao carregar histórico:', e);
  }
}

// ==========================================
// ABA 2: TRATAMENTO DE PONTO (PTRP)
// ==========================================
async function carregarTratamentoPonto() {
  return carregarTratamento();
}

async function carregarAjustes() {
  // Mantido para compatibilidade de chamadas globais
  return true;
}

async function carregarTratamento() {
  const selEl = document.getElementById('sel-trat-colaborador');
  const mesEl = document.getElementById('input-mes-competencia');
  const colabId = selEl && selEl.value ? selEl.value : (estado.colaboradorAtual ? estado.colaboradorAtual.id : 1);
  const mes = mesEl && mesEl.value ? mesEl.value : '2026-11';
  estado.mesCompetencia = mes;

  try {
    const res = await fetchAutenticado(`/api/tratamento/${colabId}/${mes}`);
    const data = await res.json();

    if (!res.ok) return;

    const tot = data.totais;
    document.getElementById('tot-trabalhado').textContent = tot.trabalhado_formatado;
    document.getElementById('tot-previsto').textContent = `Meta: ${tot.previsto_formatado}`;
    document.getElementById('tot-he-50').textContent = tot.he_50_formatado;
    document.getElementById('tot-he-100').textContent = tot.he_100_formatado;
    document.getElementById('tot-noturno').textContent = tot.noturno_formatado;
    document.getElementById('tot-atrasos').textContent = tot.atraso_formatado;
    document.getElementById('tot-faltas').textContent = `${tot.faltas_dias} falta(s)`;
    document.getElementById('tot-banco').textContent = tot.saldo_banco_formatado;

    const tbody = document.getElementById('tabela-tratamento-body');
    if (!tbody) return;
    tbody.innerHTML = '';

    data.dias.forEach(d => {
      const batidasStr = d.batidas.length > 0
        ? d.batidas.map(b => `<span class="px-1.5 py-0.5 bg-slate-100 border border-slate-200 rounded text-[#0b0f19] font-mono mr-1">${b}</span>`).join('')
        : `<span class="text-slate-400 font-mono">—</span>`;

      let badges = [];
      if (d.eh_falta) {
        badges.push(`<span class="px-2 py-0.5 bg-[#ffedea] text-[#831c1e] rounded font-medium text-[11px]">Falta Integral</span>`);
      }
      if (d.tem_atestado) {
        badges.push(`<span class="px-2 py-0.5 bg-[#dcfae5] text-[#04250e] rounded font-medium text-[11px]">Abono / Atestado</span>`);
      }
      if (d.inconsistencias.length > 0 && !d.eh_falta && !d.tem_atestado) {
        d.inconsistencias.forEach(inc => {
          badges.push(`<span class="px-2 py-0.5 bg-[#fffbeb] text-[#92400e] rounded font-medium text-[11px]">${inc}</span>`);
        });
      }
      if (badges.length === 0 && d.total_trabalhado_minutos > 0) {
        badges.push(`<span class="px-2 py-0.5 bg-[#dcfae5] text-[#04250e] rounded font-medium text-[11px]">Regular</span>`);
      }
      if (badges.length === 0 && d.total_trabalhado_minutos === 0) {
        badges.push(`<span class="text-slate-400 font-mono text-[11px]">—</span>`);
      }

      const trabalhadoFmt = formatarMinutos(d.total_trabalhado_minutos);
      const previstoFmt = formatarMinutos(d.total_previsto_minutos);
      const he50Fmt = formatarMinutos(d.horas_extras_50_minutos);
      const noturnoFmt = formatarMinutos(d.adicional_noturno_minutos);
      const bancoFmt = formatarMinutos(d.saldo_banco_minutos);

      const podeAjustar = estado.usuarioLogado && (estado.usuarioLogado.role === 'admin' || estado.usuarioLogado.role === 'gestor');

      const tr = document.createElement('tr');
      tr.className = 'hover:bg-slate-50 transition text-xs';
      tr.innerHTML = `
        <td class="py-2.5 px-5 font-mono font-medium text-[#0b0f19]">${d.data}</td>
        <td class="py-2.5 px-4">${batidasStr}</td>
        <td class="py-2.5 px-3 font-mono font-semibold text-[#0b0f19] text-right tnum">${trabalhadoFmt}</td>
        <td class="py-2.5 px-3 font-mono text-slate-500 text-right tnum">${previstoFmt}</td>
        <td class="py-2.5 px-3 font-mono text-slate-700 text-right tnum">${he50Fmt}</td>
        <td class="py-2.5 px-3 font-mono text-slate-700 text-right tnum">${noturnoFmt}</td>
        <td class="py-2.5 px-3 font-mono font-semibold text-right tnum ${d.saldo_banco_minutos > 0 ? 'text-[#059669]' : (d.saldo_banco_minutos < 0 ? 'text-rose-700' : 'text-slate-500')}">${bancoFmt}</td>
        <td class="py-2.5 px-4 font-sans flex flex-wrap gap-1">${badges.join(' ')}</td>
        <td class="py-2.5 px-5 text-right font-sans">
          ${podeAjustar ? `<button onclick="abrirModalAjusteParaData('${d.data}')" class="text-xs text-[#2563eb] hover:underline font-medium">Ajustar</button>` : `<span class="text-slate-400 font-mono">—</span>`}
        </td>
      `;
      tbody.appendChild(tr);
    });

  } catch (err) {
    console.error('Erro ao carregar tratamento:', err);
  }
}

function formatarMinutos(minutos) {
  const sinal = minutos < 0 ? '-' : '';
  const abs = Math.abs(minutos);
  const h = Math.floor(abs / 60);
  const m = abs % 60;
  return `${sinal}${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
}

function abrirModalAjuste() {
  const selTrat = document.getElementById('sel-trat-colaborador');
  const colabId = selTrat && selTrat.value ? parseInt(selTrat.value, 10) : (estado.colaboradorAtual ? estado.colaboradorAtual.id : 1);
  const alertaAuto = document.getElementById('modal-alerta-autoaprovacao');

  if (alertaAuto) {
    if (estado.usuarioLogado && estado.usuarioLogado.role === 'gestor' && estado.usuarioLogado.colaborador_id === colabId) {
      alertaAuto.classList.remove('hidden');
    } else {
      alertaAuto.classList.add('hidden');
    }
  }

  document.getElementById('modal-ajuste').classList.remove('hidden');
}

function abrirModalAjusteParaData(dataStr) {
  document.getElementById('modal-data').value = dataStr;
  abrirModalAjuste();
}

function fecharModalAjuste() {
  document.getElementById('modal-ajuste').classList.add('hidden');
}

async function salvarAjuste() {
  const selTrat = document.getElementById('sel-trat-colaborador');
  const colabId = selTrat && selTrat.value ? parseInt(selTrat.value, 10) : (estado.colaboradorAtual ? estado.colaboradorAtual.id : 1);
  const tipo = document.getElementById('modal-tipo-ajuste').value;
  const data = document.getElementById('modal-data').value;
  const hora = document.getElementById('modal-hora').value;
  const just = document.getElementById('modal-justificativa').value;
  const motivo = document.getElementById('modal-motivo-legal').value;

  if (!just || !just.trim()) {
    alert('Informe a justificativa obrigatória conforme Portaria 671.');
    return;
  }

  try {
    const res = await fetchAutenticado('/api/ajustes', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        colaborador_id: colabId,
        data_ajuste: data,
        hora_ajuste: hora,
        tipo_ajuste: tipo,
        justificativa: just.trim(),
        motivo_legal: motivo
      })
    });

    const dataRes = await res.json();
    if (res.ok) {
      fecharModalAjuste();
      document.getElementById('modal-justificativa').value = '';
      await carregarTratamento();
      await carregarDashboard();
    } else {
      alert('Restrição de Governança: ' + (dataRes.detail || 'Operação não permitida.'));
    }
  } catch (e) {
    alert('Erro ao gravar ajuste: ' + e.message);
  }
}

// ==========================================
// ABA 3: GOVERNANÇA DE COMPETÊNCIA, AUDITORIA SHA-256 E ESPELHO
// ==========================================
async function carregarStatusCompetencia() {
  const mesInput = document.getElementById('input-mes-competencia');
  const mes = mesInput && mesInput.value ? mesInput.value : '2026-11';

  try {
    const res = await fetchAutenticado(`/api/competencias/${mes}`);
    if (!res.ok) return;
    const comp = await res.json();

    const badge = document.getElementById('comp-lifecycle-badge');
    const elMes = document.getElementById('comp-info-mes');
    const elVer = document.getElementById('comp-info-versao');
    const elTs = document.getElementById('comp-info-timestamp');

    if (elMes) elMes.textContent = comp.mes_ano;
    if (elVer) elVer.textContent = `v${comp.versao_atual || 1}`;

    if (comp.status === 'FECHADO') {
      if (badge) {
        badge.className = 'px-2 py-0.5 rounded text-xs font-mono font-medium bg-[#0b0f19] text-white';
        badge.textContent = `FECHADO • v${comp.versao_atual || 1}`;
      }
      if (elTs) elTs.textContent = comp.fechado_em ? `Fechado em ${comp.fechado_em.slice(0, 16)}` : 'Competência travada';
    } else {
      if (badge) {
        badge.className = 'px-2 py-0.5 rounded text-xs font-mono font-medium bg-[#dcfae5] text-[#04250e]';
        badge.textContent = `ABERTO • v${comp.versao_atual || 1}`;
      }
      if (elTs) elTs.textContent = comp.reaberto_em ? `Reaberto em ${comp.reaberto_em.slice(0, 16)}` : 'Em apuração';
    }
  } catch (e) {
    console.warn('Erro ao consultar competência:', e);
  }
}

async function fecharCompetenciaAtual() {
  const mesInput = document.getElementById('input-mes-competencia');
  const mes = mesInput && mesInput.value ? mesInput.value : '2026-11';
  const msgEl = document.getElementById('comp-feedback-msg');

  try {
    const res = await fetchAutenticado(`/api/competencias/${mes}/fechar`, { method: 'POST' });
    const data = await res.json();
    if (msgEl) {
      msgEl.classList.remove('hidden');
      if (res.ok) {
        msgEl.className = 'text-xs font-mono p-2.5 rounded border bg-[#dcfae5] text-[#04250e] border-emerald-300';
        msgEl.textContent = `${data.mensagem} (Versão v${data.versao} pronta para assinatura eletrônica).`;
      } else {
        msgEl.className = 'text-xs font-mono p-2.5 rounded border bg-[#ffedea] text-[#831c1e] border-rose-300';
        msgEl.textContent = data.detail || 'Erro ao fechar competência.';
      }
    }
    await carregarStatusCompetencia();
    await carregarEspelhoFechamento();
  } catch (e) {
    console.error('Erro ao fechar competência:', e);
  }
}

async function reabrirCompetenciaAtual() {
  const mesInput = document.getElementById('input-mes-competencia');
  const mes = mesInput && mesInput.value ? mesInput.value : '2026-11';
  const msgEl = document.getElementById('comp-feedback-msg');

  try {
    const res = await fetchAutenticado(`/api/competencias/${mes}/reabrir`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ motivo: 'Reabertura administrativa para retificação auditada no PTRP' })
    });
    const data = await res.json();
    if (msgEl) {
      msgEl.classList.remove('hidden');
      if (res.ok) {
        msgEl.className = 'text-xs font-mono p-2.5 rounded border bg-[#fffbeb] text-[#92400e] border-[#fde68a]';
        msgEl.textContent = data.mensagem;
      } else {
        msgEl.className = 'text-xs font-mono p-2.5 rounded border bg-[#ffedea] text-[#831c1e] border-rose-300';
        msgEl.textContent = data.detail || 'Apenas Administradores podem reabrir uma competência fechada.';
      }
    }
    await carregarStatusCompetencia();
    await carregarEspelhoFechamento();
  } catch (e) {
    console.error('Erro ao reabrir competência:', e);
  }
}

async function executarVerificacaoIntegridade() {
  const labelEl = document.getElementById('integridade-status-label');
  const detEl = document.getElementById('integridade-detalhe-msg');
  const sideHash = document.getElementById('sidebar-hash-status');

  try {
    const res = await fetchAutenticado('/api/fiscal/verificar-integridade');
    if (!res.ok) return;
    const data = await res.json();

    if (data.status === 'INTEGRO') {
      if (labelEl) {
        labelEl.className = 'font-semibold text-[#059669]';
        labelEl.textContent = `ÍNTEGRO (${data.total_marcacoes} NSRs)`;
      }
      if (detEl) {
        detEl.textContent = data.total_marcacoes === 0
          ? 'Cadeia limpa (0 batidas). Genesis Hash ("0"*64) pronto para encadeamento.'
          : `Todos os ${data.total_marcacoes} registros Tipo 7 tiveram seus digests SHA-256 e ponteiros recalculados sem divergências.`;
      }
      if (sideHash) {
        sideHash.textContent = 'ÍNTEGRA';
        sideHash.className = 'font-mono text-[11px] text-[#059669] font-medium';
      }
    } else {
      if (labelEl) {
        labelEl.className = 'font-semibold text-[#831c1e]';
        labelEl.textContent = `VIOLAÇÃO DETECTADA (NSR #${data.primeiro_nsr_afetado})`;
      }
      if (detEl) {
        detEl.textContent = data.inconsistencias.join(' | ');
      }
      if (sideHash) {
        sideHash.textContent = 'ALERTA';
        sideHash.className = 'font-mono text-[11px] text-rose-700 font-semibold';
      }
    }
  } catch (e) {
    console.warn('Erro ao verificar integridade:', e);
  }
}

async function carregarEspelhoFechamento() {
  const u = estado.usuarioLogado;
  let colabId = 1;
  if (u && u.role === 'colaborador' && u.colaborador_id) {
    colabId = u.colaborador_id;
  } else {
    const selTrat = document.getElementById('sel-trat-colaborador');
    colabId = selTrat && selTrat.value ? parseInt(selTrat.value, 10) : (u && u.colaborador_id ? u.colaborador_id : 1);
  }
  const mesInput = document.getElementById('input-mes-competencia');
  const mes = mesInput && mesInput.value ? mesInput.value : '2026-11';

  try {
    const res = await fetchAutenticado(`/api/tratamento/${colabId}/${mes}`);
    const data = await res.json();
    if (!res.ok) return;

    const colab = data.colaborador;

    document.getElementById('espelho-colab-nome').textContent = colab.nome;
    document.getElementById('espelho-colab-cpf').textContent = colab.cpf_mascarado;
    document.getElementById('espelho-colab-mat').textContent = colab.matricula;
    document.getElementById('espelho-colab-cargo').textContent = colab.cargo;
    document.getElementById('espelho-competencia').textContent = `${mes} (v${data.versao || 1})`;

    const badge = document.getElementById('espelho-status-badge');
    const btnAssinar = document.getElementById('btn-assinar-espelho');
    const labelAssinatura = document.getElementById('label-assinatura-info');

    if (data.assinado) {
      badge.className = 'px-2.5 py-1 bg-[#dcfae5] text-[#04250e] text-xs font-mono font-medium rounded border border-emerald-300';
      badge.innerHTML = `<i class="fa-solid fa-check mr-1"></i>Assinado (${data.data_assinatura}) • v${data.versao || 1}`;
      btnAssinar.disabled = true;
      btnAssinar.className = 'bg-slate-200 text-slate-500 font-semibold py-2.5 px-5 rounded cursor-not-allowed text-xs';
      btnAssinar.innerHTML = `<i class="fa-solid fa-check-double mr-1"></i><span>Espelho Assinado Digitalmente</span>`;
      labelAssinatura.textContent = data.hash_integridade ? `SHA-256: ${data.hash_integridade.slice(0, 16)}...` : `Confirmado em ${data.data_assinatura}`;
    } else {
      badge.className = 'px-2.5 py-1 bg-[#fffbeb] text-[#92400e] text-xs font-mono font-medium rounded border border-[#fde68a]';
      badge.innerHTML = `Pendente de Assinatura • v${data.versao || 1}`;
      btnAssinar.disabled = false;
      btnAssinar.className = 'bg-[#059669] hover:bg-emerald-700 text-white font-semibold py-2.5 px-5 rounded transition flex items-center gap-2 text-xs';
      btnAssinar.innerHTML = `<i class="fa-solid fa-pen-nib mr-1"></i><span>Assinar Digitalmente Espelho</span>`;
      labelAssinatura.textContent = 'Requer competência no estado FECHADO';
    }

    const tbody = document.getElementById('espelho-tabela-body');
    tbody.innerHTML = '';

    data.dias.forEach(d => {
      const e1 = d.batidas[0] || '—';
      const s1 = d.batidas[1] || '—';
      const e2 = d.batidas[2] || '—';
      const s2 = d.batidas[3] || '—';

      const tr = document.createElement('tr');
      tr.className = 'hover:bg-slate-50';
      tr.innerHTML = `
        <td class="py-2 px-3 font-mono font-medium text-[#0b0f19]">${d.data.slice(8, 10)}/${d.data.slice(5, 7)}</td>
        <td class="py-2 px-3 text-right font-mono text-slate-700 tnum">${e1}</td>
        <td class="py-2 px-3 text-right font-mono text-slate-700 tnum">${s1}</td>
        <td class="py-2 px-3 text-right font-mono text-slate-700 tnum">${e2}</td>
        <td class="py-2 px-3 text-right font-mono text-slate-700 tnum">${s2}</td>
        <td class="py-2 px-3 text-right font-mono font-semibold text-[#0b0f19] tnum">${formatarMinutos(d.total_trabalhado_minutos)}</td>
        <td class="py-2 px-3 text-right font-mono text-slate-700 tnum">${formatarMinutos(d.horas_extras_50_minutos)}</td>
        <td class="py-2 px-3 text-right font-mono text-slate-700 tnum">${formatarMinutos(d.adicional_noturno_minutos)}</td>
        <td class="py-2 px-3 text-right font-mono text-rose-700 tnum">${formatarMinutos(d.atrasos_minutos)}</td>
        <td class="py-2 px-4 text-xs font-sans text-slate-600">${d.inconsistencias.join(', ') || (d.total_trabalhado_minutos > 0 ? 'Regular' : '—')}</td>
      `;
      tbody.appendChild(tr);
    });

  } catch (e) {
    console.error('Erro ao carregar espelho:', e);
  }
}

async function assinarEspelho() {
  return executarAssinaturaEspelho();
}

async function executarAssinaturaEspelho() {
  const u = estado.usuarioLogado;
  const selTrat = document.getElementById('sel-trat-colaborador');
  const colabId = (u && u.role === 'colaborador' && u.colaborador_id)
    ? u.colaborador_id
    : (selTrat && selTrat.value ? parseInt(selTrat.value, 10) : 1);
  const mesInput = document.getElementById('input-mes-competencia');
  const mes = mesInput && mesInput.value ? mesInput.value : '2026-11';

  try {
    const res = await fetchAutenticado('/api/espelho/assinar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ colaborador_id: colabId, mes_ano: mes })
    });

    const data = await res.json();
    if (res.ok) {
      await carregarEspelhoFechamento();
    } else {
      alert('Restrição de Assinatura: ' + (data.detail || 'Feche a competência formalmente antes de assinar o espelho.'));
    }
  } catch (e) {
    alert('Erro ao assinar espelho: ' + e.message);
  }
}

// Exportações Fiscais (AFD, AEJ, Folha)
async function exportarAFD() {
  const titleEl = document.getElementById('fiscal-preview-title');
  const el = document.getElementById('afd-preview-container');
  if (titleEl) titleEl.textContent = 'Arquivo Fonte de Dados (AFD • Anexo V Portaria 671)';

  try {
    const res = await fetchAutenticado('/api/fiscal/afd');
    if (!res.ok) {
      if (el) el.textContent = 'Acesso restrito a Gestores e Administradores.';
      return;
    }
    const text = await res.text();
    if (el) el.textContent = text;

    // Dispara download do arquivo .txt
    const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `AFD_Portaria671_${estado.mesCompetencia}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  } catch (e) {
    console.error('Erro ao exportar AFD:', e);
  }
}

async function baixarAFDOficial() {
  return exportarAFD();
}

async function carregarPreviaAFD() {
  const titleEl = document.getElementById('fiscal-preview-title');
  const el = document.getElementById('afd-preview-container');
  if (titleEl) titleEl.textContent = 'Arquivo Fonte de Dados (AFD • Anexo V Portaria 671)';
  try {
    const res = await fetchAutenticado('/api/fiscal/afd');
    if (!res.ok) {
      if (el) el.textContent = "Visualização restrita a Gestores e Administradores.";
      return;
    }
    const text = await res.text();
    if (el) el.textContent = text;
  } catch (e) {
    if (el) el.textContent = 'Erro ao carregar prévia do AFD: ' + e.message;
  }
}

async function exportarAEJ(apenasPrevia = false) {
  const mesInput = document.getElementById('input-mes-competencia');
  const mes = mesInput && mesInput.value ? mesInput.value : '2026-11';
  const titleEl = document.getElementById('fiscal-preview-title');
  const el = document.getElementById('afd-preview-container');
  if (titleEl) titleEl.textContent = `Arquivo Eletrônico de Jornada (AEJ • Anexo VI • ${mes})`;

  try {
    const res = await fetchAutenticado(`/api/fiscal/aej?mes_ano=${mes}`);
    const data = await res.json();
    if (!res.ok) {
      if (el) el.textContent = data.detail || 'Erro ao gerar AEJ.';
      return;
    }
    const jsonFormatted = JSON.stringify(data, null, 2);
    if (el) el.textContent = jsonFormatted;

    if (!apenasPrevia) {
      const blob = new Blob([jsonFormatted], { type: 'application/json;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `AEJ_Portaria671_${mes}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }
  } catch (e) {
    if (el) el.textContent = 'Erro ao gerar AEJ: ' + e.message;
  }
}

async function exportarFolha() {
  const mesInput = document.getElementById('input-mes-competencia');
  const mes = mesInput && mesInput.value ? mesInput.value : '2026-11';
  const titleEl = document.getElementById('fiscal-preview-title');
  const el = document.getElementById('afd-preview-container');
  if (titleEl) titleEl.textContent = `Exportação de Folha de Pagamento / eSocial (${mes})`;

  try {
    const res = await fetchAutenticado(`/api/export/folha/${mes}`);
    const data = await res.json();
    if (!res.ok) {
      if (el) el.textContent = data.detail || 'Erro ao exportar folha.';
      return;
    }
    if (el) el.textContent = JSON.stringify(data, null, 2);
  } catch (e) {
    if (el) el.textContent = 'Erro ao exportar folha: ' + e.message;
  }
}


// ==========================================
// Modal de Justificativa Obrigatória de Atraso (TASK-049)
// ==========================================
function abrirModalJustificativaAtraso() {
  const modal = document.getElementById('modal-justificativa-atraso');
  const modalInput = document.getElementById('modal-input-justificativa-atraso');
  const inputJust = document.getElementById('ponto-justificativa-input');
  const modalErro = document.getElementById('modal-justificativa-erro');
  if (modalErro) modalErro.classList.add('hidden');
  if (inputJust && inputJust.value && modalInput) {
    modalInput.value = inputJust.value;
  }
  if (modal) modal.classList.remove('hidden');
  if (modalInput) modalInput.focus();
}

function fecharModalJustificativaAtraso() {
  const modal = document.getElementById('modal-justificativa-atraso');
  if (modal) modal.classList.add('hidden');
}

function confirmarJustificativaAtraso() {
  const modalInput = document.getElementById('modal-input-justificativa-atraso');
  const modalErro = document.getElementById('modal-justificativa-erro');
  const inputJust = document.getElementById('ponto-justificativa-input');

  const texto = modalInput ? modalInput.value.trim() : "";
  if (!texto) {
    if (modalErro) {
      modalErro.textContent = "marcação de ponto em atraso. Por favor justifique para que seu gestor faça avaliação posterior";
      modalErro.classList.remove('hidden');
    }
    if (modalInput) modalInput.focus();
    return;
  }

  if (modalErro) modalErro.classList.add('hidden');
  if (inputJust) inputJust.value = texto;
  fecharModalJustificativaAtraso();
  executarBatidaPonto();
}
