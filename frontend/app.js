// Tangerino Core - Client Script (Refatoração UI/UX: Mondays & Taste-Skill Inspired)

let estado = {
  token: null,
  usuarioLogado: null,
  colaboradores: [],
  colaboradorAtual: null,
  coletorSelecionado: '02',
  gps: {
    lat: -23.561414,
    lng: -46.655881,
    precisao: 10.0,
    dentroSede: true
  },
  fotoBase64: null,
  modoOffline: false,
  webcamStream: null,
  mesCompetencia: '2026-11'
};

// ==========================================
// Inicialização e Ciclo de Vida
// ==========================================
let rateLimitInterval = null;

document.addEventListener('DOMContentLoaded', async () => {
  iniciarRelogio();
  // Inicialmente exibe a tela de login segura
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

// Alternar visibilidade de senha (ícone de olho)
function alternarVisibilidadeSenha() {
  const senhaInput = document.getElementById('login-senha');
  const btnIcone = document.querySelector('#btn-ver-senha i');
  if (!senhaInput) return;

  if (senhaInput.type === 'password') {
    senhaInput.type = 'text';
    if (btnIcone) btnIcone.className = 'fa-regular fa-eye-slash text-sm text-brand-500';
  } else {
    senhaInput.type = 'password';
    if (btnIcone) btnIcone.className = 'fa-regular fa-eye text-sm text-slate-400';
  }
}

// Preenchimento Rápido para Apresentação do MVP (Showcase Pitch)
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

  // Destaque visual suave no botão de login
  const btn = document.getElementById('login-btn-submit');
  if (btn) btn.focus();
}

// Submissão do Formulário de Login Seguro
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

  // Limpar alerta anterior
  if (alertaEl) alertaEl.classList.add('hidden');

  // Estado de carregamento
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
      // Rate Limit excedido (OWASP ASVS anti-brute-force)
      const retryAfterHeader = res.headers.get('Retry-After');
      let segundos = retryAfterHeader ? parseInt(retryAfterHeader) : 60;
      iniciarCronometroRateLimit(segundos);
      return;
    }

    if (!res.ok) {
      // Falha 401: Mensagem genérica anti-enumeração
      if (alertaEl && alertaMsg) {
        alertaEl.className = "p-3.5 rounded-2xl text-xs font-semibold border bg-rose-50 text-rose-800 border-rose-200/80 flex items-center space-x-2.5";
        alertaIcone.className = "fa-solid fa-triangle-exclamation text-rose-500 text-sm shrink-0";
        alertaMsg.textContent = data.detail || "Credenciais inválidas: e-mail ou senha incorretos.";
        alertaEl.classList.remove('hidden');
      }
      return;
    }

    // Sucesso: Grava token em memória e inicializa sessão
    estado.token = data.access_token;
    estado.usuarioLogado = data.usuario;

    exibirWorkspace();
    atualizarInterfaceUsuario();
    await carregarColaboradores();
    await carregarHistoricoMarcacoes();

    // Redirecionamento por papel RBAC
    if (estado.usuarioLogado.role === 'gestor') {
      trocarAba('dashboard');
    } else if (estado.usuarioLogado.role === 'colaborador') {
      trocarAba('registro');
    } else {
      trocarAba('dashboard');
    }

    // Verificação de Consentimento LGPD
    const modalLgpd = document.getElementById('modal-lgpd');
    const badgeLgpd = document.getElementById('badge-lgpd-sidebar');
    if (!estado.usuarioLogado.termo_lgpd_aceito) {
      if (modalLgpd) modalLgpd.classList.remove('hidden');
      if (badgeLgpd) {
        badgeLgpd.className = "bg-rose-50 text-rose-600 font-bold px-2 py-0.5 rounded-md text-[10px] border border-rose-200";
        badgeLgpd.textContent = "Pendente";
      }
    } else {
      if (modalLgpd) modalLgpd.classList.add('hidden');
      if (badgeLgpd) {
        badgeLgpd.className = "bg-emerald-50 text-emerald-600 font-bold px-2 py-0.5 rounded-md text-[10px] border border-emerald-200";
        badgeLgpd.textContent = "OK";
      }
    }

  } catch (err) {
    if (alertaEl && alertaMsg) {
      alertaEl.className = "p-3.5 rounded-2xl text-xs font-semibold border bg-rose-50 text-rose-800 border-rose-200/80 flex items-center space-x-2.5";
      alertaMsg.textContent = "Falha de conexão com o servidor. Tente novamente.";
      alertaEl.classList.remove('hidden');
    }
  } finally {
    if (!rateLimitInterval) {
      btnSubmit.disabled = false;
      btnTexto.textContent = "Acessar Sistema";
      btnIcone.className = "fa-solid fa-arrow-right text-xs";
    }
  }
}

// Cronômetro Regressivo de Rate Limiting
function iniciarCronometroRateLimit(segundos) {
  const alertaEl = document.getElementById('login-alerta');
  const alertaMsg = document.getElementById('login-alerta-msg');
  const alertaIcone = document.getElementById('login-alerta-icone');
  const btnSubmit = document.getElementById('login-btn-submit');
  const btnTexto = document.getElementById('login-btn-texto');

  if (rateLimitInterval) clearInterval(rateLimitInterval);

  btnSubmit.disabled = true;
  btnTexto.textContent = "Acesso Bloqueado";

  alertaEl.className = "p-3.5 rounded-2xl text-xs font-semibold border bg-amber-50 text-amber-900 border-amber-200/80 flex items-center space-x-2.5 animate-pulse";
  alertaIcone.className = "fa-solid fa-clock-rotate-left text-amber-600 text-sm shrink-0";
  alertaEl.classList.remove('hidden');

  let restante = segundos;
  function updateText() {
    alertaMsg.innerHTML = `Muitas tentativas incorretas. Tente novamente em <strong class="font-mono text-amber-950 font-extrabold">${restante}s</strong>.`;
  }
  updateText();

  rateLimitInterval = setInterval(() => {
    restante--;
    if (restante <= 0) {
      clearInterval(rateLimitInterval);
      rateLimitInterval = null;
      alertaEl.classList.add('hidden');
      btnSubmit.disabled = false;
      btnTexto.textContent = "Acessar Sistema";
    } else {
      updateText();
    }
  }, 1000);
}

// Logout Seguro (Limpeza de Sessão e Cookies HttpOnly)
async function efetuarLogout() {
  try {
    await fetch('/api/auth/logout', { method: 'POST' });
  } catch (e) {
    console.warn('Erro ao notificar logout no servidor:', e);
  }

  // Limpar estado em memória
  estado.token = null;
  estado.usuarioLogado = null;
  estado.colaboradorAtual = null;

  // Limpar campos de login
  const senhaEl = document.getElementById('login-senha');
  if (senhaEl) senhaEl.value = '';

  const alertaEl = document.getElementById('login-alerta');
  if (alertaEl) alertaEl.classList.add('hidden');

  exibirTelaLogin();
}

// Helper de Fetch autenticado com Bearer Token
async function fetchAutenticado(url, options = {}) {
  options.headers = options.headers || {};
  if (estado.token) {
    options.headers['Authorization'] = `Bearer ${estado.token}`;
  }
  const res = await fetch(url, options);
  if (res.status === 401) {
    console.warn('Sessão expirada ou não autenticada.');
    if (estado.token) {
      efetuarLogout();
    }
  }
  return res;
}

// Relógio em tempo real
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
// Autenticação & Troca Rápida de Perfil (RBAC)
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

    // Verificação LGPD
    const modalLgpd = document.getElementById('modal-lgpd');
    const badgeLgpd = document.getElementById('badge-lgpd-sidebar');
    if (!estado.usuarioLogado.termo_lgpd_aceito) {
      if (modalLgpd) modalLgpd.classList.remove('hidden');
      if (badgeLgpd) {
        badgeLgpd.className = "bg-rose-50 text-rose-600 font-bold px-2 py-0.5 rounded-md text-[10px] border border-rose-200";
        badgeLgpd.textContent = "Pendente";
      }
    } else {
      if (modalLgpd) modalLgpd.classList.add('hidden');
      if (badgeLgpd) {
        badgeLgpd.className = "bg-emerald-50 text-emerald-600 font-bold px-2 py-0.5 rounded-md text-[10px] border border-emerald-200";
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
    saudacaoEl.innerHTML = `Olá, <span class="text-brand-500">${nome.split(' ')[0]}!</span>`;
  }

  // 1. Controle Dinâmico do Menu Lateral por Role (Feature 007 - RBAC / Sólides)
  const navFolhaPonto = document.getElementById('nav-folha-ponto');
  const navTratamento = document.getElementById('nav-tratamento');
  const navFechamento = document.getElementById('nav-fechamento');
  const navAjustes = document.getElementById('nav-ajustes');
  const secaoSetores = document.getElementById('secao-setores-escalas');

  if (u.role === 'colaborador') {
    // Menu exclusivo do Colaborador: Dashboard, Bater Ponto e Folha de Ponto
    if (navFolhaPonto) navFolhaPonto.classList.remove('hidden');
    if (navTratamento) navTratamento.classList.add('hidden');
    if (navFechamento) navFechamento.classList.add('hidden');
    if (navAjustes) navAjustes.classList.add('hidden');
    if (secaoSetores) secaoSetores.classList.add('hidden');
  } else {
    // Menu executivo do Gestor e Administrador: Completo
    if (navFolhaPonto) navFolhaPonto.classList.add('hidden');
    if (navTratamento) navTratamento.classList.remove('hidden');
    if (navFechamento) navFechamento.classList.remove('hidden');
    if (navAjustes) navAjustes.classList.remove('hidden');
    if (secaoSetores) secaoSetores.classList.remove('hidden');
  }

  // Alternância entre Visão de Gestor e Colaborador no Dashboard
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

  // Sidebar profile card
  const nameEl = document.getElementById('user-display-name');
  const roleEl = document.getElementById('user-display-role');
  const initialsEl = document.getElementById('user-avatar-initials');

  if (nameEl) nameEl.textContent = nome;
  if (roleEl) roleEl.textContent = u.role.toUpperCase();
  if (initialsEl) {
    const parts = nome.split(' ');
    initialsEl.textContent = parts.length > 1 ? `${parts[0][0]}${parts[1][0]}` : parts[0].slice(0, 2).toUpperCase();
  }

  // Permissões de tela
  const btnExportAfd = document.getElementById('card-afd-fiscal');
  if (btnExportAfd) {
    if (u.role === 'admin') {
      btnExportAfd.classList.remove('hidden');
    } else {
      btnExportAfd.classList.add('hidden');
    }
  }

  // Preencher campo de login e vincular colaborador atual na tela minimalista
  const regLoginEl = document.getElementById('registro-login-usuario');
  if (regLoginEl) {
    regLoginEl.value = u.email || '';
  }
}

// Aceite LGPD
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
        badgeLgpd.className = "bg-emerald-50 text-emerald-600 font-bold px-2 py-0.5 rounded-md text-[10px] border border-emerald-200";
        badgeLgpd.textContent = "OK";
      }
      alert('Termo de Consentimento LGPD aceito e auditado!');
    }
  } catch (err) {
    alert('Erro ao registrar consentimento: ' + err.message);
  }
}

// Troca de Abas com Proteção de Role (RBAC)
function trocarAba(abaId) {
  const u = estado.usuarioLogado;

  // Proteção de Navegação: Colaborador não pode acessar Tratamento ou Ajustes de terceiros
  if (u && u.role === 'colaborador' && (abaId === 'tratamento' || abaId === 'ajustes' || abaId === 'fechamento')) {
    if (abaId !== 'folha-ponto') {
      abaId = 'dashboard';
    }
  }

  // Mapeamento: 'folha-ponto' ativa a tela de fechamento/espelho individual
  const idAbaReal = (abaId === 'folha-ponto') ? 'fechamento' : abaId;

  // Esconder todas as abas
  document.querySelectorAll('.tab-pane').forEach(el => el.classList.add('hidden'));
  
  // Resetar classes do menu
  document.querySelectorAll('.nav-item').forEach(btn => {
    btn.className = 'nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-2xl text-xs font-semibold text-slate-500 hover:text-slate-900 hover:bg-slate-50 transition';
  });

  // Ativar aba solicitada no canvas
  const elAba = document.getElementById(`aba-${idAbaReal}`);
  if (elAba) elAba.classList.remove('hidden');

  // Destacar o botão de navegação ativo
  const btnAtivo = document.getElementById(`nav-${abaId}`);
  if (btnAtivo) {
    btnAtivo.className = 'nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-2xl text-xs font-semibold text-white bg-brand-500 shadow-md shadow-brand-500/25 transition';
  }

  if (idAbaReal === 'dashboard') {
    if (u && (u.role === 'gestor' || u.role === 'admin')) {
      carregarDashboardGestor();
    } else {
      carregarDashboard();
    }
  } else if (idAbaReal === 'registro') {
    atualizarStatusJornadaColaborador();
  } else if (idAbaReal === 'tratamento') {
    carregarTratamento();
    carregarAjustes();
    carregarHistoricoMarcacoes();
  } else if (idAbaReal === 'fechamento') {
    carregarEspelhoFechamento();
    if (u && u.role === 'admin') {
      carregarPreviaAFD();
    }
  }
}

// ==========================================
// Carregar Dados e Colaboradores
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
      // Se for colaborador comum, seleciona ele mesmo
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
    const id = parseInt(sel.value);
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
// Dashboard do Gestor (Estritamente 3 Blocos Obrigatórios)
// 1. Pendências para Aprovação
// 2. Resumo de Banco de Horas (Positivo, Negativo, Normal/Zerado)
// 3. Escala do Colaborador (Status estritamente 'Ok' ou 'Pendente')
// ==========================================
async function carregarDashboardGestor() {
  try {
    const res = await fetchAutenticado('/api/gestor/dashboard-summary');
    if (!res.ok) {
      console.warn('Não foi possível obter resumo do gestor:', res.status);
      return;
    }
    const data = await res.json();

    // 1. Bloco 1: Pendências para Aprovação
    const qtdEl = document.getElementById('gestor-qtd-pendencias');
    const tbodyPend = document.getElementById('gestor-pendencias-tbody');
    if (qtdEl) {
      const total = data.pendencias.length;
      qtdEl.textContent = `${total} ${total === 1 ? 'pendente' : 'pendentes'}`;
      qtdEl.className = total > 0 
        ? "px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-100 text-amber-800 border border-amber-200/60"
        : "px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-slate-100 text-slate-600 border border-slate-200";
    }

    if (tbodyPend) {
      tbodyPend.innerHTML = '';
      if (data.pendencias.length === 0) {
        tbodyPend.innerHTML = `
          <tr>
            <td colspan="5" class="py-8 text-center text-slate-400">
              <i class="fa-solid fa-circle-check text-emerald-500 text-lg mb-1 block"></i>
              <span class="font-medium text-xs">Nenhuma pendência para aprovação no momento.</span>
            </td>
          </tr>
        `;
      } else {
        data.pendencias.forEach(p => {
          const tr = document.createElement('tr');
          tr.id = `linha-pendencia-${p.id}`;
          tr.className = 'hover:bg-slate-50/70 transition';
          tr.innerHTML = `
            <td class="py-3 px-6">
              <span class="font-bold text-slate-900 block">${p.colaborador_nome}</span>
              <span class="text-[11px] text-slate-400">${p.cargo || 'Equipe Direta'}</span>
            </td>
            <td class="py-3 px-4 font-mono text-slate-700">
              ${p.data_ajuste}
            </td>
            <td class="py-3 px-4">
              <span class="font-mono font-bold text-slate-800 bg-slate-100 px-2 py-0.5 rounded text-[11px] mr-1.5">${p.hora_ajuste}</span>
              <span class="text-[11px] font-medium text-slate-600">${p.tipo_label}</span>
            </td>
            <td class="py-3 px-6 text-slate-600 text-xs font-sans max-w-xs truncate" title="${p.justificativa}">
              ${p.justificativa}
            </td>
            <td class="py-3 px-6 text-right">
              <div class="inline-flex items-center space-x-2">
                <button onclick="decidirAjusteRapido(${p.id}, 'APROVADO')" class="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs shadow-2xs transition flex items-center space-x-1">
                  <i class="fa-solid fa-check text-[11px]"></i>
                  <span>Aprovar</span>
                </button>
                <button onclick="decidirAjusteRapido(${p.id}, 'REJEITADO')" class="px-3 py-1.5 rounded-xl bg-slate-100 hover:bg-rose-50 hover:text-rose-600 text-slate-600 font-bold text-xs border border-slate-200 transition flex items-center space-x-1">
                  <i class="fa-solid fa-xmark text-[11px]"></i>
                  <span>Rejeitar</span>
                </button>
              </div>
            </td>
          `;
          tbodyPend.appendChild(tr);
        });
      }
    }

    // 2. Bloco 2: Resumo de Banco de Horas (Positivo, Negativo, Normal/Zerado)
    const banco = data.banco_horas;
    
    // Positivo
    const posList = document.getElementById('banco-positivo-lista');
    const posCount = document.getElementById('banco-positivo-count');
    if (posCount) posCount.textContent = `${banco.positivo.length} colaboradores`;
    if (posList) {
      posList.innerHTML = banco.positivo.length > 0 
        ? banco.positivo.map(c => `
          <div class="flex items-center justify-between py-1 px-2 rounded-lg bg-white/70 border border-emerald-100">
            <span class="font-medium text-slate-800">${c.nome}</span>
            <span class="font-mono font-bold text-emerald-700">${c.saldo_formatado}</span>
          </div>
        `).join('')
        : `<span class="text-[11px] text-slate-400 italic block py-1">Nenhum colaborador com saldo positivo</span>`;
    }

    // Negativo
    const negList = document.getElementById('banco-negativo-lista');
    const negCount = document.getElementById('banco-negativo-count');
    if (negCount) negCount.textContent = `${banco.negativo.length} colaboradores`;
    if (negList) {
      negList.innerHTML = banco.negativo.length > 0 
        ? banco.negativo.map(c => `
          <div class="flex items-center justify-between py-1 px-2 rounded-lg bg-white/70 border border-rose-100">
            <span class="font-medium text-slate-800">${c.nome}</span>
            <span class="font-mono font-bold text-rose-600">${c.saldo_formatado}</span>
          </div>
        `).join('')
        : `<span class="text-[11px] text-slate-400 italic block py-1">Nenhum colaborador com saldo devedor</span>`;
    }

    // Normal / Zerado
    const normList = document.getElementById('banco-normal-lista');
    const normCount = document.getElementById('banco-normal-count');
    if (normCount) normCount.textContent = `${banco.normal.length} colaboradores`;
    if (normList) {
      normList.innerHTML = banco.normal.length > 0 
        ? banco.normal.map(c => `
          <div class="flex items-center justify-between py-1 px-2 rounded-lg bg-white/70 border border-slate-200/60">
            <span class="font-medium text-slate-800">${c.nome}</span>
            <span class="font-mono font-bold text-slate-600">${c.saldo_formatado}</span>
          </div>
        `).join('')
        : `<span class="text-[11px] text-slate-400 italic block py-1">Nenhum colaborador com saldo zerado</span>`;
    }

    // 3. Bloco 3: Escala do Colaborador (Status estritamente 'Ok' ou 'Pendente')
    const tbodyEscala = document.getElementById('gestor-escala-tbody');
    if (tbodyEscala) {
      tbodyEscala.innerHTML = '';
      data.escala_equipe.forEach(e => {
        const badge = e.status === 'Ok'
          ? `<span class="px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">Ok</span>`
          : `<span class="px-2.5 py-1 rounded-full text-xs font-bold bg-amber-100 text-amber-800 border border-amber-200">Pendente</span>`;

        const tr = document.createElement('tr');
        tr.className = 'hover:bg-slate-50/70 transition';
        tr.innerHTML = `
          <td class="py-3 px-4">
            <span class="font-bold text-slate-900 block">${e.nome}</span>
            <span class="text-[11px] text-slate-400">${e.cargo}</span>
          </td>
          <td class="py-3 px-3 text-slate-600 font-medium">${e.escala}</td>
          <td class="py-3 px-3 font-mono text-slate-700">${e.horario_previsto}</td>
          <td class="py-3 px-4 text-center">${badge}</td>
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
      alert('Não foi possível processar a ação: ' + (data.detail || 'Erro desconhecido'));
      return;
    }

    // Feedback visual imediato na linha com animação suave
    const linha = document.getElementById(`linha-pendencia-${ajusteId}`);
    if (linha) {
      linha.style.opacity = '0';
      linha.style.transform = 'translateX(20px)';
      linha.style.transition = 'all 0.3s ease';
      setTimeout(async () => {
        await carregarDashboardGestor();
      }, 300);
    } else {
      await carregarDashboardGestor();
    }
  } catch (err) {
    console.error('Erro ao responder ajuste:', err);
  }
}

// Dashboard: Apuração resumida da semana
async function carregarDashboard() {
  const colabId = estado.colaboradorAtual ? estado.colaboradorAtual.id : 1;
  const mes = estado.mesCompetencia;

  try {
    const res = await fetchAutenticado(`/api/tratamento/${colabId}/${mes}`);
    const data = await res.json();
    if (!res.ok) return;

    // Atualizar metric chips
    const chipHoras = document.getElementById('chip-horas-trabalhadas');
    const chipBanco = document.getElementById('chip-saldo-banco');

    if (chipHoras) chipHoras.textContent = `${data.totais.trabalhado_formatado} apuradas`;
    if (chipBanco) chipBanco.textContent = `${data.totais.saldo_banco_formatado} Banco`;

    // Atualizar tabela da semana no dashboard
    const tbody = document.getElementById('tabela-dashboard-body');
    if (!tbody) return;
    tbody.innerHTML = '';

    const ultimosDias = data.dias.slice(-4); // Últimos 4 dias
    ultimosDias.forEach(d => {
      const batidasHtml = d.batidas.length > 0
        ? d.batidas.map(b => `<span class="bg-slate-100 px-2 py-0.5 rounded font-mono font-bold mr-1 text-slate-800">${b}</span>`).join('')
        : `<span class="text-slate-400 italic">Sem registros</span>`;

      let badgeStatus = `<span class="px-2.5 py-1 rounded-full text-[10px] font-bold bg-slate-100 text-slate-700">Folga / Intervalo</span>`;
      if (d.eh_falta) {
        badgeStatus = `<span class="px-2.5 py-1 rounded-full text-[10px] font-bold bg-rose-100 text-rose-800">Falta</span>`;
      } else if (d.tem_atestado) {
        badgeStatus = `<span class="px-2.5 py-1 rounded-full text-[10px] font-bold bg-purple-100 text-purple-800">Atestado Médico</span>`;
      } else if (d.horas_extras_50_minutos > 0) {
        badgeStatus = `<span class="px-2.5 py-1 rounded-full text-[10px] font-bold bg-blue-100 text-blue-800">Hora Extra 50%</span>`;
      } else if (d.total_trabalhado_minutos > 0) {
        badgeStatus = `<span class="px-2.5 py-1 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800">Regular (Art. 58)</span>`;
      }

      const tr = document.createElement('tr');
      tr.className = 'hover:bg-slate-50/70 transition';
      tr.innerHTML = `
        <td class="py-3.5 px-6 font-bold text-slate-800 flex items-center space-x-2.5">
          <i class="fa-regular fa-clock text-slate-400"></i>
          <span>${d.data}</span>
        </td>
        <td class="py-3.5 px-4 text-slate-600">${batidasHtml}</td>
        <td class="py-3.5 px-4 font-medium text-slate-700">${data.colaborador.nome}</td>
        <td class="py-3.5 px-4 text-center">${badgeStatus}</td>
        <td class="py-3.5 px-6 text-right font-bold ${d.saldo_banco_minutos >= 0 ? 'text-brand-500' : 'text-rose-600'} font-mono">
          ${formatarMinutos(d.saldo_banco_minutos)}
        </td>
      `;
      tbody.appendChild(tr);
    });

  } catch (err) {
    console.error('Erro ao carregar dashboard:', err);
  }
}

// ==========================================
// BATER PONTO (COLETA PORTARIA 671)
// ==========================================
function selecionarColetor(tipo, btn) {
  estado.coletorSelecionado = tipo;
  document.querySelectorAll('.btn-coletor').forEach(b => {
    b.className = 'btn-coletor border-2 border-slate-200 rounded-xl p-2.5 text-center hover:border-brand-500 transition flex flex-col items-center';
    b.querySelector('i').className = b.querySelector('i').className.replace('text-brand-500', 'text-slate-600');
    b.querySelector('span').className = 'text-xs font-medium';
  });

  btn.className = 'btn-coletor border-2 border-brand-500 bg-brand-50 rounded-xl p-2.5 text-center text-brand-500 transition flex flex-col items-center';
  btn.querySelector('i').className = btn.querySelector('i').className.replace('text-slate-600', 'text-brand-500');
  btn.querySelector('span').className = 'text-xs font-bold';
}

function obterLocalizacaoReal() {
  if (navigator.geolocation) {
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        estado.gps.lat = pos.coords.latitude;
        estado.gps.lng = pos.coords.longitude;
        estado.gps.precisao = pos.coords.accuracy;
        document.getElementById('gps-lat').textContent = pos.coords.latitude.toFixed(6);
        document.getElementById('gps-lng').textContent = pos.coords.longitude.toFixed(6);
        
        const badge = document.getElementById('gps-status-badge');
        badge.className = 'flex items-center text-xs text-blue-700 bg-blue-50 border border-blue-200 rounded-lg p-2';
        badge.innerHTML = `<i class="fa-solid fa-satellite-dish mr-2"></i><span>GPS Real Detectado (±${Math.round(pos.coords.accuracy)}m)</span>`;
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
    badge.className = 'flex items-center text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg p-2';
    badge.innerHTML = `<i class="fa-solid fa-circle-check mr-2"></i><span>Dentro da sede (Sede Av. Paulista - Raio 200m)</span>`;
  } else {
    estado.gps.lat = -23.600000;
    estado.gps.lng = -46.700000;
    estado.gps.dentroSede = false;
    badge.className = 'flex items-center text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg p-2';
    badge.innerHTML = `<i class="fa-solid fa-house-laptop mr-2"></i><span>Home Office / Ponto Externo (~6.5km da sede)</span>`;
  }
  document.getElementById('gps-lat').textContent = estado.gps.lat.toFixed(6);
  document.getElementById('gps-lng').textContent = estado.gps.lng.toFixed(6);
}

function capturarFotoSimulada() {
  const canvas = document.createElement('canvas');
  canvas.width = 150;
  canvas.height = 150;
  const ctx = canvas.getContext('2d');
  
  const grad = ctx.createLinearGradient(0, 0, 150, 150);
  grad.addColorStop(0, '#2563eb');
  grad.addColorStop(1, '#1e293b');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 150, 150);

  ctx.fillStyle = '#ffffff';
  ctx.beginPath();
  ctx.arc(75, 55, 30, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.ellipse(75, 125, 45, 35, 0, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = '#93c5fd';
  ctx.font = 'bold 12px sans-serif';
  ctx.fillText('FACIAL 98.4%', 35, 140);

  estado.fotoBase64 = canvas.toDataURL('image/jpeg', 0.8);
  document.getElementById('foto-placeholder-icon').classList.add('hidden');
  const img = document.getElementById('foto-preview-img');
  img.src = estado.fotoBase64;
  img.classList.remove('hidden');
}

async function ativarCameraReal() {
  const video = document.getElementById('webcam-video');
  const canvas = document.getElementById('webcam-canvas');
  try {
    estado.webcamStream = await navigator.mediaDevices.getUserMedia({ video: true });
    video.srcObject = estado.webcamStream;
    video.classList.remove('hidden');

    setTimeout(() => {
      canvas.width = video.videoWidth || 300;
      canvas.height = video.videoHeight || 200;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(video, 0, 0);
      estado.fotoBase64 = canvas.toDataURL('image/jpeg', 0.8);

      document.getElementById('foto-placeholder-icon').classList.add('hidden');
      const img = document.getElementById('foto-preview-img');
      img.src = estado.fotoBase64;
      img.classList.remove('hidden');

      if (estado.webcamStream) {
        estado.webcamStream.getTracks().forEach(t => t.stop());
      }
      video.classList.add('hidden');
    }, 1500);
  } catch (e) {
    alert('Acesso à câmera não disponível: ' + e.message + '. Ativando simulação biométrica.');
    capturarFotoSimulada();
  }
}

// ==========================================
// MONITOR DE JORNADA: 4 BATIDAS E TOLERÂNCIA DE 5 MINUTOS (FEATURE 004)
// ==========================================
async function atualizarStatusJornadaColaborador() {
  if (!estado.colaboradorAtual) return;
  const colabId = estado.colaboradorAtual.id;

  try {
    const res = await fetchAutenticado(`/api/ponto/status-dia/${colabId}`);
    if (!res.ok) return;
    const data = await res.json();

    // 1. Atualizar Badge de Progresso (X/4 batidas)
    const progressoBadge = document.getElementById('ponto-progresso-badge');
    if (progressoBadge) {
      progressoBadge.textContent = `${data.batidas_realizadas}/4 batidas`;
      if (data.limite_atingido) {
        progressoBadge.className = "font-mono font-bold text-[11px] bg-emerald-100 text-emerald-800 px-2.5 py-0.5 rounded-full border border-emerald-200";
      } else {
        progressoBadge.className = "font-mono font-bold text-[11px] bg-blue-100 text-brand-700 px-2.5 py-0.5 rounded-full border border-blue-200";
      }
    }

    // 2. Atualizar Chips Visuais das 4 Etapas
    const etapas = [
      { id: 1, nome: "Entrada", padrao: "08:00" },
      { id: 2, nome: "Intervalo", padrao: "12:00" },
      { id: 3, nome: "Retorno", padrao: "13:00" },
      { id: 4, nome: "Saída", padrao: "17:00" }
    ];

    etapas.forEach(et => {
      const chip = document.getElementById(`etapa-chip-${et.id}`);
      const horaEl = document.getElementById(`etapa-hora-${et.id}`);
      const statusEl = document.getElementById(`etapa-status-${et.id}`);
      if (!chip || !horaEl || !statusEl) return;

      const realizada = data.historico && data.historico[et.id - 1];
      if (realizada) {
        // Etapa Concluída
        chip.className = "p-2 rounded-xl border border-emerald-200 bg-emerald-50/70 text-emerald-900 transition";
        horaEl.textContent = realizada.hora;
        horaEl.className = "font-mono font-extrabold text-xs text-emerald-700";
        statusEl.textContent = "✓ Feito";
        statusEl.className = "text-[9px] block text-emerald-600 font-bold mt-0.5";
      } else if (data.proxima_etapa && data.proxima_etapa.ordem === et.id) {
        // Próxima Etapa em Espera
        chip.className = "p-2 rounded-xl border-2 border-brand-500 bg-brand-50/50 shadow-xs transition";
        horaEl.textContent = data.proxima_etapa.horario_previsto;
        horaEl.className = "font-mono font-extrabold text-xs text-brand-600";
        statusEl.textContent = "● Próxima";
        statusEl.className = "text-[9px] block text-brand-600 font-bold mt-0.5";
      } else {
        // Etapa Futura / Pendente
        chip.className = "p-2 rounded-xl border border-slate-200 bg-white text-slate-400 transition";
        statusEl.textContent = "Pendente";
        statusEl.className = "text-[9px] block text-slate-400 mt-0.5";
      }
    });

    // 3. Controle do Card de Justificativa e do Botão de Registro
    const cardJust = document.getElementById('card-justificativa-divergencia');
    const inputJust = document.getElementById('ponto-justificativa-input');
    const btnRegistro = document.getElementById('btn-registrar-ponto');
    const descJust = document.getElementById('justificativa-alerta-desc');

    if (data.limite_atingido) {
      // Limite atingido: Bloqueio estrito da 5ª batida
      if (cardJust) cardJust.classList.add('hidden');
      if (btnRegistro) {
        btnRegistro.disabled = true;
        btnRegistro.className = "w-full bg-slate-200 text-slate-500 font-extrabold py-3.5 px-4 rounded-xl cursor-not-allowed flex items-center justify-center space-x-2 text-sm";
        btnRegistro.innerHTML = `<i class="fa-solid fa-circle-check text-lg"></i><span>JORNADA DIÁRIA CONCLUÍDA (4/4)</span>`;
      }
    } else {
      // Menos de 4 batidas: verificar se a próxima exige justificativa (> 5 min de desvio)
      const exigeJust = data.proxima_etapa && data.proxima_etapa.exige_justificativa;
      if (exigeJust) {
        if (cardJust) cardJust.classList.remove('hidden');
        if (descJust) {
          descJust.innerHTML = `Horário atual diverge do contratual previsto (<strong>${data.proxima_etapa.horario_previsto}</strong> para <em>${data.proxima_etapa.nome}</em>). Desvio de <strong>${data.proxima_etapa.desvio_minutos} min</strong>. Justificativa obrigatória.`;
        }
        if (btnRegistro) {
          btnRegistro.disabled = false;
          btnRegistro.className = "w-full bg-amber-500 hover:bg-amber-600 text-white font-extrabold py-3.5 px-4 rounded-xl shadow-md shadow-amber-500/25 transition transform active:scale-[0.99] flex items-center justify-center space-x-2 text-sm";
          btnRegistro.innerHTML = `<i class="fa-solid fa-triangle-exclamation text-lg"></i><span>REGISTRAR COM JUSTIFICATIVA</span>`;
        }
      } else {
        if (cardJust) cardJust.classList.add('hidden');
        if (btnRegistro) {
          btnRegistro.disabled = false;
          btnRegistro.className = "w-full bg-brand-500 hover:bg-brand-600 text-white font-extrabold py-3.5 px-4 rounded-xl shadow-md shadow-brand-500/25 transition transform active:scale-[0.99] flex items-center justify-center space-x-2 text-sm";
          btnRegistro.innerHTML = `<i class="fa-solid fa-fingerprint text-lg"></i><span>BATER PONTO AGORA</span>`;
        }
      }
    }

  } catch (err) {
    console.warn('Erro ao atualizar status de jornada:', err);
  }
}

// BATER PONTO (POST /api/ponto/registrar)
async function executarBatidaPonto() {
  const btn = document.getElementById('btn-registrar-ponto');
  const cardJust = document.getElementById('card-justificativa-divergencia');
  const inputJust = document.getElementById('ponto-justificativa-input');
  const inputSenha = document.getElementById('registro-senha-usuario');
  const feedbackEl = document.getElementById('registro-feedback');

  if (feedbackEl) {
    feedbackEl.className = 'hidden';
    feedbackEl.innerHTML = '';
  }

  // 1. Validação de Senha Obrigatória para Confirmação de Presença
  const senhaDigitada = inputSenha ? inputSenha.value : "";
  if (!senhaDigitada) {
    if (feedbackEl) {
      feedbackEl.className = 'text-xs rounded-xl p-3 font-semibold text-rose-700 bg-rose-50 border border-rose-200 text-center block';
      feedbackEl.innerHTML = '<i class="fa-solid fa-circle-exclamation mr-1.5"></i>Informe sua senha para confirmar a presença.';
    }
    if (inputSenha) inputSenha.focus();
    return;
  }

  // 2. Validação de Justificativa se divergência > 5 min
  let justificativaTexto = null;
  if (cardJust && !cardJust.classList.contains('hidden')) {
    justificativaTexto = inputJust ? inputJust.value.trim() : "";
    if (!justificativaTexto || justificativaTexto.length < 3) {
      if (feedbackEl) {
        feedbackEl.className = 'text-xs rounded-xl p-3 font-semibold text-amber-800 bg-amber-50 border border-amber-300 text-center block';
        feedbackEl.innerHTML = '<i class="fa-solid fa-triangle-exclamation mr-1.5"></i>Justificativa obrigatória para batidas fora da tolerância (> 5 min).';
      }
      if (inputJust) inputJust.focus();
      return;
    }
  }

  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin text-base mr-2"></i><span>Registrando...</span>`;
  }

  try {
    const payload = {
      colaborador_id: estado.usuarioLogado ? estado.usuarioLogado.colaborador_id : null,
      senha: senhaDigitada,
      tipo_coletor: estado.coletorSelecionado || '02',
      indicador_conexao: estado.modoOffline ? '1' : '0',
      latitude: estado.gps ? estado.gps.lat : null,
      longitude: estado.gps ? estado.gps.lng : null,
      precisao_gps: estado.gps ? estado.gps.precisao : 10.0,
      foto_base64: estado.fotoBase64 || null,
      justificativa: justificativaTexto
    };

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
      const horaGravada = (data.comprovante && data.comprovante.data_hora_marcacao) ? data.comprovante.data_hora_marcacao.slice(11, 19) : new Date().toLocaleTimeString();

      if (feedbackEl) {
        feedbackEl.className = 'text-xs rounded-xl p-3 font-semibold text-emerald-800 bg-emerald-50 border border-emerald-200 text-center block animate-in fade-in';
        feedbackEl.innerHTML = `<i class="fa-solid fa-circle-check text-emerald-600 mr-1.5"></i>Ponto registrado às <strong>${horaGravada}</strong>! <button type="button" onclick="abrirModalComprovante(estado.ultimoComprovante)" class="underline ml-2 font-bold text-emerald-900 hover:text-emerald-950 inline-flex items-center gap-1"><i class="fa-solid fa-receipt"></i> Ver Comprovante</button>`;
      }

      await carregarDashboard();
      await carregarHistoricoMarcacoes();
      await atualizarStatusJornadaColaborador();
    } else {
      if (feedbackEl) {
        feedbackEl.className = 'text-xs rounded-xl p-3 font-semibold text-rose-700 bg-rose-50 border border-rose-200 text-center block';
        feedbackEl.innerHTML = `<i class="fa-solid fa-circle-xmark text-rose-600 mr-1.5"></i>${data.detail || 'Falha ao registrar ponto'}`;
      }
      if (inputSenha) inputSenha.focus();
    }
  } catch (err) {
    if (feedbackEl) {
      feedbackEl.className = 'text-xs rounded-xl p-3 font-semibold text-rose-700 bg-rose-50 border border-rose-200 text-center block';
      feedbackEl.innerHTML = `<i class="fa-solid fa-triangle-exclamation mr-1.5"></i>Erro de conexão: ${err.message}`;
    }
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = `<i class="fa-solid fa-fingerprint text-base"></i><span>Registrar</span>`;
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
  const coletorTexto = comp.coletor ? `${comp.coletor} (${comp.modo || 'Online'})` : 'Web Browser (Online)';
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
    alert('Hash SHA-256 oficial copiado para a área de transferência!');
  }
}

async function carregarHistoricoMarcacoes() {
  try {
    const res = await fetchAutenticado('/api/marcacoes?limite=10');
    const marcacoes = await res.json();
    const tbody = document.getElementById('tabela-marcacoes-body');
    if (!tbody) return;
    tbody.innerHTML = '';

    if (!Array.isArray(marcacoes) || marcacoes.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-slate-400">Nenhum registro encontrado.</td></tr>`;
      return;
    }

    const coletores = { '01': 'Mobile', '02': 'Web', '03': 'Desktop', '04': 'REP Físico', '05': 'Totem' };

    marcacoes.forEach((m, idx) => {
      const horaFormat = m.data_hora_marcacao.replace('T', ' ').slice(0, 19);
      const coletorTxt = coletores[m.tipo_coletor] || 'Web';
      const modoBadge = m.alerta_auditoria
        ? `<span class="px-2 py-0.5 bg-rose-100 text-rose-800 rounded font-bold text-[10px]">${m.alerta_auditoria}</span>`
        : (m.indicador_conexao === '0'
          ? `<span class="px-2 py-0.5 bg-emerald-100 text-emerald-800 rounded font-semibold text-[10px]">Online</span>`
          : `<span class="px-2 py-0.5 bg-amber-100 text-amber-800 rounded font-semibold text-[10px]">Offline</span>`);

      const tr = document.createElement('tr');
      tr.className = 'hover:bg-slate-50 transition text-xs';
      tr.innerHTML = `
        <td class="py-2.5 font-bold text-slate-700">#${String(m.nsr).padStart(6, '0')}</td>
        <td class="py-2.5 font-medium text-slate-800">${m.colaborador_nome} <span class="text-slate-400 text-[10px]">(${m.cpf_mascarado})</span></td>
        <td class="py-2.5 text-slate-600">${horaFormat}</td>
        <td class="py-2.5 text-slate-600">${coletorTxt}</td>
        <td class="py-2.5">${modoBadge}</td>
        <td class="py-2.5 font-mono text-[10px] text-slate-500" title="${m.hash_sha256}">
          <span class="inline-flex items-center text-emerald-600 font-semibold">
            <i class="fa-solid fa-shield-check mr-1"></i>${m.hash_sha256.slice(0, 10)}...
          </span>
        </td>
        <td class="py-2.5 text-right">
          <button type="button" onclick='abrirModalComprovante(${JSON.stringify(m).replace(/'/g, "&#39;")})' class="text-xs text-brand-600 hover:text-brand-800 font-bold hover:underline inline-flex items-center gap-1">
            <i class="fa-solid fa-receipt"></i> Ver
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
async function carregarTratamento() {
  const colabId = document.getElementById('sel-trat-colaborador').value;
  const mes = document.getElementById('input-mes-competencia').value;

  try {
    const res = await fetchAutenticado(`/api/tratamento/${colabId}/${mes}`);
    const data = await res.json();

    if (!res.ok) {
      alert('Acesso negado ou erro ao apurar: ' + (data.detail || 'Falha na requisição'));
      return;
    }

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
    tbody.innerHTML = '';

    data.dias.forEach(d => {
      const batidasStr = d.batidas.length > 0
        ? d.batidas.map(b => `<span class="px-2 py-0.5 bg-slate-100 border border-slate-200 rounded text-slate-800 font-bold mr-1">${b}</span>`).join('')
        : `<span class="text-slate-400 italic">Sem registros</span>`;

      let badges = [];
      if (d.eh_falta) {
        badges.push(`<span class="px-2 py-0.5 bg-rose-100 text-rose-800 rounded font-bold text-[10px]">Falta Integral</span>`);
      }
      if (d.tem_atestado) {
        badges.push(`<span class="px-2 py-0.5 bg-purple-100 text-purple-800 rounded font-bold text-[10px]">Atestado Médico</span>`);
      }
      if (d.inconsistencias.length > 0 && !d.eh_falta && !d.tem_atestado) {
        d.inconsistencias.forEach(inc => {
          badges.push(`<span class="px-2 py-0.5 bg-amber-100 text-amber-800 rounded font-bold text-[10px]">${inc}</span>`);
        });
      }
      if (badges.length === 0 && d.total_trabalhado_minutos > 0) {
        badges.push(`<span class="px-2 py-0.5 bg-emerald-100 text-emerald-800 rounded font-medium text-[10px]">Regular (Art. 58 CLT)</span>`);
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
        <td class="py-2.5 font-bold text-slate-800">${d.data}</td>
        <td class="py-2.5">${batidasStr}</td>
        <td class="py-2.5 font-bold text-slate-800">${trabalhadoFmt}</td>
        <td class="py-2.5 text-slate-500">${previstoFmt}</td>
        <td class="py-2.5 text-emerald-600 font-semibold">${he50Fmt}</td>
        <td class="py-2.5 text-indigo-600 font-semibold">${noturnoFmt}</td>
        <td class="py-2.5 font-bold ${d.saldo_banco_minutos >= 0 ? 'text-brand-500' : 'text-rose-600'}">${bancoFmt}</td>
        <td class="py-2.5 flex flex-wrap gap-1">${badges.join(' ')}</td>
        <td class="py-2.5 text-right">
          ${podeAjustar ? `<button onclick="abrirModalAjusteParaData('${d.data}')" class="text-xs text-brand-500 hover:text-brand-600 font-bold">Ajustar</button>` : `<span class="text-slate-300">-</span>`}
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

// Modal de Ajuste com Bloqueio de Auto-Aprovação (EC-002)
function abrirModalAjuste() {
  const selTrat = document.getElementById('sel-trat-colaborador');
  const colabId = selTrat && selTrat.value ? parseInt(selTrat.value) : (estado.colaboradorAtual ? estado.colaboradorAtual.id : 1);
  const alertaAuto = document.getElementById('modal-alerta-autoaprovacao');

  if (estado.usuarioLogado && estado.usuarioLogado.role === 'gestor' && estado.usuarioLogado.colaborador_id === colabId) {
    alertaAuto.classList.remove('hidden');
  } else {
    alertaAuto.classList.add('hidden');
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
  const colabId = selTrat && selTrat.value ? parseInt(selTrat.value) : (estado.colaboradorAtual ? estado.colaboradorAtual.id : 1);
  const tipo = document.getElementById('modal-tipo-ajuste').value;
  const data = document.getElementById('modal-data').value;
  const hora = document.getElementById('modal-hora').value;
  const just = document.getElementById('modal-justificativa').value;
  const motivo = document.getElementById('modal-motivo-legal').value;

  if (!just) {
    alert('Por favor informe a justificativa obrigatória conforme Portaria 671.');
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
        justificativa: just,
        motivo_legal: motivo
      })
    });

    const dataRes = await res.json();
    if (res.ok) {
      fecharModalAjuste();
      await carregarTratamento();
      await carregarDashboard();
      alert('Ajuste registrado e auditado com sucesso!');
    } else {
      alert('Bloqueio de Governança: ' + (dataRes.detail || 'Operação não permitida.'));
    }
  } catch (e) {
    alert('Erro ao gravar ajuste: ' + e.message);
  }
}

// ==========================================
// ABA 3: FECHAMENTO & PORTARIA 671
// ==========================================
async function carregarEspelhoFechamento() {
  const u = estado.usuarioLogado;
  let colabId = 1;
  if (u && u.role === 'colaborador' && u.colaborador_id) {
    colabId = u.colaborador_id;
  } else {
    const selTrat = document.getElementById('sel-trat-colaborador');
    colabId = selTrat && selTrat.value ? parseInt(selTrat.value) : (u && u.colaborador_id ? u.colaborador_id : 1);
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
    document.getElementById('espelho-competencia').textContent = mes;

    const badge = document.getElementById('espelho-status-badge');
    const btnAssinar = document.getElementById('btn-assinar-espelho');
    const labelAssinatura = document.getElementById('label-assinatura-info');

    if (data.assinado) {
      badge.className = 'px-3 py-1 bg-emerald-100 text-emerald-800 text-xs font-bold rounded-full border border-emerald-300';
      badge.innerHTML = `<i class="fa-solid fa-certificate mr-1"></i>Assinado Digitalmente (${data.data_assinatura})`;
      btnAssinar.disabled = true;
      btnAssinar.className = 'bg-slate-200 text-slate-400 font-bold py-2.5 px-6 rounded-xl cursor-not-allowed text-xs';
      btnAssinar.innerHTML = `<i class="fa-solid fa-check-double mr-1"></i><span>ESPELHO ASSINADO</span>`;
      labelAssinatura.textContent = `Assinatura confirmada em ${data.data_assinatura}`;
    } else {
      badge.className = 'px-3 py-1 bg-amber-100 text-amber-800 text-xs font-bold rounded-full border border-amber-300';
      badge.innerHTML = `Pendente de Assinatura`;
      btnAssinar.disabled = false;
      btnAssinar.className = 'bg-emerald-600 hover:bg-emerald-700 text-white font-bold py-2.5 px-6 rounded-xl shadow-md transition flex items-center gap-2 text-xs';
      btnAssinar.innerHTML = `<i class="fa-solid fa-pen-nib mr-1"></i><span>ASSINAR DIGITALMENTE ESPELHO</span>`;
      labelAssinatura.textContent = 'Assinatura eletrônica com carimbo de tempo';
    }

    const tbody = document.getElementById('espelho-tabela-body');
    tbody.innerHTML = '';

    data.dias.forEach(d => {
      const e1 = d.batidas[0] || '-';
      const s1 = d.batidas[1] || '-';
      const e2 = d.batidas[2] || '-';
      const s2 = d.batidas[3] || '-';

      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td class="p-2 border font-bold text-slate-800">${d.data.slice(8, 10)}</td>
        <td class="p-2 border text-center">${e1}</td>
        <td class="p-2 border text-center">${s1}</td>
        <td class="p-2 border text-center">${e2}</td>
        <td class="p-2 border text-center">${s2}</td>
        <td class="p-2 border text-center font-bold">${formatarMinutos(d.total_trabalhado_minutos)}</td>
        <td class="p-2 border text-center text-emerald-600">${formatarMinutos(d.horas_extras_50_minutos)}</td>
        <td class="p-2 border text-center text-indigo-600">${formatarMinutos(d.adicional_noturno_minutos)}</td>
        <td class="p-2 border text-center text-rose-600">${formatarMinutos(d.atrasos_minutos)}</td>
        <td class="p-2 border text-[11px] text-slate-600">${d.inconsistencias.join(', ') || 'Normal'}</td>
      `;
      tbody.appendChild(tr);
    });

  } catch (e) {
    console.error('Erro ao carregar espelho:', e);
  }
}

async function executarAssinaturaEspelho() {
  const selTrat = document.getElementById('sel-trat-colaborador');
  const colabId = selTrat && selTrat.value ? parseInt(selTrat.value) : 1;
  const mes = document.getElementById('input-mes-competencia').value;

  try {
    const res = await fetchAutenticado('/api/espelho/assinar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ colaborador_id: colabId, mes_ano: mes })
    });

    const data = await res.json();
    if (res.ok) {
      alert('Espelho de ponto assinado com sucesso!');
      await carregarEspelhoFechamento();
    } else {
      alert('Erro ao assinar espelho: ' + (data.detail || 'Permissão negada'));
    }
  } catch (e) {
    alert('Erro ao assinar espelho: ' + e.message);
  }
}

async function baixarAFDOficial() {
  if (estado.usuarioLogado && estado.usuarioLogado.role !== 'admin') {
    alert('Acesso Restrito: O download do Arquivo Fonte de Dados (AFD) oficial para fiscalização é restrito ao perfil Administrador.');
    return;
  }
  window.open('/api/export/afd', '_blank');
}

async function carregarPreviaAFD() {
  const el = document.getElementById('afd-preview-container');
  try {
    const res = await fetchAutenticado('/api/export/afd');
    if (!res.ok) {
      el.textContent = "Visualização restrita a usuários com permissão de Administrador.";
      return;
    }
    const text = await res.text();
    el.textContent = text;
  } catch (e) {
    el.textContent = 'Erro ao carregar prévia do AFD: ' + e.message;
  }
}
