import React, { useState, useEffect } from 'react';
import {
  Calendar,
  Clock,
  Sparkles,
  AlertCircle,
  Plus,
  ShieldAlert,
  Users,
  RefreshCw,
  ShieldCheck,
  Activity,
  Layers,
} from 'lucide-react';
import { useAuthStore } from '@/core/auth/auth-store';
import { escalasApi } from '../api';
import { EscalaHeatmap } from '../components/EscalaHeatmap';
import { HomologacaoDrawer } from '../components/HomologacaoDrawer';
import { EmergenciaModal } from '../components/EmergenciaModal';
import { NovaSolicitacaoModal } from '../components/NovaSolicitacaoModal';
import { NovoTurnoModal } from '../components/NovoTurnoModal';
import { ElaborarEscalaModal } from '../components/ElaborarEscalaModal';
import { EscalaModalidadeDrawer } from '../components/EscalaModalidadeDrawer';
import type {
  HeatmapResponse,
  TurnoTrabalho,
  SolicitacaoEscala,
} from '../types';

function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return 'OP';
  const first = parts[0][0] ?? '';
  const last = parts.length > 1 ? parts[parts.length - 1][0] : '';
  return (first + last).toUpperCase();
}

export const EscalasPage: React.FC = () => {
  const { user } = useAuthStore();
  const isGestor = user?.role === 'gestor' || user?.role === 'admin';
  const colaboradorId = user?.colaborador_id || 1;

  const [activeTab, setActiveTab] = useState<'heatmap' | 'solicitacoes' | 'turnos'>('heatmap');
  const [currentMonth, setCurrentMonth] = useState<string>(() => {
    const hoje = new Date();
    return `${hoje.getFullYear()}-${String(hoje.getMonth() + 1).padStart(2, '0')}`;
  });
  const [selectedTurnoId, setSelectedTurnoId] = useState<number | undefined>(undefined);

  // Estados dos Dados
  const [heatmapData, setHeatmapData] = useState<HeatmapResponse | null>(null);
  const [turnos, setTurnos] = useState<TurnoTrabalho[]>([]);
  const [solicitacoes, setSolicitacoes] = useState<SolicitacaoEscala[]>([]);
  const [loading, setLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Modais e Drawers
  const [selectedSolicitacaoHomologar, setSelectedSolicitacaoHomologar] = useState<SolicitacaoEscala | null>(null);
  const [emergenciaModalOpen, setEmergenciaModalOpen] = useState(false);
  const [emergenciaPreload, setEmergenciaPreload] = useState<{ dia: string; turnoId: number }>({ dia: '', turnoId: 1 });
  const [novaSolicitacaoModalOpen, setNovaSolicitacaoModalOpen] = useState(false);
  const [solicitacaoPreload, setSolicitacaoPreload] = useState<{ dia: string; turnoId: number }>({ dia: '', turnoId: 1 });
  const [novoTurnoModalOpen, setNovoTurnoModalOpen] = useState(false);
  const [turnoParaEditar, setTurnoParaEditar] = useState<TurnoTrabalho | null>(null);
  const [elaborarEscalaModalOpen, setElaborarEscalaModalOpen] = useState(false);
  const [selectedModalidadeDrawer, setSelectedModalidadeDrawer] = useState<string | null>(null);

  // Carregar dados principais
  const carregarDados = async () => {
    setLoading(true);
    setErrorMessage(null);

    try {
      const [turnosRes, heatmapRes, solicitacoesRes] = await Promise.all([
        escalasApi.getTurnos(),
        escalasApi.getHeatmap(currentMonth, selectedTurnoId),
        escalasApi.getSolicitacoes(isGestor ? undefined : colaboradorId),
      ]);

      setTurnos(turnosRes);
      setHeatmapData(heatmapRes);
      setSolicitacoes(solicitacoesRes);
    } catch (err: any) {
      setErrorMessage(err.message || 'Erro ao carregar dados operacionais da escala.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    carregarDados();
  }, [currentMonth, selectedTurnoId]);

  // Handlers para ações rápidas a partir do Heatmap
  const handleOpenEmergencia = (dia: string, turnoId: number) => {
    setEmergenciaPreload({ dia, turnoId });
    setEmergenciaModalOpen(true);
  };

  const handleOpenNovaSolicitacao = (dia: string, turnoId: number) => {
    setSolicitacaoPreload({ dia, turnoId });
    setNovaSolicitacaoModalOpen(true);
  };

  // Mock básico de operadores para seleção de emergência baseado nos colaboradores
  const colaboradoresMock = [
    { id: 1, nome: 'Victor Lacerda (Operador N1)' },
    { id: 2, nome: 'Ana Souza (Operadora N1)' },
    { id: 3, nome: 'Carlos Mendes (Operador N2)' },
  ];

  // Métricas agregadas para a barra de telemetria
  const totalDiasMes = heatmapData?.dias.length || 0;
  const totalCriticosMes = heatmapData?.dias.reduce((acc, d) => {
    return acc + d.turnos.filter((t) => t.status_quorum === 'CRITICO').length;
  }, 0) || 0;
  const totalAtencaoMes = heatmapData?.dias.reduce((acc, d) => {
    return acc + d.turnos.filter((t) => t.status_quorum === 'ATENCAO').length;
  }, 0) || 0;
  const totalPendentes = solicitacoes.filter((s) => s.status === 'PENDENTE').length;

  return (
    <div className="space-y-6">
      
      {/* Header Executivo da Página & Telemetria Flit */}
      <div className="card-taste relative overflow-hidden bg-white dark:bg-[#0D1524] p-6 sm:p-7 rounded-3xl border border-slate-200/90 dark:border-[#1E2D44] shadow-xs space-y-6">
        <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-5">
          <div className="space-y-1.5 max-w-2xl">
            <div className="flex items-center gap-2">
              <span className="p-1.5 rounded-lg bg-sky-500/10 text-sky-600 dark:text-sky-400">
                <ShieldCheck className="w-4 h-4" />
              </span>
              <span className="text-[11px] font-mono font-bold tracking-widest text-sky-600 dark:text-sky-400 uppercase">
                Compliance Trabalhista & Escala Ininterrupta
              </span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-display font-extrabold tracking-tight text-slate-900 dark:text-white">
              Organizador Inteligente de Escalas & Plantões
            </h1>
            <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed font-sans">
              Grade contínua de 44h semanais com compensação de sábados e revezamento dominical estrito perante a CLT (Art. 386 / STF Tema 1024 e Lei 10.101/2000).
            </p>
          </div>

          {/* Botões de Ação Global com Microinterações */}
          <div className="flex items-center gap-3 w-full sm:w-auto flex-wrap">
            <button
              onClick={() => {
                setSolicitacaoPreload({ dia: new Date().toISOString().split('T')[0], turnoId: 1 });
                setNovaSolicitacaoModalOpen(true);
              }}
              className="btn-pressable flex-1 sm:flex-initial px-4 py-2.5 text-xs font-bold rounded-xl bg-sky-600 hover:bg-sky-500 text-white shadow-xs shadow-sky-600/20 flex items-center justify-center gap-1.5 transition-all"
            >
              <Plus className="w-4 h-4" />
              Solicitar Permuta / Folga
            </button>

            {isGestor && (
              <button
                onClick={() => setElaborarEscalaModalOpen(true)}
                className="btn-pressable flex-1 sm:flex-initial px-4 py-2.5 text-xs font-bold rounded-xl bg-sky-600 hover:bg-sky-500 text-white shadow-xs shadow-sky-600/20 flex items-center justify-center gap-1.5 transition-all cursor-pointer"
              >
                <Calendar className="w-4 h-4" />
                Elaborar Escala do Time
              </button>
            )}

            {isGestor && (
              <button
                onClick={() => {
                  setEmergenciaPreload({ dia: new Date().toISOString().split('T')[0], turnoId: 1 });
                  setEmergenciaModalOpen(true);
                }}
                className="btn-pressable flex-1 sm:flex-initial px-4 py-2.5 text-xs font-bold rounded-xl bg-rose-600 hover:bg-rose-500 text-white shadow-xs shadow-rose-600/20 flex items-center justify-center gap-1.5 transition-all"
              >
                <ShieldAlert className="w-4 h-4" />
                Alocar Emergência
              </button>
            )}
          </div>
        </div>

        {/* Barra de Telemetria Rápida (4 Indicadores Executivos) */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-4 border-t border-slate-100 dark:border-[#1E2D44]">
          <div className="p-3 rounded-2xl bg-slate-50/70 dark:bg-[#131E33]/60 border border-slate-200/80 dark:border-slate-800">
            <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-[10px] font-mono uppercase tracking-wider">
              <span>Turnos Ativos</span>
              <Layers className="w-3.5 h-3.5 text-sky-500" />
            </div>
            <div className="text-xl font-mono font-bold text-slate-900 dark:text-white mt-1 tabular-nums">
              {turnos.length} turnos
            </div>
          </div>

          <div className="p-3 rounded-2xl bg-slate-50/70 dark:bg-[#131E33]/60 border border-slate-200/80 dark:border-slate-800">
            <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-[10px] font-mono uppercase tracking-wider">
              <span>Dias Monitorados</span>
              <Calendar className="w-3.5 h-3.5 text-sky-500" />
            </div>
            <div className="text-xl font-mono font-bold text-slate-900 dark:text-white mt-1 tabular-nums">
              {totalDiasMes} dias
            </div>
          </div>

          <div className="p-3 rounded-2xl bg-slate-50/70 dark:bg-[#131E33]/60 border border-slate-200/80 dark:border-slate-800">
            <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-[10px] font-mono uppercase tracking-wider">
              <span>Déficits de Quórum</span>
              <AlertCircle className={`w-3.5 h-3.5 ${totalCriticosMes > 0 ? 'text-rose-500' : 'text-emerald-500'}`} />
            </div>
            <div className="flex items-baseline gap-1.5 mt-1">
              <span className={`text-xl font-mono font-bold tabular-nums ${totalCriticosMes > 0 ? 'text-rose-600 dark:text-rose-400' : 'text-emerald-600 dark:text-emerald-400'}`}>
                {totalCriticosMes}
              </span>
              <span className="text-[11px] font-mono text-slate-400">críticos</span>
              {totalAtencaoMes > 0 && (
                <span className="text-[10px] font-mono text-amber-600 dark:text-amber-400 font-bold ml-1">
                  • {totalAtencaoMes} atenção
                </span>
              )}
            </div>
          </div>

          <div className="p-3 rounded-2xl bg-slate-50/70 dark:bg-[#131E33]/60 border border-slate-200/80 dark:border-slate-800">
            <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-[10px] font-mono uppercase tracking-wider">
              <span>Fila de Trocas</span>
              <Activity className="w-3.5 h-3.5 text-amber-500" />
            </div>
            <div className="text-xl font-mono font-bold text-slate-900 dark:text-white mt-1 tabular-nums">
              {totalPendentes} pendentes
            </div>
          </div>
        </div>

        {/* Filtros Rápidos de Modalidades (Drilldown TASK-119) */}
        <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-slate-100 dark:border-[#1E2D44]">
          <div className="flex items-center gap-2">
            <span className="text-xs font-medium text-slate-500 dark:text-slate-400">Drilldown por Modalidade:</span>
            <div className="inline-flex items-center gap-1.5 flex-wrap">
              {['5x2', '6x1', '12x36'].map((mod) => (
                <button
                  key={mod}
                  type="button"
                  onClick={() => setSelectedModalidadeDrawer(mod)}
                  className="btn-pressable inline-flex items-center gap-1.5 px-3 py-1 rounded-xl text-xs font-mono font-bold bg-sky-500/10 text-sky-600 dark:text-sky-400 border border-sky-500/20 hover:bg-sky-500/20 hover:border-sky-500/40 transition-colors"
                >
                  <Users className="w-3.5 h-3.5" />
                  <span>Escala {mod}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Tabs de Navegação Estilo Pílula Flit */}
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div className="p-1 rounded-2xl bg-slate-200/70 dark:bg-[#0A101D] border border-slate-300/70 dark:border-[#1E2D44] inline-flex items-center gap-1 shadow-2xs">
          <button
            onClick={() => setActiveTab('heatmap')}
            className={`btn-pressable flex items-center gap-2 px-4 py-2 text-xs font-bold rounded-xl transition-all ${
              activeTab === 'heatmap'
                ? 'bg-white dark:bg-[#131E33] text-sky-600 dark:text-sky-400 shadow-xs border border-slate-200/60 dark:border-sky-500/30'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-white/40 dark:hover:bg-[#131E33]/40'
            }`}
          >
            <Calendar className="w-3.5 h-3.5" />
            Calendário & Heatmap da Grade
          </button>

          <button
            onClick={() => setActiveTab('solicitacoes')}
            className={`btn-pressable flex items-center gap-2 px-4 py-2 text-xs font-bold rounded-xl transition-all relative ${
              activeTab === 'solicitacoes'
                ? 'bg-white dark:bg-[#131E33] text-sky-600 dark:text-sky-400 shadow-xs border border-slate-200/60 dark:border-sky-500/30'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-white/40 dark:hover:bg-[#131E33]/40'
            }`}
          >
            <Users className="w-3.5 h-3.5" />
            Solicitações de Permuta & Folga
            {totalPendentes > 0 && (
              <span className="px-1.5 py-0.2 rounded-full bg-amber-500 text-white font-mono text-[9px] font-bold">
                {totalPendentes}
              </span>
            )}
          </button>

          <button
            onClick={() => setActiveTab('turnos')}
            className={`btn-pressable flex items-center gap-2 px-4 py-2 text-xs font-bold rounded-xl transition-all ${
              activeTab === 'turnos'
                ? 'bg-white dark:bg-[#131E33] text-sky-600 dark:text-sky-400 shadow-xs border border-slate-200/60 dark:border-sky-500/30'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-white/40 dark:hover:bg-[#131E33]/40'
            }`}
          >
            <Clock className="w-3.5 h-3.5" />
            Turnos & Quórum do Provedor
          </button>
        </div>

        {/* Indicador de Status do Ledger Operacional */}
        <div className="hidden sm:flex items-center gap-2 text-xs font-mono text-slate-500 dark:text-slate-400 bg-white dark:bg-[#0D1524] px-3.5 py-1.5 rounded-xl border border-slate-200/90 dark:border-[#1E2D44]">
          <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          <span>Motor de Decisão CLT: Ativo</span>
        </div>
      </div>

      {/* Alerta de Erro se houver */}
      {errorMessage && (
        <div className="p-4 rounded-2xl bg-rose-500/10 border border-rose-500/30 text-rose-600 dark:text-rose-400 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4" />
            <span>{errorMessage}</span>
          </div>
          <button
            onClick={carregarDados}
            className="font-bold underline hover:opacity-80 font-mono"
          >
            Tentar novamente
          </button>
        </div>
      )}

      {/* Conteúdo da Tab Ativa */}
      {loading && !heatmapData ? (
        <div className="py-20 flex flex-col items-center justify-center gap-3 text-slate-400">
          <RefreshCw className="w-8 h-8 animate-spin text-sky-500" />
          <span className="text-xs font-mono">Sincronizando grade operacional...</span>
        </div>
      ) : (
        <>
          {activeTab === 'heatmap' && heatmapData && (
            <EscalaHeatmap
              data={heatmapData}
              currentMonth={currentMonth}
              onMonthChange={setCurrentMonth}
              selectedTurnoId={selectedTurnoId}
              onSelectTurnoId={setSelectedTurnoId}
              onOpenEmergencia={handleOpenEmergencia}
              onOpenNovaSolicitacao={handleOpenNovaSolicitacao}
              isGestor={isGestor}
            />
          )}

          {activeTab === 'solicitacoes' && (
            <div className="card-taste bg-white dark:bg-[#0D1524] rounded-3xl border border-slate-200/90 dark:border-[#1E2D44] p-6 sm:p-7 shadow-xs">
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 pb-5 mb-5 border-b border-slate-100 dark:border-[#1E2D44]">
                <div>
                  <h3 className="text-base font-display font-bold text-slate-900 dark:text-white">
                    Fila de Solicitações de Escala & Permuta
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 font-sans mt-0.5">
                    Homologação em tempo real pelo supervisor com apoio do motor de conformidade legal CLT.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono font-semibold px-2.5 py-1 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                    Total: {solicitacoes.length} solicitações
                  </span>
                </div>
              </div>

              {solicitacoes.length === 0 ? (
                <div className="text-center py-16 text-slate-400 space-y-2">
                  <Users className="w-8 h-8 mx-auto text-slate-300 dark:text-slate-600" />
                  <p className="text-xs font-sans">Nenhuma solicitação de troca ou folga pendente no momento.</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {solicitacoes.map((solic) => {
                    const statusConfig = {
                      PENDENTE: {
                        label: 'PENDENTE',
                        class: 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30',
                      },
                      APROVADO: {
                        label: 'HOMOLOGADA',
                        class: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
                      },
                      RECUSADO: {
                        label: 'RECUSADA',
                        class: 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/30',
                      },
                      CANCELADO: {
                        label: 'CANCELADA',
                        class: 'bg-slate-500/10 text-slate-600 dark:text-slate-400 border-slate-500/30',
                      },
                    };

                    const cfg = statusConfig[solic.status] || statusConfig.PENDENTE;
                    const nomeColab = solic.colaborador_nome || `Colaborador #${solic.colaborador_id}`;

                    return (
                      <div
                        key={solic.id}
                        className="p-4 sm:p-5 rounded-2xl border border-slate-200/90 dark:border-[#1E2D44] bg-slate-50/60 dark:bg-[#131E33] flex flex-col md:flex-row items-start md:items-center justify-between gap-4 hover:border-sky-500/40 dark:hover:border-sky-500/40 transition-colors"
                      >
                        <div className="flex items-start gap-3.5">
                          {/* Avatar com Iniciais */}
                          <div className="w-10 h-10 rounded-xl bg-sky-500/10 dark:bg-sky-950/40 border border-sky-500/20 text-sky-600 dark:text-sky-400 flex items-center justify-center font-mono font-bold text-xs shrink-0 mt-0.5">
                            {initialsOf(nomeColab)}
                          </div>

                          <div className="space-y-1.5">
                            <div className="flex items-center gap-2 flex-wrap">
                              <span className="text-sm font-bold font-display text-slate-900 dark:text-white">
                                {nomeColab}
                              </span>
                              <span className="text-slate-400 text-xs">•</span>
                              <span className="text-xs font-mono font-bold text-sky-600 dark:text-sky-400">
                                {solic.tipo_solicitacao}
                              </span>
                              <span className={`px-2 py-0.5 rounded-full text-[10px] font-mono font-bold border ${cfg.class}`}>
                                {cfg.label}
                              </span>
                            </div>

                            <div className="flex items-center gap-4 text-xs text-slate-500 dark:text-slate-400 flex-wrap">
                              <span className="flex items-center gap-1.5">
                                <Calendar className="w-3.5 h-3.5 text-sky-500" />
                                Data do Plantão: <strong className="font-mono text-slate-800 dark:text-slate-200">{solic.data_solicitada}</strong>
                              </span>
                              {solic.substituto_nome && (
                                <span>
                                  Substituto: <strong className="text-slate-800 dark:text-slate-200">{solic.substituto_nome}</strong>
                                </span>
                              )}
                              {solic.data_folga_compensatoria && (
                                <span className="text-emerald-600 dark:text-emerald-400 font-medium">
                                  Folga: <strong className="font-mono">{solic.data_folga_compensatoria}</strong>
                                </span>
                              )}
                            </div>

                            {solic.motivo && (
                              <p className="text-xs text-slate-600 dark:text-slate-300 italic pt-0.5 font-sans">
                                "{solic.motivo}"
                              </p>
                            )}
                          </div>
                        </div>

                        {/* Ação de Homologação */}
                        <div className="flex items-center gap-2 w-full md:w-auto justify-end pt-2 md:pt-0">
                          {isGestor && solic.status === 'PENDENTE' && (
                            <button
                              onClick={() => setSelectedSolicitacaoHomologar(solic)}
                              className="btn-pressable px-4 py-2 text-xs font-bold rounded-xl bg-sky-600 hover:bg-sky-500 text-white shadow-xs shadow-sky-600/20 flex items-center gap-1.5 transition-all"
                            >
                              <Sparkles className="w-3.5 h-3.5" />
                              Avaliar com Motor
                            </button>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          {activeTab === 'turnos' && (
            <div className="space-y-6">
              {/* Barra de Ações de Gestão de Turnos & Quórum */}
              <div className="card-taste bg-white dark:bg-[#0D1524] rounded-3xl border border-slate-200/90 dark:border-[#1E2D44] p-6 shadow-xs flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                <div>
                  <h3 className="text-base font-display font-bold text-slate-900 dark:text-white">
                    Gestão de Turnos & Quórum do Time
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 font-sans mt-0.5">
                    Configure os horários de trabalho, pausas intrajornada (Art. 71 CLT) e o quórum mínimo de operadores por equipe.
                  </p>
                </div>
                {isGestor && (
                  <button
                    onClick={() => {
                      setTurnoParaEditar(null);
                      setNovoTurnoModalOpen(true);
                    }}
                    className="btn-pressable px-4 py-2 text-xs font-bold rounded-xl bg-sky-600 hover:bg-sky-500 text-white shadow-xs shadow-sky-600/20 flex items-center gap-1.5 transition-all cursor-pointer"
                  >
                    <Plus className="w-4 h-4" />
                    Novo Turno / Definir Quórum
                  </button>
                )}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {turnos.map((t) => (
                  <div
                    key={t.id}
                    className="card-taste bg-white dark:bg-[#0D1524] rounded-3xl border border-slate-200/90 dark:border-[#1E2D44] p-6 shadow-xs flex flex-col justify-between group"
                  >
                    <div className="space-y-4">
                      {/* Header do Turno */}
                      <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-[#1E2D44]">
                        <div className="flex items-center gap-2.5">
                          <span
                            className="w-3.5 h-3.5 rounded-full ring-2 ring-white dark:ring-[#0D1524] shadow-2xs"
                            style={{ backgroundColor: t.cor_identificadora || '#0284C7' }}
                          />
                          <h3 className="text-base font-display font-bold text-slate-900 dark:text-white">
                            {t.nome}
                          </h3>
                        </div>
                        <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                          ATIVO
                        </span>
                      </div>

                      {/* Especificações de Telemetria */}
                      <div className="space-y-2.5 text-xs">
                        <div className="flex items-center justify-between py-1 border-b border-slate-100/80 dark:border-slate-800/80">
                          <span className="text-slate-500 dark:text-slate-400">Horário Previsto:</span>
                          <span className="font-mono font-bold text-slate-900 dark:text-white">
                            {t.horario_inicio} às {t.horario_fim}
                          </span>
                        </div>
                        <div className="flex items-center justify-between py-1 border-b border-slate-100/80 dark:border-slate-800/80">
                          <span className="text-slate-500 dark:text-slate-400">Duração / Intervalo:</span>
                          <span className="font-mono text-slate-700 dark:text-slate-300">
                            {Math.floor(t.duracao_minutos / 60)}h ({t.intervalo_minutos} min pausa CLT)
                          </span>
                        </div>
                        <div className="flex items-center justify-between py-1 border-b border-slate-100/80 dark:border-slate-800/80">
                          <span className="text-slate-500 dark:text-slate-400">Quórum Mínimo Requerido:</span>
                          <span className="font-mono font-bold text-sky-600 dark:text-sky-400">
                            {t.quorum_minimo} operadores
                          </span>
                        </div>
                      </div>

                      {/* Mini Gauge de Capacidade */}
                      <div className="pt-2">
                        <div className="flex items-center justify-between text-[11px] font-mono text-slate-500 dark:text-slate-400 mb-1">
                          <span>Capacidade Operacional</span>
                          <span className="font-bold text-sky-600 dark:text-sky-400">100% Coberto</span>
                        </div>
                        <div className="w-full bg-slate-100 dark:bg-slate-800 h-2 rounded-full overflow-hidden">
                          <div
                            className="bg-sky-600 dark:bg-sky-400 h-full rounded-full transition-all"
                            style={{ width: '100%' }}
                          />
                        </div>
                      </div>
                    </div>

                    <div className="pt-4 mt-4 border-t border-slate-100 dark:border-[#1E2D44] text-[11px] text-slate-400 font-sans flex items-center justify-between">
                      {isGestor ? (
                        <button
                          onClick={() => {
                            setTurnoParaEditar(t);
                            setNovoTurnoModalOpen(true);
                          }}
                          className="font-bold text-sky-600 dark:text-sky-400 hover:underline cursor-pointer"
                        >
                          Editar Quórum / Horário
                        </button>
                      ) : (
                        <span>Call Center / Suporte ISP</span>
                      )}
                      <span className="font-mono text-[10px]">CLT Art. 71</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}

      {/* Drawer de Homologação em 1 Clique */}
      <HomologacaoDrawer
        solicitacao={selectedSolicitacaoHomologar}
        onClose={() => setSelectedSolicitacaoHomologar(null)}
        onSuccess={() => {
          setSelectedSolicitacaoHomologar(null);
          carregarDados();
        }}
      />

      {/* Modal de Alocação Emergencial */}
      <EmergenciaModal
        isOpen={emergenciaModalOpen}
        onClose={() => setEmergenciaModalOpen(false)}
        onSuccess={() => {
          setEmergenciaModalOpen(false);
          carregarDados();
        }}
        initialData={emergenciaPreload.dia}
        initialTurnoId={emergenciaPreload.turnoId}
        turnos={turnos}
        colaboradores={colaboradoresMock}
      />

      {/* Modal de Nova Solicitação */}
      <NovaSolicitacaoModal
        isOpen={novaSolicitacaoModalOpen}
        onClose={() => setNovaSolicitacaoModalOpen(false)}
        onSuccess={() => {
          setNovaSolicitacaoModalOpen(false);
          carregarDados();
        }}
        colaboradorId={colaboradorId}
        initialData={solicitacaoPreload.dia}
        initialTurnoId={solicitacaoPreload.turnoId}
        turnos={turnos}
      />

      {/* Modal de Novo Turno & Definição de Quórum do Time (TASK-098) */}
      <NovoTurnoModal
        isOpen={novoTurnoModalOpen}
        onClose={() => {
          setNovoTurnoModalOpen(false);
          setTurnoParaEditar(null);
        }}
        onSuccess={() => {
          setNovoTurnoModalOpen(false);
          setTurnoParaEditar(null);
          carregarDados();
        }}
        turnoParaEditar={turnoParaEditar}
      />

      {/* Modal de Elaboração de Escala do Time pelo Gestor (TASK-098) */}
      <ElaborarEscalaModal
        isOpen={elaborarEscalaModalOpen}
        onClose={() => setElaborarEscalaModalOpen(false)}
        onSuccess={() => {
          setElaborarEscalaModalOpen(false);
          carregarDados();
        }}
        turnos={turnos}
        colaboradores={colaboradoresMock}
      />

      {/* Drawer Lateral de Detalhamento por Modalidade (TASK-119) */}
      <EscalaModalidadeDrawer
        modalidade={selectedModalidadeDrawer}
        isOpen={!!selectedModalidadeDrawer}
        onClose={() => setSelectedModalidadeDrawer(null)}
      />
    </div>
  );
};
