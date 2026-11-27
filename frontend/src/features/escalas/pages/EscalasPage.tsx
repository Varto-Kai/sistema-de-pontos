import React, { useState, useEffect } from 'react';
import {
  Calendar,
  Sparkles,
  AlertCircle,
  Plus,
  ShieldAlert,
} from 'lucide-react';
import { useAuthStore } from '@/core/auth/auth-store';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { CockpitTabs } from '@/components/cockpit/CockpitTabs';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { EmptyState } from '@/components/cockpit/EmptyState';
import { Skeleton } from '@/components/cockpit/Skeleton';
import { escalasApi } from '../api';
import { EscalaHeatmap } from '../components/EscalaHeatmap';
import { HomologacaoDrawer } from '../components/HomologacaoDrawer';
import { EmergenciaModal } from '../components/EmergenciaModal';
import { NovaSolicitacaoModal } from '../components/NovaSolicitacaoModal';
import { NovoTurnoModal } from '../components/NovoTurnoModal';
import { ElaborarEscalaModal } from '../components/ElaborarEscalaModal';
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

  const [heatmapData, setHeatmapData] = useState<HeatmapResponse | null>(null);
  const [turnos, setTurnos] = useState<TurnoTrabalho[]>([]);
  const [solicitacoes, setSolicitacoes] = useState<SolicitacaoEscala[]>([]);
  const [loading, setLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const [selectedSolicitacaoHomologar, setSelectedSolicitacaoHomologar] = useState<SolicitacaoEscala | null>(null);
  const [emergenciaModalOpen, setEmergenciaModalOpen] = useState(false);
  const [emergenciaPreload, setEmergenciaPreload] = useState<{ dia: string; turnoId: number }>({ dia: '', turnoId: 1 });
  const [novaSolicitacaoModalOpen, setNovaSolicitacaoModalOpen] = useState(false);
  const [solicitacaoPreload, setSolicitacaoPreload] = useState<{ dia: string; turnoId: number }>({ dia: '', turnoId: 1 });
  const [novoTurnoModalOpen, setNovoTurnoModalOpen] = useState(false);
  const [turnoParaEditar, setTurnoParaEditar] = useState<TurnoTrabalho | null>(null);
  const [elaborarEscalaModalOpen, setElaborarEscalaModalOpen] = useState(false);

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

  const handleOpenEmergencia = (dia: string, turnoId: number) => {
    setEmergenciaPreload({ dia, turnoId });
    setEmergenciaModalOpen(true);
  };

  const handleOpenNovaSolicitacao = (dia: string, turnoId: number) => {
    setSolicitacaoPreload({ dia, turnoId });
    setNovaSolicitacaoModalOpen(true);
  };

  const colaboradoresMock = [
    { id: 1, nome: 'Victor Lacerda (Operador N1)' },
    { id: 2, nome: 'Ana Souza (Operadora N1)' },
    { id: 3, nome: 'Carlos Mendes (Operador N2)' },
  ];

  const totalDiasMes = heatmapData?.dias.length || 0;
  const totalCriticosMes =
    heatmapData?.dias.reduce(
      (acc, d) => acc + d.turnos.filter((t) => t.status_quorum === 'CRITICO').length,
      0
    ) || 0;
  const totalAtencaoMes =
    heatmapData?.dias.reduce(
      (acc, d) => acc + d.turnos.filter((t) => t.status_quorum === 'ATENCAO').length,
      0
    ) || 0;
  const totalPendentes = solicitacoes.filter((s) => s.status === 'PENDENTE').length;

  const mastheadVisual = (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-[var(--p-line)]">
        <span className="t-label text-[var(--p-muted)]">Telemetria da Grade</span>
        <StatusChip variant="ok" label="Motor CLT Ativo" />
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Turnos Ativos</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)]">{turnos.length}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Dias Monitorados</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)]">{totalDiasMes}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Déficits Críticos</span>
          <span
            className={`t-stat-sm font-mono ${
              totalCriticosMes > 0 ? 'text-[var(--danger)]' : 'text-[var(--ok)]'
            }`}
          >
            {totalCriticosMes}
          </span>
          {totalAtencaoMes > 0 && (
            <span className="t-micro text-[var(--warn)] block mt-0.5">
              {totalAtencaoMes} atenção
            </span>
          )}
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Fila de Trocas</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)]">{totalPendentes}</span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-8">
      <PageMasthead
        eyebrow="Compliance Trabalhista & Escala Ininterrupta"
        title="Organizador Inteligente de Escalas & Plantões"
        lead="Grade contínua de 44h semanais com compensação de sábados e revezamento dominical estrito perante a CLT (Art. 386 / STF Tema 1024 e Lei 10.101/2000)."
        factLabel="turnos configurados"
        factValue={turnos.length}
        action={
          <div className="flex flex-wrap items-center gap-2.5">
            <Button
              type="button"
              size="sm"
              onClick={() => {
                setSolicitacaoPreload({ dia: new Date().toISOString().split('T')[0], turnoId: 1 });
                setNovaSolicitacaoModalOpen(true);
              }}
            >
              <Plus className="w-4 h-4 mr-1.5" />
              Solicitar Permuta / Folga
            </Button>

            {isGestor && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setElaborarEscalaModalOpen(true)}
              >
                <Calendar className="w-4 h-4 mr-1.5" />
                Elaborar Escala do Time
              </Button>
            )}

            {isGestor && (
              <Button
                type="button"
                variant="destructive"
                size="sm"
                onClick={() => {
                  setEmergenciaPreload({ dia: new Date().toISOString().split('T')[0], turnoId: 1 });
                  setEmergenciaModalOpen(true);
                }}
              >
                <ShieldAlert className="w-4 h-4 mr-1.5" />
                Alocar Emergência
              </Button>
            )}
          </div>
        }
        visual={mastheadVisual}
      />

      <CockpitTabs
        value={activeTab}
        onValueChange={(v) => setActiveTab(v as typeof activeTab)}
        tabs={[
          { id: 'heatmap', label: 'Calendário & Heatmap da Grade' },
          {
            id: 'solicitacoes',
            label: 'Solicitações de Permuta & Folga',
            hint: totalPendentes > 0 ? String(totalPendentes) : undefined,
          },
          { id: 'turnos', label: 'Turnos & Quórum do Provedor' },
        ]}
      />

      {errorMessage && (
        <div className="p-4 rounded-[var(--r-lg)] bg-[var(--danger)]/10 border border-[var(--danger)]/35 text-[var(--danger)] text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{errorMessage}</span>
          </div>
          <button
            type="button"
            onClick={carregarDados}
            className="t-mono underline hover:opacity-80 cursor-pointer"
          >
            Tentar novamente
          </button>
        </div>
      )}

      {loading && !heatmapData ? (
        <div className="space-y-4 py-6">
          <Skeleton className="h-20" />
          <Skeleton className="h-96" />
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
            <Card className="bg-[var(--p-card)] rounded-[var(--r-xl)] border-[var(--p-line)] p-6 sm:p-7">
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 pb-5 mb-5 border-b border-[var(--p-line)]">
                <div>
                  <h2 className="t-h3 text-[var(--p-ink)]">
                    Fila de Solicitações de Escala &amp; Permuta
                  </h2>
                  <p className="text-xs text-[var(--p-muted)] mt-0.5">
                    Homologação em tempo real pelo supervisor com apoio do motor de conformidade legal CLT.
                  </p>
                </div>
                <span className="t-micro px-3 py-1 rounded-[var(--r-btn)] bg-[var(--p-surface)] text-[var(--p-ink)] border border-[var(--p-line)]">
                  Total: {solicitacoes.length} solicitações
                </span>
              </div>

              {solicitacoes.length === 0 ? (
                <EmptyState
                  title="Nenhuma solicitação pendente"
                  description="Nenhuma solicitação de troca ou folga pendente no momento."
                />
              ) : (
                <div className="space-y-3">
                  {solicitacoes.map((solic) => {
                    const statusVariant: Record<
                      string,
                      { label: string; variant: 'warn' | 'ok' | 'danger' | 'neutral' }
                    > = {
                      PENDENTE: { label: 'PENDENTE', variant: 'warn' },
                      APROVADO: { label: 'HOMOLOGADA', variant: 'ok' },
                      RECUSADO: { label: 'RECUSADA', variant: 'danger' },
                      CANCELADO: { label: 'CANCELADA', variant: 'neutral' },
                    };

                    const cfg = statusVariant[solic.status] || statusVariant.PENDENTE;
                    const nomeColab = solic.colaborador_nome || `Colaborador #${solic.colaborador_id}`;

                    return (
                      <div
                        key={solic.id}
                        className="p-4 sm:p-5 rounded-[var(--r-lg)] border border-[var(--p-line)] bg-[var(--p-surface)] flex flex-col md:flex-row items-start md:items-center justify-between gap-4 hover:border-[var(--p-line-strong)] transition-colors"
                      >
                        <div className="flex items-start gap-3.5">
                          <div className="w-10 h-10 rounded-[var(--r-md)] bg-[var(--p-card)] border border-[var(--p-line)] text-[var(--p-accent)] flex items-center justify-center t-mono font-semibold text-xs shrink-0 mt-0.5">
                            {initialsOf(nomeColab)}
                          </div>

                          <div className="space-y-1.5">
                            <div className="flex items-center gap-2 flex-wrap">
                              <span className="text-sm font-semibold text-[var(--p-ink)]">
                                {nomeColab}
                              </span>
                              <span className="text-[var(--p-muted)] text-xs">·</span>
                              <span className="t-mono text-xs font-medium text-[var(--p-accent)]">
                                {solic.tipo_solicitacao}
                              </span>
                              <StatusChip variant={cfg.variant} label={cfg.label} />
                            </div>

                            <div className="flex items-center gap-4 text-xs text-[var(--p-muted)] flex-wrap">
                              <span className="flex items-center gap-1.5">
                                <Calendar className="w-3.5 h-3.5 text-[var(--p-accent)]" />
                                Data do Plantão:{' '}
                                <strong className="t-mono font-medium text-[var(--p-ink)]">
                                  {solic.data_solicitada}
                                </strong>
                              </span>
                              {solic.substituto_nome && (
                                <span>
                                  Substituto:{' '}
                                  <strong className="font-medium text-[var(--p-ink)]">
                                    {solic.substituto_nome}
                                  </strong>
                                </span>
                              )}
                              {solic.data_folga_compensatoria && (
                                <span className="text-[var(--ok)] font-medium">
                                  Folga:{' '}
                                  <strong className="t-mono font-medium">
                                    {solic.data_folga_compensatoria}
                                  </strong>
                                </span>
                              )}
                            </div>

                            {solic.motivo && (
                              <p className="text-xs text-[var(--p-muted)] italic pt-0.5">
                                &ldquo;{solic.motivo}&rdquo;
                              </p>
                            )}
                          </div>
                        </div>

                        <div className="flex items-center gap-2 w-full md:w-auto justify-end pt-2 md:pt-0">
                          {isGestor && solic.status === 'PENDENTE' && (
                            <Button
                              type="button"
                              size="sm"
                              onClick={() => setSelectedSolicitacaoHomologar(solic)}
                            >
                              <Sparkles className="w-3.5 h-3.5 mr-1.5" />
                              Avaliar com Motor
                            </Button>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </Card>
          )}

          {activeTab === 'turnos' && (
            <div className="space-y-6">
              <Card className="bg-[var(--p-card)] rounded-[var(--r-xl)] border-[var(--p-line)] p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                <div>
                  <h2 className="t-h3 text-[var(--p-ink)]">
                    Gestão de Turnos &amp; Quórum do Time
                  </h2>
                  <p className="text-xs text-[var(--p-muted)] mt-0.5">
                    Configure os horários de trabalho, pausas intrajornada (Art. 71 CLT) e o quórum mínimo de operadores por equipe.
                  </p>
                </div>
                {isGestor && (
                  <Button
                    type="button"
                    size="sm"
                    onClick={() => {
                      setTurnoParaEditar(null);
                      setNovoTurnoModalOpen(true);
                    }}
                  >
                    <Plus className="w-4 h-4 mr-1.5" />
                    Novo Turno / Definir Quórum
                  </Button>
                )}
              </Card>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {turnos.map((t) => (
                  <Card
                    key={t.id}
                    className="bg-[var(--p-card)] rounded-[var(--r-xl)] border-[var(--p-line)] p-6 flex flex-col justify-between"
                  >
                    <div className="space-y-4">
                      <div className="flex items-center justify-between pb-3 border-b border-[var(--p-line)]">
                        <div className="flex items-center gap-2.5">
                          <span
                            className="w-3.5 h-3.5 rounded-full border border-[var(--p-line-strong)]"
                            style={{ backgroundColor: t.cor_identificadora || 'var(--p-accent)' }}
                          />
                          <h3 className="text-base font-semibold text-[var(--p-ink)]">{t.nome}</h3>
                        </div>
                        <StatusChip variant="ok" label="ATIVO" />
                      </div>

                      <div className="space-y-2.5 text-xs">
                        <div className="flex items-center justify-between py-1 border-b border-[var(--p-line)]">
                          <span className="text-[var(--p-muted)]">Horário Previsto:</span>
                          <span className="t-mono font-medium text-[var(--p-ink)]">
                            {t.horario_inicio} às {t.horario_fim}
                          </span>
                        </div>
                        <div className="flex items-center justify-between py-1 border-b border-[var(--p-line)]">
                          <span className="text-[var(--p-muted)]">Duração / Intervalo:</span>
                          <span className="t-mono text-[var(--p-ink)]">
                            {Math.floor(t.duracao_minutos / 60)}h ({t.intervalo_minutos} min pausa CLT)
                          </span>
                        </div>
                        <div className="flex items-center justify-between py-1 border-b border-[var(--p-line)]">
                          <span className="text-[var(--p-muted)]">Quórum Mínimo Requerido:</span>
                          <span className="t-mono font-semibold text-[var(--p-accent)]">
                            {t.quorum_minimo} operadores
                          </span>
                        </div>
                      </div>

                      <div className="pt-2">
                        <div className="flex items-center justify-between t-micro text-[var(--p-muted)] mb-1">
                          <span>Capacidade Operacional</span>
                          <span className="font-medium text-[var(--p-accent)]">100% Coberto</span>
                        </div>
                        <div className="w-full bg-[var(--p-surface)] border border-[var(--p-line)] h-2 rounded-full overflow-hidden">
                          <div className="bg-[var(--p-accent)] h-full rounded-full" style={{ width: '100%' }} />
                        </div>
                      </div>
                    </div>

                    <div className="pt-4 mt-4 border-t border-[var(--p-line)] t-micro text-[var(--p-muted)] flex items-center justify-between">
                      {isGestor ? (
                        <button
                          type="button"
                          onClick={() => {
                            setTurnoParaEditar(t);
                            setNovoTurnoModalOpen(true);
                          }}
                          className="font-medium text-[var(--p-accent)] hover:underline cursor-pointer"
                        >
                          Editar Quórum / Horário
                        </button>
                      ) : (
                        <span>Call Center / Suporte ISP</span>
                      )}
                      <span className="t-mono">CLT Art. 71</span>
                    </div>
                  </Card>
                ))}
              </div>
            </div>
          )}
        </>
      )}

      <HomologacaoDrawer
        solicitacao={selectedSolicitacaoHomologar}
        onClose={() => setSelectedSolicitacaoHomologar(null)}
        onSuccess={() => {
          setSelectedSolicitacaoHomologar(null);
          carregarDados();
        }}
      />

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
    </div>
  );
};
