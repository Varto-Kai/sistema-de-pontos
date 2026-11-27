import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  ShieldCheck,
  AlertCircle,
  Calendar,
  CalendarDays,
  User,
  Clock,
  FileCheck,
  FileText,
  FileSpreadsheet,
  Stethoscope,
  Plus,
  FileSignature,
  MessageSquareWarning,
  CheckCircle2,
  History,
  Palmtree,
  X,
  Download,
  ChevronDown,
  Printer,
} from 'lucide-react';
import { useAuthStore } from '@/core/auth/auth-store';
import { apiClient, downloadBlob } from '@/core/api/client';
import { AtestadoSubmitModal } from '@/features/atestados/components/AtestadoSubmitModal';
import { MarcacaoAuditoriaModal } from '@/features/ponto/components/MarcacaoAuditoriaModal';

interface AtestadoItem {
  id: number;
  data_inicio: string;
  data_fim: string;
  horas_abono: number;
  cid: string | null;
  nome_medico: string | null;
  crm_medico: string | null;
  arquivo_id: number | null;
  arquivo_nome: string | null;
  status: string;
  justificativa: string;
  justificativa_decisao: string | null;
  sigilo_medico_aplicado?: boolean;
}

interface ColaboradorOption {
  id: number;
  nome: string;
  matricula: string;
  cargo: string;
}

interface DiaApurado {
  data: string;
  dia_semana: string;
  eh_dia_util: boolean;
  eh_falta: boolean;
  total_trabalhado_formatado: string;
  total_previsto_formatado: string;
  saldo_banco_formatado: string;
  horas_extras_50_formatado: string;
  horas_extras_100_formatado: string;
  adicional_noturno_formatado: string;
  marcacoes: string[];
  ocorrencias?: string[];
  alerta_auditoria?: string | null;
  motivo_afastamento_batida?: string | null;
}

interface EspelhoVersao {
  versao: number;
  status: string;
  assinado_colaborador: number;
  data_assinatura: string | null;
  hash_integridade_espelho: string | null;
  assinado_gestor: number;
  data_assinatura_gestor: string | null;
  hash_contra_assinatura: string | null;
  status_assinatura: string;
  motivo_contestacao: string | null;
}

interface TratamentoResponse {
  colaborador: {
    id: number;
    nome: string;
    matricula: string;
    cargo: string;
    departamento: string;
    escala_tipo: string;
    cpf_mascarado: string;
  };
  mes_ano: string;
  versao?: number;
  assinado: boolean;
  data_assinatura: string | null;
  hash_integridade: string | null;
  assinado_gestor?: boolean;
  data_assinatura_gestor?: string | null;
  hash_contra_assinatura?: string | null;
  status_assinatura?: string;
  motivo_contestacao?: string | null;
  versoes?: EspelhoVersao[];
  totais: {
    trabalhado_formatado: string;
    previsto_formatado: string;
    saldo_banco_formatado: string;
    he_50_formatado: string;
    he_100_formatado: string;
    noturno_formatado: string;
    faltas_dias: number;
  };
  dias: DiaApurado[];
}

export const TimesheetPage: React.FC = () => {
  const queryClient = useQueryClient();
  const user = useAuthStore((s) => s.user);
  const isColaborador = user?.role === 'colaborador';

  const [tipoFiltro, setTipoFiltro] = useState<'mes' | 'periodo'>('mes');
  const [mesAno, setMesAno] = useState('2026-11');
  const [dataInicio, setDataInicio] = useState('2026-11-01');
  const [dataFim, setDataFim] = useState('2026-11-30');
  const [isExportDropdownOpen, setIsExportDropdownOpen] = useState(false);
  const [isDownloading, setIsDownloading] = useState(false);
  const [selectedColabId, setSelectedColabId] = useState<number | null>(user?.colaborador_id ?? null);
  const [feedbackMsg, setFeedbackMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'espelho' | 'assinar' | 'atestados' | 'ferias'>('espelho');
  const [isAtestadoModalOpen, setIsAtestadoModalOpen] = useState(false);
  const [isContestarModalOpen, setIsContestarModalOpen] = useState(false);
  const [motivoContestacao, setMotivoContestacao] = useState('');
  const [feriasDataInicio, setFeriasDataInicio] = useState('');
  const [feriasDiasGozo, setFeriasDiasGozo] = useState(15);
  const [feriasAbono, setFeriasAbono] = useState(false);
  const [selectedAuditoriaMarcacaoId, setSelectedAuditoriaMarcacaoId] = useState<number | null>(null);

  const activeColabId = isColaborador ? (user?.colaborador_id ?? 1) : (selectedColabId ?? user?.colaborador_id ?? 1);
  const effectiveMesAno = tipoFiltro === 'periodo' ? dataInicio.slice(0, 7) : mesAno;

  const assinarMutation = useMutation({
    mutationFn: () =>
      apiClient<{ mensagem: string }>('/api/espelho/assinar', {
        method: 'POST',
        body: JSON.stringify({
          colaborador_id: activeColabId,
          mes_ano: effectiveMesAno,
        }),
      }),
    onSuccess: (res) => {
      setErrorMsg(null);
      setFeedbackMsg(res.mensagem || 'Espelho assinado eletronicamente.');
      queryClient.invalidateQueries({ queryKey: ['tratamento-periodo'] });
      queryClient.invalidateQueries({ queryKey: ['tratamento-mes'] });
      queryClient.invalidateQueries({ queryKey: ['painel-assinaturas'] });
    },
    onError: (err: Error) => {
      setErrorMsg(err.message);
    },
  });

  const contestarMutation = useMutation({
    mutationFn: (motivo: string) =>
      apiClient<{ mensagem: string }>('/api/espelho/contestar', {
        method: 'POST',
        body: JSON.stringify({
          colaborador_id: activeColabId,
          mes_ano: effectiveMesAno,
          motivo_contestacao: motivo,
        }),
      }),
    onSuccess: (res) => {
      setErrorMsg(null);
      setMotivoContestacao('');
      setIsContestarModalOpen(false);
      setFeedbackMsg(res.mensagem || 'Contestação registrada.');
      queryClient.invalidateQueries({ queryKey: ['tratamento-periodo'] });
      queryClient.invalidateQueries({ queryKey: ['tratamento-mes'] });
      queryClient.invalidateQueries({ queryKey: ['painel-assinaturas'] });
    },
    onError: (err: Error) => {
      setErrorMsg(err.message);
    },
  });

  // Lista de colaboradores disponíveis (restrito a gestor/admin conforme Spec 007)
  const { data: colaboradores } = useQuery<ColaboradorOption[]>({
    queryKey: ['colaboradores-lista'],
    queryFn: () => apiClient('/api/colaboradores'),
    enabled: !isColaborador,
  });

  // Apuração do espelho de ponto via motor CLT (por mês ou por período customizado)
  const queryParams = tipoFiltro === 'periodo'
    ? `?data_inicio=${dataInicio}&data_fim=${dataFim}`
    : `?mes_ano=${mesAno}`;

  const { data: tratamento, isLoading, error } = useQuery<TratamentoResponse>({
    queryKey: ['tratamento-periodo', activeColabId, tipoFiltro, mesAno, dataInicio, dataFim],
    queryFn: () => apiClient(`/api/tratamento/${activeColabId}${queryParams}`),
    enabled: !!activeColabId,
  });

  const handleDownload = async (formato: 'pdf' | 'xlsx' | 'csv') => {
    try {
      setIsDownloading(true);
      setErrorMsg(null);
      setIsExportDropdownOpen(false);

      const params = new URLSearchParams();
      params.set('colaborador_id', String(activeColabId));
      params.set('formato', formato);

      if (tipoFiltro === 'periodo') {
        params.set('data_inicio', dataInicio);
        params.set('data_fim', dataFim);
      } else {
        params.set('mes_ano', mesAno);
      }

      const matricula = tratamento?.colaborador?.matricula || `ID-${activeColabId}`;
      const periodoSlug = tipoFiltro === 'periodo' ? `${dataInicio}_a_${dataFim}` : mesAno;
      const filename = `extrato_espelho_${matricula}_${periodoSlug}.${formato}`;

      await downloadBlob(`/api/espelho/extrato?${params.toString()}`, filename);
      setFeedbackMsg(`Extrato completo (${formato.toUpperCase()}) baixado com sucesso!`);
    } catch (err: any) {
      setErrorMsg(err.message || 'Falha ao baixar extrato do espelho.');
    } finally {
      setIsDownloading(false);
    }
  };

  const aplicarPreset = (inicio: string, fim: string) => {
    setDataInicio(inicio);
    setDataFim(fim);
  };


  const { data: meusAtestados = [] } = useQuery<AtestadoItem[]>({
    queryKey: ['meus-atestados'],
    queryFn: () => apiClient<AtestadoItem[]>('/api/atestados/meus'),
    enabled: !!user?.colaborador_id,
  });

  const { data: meuSaldoFerias } = useQuery<{
    saldo_total_disponivel: number;
    possui_alerta_dobro: boolean;
    periodos_aquisitivos: Array<{
      id: number;
      inicio_periodo: string;
      fim_periodo: string;
      data_limite_concessao: string;
      dias_direito: number;
      dias_gozados: number;
      dias_vendidos: number;
      saldo_disponivel: number;
      alerta_nivel: string;
    }>;
  }>({
    queryKey: ['ferias-saldo', activeColabId],
    queryFn: () => apiClient(`/api/ferias/saldo?colaborador_id=${activeColabId}`),
    enabled: !!activeColabId,
  });

  const { data: minhasFeriasData } = useQuery<{
    solicitacoes: Array<{
      id: number;
      data_inicio: string;
      data_fim: string;
      dias_solicitados: number;
      dias_abono: number;
      status: string;
    }>;
  }>({
    queryKey: ['ferias-minhas', activeColabId],
    queryFn: () => apiClient(`/api/ferias/solicitacoes?colaborador_id=${activeColabId}`),
    enabled: !!activeColabId,
  });

  const solicitarFeriasMutation = useMutation({
    mutationFn: () =>
      apiClient<{ mensagem: string }>('/api/ferias/solicitacoes', {
        method: 'POST',
        body: JSON.stringify({
          colaborador_id: activeColabId,
          data_inicio: feriasDataInicio,
          dias_solicitados: Number(feriasDiasGozo),
          abono_pecuniario: feriasAbono,
          dias_abono: feriasAbono ? 10 : 0,
        }),
      }),
    onSuccess: (res) => {
      setErrorMsg(null);
      setFeriasDataInicio('');
      setFeedbackMsg(res.mensagem || 'Solicitação de férias registrada.');
      queryClient.invalidateQueries({ queryKey: ['ferias-saldo', activeColabId] });
      queryClient.invalidateQueries({ queryKey: ['ferias-minhas', activeColabId] });
    },
    onError: (err: Error) => {
      setErrorMsg(err.message);
    },
  });


  const formatDataBr = (iso: string) => {
    const [ano, mes, dia] = iso.split('-');
    return `${dia}/${mes}/${ano}`;
  };

  return (
    <div className="space-y-6">
      {/* Cabeçalho da Página */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white font-display">
            {isColaborador ? 'Minha Folha de Ponto' : 'Espelho de Ponto Eletrônico'}
          </h1>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">
            Conferência contínua de jornada, banco de horas e assinatura eletrônica.
          </p>
        </div>

        {/* Controles de Ação e Exportação */}
        <div className="flex flex-wrap items-center gap-2.5">
          {!isColaborador && colaboradores && colaboradores.length > 0 && (
            <div className="flex items-center gap-1.5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3 py-1.5 text-xs">
              <User className="w-3.5 h-3.5 text-slate-400" />
              <select
                id="select-colaborador-lider"
                value={activeColabId}
                onChange={(e) => setSelectedColabId(Number(e.target.value))}
                className="bg-transparent font-medium text-slate-700 dark:text-slate-200 focus:outline-none cursor-pointer max-w-[180px] truncate"
              >
                {colaboradores.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.nome} ({c.matricula})
                  </option>
                ))}
              </select>
            </div>
          )}

          {tratamento?.assinado && (
            <Badge variant="default" className="py-1.5 px-3">
              <FileCheck className="w-3.5 h-3.5 mr-1 inline" /> Folha Assinada
            </Badge>
          )}

          {/* Botão de Download do Extrato Completo do Espelho */}
          <div className="relative">
            <button
              type="button"
              id="btn-baixar-extrato"
              onClick={() => setIsExportDropdownOpen((prev) => !prev)}
              disabled={isDownloading || isLoading}
              className="px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 dark:bg-slate-800 dark:hover:bg-slate-700 text-white text-xs font-bold inline-flex items-center gap-1.5 shadow-sm cursor-pointer transition disabled:opacity-50"
            >
              <Download className={`w-3.5 h-3.5 ${isDownloading ? 'animate-bounce' : ''}`} />
              <span>{isDownloading ? 'Baixando...' : 'Baixar Extrato'}</span>
              <ChevronDown className="w-3 h-3 ml-0.5 opacity-70" />
            </button>

            {isExportDropdownOpen && (
              <div className="absolute right-0 mt-2 w-64 rounded-2xl bg-white dark:bg-[#0D1524] border border-slate-200 dark:border-[#1E2D44] shadow-xl p-2 z-50 space-y-1">
                <div className="px-2.5 py-1 text-[10px] font-mono uppercase tracking-wider text-slate-400">
                  Extrato do Espelho Completo
                </div>
                <button
                  type="button"
                  id="btn-export-pdf"
                  onClick={() => handleDownload('pdf')}
                  className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition text-left cursor-pointer"
                >
                  <FileText className="w-4 h-4 text-sky-500 shrink-0" />
                  <div>
                    <div className="font-bold">Extrato Oficial em PDF</div>
                    <div className="text-[10px] text-slate-400">Espelho completo com cadeia SHA-256</div>
                  </div>
                </button>
                <button
                  type="button"
                  id="btn-export-xlsx"
                  onClick={() => handleDownload('xlsx')}
                  className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition text-left cursor-pointer"
                >
                  <FileSpreadsheet className="w-4 h-4 text-emerald-500 shrink-0" />
                  <div>
                    <div className="font-bold">Planilha Excel (XLSX)</div>
                    <div className="text-[10px] text-slate-400">Dados diários e resumo apurado</div>
                  </div>
                </button>
                <button
                  type="button"
                  id="btn-export-csv"
                  onClick={() => handleDownload('csv')}
                  className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition text-left cursor-pointer"
                >
                  <FileCheck className="w-4 h-4 text-indigo-500 shrink-0" />
                  <div>
                    <div className="font-bold">Arquivo CSV Estruturado</div>
                    <div className="text-[10px] text-slate-400">Delimitado por ponto e vírgula</div>
                  </div>
                </button>
                <div className="border-t border-slate-100 dark:border-slate-800 my-1" />
                <button
                  type="button"
                  id="btn-imprimir-espelho"
                  onClick={() => {
                    setIsExportDropdownOpen(false);
                    window.print();
                  }}
                  className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition text-left cursor-pointer"
                >
                  <Printer className="w-4 h-4 text-slate-500 shrink-0" />
                  <div>
                    <div className="font-bold">Imprimir Espelho de Ponto</div>
                    <div className="text-[10px] text-slate-400">Impressão direta do navegador</div>
                  </div>
                </button>
              </div>
            )}
          </div>

          {user?.colaborador_id && (
            <button
              type="button"
              id="btn-abrir-atestado"
              onClick={() => setIsAtestadoModalOpen(true)}
              className="px-3.5 py-2 rounded-xl bg-[var(--p-accent)] hover:bg-opacity-90 text-[var(--p-action-ink)] text-xs font-bold inline-flex items-center gap-1.5 shadow-sm cursor-pointer transition disabled:opacity-50"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Enviar Atestado</span>
            </button>
          )}
        </div>
      </div>

      {/* Barra de Filtro de Período Flexível (Mês ou Intervalo Customizado) */}
      <Card className="p-3.5 rounded-2xl border-slate-200/80 dark:border-slate-800 bg-white/70 dark:bg-[#0D1524]/70 backdrop-blur-sm">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <div className="flex items-center bg-slate-100 dark:bg-slate-900 p-0.5 rounded-xl border border-slate-200 dark:border-slate-800 text-xs">
              <button
                type="button"
                id="btn-filtro-mes"
                onClick={() => setTipoFiltro('mes')}
                className={`px-3 py-1 rounded-lg font-bold transition cursor-pointer inline-flex items-center gap-1.5 ${
                  tipoFiltro === 'mes'
                    ? 'bg-white dark:bg-slate-800 text-[var(--p-accent)] dark:text-[var(--p-accent)] shadow-xs'
                    : 'text-[var(--p-muted)] hover:text-[var(--p-ink)] dark:hover:text-[var(--p-muted)]'
                }`}
              >
                <Calendar className="w-3.5 h-3.5" />
                <span>Por Mês</span>
              </button>
              <button
                type="button"
                id="btn-filtro-periodo"
                onClick={() => setTipoFiltro('periodo')}
                className={`px-3 py-1 rounded-lg font-bold transition cursor-pointer inline-flex items-center gap-1.5 ${
                  tipoFiltro === 'periodo'
                    ? 'bg-white dark:bg-slate-800 text-[var(--p-accent)] dark:text-[var(--p-accent)] shadow-xs'
                    : 'text-[var(--p-muted)] hover:text-[var(--p-ink)] dark:hover:text-[var(--p-muted)]'
                }`}
              >
                <CalendarDays className="w-3.5 h-3.5" />
                <span>Período Personalizado</span>
              </button>
            </div>

            {tipoFiltro === 'mes' ? (
              <div className="flex items-center gap-1.5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3 py-1.5 text-xs">
                <Calendar className="w-3.5 h-3.5 text-slate-400" />
                <select
                  id="select-mes-ano"
                  value={mesAno}
                  onChange={(e) => setMesAno(e.target.value)}
                  className="bg-transparent font-medium text-slate-700 dark:text-slate-200 focus:outline-none cursor-pointer"
                >
                  <option value="2026-11">Novembro / 2026</option>
                  <option value="2026-10">Outubro / 2026</option>
                  <option value="2026-09">Setembro / 2026</option>
                  <option value="2026-08">Agosto / 2026</option>
                  <option value="2026-07">Julho / 2026</option>
                </select>
              </div>
            ) : (
              <div className="flex flex-wrap items-center gap-2">
                <div className="flex items-center gap-1.5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-2.5 py-1 text-xs">
                  <span className="text-[11px] font-mono text-slate-400">De:</span>
                  <input
                    type="date"
                    id="input-data-inicio"
                    value={dataInicio}
                    onChange={(e) => setDataInicio(e.target.value)}
                    className="bg-transparent font-mono text-slate-700 dark:text-slate-200 focus:outline-none cursor-pointer text-xs"
                  />
                </div>
                <div className="flex items-center gap-1.5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-2.5 py-1 text-xs">
                  <span className="text-[11px] font-mono text-slate-400">Até:</span>
                  <input
                    type="date"
                    id="input-data-fim"
                    value={dataFim}
                    onChange={(e) => setDataFim(e.target.value)}
                    className="bg-transparent font-mono text-slate-700 dark:text-slate-200 focus:outline-none cursor-pointer text-xs"
                  />
                </div>

                <div className="hidden lg:flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => aplicarPreset('2026-11-01', '2026-11-30')}
                    className="px-2 py-1 rounded-lg text-[10px] font-mono font-medium bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-600 dark:text-slate-300 transition cursor-pointer"
                  >
                    Mês Atual
                  </button>
                  <button
                    type="button"
                    onClick={() => aplicarPreset('2026-10-01', '2026-10-31')}
                    className="px-2 py-1 rounded-lg text-[10px] font-mono font-medium bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-600 dark:text-slate-300 transition cursor-pointer"
                  >
                    Mês Anterior
                  </button>
                  <button
                    type="button"
                    onClick={() => aplicarPreset('2026-10-16', '2026-11-15')}
                    className="px-2 py-1 rounded-lg text-[10px] font-mono font-medium bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-600 dark:text-slate-300 transition cursor-pointer"
                  >
                    Ciclo 16-15
                  </button>
                </div>
              </div>
            )}
          </div>

          <div className="text-xs font-mono text-slate-500 dark:text-slate-400 flex items-center gap-2">
            <span>Período:</span>
            <span className="font-bold text-slate-800 dark:text-slate-200">
              {tipoFiltro === 'periodo' ? `${formatDataBr(dataInicio)} a ${formatDataBr(dataFim)}` : mesAno}
            </span>
            {tratamento?.dias && (
              <Badge variant="outline" className="text-[10px]">
                {tratamento.dias.length} dias apurados
              </Badge>
            )}
          </div>
        </div>
      </Card>

      {/* Navegação de Abas */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-[#1E2D44] pb-2">
        <button
          type="button"
          onClick={() => setActiveTab('espelho')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition cursor-pointer inline-flex items-center gap-1.5 ${
            activeTab === 'espelho'
              ? 'bg-[#0284C7] text-white shadow-sm'
              : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#131E33]'
          }`}
        >
          <Clock className="w-3.5 h-3.5" />
          <span>Folha & Batidas</span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('assinar')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition cursor-pointer inline-flex items-center gap-1.5 ${
            activeTab === 'assinar'
              ? 'bg-[#0284C7] text-white shadow-sm'
              : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#131E33]'
          }`}
        >
          <FileSignature className="w-3.5 h-3.5" />
          <span>Assinar Folha</span>
          {tratamento?.versao && (
            <span className="px-1.5 py-0.5 rounded-full text-[10px] font-mono bg-white/20">
              v{tratamento.versao}
            </span>
          )}
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('atestados')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition cursor-pointer inline-flex items-center gap-1.5 ${
            activeTab === 'atestados'
              ? 'bg-[#0284C7] text-white shadow-sm'
              : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#131E33]'
          }`}
        >
          <Stethoscope className="w-3.5 h-3.5" />
          <span>Atestados & Afastamentos</span>
          {meusAtestados.length > 0 && (
            <span className="px-1.5 py-0.5 rounded-full text-[10px] font-mono bg-white/20">
              {meusAtestados.length}
            </span>
          )}
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('ferias')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition cursor-pointer inline-flex items-center gap-1.5 ${
            activeTab === 'ferias'
              ? 'bg-[#0284C7] text-white shadow-sm'
              : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#131E33]'
          }`}
        >
          <Palmtree className="w-3.5 h-3.5" />
          <span>Minhas Férias</span>
          {meuSaldoFerias && (
            <span className="px-1.5 py-0.5 rounded-full text-[10px] font-mono bg-white/20">
              {meuSaldoFerias.saldo_total_disponivel}d
            </span>
          )}
        </button>
      </div>

      {feedbackMsg && (
        <div className="p-3.5 rounded-xl text-xs font-semibold bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 flex items-center justify-between">
          <span>{feedbackMsg}</span>
          <button type="button" onClick={() => setFeedbackMsg(null)} className="text-xs hover:underline cursor-pointer">
            Fechar
          </button>
        </div>
      )}

      {errorMsg && (
        <div className="p-3.5 rounded-xl text-xs font-semibold bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 border border-rose-200 dark:border-rose-800 flex items-center justify-between">
          <span>{errorMsg}</span>
          <button type="button" onClick={() => setErrorMsg(null)} className="text-xs hover:underline cursor-pointer">
            Fechar
          </button>
        </div>
      )}

      {error && (
        <div className="p-4 rounded-xl text-xs bg-rose-50 dark:bg-rose-950/40 text-rose-800 dark:text-rose-300 border border-rose-200 dark:border-rose-800 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>Erro ao carregar folha de ponto: {(error as any).message}</span>
        </div>
      )}

      {activeTab === 'espelho' && (isLoading ? (
        <div className="p-12 text-center text-xs font-mono text-slate-400 animate-pulse">
          Calculando apuração de jornada com motor CLT...
        </div>
      ) : tratamento ? (
        <>
          {/* Card Resumo do Colaborador & Totais do Mês */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Card className="p-4 md:col-span-2">
              <div className="text-xs text-slate-400 uppercase font-mono">Colaborador</div>
              <div className="text-base font-bold text-slate-900 dark:text-white mt-0.5">
                {tratamento.colaborador.nome}
              </div>
              <div className="text-xs text-slate-500 font-mono mt-1 flex flex-wrap gap-2">
                <span>Mat: {tratamento.colaborador.matricula}</span>
                <span>•</span>
                <span>Cargo: {tratamento.colaborador.cargo}</span>
                <span>•</span>
                <span>CPF: {tratamento.colaborador.cpf_mascarado}</span>
              </div>
            </Card>

            <Card className="p-4">
              <div className="text-xs text-slate-400 uppercase font-mono">Horas Trabalhadas</div>
              <div className="text-2xl font-bold font-mono text-slate-900 dark:text-white mt-0.5">
                {tratamento.totais.trabalhado_formatado}
              </div>
              <div className="text-[11px] text-slate-500 font-mono mt-1">
                Previsto: {tratamento.totais.previsto_formatado}
              </div>
            </Card>

            <Card className="p-4">
              <div className="text-xs text-slate-400 uppercase font-mono">Saldo Banco de Horas</div>
              <div
                className={`text-2xl font-bold font-mono mt-0.5 ${
                  (tratamento.totais?.saldo_banco_formatado ?? '').startsWith('-')
                    ? 'text-rose-600 dark:text-rose-400'
                    : 'text-[#46C655]'
                }`}
              >
                {tratamento.totais?.saldo_banco_formatado ?? '00:00'}
              </div>
              <div className="text-[11px] text-slate-500 font-mono mt-1">
                Faltas: {tratamento.totais.faltas_dias} dia(s)
              </div>
            </Card>
          </div>

          {/* Tabela de Marcações Diárias */}
          <Card>
            <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
              <div className="flex items-center gap-2">
                <Clock className="w-4 h-4 text-sky-600 dark:text-sky-400" />
                <h3 className="font-semibold text-slate-800 dark:text-slate-200 text-sm">
                  Detalhamento de Apuração Diária ({tipoFiltro === 'periodo' ? `${formatDataBr(dataInicio)} a ${formatDataBr(dataFim)}` : mesAno})
                </h3>
              </div>
              <Badge variant="secondary">Escala: {tratamento.colaborador.escala_tipo}</Badge>
            </div>

            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="text-xs uppercase text-slate-400 border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="py-2.5 px-3">Data</th>
                    <th className="py-2.5 px-3">Dia</th>
                    <th className="py-2.5 px-3">Marcações Realizadas</th>
                    <th className="py-2.5 px-3">Trabalhado</th>
                    <th className="py-2.5 px-3">Previsto</th>
                    <th className="py-2.5 px-3">Saldo</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60 font-mono text-xs">
                  {tratamento.dias && tratamento.dias.length > 0 ? (
                    tratamento.dias.map((d) => {
                      const marcacoes = d.marcacoes || (d as any).batidas || [];
                      const hojeIso = new Date().toISOString().slice(0, 10);
                      const isFuture = d.data > hojeIso;
                      const saldoFmt = isFuture ? '—' : (d.saldo_banco_formatado ?? '00:00');
                      const trabalhadoFmt = isFuture ? '—' : (d.total_trabalhado_formatado ?? '00:00');
                      const previstoFmt = d.total_previsto_formatado ?? '00:00';
                      const isNegativo = !isFuture && saldoFmt.startsWith('-');
                      return (
                        <tr key={d.data} className={!d.eh_dia_util ? 'opacity-60 bg-slate-50/50 dark:bg-slate-900/30' : ''}>
                          <td className="py-3 px-3 font-semibold text-slate-800 dark:text-slate-200">
                            {formatDataBr(d.data)}
                          </td>
                          <td className="py-3 px-3 capitalize">{d.dia_semana || ''}</td>
                          <td className="py-3 px-3">
                            {marcacoes.length > 0 ? (
                              <div className="flex flex-wrap gap-1">
                                {marcacoes.map((m: string, idx: number) => (
                                  <span
                                    key={idx}
                                    className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-bold"
                                  >
                                    {m}
                                  </span>
                                ))}
                                {d.alerta_auditoria && (
                                  <span className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-700 dark:text-amber-300 border border-amber-500/30 text-[10px] font-semibold">
                                    {d.alerta_auditoria}
                                  </span>
                                )}
                              </div>
                            ) : isFuture ? (
                              <span className="text-slate-400/70 italic text-[11px]">
                                {d.eh_dia_util ? 'Jornada Futura' : 'Folga / DSR'}
                              </span>
                            ) : (
                              <span className="text-slate-400 italic">
                                {d.eh_dia_util ? 'Sem registro' : 'Folga / DSR'}
                              </span>
                            )}
                          </td>
                          <td className="py-3 px-3 font-semibold text-slate-800 dark:text-slate-200">
                            {trabalhadoFmt}
                          </td>
                          <td className="py-3 px-3 text-slate-500">{previstoFmt}</td>
                          <td
                            className={`py-3 px-3 font-bold ${
                              isFuture
                                ? 'text-slate-400'
                                : isNegativo
                                ? 'text-rose-600 dark:text-rose-400'
                                : 'text-emerald-600'
                            }`}
                          >
                            {saldoFmt}
                          </td>
                        </tr>
                      );
                    })
                  ) : (
                    <tr>
                      <td colSpan={6} className="py-8 text-center text-slate-400 font-sans italic text-xs">
                        Nenhuma apuração gravada para esta competência.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {/* Carimbo de Assinatura Eletrônica Bilateral (Cadeia SHA-256) */}
            {(tratamento.assinado || tratamento.status_assinatura === 'CONTESTADO' || tratamento.assinado_gestor) && (
              <div className="mt-6 pt-4 border-t border-slate-200 dark:border-slate-800 bg-emerald-50/50 dark:bg-emerald-950/20 p-4 rounded-2xl space-y-3">
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
                  <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded-lg bg-[#0284C7]/15 text-[#0284C7] dark:text-[#38BDF8] flex items-center justify-center">
                      <ShieldCheck className="w-5 h-5" />
                    </div>
                    <div>
                      <div className="text-xs font-bold text-slate-900 dark:text-white flex items-center gap-2">
                        <span>
                          {tratamento.status_assinatura === 'HOMOLOGADO'
                            ? 'Folha Homologada Bilateralmente'
                            : tratamento.status_assinatura === 'CONTESTADO'
                            ? 'Espelho Contestado pelo Colaborador'
                            : 'Espelho de Ponto Assinado Eletronicamente'}
                        </span>
                        <Badge variant="outline" className="font-mono text-[10px]">
                          v{tratamento.versao ?? 1} · {tratamento.status_assinatura || 'AGUARDANDO_GESTOR'}
                        </Badge>
                      </div>
                      <div className="text-[11px] font-mono text-slate-500 dark:text-slate-400">
                        {tratamento.data_assinatura
                          ? `Colaborador: ${tratamento.data_assinatura}`
                          : 'Aguardando assinatura'}
                        {tratamento.data_assinatura_gestor
                          ? ` · Gestor: ${tratamento.data_assinatura_gestor}`
                          : ''}
                      </div>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => setActiveTab('assinar')}
                    className="text-xs font-bold text-[#0284C7] dark:text-[#38BDF8] hover:underline cursor-pointer"
                  >
                    Ver trilha de hashes →
                  </button>
                </div>

                {tratamento.motivo_contestacao && (
                  <div className="text-xs text-rose-700 dark:text-rose-300 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 rounded-xl px-3 py-2">
                    Contestação registrada: {tratamento.motivo_contestacao}
                  </div>
                )}

                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[10px] font-mono">
                  {tratamento.hash_integridade && (
                    <div className="p-2.5 rounded-xl bg-white/80 dark:bg-[#0D1524] border border-slate-200 dark:border-[#1E2D44]">
                      <div className="text-slate-400">SHA-256 Colaborador</div>
                      <div className="text-slate-700 dark:text-slate-300 break-all mt-0.5">
                        {tratamento.hash_integridade}
                      </div>
                    </div>
                  )}
                  {tratamento.hash_contra_assinatura && (
                    <div className="p-2.5 rounded-xl bg-white/80 dark:bg-[#0D1524] border border-emerald-200 dark:border-emerald-900/50">
                      <div className="text-emerald-600 dark:text-emerald-400">Contra-Assinatura SHA-256 Gestor</div>
                      <div className="text-slate-700 dark:text-slate-300 break-all mt-0.5">
                        {tratamento.hash_contra_assinatura}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </Card>
        </>
      ) : null)}

      {activeTab === 'assinar' && (
        <div className="space-y-5">
          {isLoading ? (
            <div className="p-10 text-center text-slate-400 text-xs">Carregando status de assinatura...</div>
          ) : tratamento ? (
            <>
              <Card className="p-6 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] space-y-5">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <h2 className="text-lg font-extrabold text-slate-900 dark:text-white">
                        Homologação da Folha — {tratamento.mes_ano}
                      </h2>
                      <Badge variant="outline" className="font-mono text-xs">
                        v{tratamento.versao ?? 1}
                      </Badge>
                    </div>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                      Confira seus totais ({tratamento.totais.trabalhado_formatado} trabalhadas · saldo{' '}
                      {tratamento.totais.saldo_banco_formatado}) antes de assinar ou registrar contestação.
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2.5">
                    {!tratamento.assinado &&
                      tratamento.status_assinatura !== 'CONTESTADO' &&
                      (user?.colaborador_id === activeColabId || !isColaborador) && (
                        <>
                          <button
                            type="button"
                            onClick={() => setIsContestarModalOpen(true)}
                            disabled={contestarMutation.isPending}
                            className="px-3.5 py-2 rounded-xl border border-rose-300 dark:border-rose-800 text-rose-700 dark:text-rose-300 hover:bg-rose-50 dark:hover:bg-rose-950/30 text-xs font-bold inline-flex items-center gap-1.5 cursor-pointer transition"
                          >
                            <MessageSquareWarning className="w-3.5 h-3.5" />
                            <span>Contestar Espelho</span>
                          </button>

                          <button
                            type="button"
                            onClick={() => assinarMutation.mutate()}
                            disabled={assinarMutation.isPending}
                            className="px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold inline-flex items-center gap-1.5 shadow-sm cursor-pointer transition disabled:opacity-50"
                          >
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            <span>
                              {assinarMutation.isPending
                                ? 'Registrando...'
                                : 'Confirmar Assinatura Eletrônica'}
                            </span>
                          </button>
                        </>
                      )}

                    {tratamento.assinado &&
                      tratamento.status_assinatura === 'AGUARDANDO_GESTOR' &&
                      (user?.colaborador_id === activeColabId || !isColaborador) && (
                        <button
                          type="button"
                          onClick={() => setIsContestarModalOpen(true)}
                          disabled={contestarMutation.isPending}
                          className="px-3.5 py-2 rounded-xl border border-rose-300 dark:border-rose-800 text-rose-700 dark:text-rose-300 hover:bg-rose-50 dark:hover:bg-rose-950/30 text-xs font-bold inline-flex items-center gap-1.5 cursor-pointer transition"
                        >
                          <MessageSquareWarning className="w-3.5 h-3.5" />
                          <span>Contestar Espelho</span>
                        </button>
                      )}
                  </div>
                </div>

                {/* Etapas Visuais */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                  <div className="p-4 rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50/70 dark:bg-[#131E33]/50">
                    <div className="text-[11px] font-mono uppercase text-slate-400">1. Assinatura Colaborador</div>
                    <div className="mt-1 font-bold text-slate-900 dark:text-white">
                      {tratamento.assinado ? 'Assinado' : tratamento.status_assinatura === 'CONTESTADO' ? 'Contestado' : 'Pendente'}
                    </div>
                    <div className="text-[11px] font-mono text-slate-500 mt-1">
                      {tratamento.data_assinatura || 'Aguardando confirmação'}
                    </div>
                  </div>

                  <div className="p-4 rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50/70 dark:bg-[#131E33]/50">
                    <div className="text-[11px] font-mono uppercase text-slate-400">2. Contra-Assinatura Gestor</div>
                    <div className="mt-1 font-bold text-slate-900 dark:text-white">
                      {tratamento.assinado_gestor ? 'Homologado' : 'Aguardando Gestor'}
                    </div>
                    <div className="text-[11px] font-mono text-slate-500 mt-1">
                      {tratamento.data_assinatura_gestor || 'Após aceite do colaborador'}
                    </div>
                  </div>

                  <div className="p-4 rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50/70 dark:bg-[#131E33]/50">
                    <div className="text-[11px] font-mono uppercase text-slate-400">Status Atual</div>
                    <div className="mt-1 font-bold text-[#0284C7] dark:text-[#38BDF8]">
                      {tratamento.status_assinatura || 'AGUARDANDO_COLABORADOR'}
                    </div>
                    {tratamento.motivo_contestacao && (
                      <div className="text-[11px] text-rose-600 dark:text-rose-400 mt-1">
                        {tratamento.motivo_contestacao}
                      </div>
                    )}
                  </div>
                </div>

                {/* Hashes Criptográficos */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[11px] font-mono">
                  <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-[#131E33] border border-slate-200 dark:border-[#1E2D44]">
                    <div className="text-slate-400">Hash SHA-256 (Colaborador)</div>
                    <div className="text-slate-800 dark:text-slate-200 break-all mt-1">
                      {tratamento.hash_integridade || 'Ainda não gerado'}
                    </div>
                  </div>
                  <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-[#131E33] border border-slate-200 dark:border-[#1E2D44]">
                    <div className="text-slate-400">Hash Encadeado (Contra-Assinatura Gestor)</div>
                    <div className="text-emerald-700 dark:text-emerald-400 break-all mt-1">
                      {tratamento.hash_contra_assinatura || 'Aguardando contra-assinatura'}
                    </div>
                  </div>
                </div>
              </Card>

              {/* Histórico Aditivo de Versões */}
              <Card className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] space-y-3">
                <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                  <History className="w-4 h-4 text-[#0284C7] dark:text-[#38BDF8]" />
                  <span>Histórico Imutável de Versões do Espelho</span>
                </div>

                {tratamento.versoes && tratamento.versoes.length > 0 ? (
                  <div className="space-y-2.5">
                    {tratamento.versoes.map((v) => (
                      <div
                        key={v.versao}
                        className="p-3.5 rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50/50 dark:bg-[#131E33]/40 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs"
                      >
                        <div>
                          <div className="font-mono font-bold text-slate-900 dark:text-white">
                            Versão v{v.versao} · {v.status_assinatura} ({v.status})
                          </div>
                          {v.motivo_contestacao && (
                            <div className="text-[11px] text-rose-600 dark:text-rose-400 mt-0.5">
                              Contestação: {v.motivo_contestacao}
                            </div>
                          )}
                        </div>
                        <div className="font-mono text-[10px] text-slate-500 text-right space-y-0.5">
                          <div>Colab: {v.hash_integridade_espelho ? `${v.hash_integridade_espelho.slice(0, 20)}…` : '—'}</div>
                          <div>Gestor: {v.hash_contra_assinatura ? `${v.hash_contra_assinatura.slice(0, 20)}…` : '—'}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-xs text-slate-400 py-4">
                    Competência em apuração inicial (sem versões fechadas emitidas ainda).
                  </div>
                )}
              </Card>
            </>
          ) : null}
        </div>
      )}

      {activeTab === 'atestados' && (
        <Card className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-extrabold text-slate-900 dark:text-white">
                Meus Atestados Médicos & Afastamentos
              </h2>
              <p className="text-xs text-slate-500">
                Sigilo médico LGPD Art. 11 garantido: CID e documento digitalizado ficam restritos a você e ao RH/Admin.
              </p>
            </div>
            {user?.colaborador_id && (
              <button
                type="button"
                onClick={() => setIsAtestadoModalOpen(true)}
                className="px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold inline-flex items-center gap-1.5 cursor-pointer self-start"
              >
                <Plus className="w-3.5 h-3.5" /> Novo Atestado
              </button>
            )}
          </div>

          {meusAtestados.length === 0 ? (
            <div className="py-10 text-center text-xs text-slate-400">
              Nenhum atestado enviado até o momento.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-slate-200 dark:border-[#1E2D44] text-[11px] font-mono uppercase text-slate-400">
                    <th className="py-2.5 px-3">Período</th>
                    <th className="py-2.5 px-3">Justificativa</th>
                    <th className="py-2.5 px-3">CID / Médico</th>
                    <th className="py-2.5 px-3">Status</th>
                    <th className="py-2.5 px-3">Anexo</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-[#1E2D44]">
                  {meusAtestados.map((at) => (
                    <tr key={at.id}>
                      <td className="py-3 px-3 font-mono font-semibold">
                        {formatDataBr(at.data_inicio)} a {formatDataBr(at.data_fim)}
                        {at.horas_abono > 0 && (
                          <div className="text-[10px] text-slate-400">{at.horas_abono}h parciais</div>
                        )}
                      </td>
                      <td className="py-3 px-3">{at.justificativa}</td>
                      <td className="py-3 px-3 font-mono text-[11px]">
                        <div>CID: {at.cid || 'Não informado'}</div>
                        {at.nome_medico && (
                          <div className="text-slate-400">
                            {at.nome_medico} {at.crm_medico ? `(${at.crm_medico})` : ''}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-3">
                        <Badge variant="outline" className="font-mono text-[10px]">
                          {at.status}
                        </Badge>
                      </td>
                      <td className="py-3 px-3 font-mono text-[11px]">
                        {at.arquivo_id ? (
                          <button
                            type="button"
                            onClick={async () => {
                              try {
                                await downloadBlob(`/api/atestados/${at.id}/anexo`, at.arquivo_nome || `atestado-${at.id}`);
                              } catch {
                                // download falhou silenciosamente
                              }
                            }}
                            className="text-[#0284C7] dark:text-[#38BDF8] hover:underline cursor-pointer"
                          >
                            {at.arquivo_nome || 'Ver anexo'}
                          </button>
                        ) : (
                          <span className="text-slate-400">—</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}

      {activeTab === 'ferias' && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card className="p-5 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
              <div className="text-[11px] font-mono uppercase text-slate-400">Saldo Disponível</div>
              <div className="text-2xl font-extrabold font-mono text-[#0284C7] dark:text-[#38BDF8] mt-1">
                {meuSaldoFerias?.saldo_total_disponivel ?? 0} dias
              </div>
            </Card>
            <Card className="p-5 rounded-2xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] md:col-span-2">
              <div className="text-[11px] font-mono uppercase text-slate-400 mb-2">Períodos Aquisitivos</div>
              <div className="space-y-2 text-xs">
                {(meuSaldoFerias?.periodos_aquisitivos || []).map((pa) => (
                  <div
                    key={pa.id}
                    className="flex flex-wrap items-center justify-between gap-2 p-2.5 rounded-xl bg-slate-50 dark:bg-[#131E33]"
                  >
                    <span className="font-mono font-semibold">
                      {formatDataBr(pa.inicio_periodo)} — {formatDataBr(pa.fim_periodo)}
                    </span>
                    <span className="font-mono text-slate-500">
                      Limite: {formatDataBr(pa.data_limite_concessao)} · Restante: {pa.saldo_disponivel}d
                    </span>
                    <Badge variant="outline" className="font-mono text-[10px]">
                      {pa.alerta_nivel}
                    </Badge>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          <Card className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] space-y-4">
            <h2 className="text-base font-extrabold text-slate-900 dark:text-white">
              Solicitar Programação de Férias (CLT)
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end text-xs">
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Início</label>
                <input
                  type="date"
                  value={feriasDataInicio}
                  onChange={(e) => setFeriasDataInicio(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 font-mono text-slate-900 dark:text-white"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Dias de Gozo</label>
                <input
                  type="number"
                  min={5}
                  max={30}
                  value={feriasDiasGozo}
                  onChange={(e) => setFeriasDiasGozo(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 font-mono text-slate-900 dark:text-white"
                />
              </div>
              <label className="inline-flex items-center gap-2 font-semibold text-slate-700 dark:text-slate-300 py-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={feriasAbono}
                  onChange={(e) => setFeriasAbono(e.target.checked)}
                  className="rounded border-slate-300"
                />
                Vender 10d (Abono)
              </label>
              <button
                type="button"
                disabled={!feriasDataInicio || solicitarFeriasMutation.isPending}
                onClick={() => solicitarFeriasMutation.mutate()}
                className="px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white font-bold cursor-pointer disabled:opacity-40"
              >
                {solicitarFeriasMutation.isPending ? 'Enviando...' : 'Solicitar Férias'}
              </button>
            </div>

            {(minhasFeriasData?.solicitacoes || []).length > 0 && (
              <div className="overflow-x-auto pt-2">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 dark:border-[#1E2D44] text-[11px] font-mono uppercase text-slate-400">
                      <th className="py-2 px-3">Período</th>
                      <th className="py-2 px-3">Dias</th>
                      <th className="py-2 px-3">Abono</th>
                      <th className="py-2 px-3">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-[#1E2D44]">
                    {(minhasFeriasData?.solicitacoes || []).map((sol) => (
                      <tr key={sol.id}>
                        <td className="py-2.5 px-3 font-mono font-semibold">
                          {formatDataBr(sol.data_inicio)} a {formatDataBr(sol.data_fim)}
                        </td>
                        <td className="py-2.5 px-3 font-mono">{sol.dias_solicitados}d</td>
                        <td className="py-2.5 px-3 font-mono">{sol.dias_abono}d</td>
                        <td className="py-2.5 px-3">
                          <Badge variant="outline" className="font-mono text-[10px]">
                            {sol.status}
                          </Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </div>
      )}

      <AtestadoSubmitModal
        isOpen={isAtestadoModalOpen}
        onClose={() => setIsAtestadoModalOpen(false)}
        onSuccess={(msg) => setFeedbackMsg(msg)}
      />

      {isContestarModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
                <MessageSquareWarning className="w-4 h-4 text-rose-500" />
                Contestar Espelho ({mesAno})
              </h3>
              <button
                type="button"
                onClick={() => setIsContestarModalOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-[#131E33] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Descreva a divergência encontrada na apuração para que o gestor/RH emita uma versão retificada sem apagar o histórico anterior.
            </p>
            <textarea
              rows={4}
              value={motivoContestacao}
              onChange={(e) => setMotivoContestacao(e.target.value)}
              placeholder="Ex.: Falta computada em 12/11 mesmo com ajuste aprovado ou horas extras divergentes."
              className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2.5 text-xs text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-[#0284C7]"
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setIsContestarModalOpen(false)}
                className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] text-xs font-semibold text-slate-600 dark:text-slate-300 cursor-pointer"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={motivoContestacao.trim().length < 5 || contestarMutation.isPending}
                onClick={() => contestarMutation.mutate(motivoContestacao.trim())}
                className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold cursor-pointer disabled:opacity-40"
              >
                {contestarMutation.isPending ? 'Enviando...' : 'Registrar Contestação'}
              </button>
            </div>
          </div>
        </div>
      )}

      <MarcacaoAuditoriaModal
        marcacaoId={selectedAuditoriaMarcacaoId}
        onClose={() => setSelectedAuditoriaMarcacaoId(null)}
      />
    </div>
  );
};
