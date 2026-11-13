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
} from 'lucide-react';
import { useAuthStore } from '@/core/auth/auth-store';
import { escalasApi } from '../api';
import { EscalaHeatmap } from '../components/EscalaHeatmap';
import { HomologacaoDrawer } from '../components/HomologacaoDrawer';
import { EmergenciaModal } from '../components/EmergenciaModal';
import { NovaSolicitacaoModal } from '../components/NovaSolicitacaoModal';
import type {
  HeatmapResponse,
  TurnoTrabalho,
  SolicitacaoEscala,
} from '../types';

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

  return (
    <div className="space-y-6">
      
      {/* Header Executivo da Página */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 bg-white dark:bg-[#0D1524] p-6 rounded-3xl border border-slate-200/80 dark:border-[#1E2D44] shadow-sm">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="p-2 rounded-xl bg-sky-500/10 text-sky-600 dark:text-sky-400">
              <Calendar className="w-5 h-5" />
            </span>
            <span className="text-xs font-mono font-bold tracking-wider text-sky-600 dark:text-sky-400 uppercase">
              Compliance Trabalhista & Operação ISP
            </span>
          </div>
          <h1 className="text-xl sm:text-2xl font-display font-extrabold text-slate-800 dark:text-slate-100">
            Organizador Inteligente de Escalas & Troca de Plantões
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 font-sans">
            Jornada de 44h semanais com compensação de sábados e revezamento dominical CLT (Art. 386 / STF Tema 1024 & Lei 10.101/2000)
          </p>
        </div>

        {/* Botões de Ação Global */}
        <div className="flex items-center gap-3">
          <button
            onClick={() => {
              setSolicitacaoPreload({ dia: new Date().toISOString().split('T')[0], turnoId: 1 });
              setNovaSolicitacaoModalOpen(true);
            }}
            className="px-4 py-2 text-xs font-bold rounded-xl bg-sky-600 hover:bg-sky-500 text-white shadow-sm transition-all flex items-center gap-1.5"
          >
            <Plus className="w-4 h-4" />
            Solicitar Permuta / Folga
          </button>

          {isGestor && (
            <button
              onClick={() => {
                setEmergenciaPreload({ dia: new Date().toISOString().split('T')[0], turnoId: 1 });
                setEmergenciaModalOpen(true);
              }}
              className="px-4 py-2 text-xs font-bold rounded-xl bg-rose-600 hover:bg-rose-700 text-white shadow-sm transition-all flex items-center gap-1.5"
            >
              <ShieldAlert className="w-4 h-4" />
              Alocar Emergência
            </button>
          )}
        </div>
      </div>

      {/* Tabs de Navegação */}
      <div className="flex items-center gap-2 border-b border-slate-200 dark:border-[#1E2D44] pb-2">
        <button
          onClick={() => setActiveTab('heatmap')}
          className={`flex items-center gap-2 px-4 py-2 text-xs font-bold rounded-xl transition-all ${
            activeTab === 'heatmap'
              ? 'bg-sky-600 text-white shadow-xs'
              : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800'
          }`}
        >
          <Calendar className="w-4 h-4" />
          Calendário & Heatmap da Grade
        </button>

        <button
          onClick={() => setActiveTab('solicitacoes')}
          className={`flex items-center gap-2 px-4 py-2 text-xs font-bold rounded-xl transition-all relative ${
            activeTab === 'solicitacoes'
              ? 'bg-sky-600 text-white shadow-xs'
              : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800'
          }`}
        >
          <Users className="w-4 h-4" />
          Solicitações de Permuta & Folga
          {solicitacoes.filter((s) => s.status === 'PENDENTE').length > 0 && (
            <span className="w-2 h-2 rounded-full bg-rose-500 animate-ping" />
          )}
        </button>

        <button
          onClick={() => setActiveTab('turnos')}
          className={`flex items-center gap-2 px-4 py-2 text-xs font-bold rounded-xl transition-all ${
            activeTab === 'turnos'
              ? 'bg-sky-600 text-white shadow-xs'
              : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800'
          }`}
        >
          <Clock className="w-4 h-4" />
          Turnos & Quórum do Provedor
        </button>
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
            <div className="bg-white dark:bg-[#0D1524] rounded-3xl border border-slate-200/80 dark:border-[#1E2D44] p-6 shadow-xs">
              <div className="flex items-center justify-between pb-4 mb-4 border-b border-slate-200 dark:border-slate-800">
                <div>
                  <h3 className="text-base font-display font-bold text-slate-800 dark:text-slate-100">
                    Fila de Solicitações de Escala & Permuta
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Processamento por supervisor com apoio do motor de conformidade legal
                  </p>
                </div>
                <span className="text-xs font-mono text-slate-400">
                  Total: {solicitacoes.length} solicitações
                </span>
              </div>

              {solicitacoes.length === 0 ? (
                <div className="text-center py-12 text-slate-400">
                  <p className="text-xs font-sans">Nenhuma solicitação de troca ou folga registrada.</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {solicitacoes.map((solic) => {
                    const statusConfig = {
                      PENDENTE: {
                        label: 'PENDENTE',
                        class: 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20',
                      },
                      APROVADO: {
                        label: 'HOMOLOGADA',
                        class: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20',
                      },
                      RECUSADO: {
                        label: 'RECUSADA',
                        class: 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20',
                      },
                      CANCELADO: {
                        label: 'CANCELADA',
                        class: 'bg-slate-500/10 text-slate-600 dark:text-slate-400 border-slate-500/20',
                      },
                    };

                    const cfg = statusConfig[solic.status] || statusConfig.PENDENTE;

                    return (
                      <div
                        key={solic.id}
                        className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-[#131E33] flex flex-col md:flex-row items-start md:items-center justify-between gap-4 hover:shadow-xs transition-shadow"
                      >
                        <div className="space-y-1">
                          <div className="flex items-center gap-2">
                            <span className="text-xs font-bold text-slate-800 dark:text-slate-100">
                              {solic.colaborador_nome || `Colaborador #${solic.colaborador_id}`}
                            </span>
                            <span className="text-slate-400">•</span>
                            <span className="text-xs font-mono text-sky-600 dark:text-sky-400 font-semibold">
                              {solic.tipo_solicitacao}
                            </span>
                            <span className={`px-2 py-0.5 rounded-full text-[10px] font-mono border ${cfg.class}`}>
                              {cfg.label}
                            </span>
                          </div>

                          <div className="flex items-center gap-4 text-xs text-slate-500 dark:text-slate-400">
                            <span>Data do Plantão: <strong className="font-mono text-slate-700 dark:text-slate-200">{solic.data_solicitada}</strong></span>
                            {solic.substituto_nome && (
                              <span>Substituto: <strong className="text-slate-700 dark:text-slate-200">{solic.substituto_nome}</strong></span>
                            )}
                            {solic.data_folga_compensatoria && (
                              <span>Folga Compensatória: <strong className="font-mono text-emerald-600 dark:text-emerald-400">{solic.data_folga_compensatoria}</strong></span>
                            )}
                          </div>

                          {solic.motivo && (
                            <p className="text-xs text-slate-600 dark:text-slate-300 italic pt-1">
                              "{solic.motivo}"
                            </p>
                          )}
                        </div>

                        {/* Ações */}
                        <div className="flex items-center gap-2 w-full md:w-auto justify-end">
                          {isGestor && solic.status === 'PENDENTE' && (
                            <button
                              onClick={() => setSelectedSolicitacaoHomologar(solic)}
                              className="px-4 py-2 text-xs font-bold rounded-xl bg-sky-600 hover:bg-sky-500 text-white shadow-xs transition-colors flex items-center gap-1.5"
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
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {turnos.map((t) => (
                <div
                  key={t.id}
                  className="bg-white dark:bg-[#0D1524] rounded-3xl border border-slate-200/80 dark:border-[#1E2D44] p-6 shadow-xs flex flex-col justify-between"
                >
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2.5">
                        <span
                          className="w-3 h-3 rounded-full"
                          style={{ backgroundColor: t.cor_identificadora || '#0284C7' }}
                        />
                        <h3 className="text-base font-display font-bold text-slate-800 dark:text-slate-100">
                          {t.nome}
                        </h3>
                      </div>
                      <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                        ATIVO
                      </span>
                    </div>

                    <div className="space-y-2 text-xs">
                      <div className="flex items-center justify-between py-1.5 border-b border-slate-100 dark:border-slate-800">
                        <span className="text-slate-500 dark:text-slate-400">Horário Previsto:</span>
                        <span className="font-mono font-bold text-slate-800 dark:text-slate-100">
                          {t.horario_inicio} às {t.horario_fim}
                        </span>
                      </div>
                      <div className="flex items-center justify-between py-1.5 border-b border-slate-100 dark:border-slate-800">
                        <span className="text-slate-500 dark:text-slate-400">Duração / Intervalo:</span>
                        <span className="font-mono text-slate-700 dark:text-slate-200">
                          {Math.floor(t.duracao_minutos / 60)}h ({t.intervalo_minutos} min pausa)
                        </span>
                      </div>
                      <div className="flex items-center justify-between py-1.5 border-b border-slate-100 dark:border-slate-800">
                        <span className="text-slate-500 dark:text-slate-400">Quórum Mínimo Requerido:</span>
                        <span className="font-mono font-bold text-sky-600 dark:text-sky-400">
                          {t.quorum_minimo} operadores
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="pt-4 mt-4 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-400">
                    Definido conforme o dimensionamento operacional do Call Center / Suporte Técnico.
                  </div>
                </div>
              ))}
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
    </div>
  );
};
