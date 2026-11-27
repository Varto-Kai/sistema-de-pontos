import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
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
  Plus,
  MessageSquareWarning,
  CheckCircle2,
  History,
  X,
  Download,
  ChevronDown,
  Printer,
} from 'lucide-react';
import { useAuthStore } from '@/core/auth/auth-store';
import { apiClient, downloadBlob } from '@/core/api/client';
import { AtestadoSubmitModal } from '@/features/atestados/components/AtestadoSubmitModal';
import { MarcacaoAuditoriaModal } from '@/features/ponto/components/MarcacaoAuditoriaModal';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { CockpitTabs } from '@/components/cockpit/CockpitTabs';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { SealMark } from '@/components/cockpit/SealMark';
import { HashCopy } from '@/components/cockpit/HashCopy';
import { EmptyState } from '@/components/cockpit/EmptyState';
import { Skeleton } from '@/components/cockpit/Skeleton';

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

  const { data: colaboradores } = useQuery<ColaboradorOption[]>({
    queryKey: ['colaboradores-lista'],
    queryFn: () => apiClient('/api/colaboradores'),
    enabled: !isColaborador,
  });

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

  const periodoExibido =
    tipoFiltro === 'periodo' ? `${formatDataBr(dataInicio)} a ${formatDataBr(dataFim)}` : mesAno;

  const inputClass =
    'rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)] px-3 py-2 text-xs text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  const mastheadVisual = (
    <div className="p-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-[var(--p-line)]">
        <div>
          <p className="t-label text-[var(--p-muted)]">Competência em apuração</p>
          <p className="t-h3 text-[var(--p-ink)] mt-0.5">
            {tratamento?.colaborador?.nome || 'Carregando colaborador...'}
          </p>
          {tratamento?.colaborador && (
            <p className="t-micro text-[var(--p-muted)] mt-0.5">
              Mat. {tratamento.colaborador.matricula} · {tratamento.colaborador.cargo} ·{' '}
              {tratamento.colaborador.escala_tipo}
            </p>
          )}
        </div>
        <SealMark
          integro={Boolean(tratamento?.assinado)}
          label={tratamento?.assinado ? 'Folha assinada' : 'Em apuração'}
        />
      </div>

      <div className="grid grid-cols-3 gap-3">
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Trabalhado</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)]">
            {tratamento?.totais?.trabalhado_formatado ?? '—'}
          </span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Previsto</span>
          <span className="t-stat-sm font-mono text-[var(--p-muted)]">
            {tratamento?.totais?.previsto_formatado ?? '—'}
          </span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Saldo</span>
          <span
            className={`t-stat-sm font-mono ${
              (tratamento?.totais?.saldo_banco_formatado ?? '').startsWith('-')
                ? 'text-[var(--danger)]'
                : 'text-[var(--ok)]'
            }`}
          >
            {tratamento?.totais?.saldo_banco_formatado ?? '00:00'}
          </span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-8">
      <PageMasthead
        eyebrow={isColaborador ? 'Minha Folha & Banco de Horas' : 'Espelho Eletrônico · REP-P'}
        title={isColaborador ? 'Minha Folha de Ponto' : 'Espelho de Ponto Eletrônico'}
        lead="Conferência contínua de jornada, banco de horas, afastamentos e assinatura eletrônica."
        factLabel={`Período: ${periodoExibido}`}
        factValue={tratamento?.totais?.trabalhado_formatado ?? '00:00'}
        action={
          <div className="flex flex-wrap items-center gap-2.5">
            {!isColaborador && colaboradores && colaboradores.length > 0 && (
              <div className="flex items-center gap-1.5 bg-[var(--p-card)] border border-[var(--p-line)] rounded-[var(--r-btn)] px-3 py-1.5 text-xs">
                <User className="w-3.5 h-3.5 text-[var(--p-muted)]" />
                <select
                  id="select-colaborador-lider"
                  value={activeColabId}
                  onChange={(e) => setSelectedColabId(Number(e.target.value))}
                  className="bg-transparent font-medium text-[var(--p-ink)] focus:outline-none cursor-pointer max-w-[180px] truncate"
                >
                  {colaboradores.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.nome} ({c.matricula})
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="relative">
              <Button
                type="button"
                id="btn-baixar-extrato"
                variant="outline"
                size="sm"
                onClick={() => setIsExportDropdownOpen((prev) => !prev)}
                disabled={isDownloading || isLoading}
              >
                <Download className={`w-3.5 h-3.5 mr-1.5 ${isDownloading ? 'animate-bounce' : ''}`} />
                <span>{isDownloading ? 'Baixando...' : 'Baixar Extrato'}</span>
                <ChevronDown className="w-3 h-3 ml-1 opacity-70" />
              </Button>

              {isExportDropdownOpen && (
                <div className="absolute left-0 sm:right-0 sm:left-auto mt-2 w-64 rounded-[var(--r-lg)] bg-[var(--p-card)] border border-[var(--p-line)] shadow-[var(--shadow-float)] p-2 z-50 space-y-1">
                  <div className="px-2.5 py-1 t-micro text-[var(--p-muted)] uppercase">
                    Extrato do Espelho Completo
                  </div>
                  <button
                    type="button"
                    id="btn-export-pdf"
                    onClick={() => handleDownload('pdf')}
                    className="w-full flex items-center gap-2.5 px-3 py-2 rounded-[var(--r-md)] text-xs font-medium text-[var(--p-ink)] hover:bg-[var(--p-surface)] transition-colors text-left cursor-pointer"
                  >
                    <FileText className="w-4 h-4 text-[var(--p-seal)] shrink-0" />
                    <div>
                      <div className="font-semibold">Extrato Oficial em PDF</div>
                      <div className="t-micro text-[var(--p-muted)]">Espelho com cadeia SHA-256</div>
                    </div>
                  </button>
                  <button
                    type="button"
                    id="btn-export-xlsx"
                    onClick={() => handleDownload('xlsx')}
                    className="w-full flex items-center gap-2.5 px-3 py-2 rounded-[var(--r-md)] text-xs font-medium text-[var(--p-ink)] hover:bg-[var(--p-surface)] transition-colors text-left cursor-pointer"
                  >
                    <FileSpreadsheet className="w-4 h-4 text-[var(--ok)] shrink-0" />
                    <div>
                      <div className="font-semibold">Planilha Excel (XLSX)</div>
                      <div className="t-micro text-[var(--p-muted)]">Dados diários e resumo apurado</div>
                    </div>
                  </button>
                  <button
                    type="button"
                    id="btn-export-csv"
                    onClick={() => handleDownload('csv')}
                    className="w-full flex items-center gap-2.5 px-3 py-2 rounded-[var(--r-md)] text-xs font-medium text-[var(--p-ink)] hover:bg-[var(--p-surface)] transition-colors text-left cursor-pointer"
                  >
                    <FileCheck className="w-4 h-4 text-[var(--info)] shrink-0" />
                    <div>
                      <div className="font-semibold">Arquivo CSV Estruturado</div>
                      <div className="t-micro text-[var(--p-muted)]">Delimitado por ponto e vírgula</div>
                    </div>
                  </button>
                  <div className="border-t border-[var(--p-line)] my-1" />
                  <button
                    type="button"
                    id="btn-imprimir-espelho"
                    onClick={() => {
                      setIsExportDropdownOpen(false);
                      window.print();
                    }}
                    className="w-full flex items-center gap-2.5 px-3 py-2 rounded-[var(--r-md)] text-xs font-medium text-[var(--p-ink)] hover:bg-[var(--p-surface)] transition-colors text-left cursor-pointer"
                  >
                    <Printer className="w-4 h-4 text-[var(--p-muted)] shrink-0" />
                    <div>
                      <div className="font-semibold">Imprimir Espelho de Ponto</div>
                      <div className="t-micro text-[var(--p-muted)]">Impressão direta do navegador</div>
                    </div>
                  </button>
                </div>
              )}
            </div>

            {user?.colaborador_id && (
              <Button
                type="button"
                id="btn-abrir-atestado"
                size="sm"
                onClick={() => setIsAtestadoModalOpen(true)}
              >
                <Plus className="w-3.5 h-3.5 mr-1.5" />
                Enviar Atestado
              </Button>
            )}
          </div>
        }
        visual={mastheadVisual}
      />

      {/* Barra de Filtro de Período Flexível */}
      <Card className="p-4 rounded-[var(--r-lg)] border-[var(--p-line)] bg-[var(--p-card)]">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <div className="flex items-center bg-[var(--p-surface)] p-0.5 rounded-[var(--r-btn)] border border-[var(--p-line)] text-xs">
              <button
                type="button"
                id="btn-filtro-mes"
                onClick={() => setTipoFiltro('mes')}
                className={`px-3 py-1.5 rounded-[var(--r-btn)] font-medium transition-colors cursor-pointer inline-flex items-center gap-1.5 ${
                  tipoFiltro === 'mes'
                    ? 'bg-[var(--p-card)] text-[var(--p-accent)] border border-[var(--p-line)]'
                    : 'text-[var(--p-muted)] hover:text-[var(--p-ink)]'
                }`}
              >
                <Calendar className="w-3.5 h-3.5" />
                <span>Por Mês</span>
              </button>
              <button
                type="button"
                id="btn-filtro-periodo"
                onClick={() => setTipoFiltro('periodo')}
                className={`px-3 py-1.5 rounded-[var(--r-btn)] font-medium transition-colors cursor-pointer inline-flex items-center gap-1.5 ${
                  tipoFiltro === 'periodo'
                    ? 'bg-[var(--p-card)] text-[var(--p-accent)] border border-[var(--p-line)]'
                    : 'text-[var(--p-muted)] hover:text-[var(--p-ink)]'
                }`}
              >
                <CalendarDays className="w-3.5 h-3.5" />
                <span>Período Personalizado</span>
              </button>
            </div>

            {tipoFiltro === 'mes' ? (
              <div className="flex items-center gap-1.5 bg-[var(--p-surface)] border border-[var(--p-line)] rounded-[var(--r-md)] px-3 py-1.5 text-xs">
                <Calendar className="w-3.5 h-3.5 text-[var(--p-muted)]" />
                <select
                  id="select-mes-ano"
                  value={mesAno}
                  onChange={(e) => setMesAno(e.target.value)}
                  className="bg-transparent font-medium text-[var(--p-ink)] focus:outline-none cursor-pointer"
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
                <div className="flex items-center gap-1.5 bg-[var(--p-surface)] border border-[var(--p-line)] rounded-[var(--r-md)] px-2.5 py-1 text-xs">
                  <span className="t-micro text-[var(--p-muted)]">De:</span>
                  <input
                    type="date"
                    id="input-data-inicio"
                    value={dataInicio}
                    onChange={(e) => setDataInicio(e.target.value)}
                    className="bg-transparent t-mono text-[var(--p-ink)] focus:outline-none cursor-pointer text-xs"
                  />
                </div>
                <div className="flex items-center gap-1.5 bg-[var(--p-surface)] border border-[var(--p-line)] rounded-[var(--r-md)] px-2.5 py-1 text-xs">
                  <span className="t-micro text-[var(--p-muted)]">Até:</span>
                  <input
                    type="date"
                    id="input-data-fim"
                    value={dataFim}
                    onChange={(e) => setDataFim(e.target.value)}
                    className="bg-transparent t-mono text-[var(--p-ink)] focus:outline-none cursor-pointer text-xs"
                  />
                </div>

                <div className="hidden lg:flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => aplicarPreset('2026-11-01', '2026-11-30')}
                    className="px-2.5 py-1 rounded-[var(--r-sm)] t-micro bg-[var(--p-surface)] hover:bg-[var(--p-bg)] border border-[var(--p-line)] text-[var(--p-muted)] hover:text-[var(--p-ink)] transition-colors cursor-pointer"
                  >
                    Mês Atual
                  </button>
                  <button
                    type="button"
                    onClick={() => aplicarPreset('2026-10-01', '2026-10-31')}
                    className="px-2.5 py-1 rounded-[var(--r-sm)] t-micro bg-[var(--p-surface)] hover:bg-[var(--p-bg)] border border-[var(--p-line)] text-[var(--p-muted)] hover:text-[var(--p-ink)] transition-colors cursor-pointer"
                  >
                    Mês Anterior
                  </button>
                  <button
                    type="button"
                    onClick={() => aplicarPreset('2026-10-16', '2026-11-15')}
                    className="px-2.5 py-1 rounded-[var(--r-sm)] t-micro bg-[var(--p-surface)] hover:bg-[var(--p-bg)] border border-[var(--p-line)] text-[var(--p-muted)] hover:text-[var(--p-ink)] transition-colors cursor-pointer"
                  >
                    Ciclo 16-15
                  </button>
                </div>
              </div>
            )}
          </div>

          <div className="t-mono text-xs text-[var(--p-muted)] flex items-center gap-2">
            <span>Período:</span>
            <span className="font-semibold text-[var(--p-ink)]">{periodoExibido}</span>
            {tratamento?.dias && (
              <Badge variant="outline" className="t-micro">
                {tratamento.dias.length} dias apurados
              </Badge>
            )}
          </div>
        </div>
      </Card>

      {/* Navegação de Abas */}
      <CockpitTabs
        value={activeTab}
        onValueChange={(v) => setActiveTab(v as typeof activeTab)}
        tabs={[
          { id: 'espelho', label: 'Folha & Batidas' },
          {
            id: 'assinar',
            label: 'Assinar Folha',
            hint: tratamento?.versao ? `v${tratamento.versao}` : undefined,
          },
          {
            id: 'atestados',
            label: 'Atestados & Afastamentos',
            hint: meusAtestados.length > 0 ? String(meusAtestados.length) : undefined,
          },
          {
            id: 'ferias',
            label: 'Minhas Férias',
            hint: meuSaldoFerias ? `${meuSaldoFerias.saldo_total_disponivel}d` : undefined,
          },
        ]}
      />

      {feedbackMsg && (
        <div className="p-3.5 rounded-[var(--r-md)] text-xs font-medium bg-[var(--ok)]/10 text-[var(--ok)] border border-[var(--ok)]/35 flex items-center justify-between">
          <span>{feedbackMsg}</span>
          <button
            type="button"
            onClick={() => setFeedbackMsg(null)}
            className="t-micro hover:underline cursor-pointer"
          >
            Fechar
          </button>
        </div>
      )}

      {errorMsg && (
        <div className="p-3.5 rounded-[var(--r-md)] text-xs font-medium bg-[var(--danger)]/10 text-[var(--danger)] border border-[var(--danger)]/35 flex items-center justify-between">
          <span>{errorMsg}</span>
          <button
            type="button"
            onClick={() => setErrorMsg(null)}
            className="t-micro hover:underline cursor-pointer"
          >
            Fechar
          </button>
        </div>
      )}

      {error && (
        <div className="p-4 rounded-[var(--r-md)] text-xs bg-[var(--danger)]/10 text-[var(--danger)] border border-[var(--danger)]/35 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>Erro ao carregar folha de ponto: {(error as any).message}</span>
        </div>
      )}

      {activeTab === 'espelho' && (
        isLoading ? (
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <Skeleton className="h-24 md:col-span-2" />
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
            </div>
            <Skeleton className="h-64" />
          </div>
        ) : tratamento ? (
          <div className="space-y-5">
            {/* Resumo do Colaborador & Totais */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <Card className="p-4 md:col-span-2 bg-[var(--p-card)] border-[var(--p-line)]">
                <div className="t-label text-[var(--p-muted)]">Colaborador</div>
                <div className="t-h3 text-[var(--p-ink)] mt-1">{tratamento.colaborador.nome}</div>
                <div className="t-micro text-[var(--p-muted)] mt-1 flex flex-wrap gap-2">
                  <span>Mat: {tratamento.colaborador.matricula}</span>
                  <span>·</span>
                  <span>Cargo: {tratamento.colaborador.cargo}</span>
                  <span>·</span>
                  <span>CPF: {tratamento.colaborador.cpf_mascarado}</span>
                </div>
              </Card>

              <Card className="p-4 bg-[var(--p-card)] border-[var(--p-line)]">
                <div className="t-label text-[var(--p-muted)]">Horas Trabalhadas</div>
                <div className="t-stat-sm font-mono text-[var(--p-ink)] mt-1">
                  {tratamento.totais.trabalhado_formatado}
                </div>
                <div className="t-micro text-[var(--p-muted)] mt-1">
                  Previsto: {tratamento.totais.previsto_formatado}
                </div>
              </Card>

              <Card className="p-4 bg-[var(--p-card)] border-[var(--p-line)]">
                <div className="t-label text-[var(--p-muted)]">Saldo Banco de Horas</div>
                <div
                  className={`t-stat-sm font-mono mt-1 ${
                    (tratamento.totais?.saldo_banco_formatado ?? '').startsWith('-')
                      ? 'text-[var(--danger)]'
                      : 'text-[var(--ok)]'
                  }`}
                >
                  {tratamento.totais?.saldo_banco_formatado ?? '00:00'}
                </div>
                <div className="t-micro text-[var(--p-muted)] mt-1">
                  Faltas: {tratamento.totais.faltas_dias} dia(s)
                </div>
              </Card>
            </div>

            {/* Tabela de Marcações Diárias */}
            <Card className="p-5 bg-[var(--p-card)] border-[var(--p-line)]">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-[var(--p-line)]">
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4 text-[var(--p-accent)]" />
                  <h2 className="text-sm font-semibold text-[var(--p-ink)]">
                    Detalhamento de Apuração Diária ({periodoExibido})
                  </h2>
                </div>
                <Badge variant="outline" className="t-micro">
                  Escala: {tratamento.colaborador.escala_tipo}
                </Badge>
              </div>

              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="t-label text-[var(--p-muted)] border-b border-[var(--p-line)]">
                    <tr>
                      <th className="py-2.5 px-3 font-medium">Data</th>
                      <th className="py-2.5 px-3 font-medium">Dia</th>
                      <th className="py-2.5 px-3 font-medium">Marcações Realizadas</th>
                      <th className="py-2.5 px-3 font-medium">Trabalhado</th>
                      <th className="py-2.5 px-3 font-medium">Previsto</th>
                      <th className="py-2.5 px-3 font-medium">Saldo</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--p-line)] t-mono text-xs">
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
                          <tr
                            key={d.data}
                            className={!d.eh_dia_util ? 'opacity-70 bg-[var(--p-surface)]' : ''}
                          >
                            <td className="py-3 px-3 font-medium text-[var(--p-ink)]">
                              {formatDataBr(d.data)}
                            </td>
                            <td className="py-3 px-3 capitalize text-[var(--p-muted)]">
                              {d.dia_semana || ''}
                            </td>
                            <td className="py-3 px-3">
                              {marcacoes.length > 0 ? (
                                <div className="flex flex-wrap gap-1">
                                  {marcacoes.map((m: string, idx: number) => (
                                    <span
                                      key={idx}
                                      className="px-2 py-0.5 rounded-[var(--r-sm)] bg-[var(--p-surface)] border border-[var(--p-line)] text-[var(--p-ink)] font-medium"
                                    >
                                      {m}
                                    </span>
                                  ))}
                                  {d.alerta_auditoria && (
                                    <StatusChip variant="warn" label={d.alerta_auditoria} />
                                  )}
                                </div>
                              ) : isFuture ? (
                                <span className="text-[var(--p-muted)] italic text-[11px]">
                                  {d.eh_dia_util ? 'Jornada Futura' : 'Folga / DSR'}
                                </span>
                              ) : (
                                <span className="text-[var(--p-muted)] italic">
                                  {d.eh_dia_util ? 'Sem registro' : 'Folga / DSR'}
                                </span>
                              )}
                            </td>
                            <td className="py-3 px-3 font-medium text-[var(--p-ink)]">
                              {trabalhadoFmt}
                            </td>
                            <td className="py-3 px-3 text-[var(--p-muted)]">{previstoFmt}</td>
                            <td
                              className={`py-3 px-3 font-semibold ${
                                isFuture
                                  ? 'text-[var(--p-muted)]'
                                  : isNegativo
                                  ? 'text-[var(--danger)]'
                                  : 'text-[var(--ok)]'
                              }`}
                            >
                              {saldoFmt}
                            </td>
                          </tr>
                        );
                      })
                    ) : (
                      <tr>
                        <td colSpan={6} className="py-8 text-center text-[var(--p-muted)] text-xs">
                          Nenhuma apuração gravada para esta competência.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>

              {/* Carimbo de Assinatura Eletrônica Bilateral */}
              {(tratamento.assinado ||
                tratamento.status_assinatura === 'CONTESTADO' ||
                tratamento.assinado_gestor) && (
                <div className="mt-6 pt-4 border-t border-[var(--p-line)] bg-[var(--p-surface)] p-4 rounded-[var(--r-lg)] space-y-3">
                  <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
                    <div className="flex items-center gap-3">
                      <div className="w-9 h-9 rounded-[var(--r-md)] bg-[var(--p-card)] border border-[var(--p-line)] text-[var(--p-seal)] flex items-center justify-center">
                        <ShieldCheck className="w-5 h-5" />
                      </div>
                      <div>
                        <div className="text-xs font-semibold text-[var(--p-ink)] flex flex-wrap items-center gap-2">
                          <span>
                            {tratamento.status_assinatura === 'HOMOLOGADO'
                              ? 'Folha Homologada Bilateralmente'
                              : tratamento.status_assinatura === 'CONTESTADO'
                              ? 'Espelho Contestado pelo Colaborador'
                              : 'Espelho de Ponto Assinado Eletronicamente'}
                          </span>
                          <SealMark
                            integro={tratamento.status_assinatura !== 'CONTESTADO'}
                            label={`v${tratamento.versao ?? 1} · ${tratamento.status_assinatura || 'AGUARDANDO_GESTOR'}`}
                          />
                        </div>
                        <div className="t-micro text-[var(--p-muted)] mt-0.5">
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
                      className="text-xs font-medium text-[var(--p-accent)] hover:underline cursor-pointer"
                    >
                      Ver trilha de hashes →
                    </button>
                  </div>

                  {tratamento.motivo_contestacao && (
                    <div className="text-xs text-[var(--danger)] bg-[var(--danger)]/10 border border-[var(--danger)]/35 rounded-[var(--r-md)] px-3 py-2">
                      Contestação registrada: {tratamento.motivo_contestacao}
                    </div>
                  )}

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {tratamento.hash_integridade && (
                      <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-card)] border border-[var(--p-line)]">
                        <HashCopy hash={tratamento.hash_integridade} label="SHA-256 Colab" />
                      </div>
                    )}
                    {tratamento.hash_contra_assinatura && (
                      <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-card)] border border-[var(--p-line)]">
                        <HashCopy hash={tratamento.hash_contra_assinatura} label="SHA-256 Gestor" />
                      </div>
                    )}
                  </div>
                </div>
              )}
            </Card>
          </div>
        ) : null
      )}

      {activeTab === 'assinar' && (
        <div className="space-y-5">
          {isLoading ? (
            <Skeleton className="h-64" />
          ) : tratamento ? (
            <>
              <Card className="p-6 rounded-[var(--r-xl)] border-[var(--p-line)] bg-[var(--p-card)] space-y-5">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <h2 className="t-h3 text-[var(--p-ink)]">
                        Homologação da Folha — {tratamento.mes_ano}
                      </h2>
                      <Badge variant="outline" className="t-micro">
                        v{tratamento.versao ?? 1}
                      </Badge>
                    </div>
                    <p className="text-xs text-[var(--p-muted)] mt-1">
                      Confira seus totais ({tratamento.totais.trabalhado_formatado} trabalhadas · saldo{' '}
                      {tratamento.totais.saldo_banco_formatado}) antes de assinar ou registrar contestação.
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2.5">
                    {!tratamento.assinado &&
                      tratamento.status_assinatura !== 'CONTESTADO' &&
                      (user?.colaborador_id === activeColabId || !isColaborador) && (
                        <>
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => setIsContestarModalOpen(true)}
                            disabled={contestarMutation.isPending}
                            className="border-[var(--danger)]/40 text-[var(--danger)] hover:bg-[var(--danger)]/10"
                          >
                            <MessageSquareWarning className="w-3.5 h-3.5 mr-1.5" />
                            Contestar Espelho
                          </Button>

                          <Button
                            type="button"
                            size="sm"
                            onClick={() => assinarMutation.mutate()}
                            disabled={assinarMutation.isPending}
                          >
                            <CheckCircle2 className="w-3.5 h-3.5 mr-1.5" />
                            {assinarMutation.isPending
                              ? 'Registrando...'
                              : 'Confirmar Assinatura Eletrônica'}
                          </Button>
                        </>
                      )}

                    {tratamento.assinado &&
                      tratamento.status_assinatura === 'AGUARDANDO_GESTOR' &&
                      (user?.colaborador_id === activeColabId || !isColaborador) && (
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={() => setIsContestarModalOpen(true)}
                          disabled={contestarMutation.isPending}
                          className="border-[var(--danger)]/40 text-[var(--danger)] hover:bg-[var(--danger)]/10"
                        >
                          <MessageSquareWarning className="w-3.5 h-3.5 mr-1.5" />
                          Contestar Espelho
                        </Button>
                      )}
                  </div>
                </div>

                {/* Etapas Visuais */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                  <div className="p-4 rounded-[var(--r-lg)] border border-[var(--p-line)] bg-[var(--p-surface)]">
                    <div className="t-label text-[var(--p-muted)]">1. Assinatura Colaborador</div>
                    <div className="mt-1 font-semibold text-[var(--p-ink)]">
                      {tratamento.assinado
                        ? 'Assinado'
                        : tratamento.status_assinatura === 'CONTESTADO'
                        ? 'Contestado'
                        : 'Pendente'}
                    </div>
                    <div className="t-micro text-[var(--p-muted)] mt-1">
                      {tratamento.data_assinatura || 'Aguardando confirmação'}
                    </div>
                  </div>

                  <div className="p-4 rounded-[var(--r-lg)] border border-[var(--p-line)] bg-[var(--p-surface)]">
                    <div className="t-label text-[var(--p-muted)]">2. Contra-Assinatura Gestor</div>
                    <div className="mt-1 font-semibold text-[var(--p-ink)]">
                      {tratamento.assinado_gestor ? 'Homologado' : 'Aguardando Gestor'}
                    </div>
                    <div className="t-micro text-[var(--p-muted)] mt-1">
                      {tratamento.data_assinatura_gestor || 'Após aceite do colaborador'}
                    </div>
                  </div>

                  <div className="p-4 rounded-[var(--r-lg)] border border-[var(--p-line)] bg-[var(--p-surface)]">
                    <div className="t-label text-[var(--p-muted)]">Status Atual</div>
                    <div className="mt-1">
                      <StatusChip
                        variant={
                          tratamento.status_assinatura === 'HOMOLOGADO'
                            ? 'ok'
                            : tratamento.status_assinatura === 'CONTESTADO'
                            ? 'danger'
                            : 'info'
                        }
                        label={tratamento.status_assinatura || 'AGUARDANDO_COLABORADOR'}
                      />
                    </div>
                    {tratamento.motivo_contestacao && (
                      <div className="text-[11px] text-[var(--danger)] mt-2">
                        {tratamento.motivo_contestacao}
                      </div>
                    )}
                  </div>
                </div>

                {/* Hashes Criptográficos */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[11px]">
                  <div className="p-3.5 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)]">
                    {tratamento.hash_integridade ? (
                      <HashCopy hash={tratamento.hash_integridade} label="SHA-256 Colaborador" />
                    ) : (
                      <span className="t-micro text-[var(--p-muted)]">
                        SHA-256 Colaborador: Ainda não gerado
                      </span>
                    )}
                  </div>
                  <div className="p-3.5 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)]">
                    {tratamento.hash_contra_assinatura ? (
                      <HashCopy
                        hash={tratamento.hash_contra_assinatura}
                        label="Contra-Assinatura Gestor"
                      />
                    ) : (
                      <span className="t-micro text-[var(--p-muted)]">
                        Contra-Assinatura Gestor: Aguardando contra-assinatura
                      </span>
                    )}
                  </div>
                </div>
              </Card>

              {/* Histórico Aditivo de Versões */}
              <Card className="p-5 rounded-[var(--r-xl)] border-[var(--p-line)] bg-[var(--p-card)] space-y-3">
                <div className="flex items-center gap-2 text-sm font-semibold text-[var(--p-ink)]">
                  <History className="w-4 h-4 text-[var(--p-accent)]" />
                  <span>Histórico Imutável de Versões do Espelho</span>
                </div>

                {tratamento.versoes && tratamento.versoes.length > 0 ? (
                  <div className="space-y-2.5">
                    {tratamento.versoes.map((v) => (
                      <div
                        key={v.versao}
                        className="p-3.5 rounded-[var(--r-lg)] border border-[var(--p-line)] bg-[var(--p-surface)] flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs"
                      >
                        <div>
                          <div className="t-mono font-semibold text-[var(--p-ink)]">
                            Versão v{v.versao} · {v.status_assinatura} ({v.status})
                          </div>
                          {v.motivo_contestacao && (
                            <div className="text-[11px] text-[var(--danger)] mt-0.5">
                              Contestação: {v.motivo_contestacao}
                            </div>
                          )}
                        </div>
                        <div className="t-micro text-[var(--p-muted)] text-right space-y-0.5">
                          <div>
                            Colab:{' '}
                            {v.hash_integridade_espelho
                              ? `${v.hash_integridade_espelho.slice(0, 20)}…`
                              : '—'}
                          </div>
                          <div>
                            Gestor:{' '}
                            {v.hash_contra_assinatura
                              ? `${v.hash_contra_assinatura.slice(0, 20)}…`
                              : '—'}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <EmptyState
                    title="Sem versões fechadas"
                    description="Competência em apuração inicial (nenhuma versão emitida ainda)."
                  />
                )}
              </Card>
            </>
          ) : null}
        </div>
      )}

      {activeTab === 'atestados' && (
        <Card className="p-5 rounded-[var(--r-xl)] border-[var(--p-line)] bg-[var(--p-card)] space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="t-h3 text-[var(--p-ink)]">
                Meus Atestados Médicos &amp; Afastamentos
              </h2>
              <p className="text-xs text-[var(--p-muted)] mt-0.5">
                Sigilo médico LGPD Art. 11 garantido: CID e documento digitalizado ficam restritos a você e ao RH/Admin.
              </p>
            </div>
            {user?.colaborador_id && (
              <Button
                type="button"
                size="sm"
                onClick={() => setIsAtestadoModalOpen(true)}
                className="self-start"
              >
                <Plus className="w-3.5 h-3.5 mr-1.5" /> Novo Atestado
              </Button>
            )}
          </div>

          {meusAtestados.length === 0 ? (
            <EmptyState
              title="Nenhum atestado enviado"
              description="Seus atestados e declarações de afastamento aparecerão aqui."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-[var(--p-line)] t-label text-[var(--p-muted)]">
                    <th className="py-2.5 px-3 font-medium">Período</th>
                    <th className="py-2.5 px-3 font-medium">Justificativa</th>
                    <th className="py-2.5 px-3 font-medium">CID / Médico</th>
                    <th className="py-2.5 px-3 font-medium">Status</th>
                    <th className="py-2.5 px-3 font-medium">Anexo</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--p-line)]">
                  {meusAtestados.map((at) => (
                    <tr key={at.id}>
                      <td className="py-3 px-3 t-mono font-medium text-[var(--p-ink)]">
                        {formatDataBr(at.data_inicio)} a {formatDataBr(at.data_fim)}
                        {at.horas_abono > 0 && (
                          <div className="t-micro text-[var(--p-muted)]">
                            {at.horas_abono}h parciais
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-3 text-[var(--p-ink)]">{at.justificativa}</td>
                      <td className="py-3 px-3 t-mono text-[11px] text-[var(--p-ink)]">
                        <div>CID: {at.cid || 'Não informado'}</div>
                        {at.nome_medico && (
                          <div className="text-[var(--p-muted)]">
                            {at.nome_medico} {at.crm_medico ? `(${at.crm_medico})` : ''}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-3">
                        <StatusChip
                          variant={
                            at.status === 'APROVADO'
                              ? 'ok'
                              : at.status === 'RECUSADO' || at.status === 'REJEITADO'
                              ? 'danger'
                              : 'info'
                          }
                          label={at.status}
                        />
                      </td>
                      <td className="py-3 px-3 t-mono text-[11px]">
                        {at.arquivo_id ? (
                          <button
                            type="button"
                            onClick={async () => {
                              try {
                                await downloadBlob(
                                  `/api/atestados/${at.id}/anexo`,
                                  at.arquivo_nome || `atestado-${at.id}`
                                );
                              } catch {
                                // download falhou silenciosamente
                              }
                            }}
                            className="text-[var(--p-accent)] hover:underline cursor-pointer"
                          >
                            {at.arquivo_nome || 'Ver anexo'}
                          </button>
                        ) : (
                          <span className="text-[var(--p-muted)]">—</span>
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
            <Card className="p-5 rounded-[var(--r-lg)] border-[var(--p-line)] bg-[var(--p-card)]">
              <div className="t-label text-[var(--p-muted)]">Saldo Disponível</div>
              <div className="t-stat-sm font-mono text-[var(--p-accent)] mt-1">
                {meuSaldoFerias?.saldo_total_disponivel ?? 0} dias
              </div>
            </Card>
            <Card className="p-5 rounded-[var(--r-lg)] border-[var(--p-line)] bg-[var(--p-card)] md:col-span-2">
              <div className="t-label text-[var(--p-muted)] mb-2">Períodos Aquisitivos</div>
              <div className="space-y-2 text-xs">
                {(meuSaldoFerias?.periodos_aquisitivos || []).map((pa) => (
                  <div
                    key={pa.id}
                    className="flex flex-wrap items-center justify-between gap-2 p-2.5 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]"
                  >
                    <span className="t-mono font-medium text-[var(--p-ink)]">
                      {formatDataBr(pa.inicio_periodo)} — {formatDataBr(pa.fim_periodo)}
                    </span>
                    <span className="t-mono text-[var(--p-muted)]">
                      Limite: {formatDataBr(pa.data_limite_concessao)} · Restante: {pa.saldo_disponivel}d
                    </span>
                    <Badge variant="outline" className="t-micro">
                      {pa.alerta_nivel}
                    </Badge>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          <Card className="p-5 rounded-[var(--r-xl)] border-[var(--p-line)] bg-[var(--p-card)] space-y-4">
            <h2 className="t-h3 text-[var(--p-ink)]">Solicitar Programação de Férias (CLT)</h2>
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end text-xs">
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Início</label>
                <input
                  type="date"
                  value={feriasDataInicio}
                  onChange={(e) => setFeriasDataInicio(e.target.value)}
                  className={`w-full t-mono ${inputClass}`}
                />
              </div>
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Dias de Gozo</label>
                <input
                  type="number"
                  min={5}
                  max={30}
                  value={feriasDiasGozo}
                  onChange={(e) => setFeriasDiasGozo(Number(e.target.value))}
                  className={`w-full t-mono ${inputClass}`}
                />
              </div>
              <label className="inline-flex items-center gap-2 font-medium text-[var(--p-ink)] py-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={feriasAbono}
                  onChange={(e) => setFeriasAbono(e.target.checked)}
                  className="rounded border-[var(--p-line-strong)]"
                />
                Vender 10d (Abono)
              </label>
              <Button
                type="button"
                size="sm"
                disabled={!feriasDataInicio || solicitarFeriasMutation.isPending}
                onClick={() => solicitarFeriasMutation.mutate()}
              >
                {solicitarFeriasMutation.isPending ? 'Enviando...' : 'Solicitar Férias'}
              </Button>
            </div>

            {(minhasFeriasData?.solicitacoes || []).length > 0 && (
              <div className="overflow-x-auto pt-2">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-[var(--p-line)] t-label text-[var(--p-muted)]">
                      <th className="py-2 px-3 font-medium">Período</th>
                      <th className="py-2 px-3 font-medium">Dias</th>
                      <th className="py-2 px-3 font-medium">Abono</th>
                      <th className="py-2 px-3 font-medium">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--p-line)]">
                    {(minhasFeriasData?.solicitacoes || []).map((sol) => (
                      <tr key={sol.id}>
                        <td className="py-2.5 px-3 t-mono font-medium text-[var(--p-ink)]">
                          {formatDataBr(sol.data_inicio)} a {formatDataBr(sol.data_fim)}
                        </td>
                        <td className="py-2.5 px-3 t-mono text-[var(--p-ink)]">
                          {sol.dias_solicitados}d
                        </td>
                        <td className="py-2.5 px-3 t-mono text-[var(--p-muted)]">
                          {sol.dias_abono}d
                        </td>
                        <td className="py-2.5 px-3">
                          <StatusChip
                            variant={
                              sol.status === 'APROVADA' || sol.status === 'APROVADO'
                                ? 'ok'
                                : sol.status === 'RECUSADA' || sol.status === 'REJEITADO'
                                ? 'danger'
                                : 'info'
                            }
                            label={sol.status}
                          />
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
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--p-ink)]/60 backdrop-blur-xs p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-md rounded-[var(--r-xl)] border border-[var(--p-line)] bg-[var(--p-card)] p-6 shadow-[var(--shadow-float)] space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="t-h3 text-[var(--p-ink)] flex items-center gap-2">
                <MessageSquareWarning className="w-4 h-4 text-[var(--danger)]" />
                Contestar Espelho ({mesAno})
              </h3>
              <button
                type="button"
                onClick={() => setIsContestarModalOpen(false)}
                aria-label="Fechar"
                className="p-1.5 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:bg-[var(--p-surface)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs text-[var(--p-muted)]">
              Descreva a divergência encontrada na apuração para que o gestor/RH emita uma versão retificada sem apagar o histórico anterior.
            </p>
            <textarea
              rows={4}
              value={motivoContestacao}
              onChange={(e) => setMotivoContestacao(e.target.value)}
              placeholder="Ex.: Falta computada em 12/11 mesmo com ajuste aprovado ou horas extras divergentes."
              className={`w-full ${inputClass}`}
            />
            <div className="flex justify-end gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setIsContestarModalOpen(false)}
              >
                Cancelar
              </Button>
              <Button
                type="button"
                variant="destructive"
                size="sm"
                disabled={motivoContestacao.trim().length < 5 || contestarMutation.isPending}
                onClick={() => contestarMutation.mutate(motivoContestacao.trim())}
              >
                {contestarMutation.isPending ? 'Enviando...' : 'Registrar Contestação'}
              </Button>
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
