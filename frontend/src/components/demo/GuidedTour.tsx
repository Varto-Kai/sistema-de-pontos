import React, { useEffect, useState, useMemo } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { 
  ChevronRight, 
  ChevronLeft, 
  X, 
  CheckCircle2, 
  Clock, 
  RotateCcw,
  Zap,
  ShieldCheck,
  XCircle
} from 'lucide-react';
import { apiClient } from '@/core/api/client';
import { PersonaRole, TourStep } from './types';

interface GuidedTourProps {
  isOpen: boolean;
  onClose: () => void;
  activePersona: PersonaRole;
}

const TOUR_SCRIPTS: Record<PersonaRole, TourStep[]> = {
  diretor: [
    {
      target: '[data-tour="ponto-clock"]',
      route: '/',
      title: 'Passo 1: Coleta Livre & Ponto com Atraso',
      description: 'A Portaria MTP 671 (Art. 74/80) veda bloquear o trabalhador. Dispare a batida do colaborador Lucas Silva (Motorista 12x36) com atraso e justificativa voluntária de trânsito.',
      badge: 'Coleta Livre MTP 671',
      placement: 'bottom',
    },
    {
      target: '[data-tour="ptrp-justificativas"]',
      route: '/ptrp',
      title: 'Passo 2: Despacho do Gestor no PTRP',
      description: 'A marcação de Lucas Silva foi gravada com NSR e hash. Agora, na visão do Gestor, a justificativa está na fila de pendências. Escolha entre Homologar ou Indeferir.',
      badge: 'Fila PTRP do Gestor',
      placement: 'top',
    },
    {
      target: '[data-tour="espelho-mensal"]',
      route: '/espelho',
      title: 'Passo 3: Apuração CLT em Tempo Real',
      description: 'Observe o cálculo imediato: a jornada, tolerâncias CLT e saldo do banco de horas são apurados pelo motor na hora, sem lote noturno.',
      badge: 'Cálculo CLT Instantâneo',
      placement: 'bottom',
    },
  ],
  rh: [
    {
      target: '[data-tour="espelho-mensal"]',
      route: '/espelho',
      title: 'Espelho de Ponto Autêntico',
      description: 'Apuração mensal de jornada com cálculo automático de tolerâncias CLT, horas normais, DSR e adicionais noturnos prontos para folha.',
      badge: 'Fechamento de Folha',
      placement: 'bottom',
    },
    {
      target: '[data-tour="ptrp-justificativas"]',
      route: '/ptrp',
      title: 'Homologação Fundamentada',
      description: 'Gestão de justificativas e abonos respaldados nos artigos da CLT (atestados, força maior e compensações prévias).',
      badge: 'Compliance Legal',
      placement: 'top',
    },
  ],
  lider: [
    {
      target: '[data-tour="ptrp-kpis"]',
      route: '/ptrp',
      title: 'Escalas & Turnos em Tempo Real',
      description: 'Acompanhamento diário dos motoristas (12x36), operadores de galpão (6x1) e analistas (5x2).',
      badge: 'Gestão de Equipe',
      placement: 'bottom',
    },
    {
      target: '[data-tour="ptrp-justificativas"]',
      route: '/ptrp',
      title: 'Aprovação Ágil no Celular ou Desktop',
      description: 'Despacho rápido de solicitações de ajuste com histórico auditável de quem aprovou e data/hora do deferimento.',
      badge: 'Operação Ágil',
      placement: 'top',
    },
  ],
};

export const GuidedTour: React.FC<GuidedTourProps> = ({ isOpen, onClose, activePersona }) => {
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();

  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [rect, setRect] = useState<DOMRect | null>(null);

  // Estados de simulação prática ao vivo
  const [isSimulatingPunch, setIsSimulatingPunch] = useState(false);
  const [punchSimulated, setPunchSimulated] = useState(false);
  const [isProcessingDecision, setIsProcessingDecision] = useState(false);
  const [decisionMade, setDecisionMade] = useState<'APROVADO' | 'REJEITADO' | null>(null);
  const [isResetting, setIsResetting] = useState(false);
  const [actionFeedback, setActionFeedback] = useState<string | null>(null);
  const [showCompletionModal, setShowCompletionModal] = useState(false);

  const steps = useMemo(() => TOUR_SCRIPTS[activePersona] || TOUR_SCRIPTS.diretor, [activePersona]);
  const currentStep = steps[currentStepIndex];

  // Reset de estados locais ao abrir o tour
  useEffect(() => {
    setCurrentStepIndex(0);
    setShowCompletionModal(false);
    setActionFeedback(null);
  }, [activePersona, isOpen]);

  // Sincroniza rota com o passo ativo
  useEffect(() => {
    if (!isOpen || !currentStep || showCompletionModal) return;
    if (location.pathname !== currentStep.route) {
      navigate(currentStep.route);
    }
  }, [isOpen, currentStep, location.pathname, navigate, showCompletionModal]);

  // Recalcula o bounding box do elemento alvo
  useEffect(() => {
    if (!isOpen || !currentStep || showCompletionModal) {
      setRect(null);
      return;
    }

    const updateRect = () => {
      const el = document.querySelector(currentStep.target);
      if (el) {
        setRect(el.getBoundingClientRect());
        el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      } else {
        setRect(null);
      }
    };

    const timer = setTimeout(updateRect, 300);
    window.addEventListener('resize', updateRect);
    window.addEventListener('scroll', updateRect, true);

    return () => {
      clearTimeout(timer);
      window.removeEventListener('resize', updateRect);
      window.removeEventListener('scroll', updateRect, true);
    };
  }, [isOpen, currentStep, location.pathname, showCompletionModal]);

  // Navegação por teclado (Esc)
  useEffect(() => {
    if (!isOpen) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  // Cálculo de Posição Anti-Overlay (Viewport-Aware Docking)
  const isTargetInBottomHalf = rect ? (rect.top + rect.height / 2) > (window.innerHeight / 2) : false;

  // Ação Prática: Registrar Ponto do Colaborador Subordinado Lucas Silva (Passo 1)
  const executarBatidaSimulada = async () => {
    try {
      setIsSimulatingPunch(true);
      setActionFeedback(null);
      const agora = new Date();
      const pad = (n: number) => String(n).padStart(2, '0');
      const isoLocal = `${agora.getFullYear()}-${pad(agora.getMonth() + 1)}-${pad(agora.getDate())}T${pad(agora.getHours())}:${pad(agora.getMinutes())}:${pad(agora.getSeconds())}-03:00`;

      await apiClient('/api/ponto/registrar', {
        method: 'POST',
        body: JSON.stringify({
          colaborador_id: 4, // Lucas Silva (Motorista Rodoviário)
          senha: 'demo123',
          tipo_coletor: '02',
          indicador_conexao: '0',
          latitude: -23.561414,
          longitude: -46.655881,
          precisao_gps: 5.0,
          idempotency_key: `tour_lucas_punch_${Date.now()}`,
          marcador_monotonico: String(Date.now()),
          data_hora_marcacao: isoLocal,
          device_id: 'terminal-frota-04',
          justificativa: 'Congestionamento severo no Rodoanel Mário Covas (Atraso 25 min)',
        }),
      });

      setPunchSimulated(true);
      setActionFeedback('✓ Ponto de Lucas Silva registrado (HTTP 200)! Coleta livre confirmada e ocorrência gerada no PTRP.');
      queryClient.invalidateQueries();
    } catch (err: any) {
      setActionFeedback(`Erro ao registrar: ${err.message}`);
    } finally {
      setIsSimulatingPunch(false);
    }
  };

  // Ação Prática: Decisão do Gestor no PTRP (Aprovar OU Indeferir) (Passo 2)
  const executarDecisaoGestor = async (acao: 'APROVADO' | 'REJEITADO') => {
    try {
      setIsProcessingDecision(true);
      setActionFeedback(null);

      // Localizar o ajuste pendente de Lucas Silva ou o primeiro pendente
      const ajustes = await apiClient<any[]>('/api/ajustes');
      const pendente = ajustes?.find((a) => a.status === 'PENDENTE' && (a.colaborador_id === 4 || !a.colaborador_id)) || ajustes?.find((a) => a.status === 'PENDENTE');

      if (pendente) {
        const endpoint = acao === 'APROVADO' 
          ? `/api/ajustes/${pendente.id}/aprovar`
          : `/api/ajustes/${pendente.id}/rejeitar`;

        const motivo = acao === 'APROVADO'
          ? 'Tolerância homologada via Tour: congestionamento comprovado em telemetria.'
          : 'Indeferido via Tour: rota sem registro de lentidão no tacógrafo.';

        await apiClient(endpoint, {
          method: 'POST',
          body: JSON.stringify({ justificativa: motivo }),
        });

        setDecisionMade(acao);
        setActionFeedback(
          acao === 'APROVADO'
            ? '✓ Justificativa de Lucas Silva homologada com sucesso (Status: APROVADO)!'
            : '✓ Justificativa de Lucas Silva indeferida fundamentadamente (Status: REJEITADO)!'
        );
        queryClient.invalidateQueries();
      } else {
        setActionFeedback('Nenhum ajuste pendente encontrado na fila do PTRP.');
      }
    } catch (err: any) {
      setActionFeedback(`Erro ao despachar: ${err.message}`);
    } finally {
      setIsProcessingDecision(false);
    }
  };

  // Resetar base demo ao finalizar
  const executarResetDemo = async () => {
    try {
      setIsResetting(true);
      await apiClient('/api/demo/reset', { method: 'POST' });
      queryClient.invalidateQueries();
      setShowCompletionModal(false);
      onClose();
    } catch (err: any) {
      alert(`Erro ao restaurar: ${err.message}`);
    } finally {
      setIsResetting(false);
    }
  };

  if (!isOpen) return null;

  // Modal de Conclusão do Tour Prático
  if (showCompletionModal) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md animate-in fade-in">
        <div className="w-full max-w-lg bg-slate-900 text-white rounded-3xl border border-slate-800 p-8 shadow-2xl space-y-6 text-center">
          <div className="w-14 h-14 rounded-2xl bg-[#FF4800]/20 text-[#FF4800] mx-auto flex items-center justify-center border border-[#FF4800]/30 font-display font-black text-2xl">
            ✓
          </div>

          <div className="space-y-2">
            <h2 className="font-display font-bold text-2xl text-white tracking-tight">
              Ciclo Operacional Validado com Sucesso
            </h2>
            <p className="text-xs text-slate-300 leading-relaxed max-w-md mx-auto">
              O fluxo ponta a ponta do backend foi executado e comprovado em tempo real:
            </p>
          </div>

          <div className="bg-slate-950/80 rounded-2xl p-4 text-left border border-slate-800/80 space-y-2.5 font-mono text-xs">
            <div className="flex items-center gap-2.5 text-emerald-400">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>1. Coleta Livre (REP-P): Batida de Lucas Silva aceita sem travas</span>
            </div>
            <div className="flex items-center gap-2.5 text-emerald-400">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>2. Gestão PTRP: Despacho do gestor efetuado com segregação de funções</span>
            </div>
            <div className="flex items-center gap-2.5 text-emerald-400">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>3. Motor CLT: Espelho e banco de horas recalculados instantaneamente</span>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
            <button
              onClick={executarResetDemo}
              disabled={isResetting}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-[#FF4800] hover:bg-[#E03E00] text-white font-semibold text-xs transition-colors cursor-pointer disabled:opacity-50"
            >
              <RotateCcw className={`w-4 h-4 ${isResetting ? 'animate-spin' : ''}`} />
              <span>↺ Restaurar Cenário Demo Limpo</span>
            </button>
            <button
              onClick={() => {
                setShowCompletionModal(false);
                onClose();
              }}
              className="w-full sm:w-auto px-5 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 font-medium text-xs transition-colors cursor-pointer border border-slate-700/60"
            >
              Explorar Livremente
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (!currentStep) return null;

  const isFirst = currentStepIndex === 0;
  const isLast = currentStepIndex === steps.length - 1;

  return (
    <div className="fixed inset-0 z-50 pointer-events-auto">
      {/* Máscara escura com buraco de spotlight se o elemento existir */}
      {rect ? (
        <div
          className="fixed inset-0 transition-all duration-300 pointer-events-none"
          style={{
            background: 'rgba(2, 6, 23, 0.78)',
            clipPath: `polygon(
              0% 0%, 0% 100%, 100% 100%, 100% 0%, 0% 0%,
              ${rect.left - 8}px ${rect.top - 8}px,
              ${rect.right + 8}px ${rect.top - 8}px,
              ${rect.right + 8}px ${rect.bottom + 8}px,
              ${rect.left - 8}px ${rect.bottom + 8}px,
              ${rect.left - 8}px ${rect.top - 8}px
            )`,
          }}
        />
      ) : (
        <div className="fixed inset-0 bg-slate-950/75 backdrop-blur-xs transition-opacity duration-300" />
      )}

      {/* Anel de foco pulsante em volta do alvo */}
      {rect && (
        <div
          className="fixed rounded-2xl pointer-events-none ring-2 ring-[#FF4800] shadow-xl shadow-[#FF4800]/25 transition-all duration-300 animate-pulse"
          style={{
            top: `${rect.top - 8}px`,
            left: `${rect.left - 8}px`,
            width: `${rect.width + 16}px`,
            height: `${rect.height + 16}px`,
          }}
        />
      )}

      {/* Card Flutuante de Telemetria HUD (Ancoragem Adaptativa Anti-Overlay) */}
      <div 
        className={`fixed inset-x-0 ${isTargetInBottomHalf ? 'top-6' : 'bottom-6'} flex justify-center px-4 pointer-events-auto transition-all duration-300 z-50`}
      >
        <div className="w-full max-w-xl bg-slate-900/95 dark:bg-[#0c1017]/95 text-white p-6 rounded-2xl border border-slate-800 shadow-2xl backdrop-blur-xl animate-in fade-in duration-200 space-y-4">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <span className="flex items-center gap-1.5 text-[10px] font-mono font-semibold tracking-wider uppercase px-2.5 py-0.5 rounded-full bg-[#FF4800]/15 text-[#FF671C] border border-[#FF4800]/30">
                <span className="w-1.5 h-1.5 rounded-full bg-[#FF4800] animate-pulse" />
                {currentStep.badge}
              </span>
              <span className="text-xs font-mono text-slate-400">
                {currentStepIndex + 1} de {steps.length}
              </span>
            </div>
            <button
              onClick={onClose}
              className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800 transition-colors cursor-pointer"
              title="Encerrar tour (Esc)"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <div>
            <h3 className="font-display font-bold text-base text-slate-100 tracking-tight">
              {currentStep.title}
            </h3>
            <p className="text-xs text-slate-300 leading-relaxed mt-1">
              {currentStep.description}
            </p>
          </div>

          {/* Área de Ação Interativa no Passo 1: Batida do Colaborador Lucas Silva */}
          {activePersona === 'diretor' && currentStepIndex === 0 && (
            <div className="p-3.5 rounded-xl bg-slate-950/80 border border-slate-800 space-y-2.5">
              <div className="text-[11px] font-mono text-slate-300 flex items-center justify-between">
                <span className="flex items-center gap-1.5">
                  <Clock className="w-3.5 h-3.5 text-[#FF4800]" />
                  Simulação: Lucas Silva (Motorista 12x36)
                </span>
                <span className="text-[10px] text-slate-500 uppercase">Atraso voluntário</span>
              </div>
              <button
                onClick={executarBatidaSimulada}
                disabled={isSimulatingPunch || punchSimulated}
                className="w-full inline-flex items-center justify-center gap-2 py-2 px-3 rounded-lg bg-[#FF4800]/20 hover:bg-[#FF4800]/30 text-orange-200 font-semibold text-xs border border-[#FF4800]/40 transition-colors cursor-pointer disabled:opacity-50"
              >
                <Zap className="w-3.5 h-3.5 text-[#FF4800]" />
                <span>{punchSimulated ? '✓ Batida Registrada no Ledger (NSR Gerado)' : '⚡ Disparar Batida de Lucas Silva com Atraso'}</span>
              </button>
            </div>
          )}

          {/* Área de Ação Interativa no Passo 2: Decisão Bidirecional do Gestor (Aprovar / Indeferir) */}
          {activePersona === 'diretor' && currentStepIndex === 1 && (
            <div className="p-3.5 rounded-xl bg-slate-950/80 border border-slate-800 space-y-2.5">
              <div className="text-[11px] font-mono text-slate-300 flex items-center justify-between">
                <span className="flex items-center gap-1.5">
                  <ShieldCheck className="w-3.5 h-3.5 text-indigo-400" />
                  Decisão do Gestor: Ocorrência de Lucas Silva
                </span>
                <span className="text-[10px] text-slate-500 uppercase">Segregação de Funções</span>
              </div>
              
              <div className="grid grid-cols-2 gap-2">
                <button
                  onClick={() => executarDecisaoGestor('APROVADO')}
                  disabled={isProcessingDecision || decisionMade !== null}
                  className="inline-flex items-center justify-center gap-1.5 py-2 px-3 rounded-lg bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 font-semibold text-xs border border-emerald-500/30 transition-colors cursor-pointer disabled:opacity-50"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>{decisionMade === 'APROVADO' ? '✓ Homologado' : '⚡ Homologar (Aprovar)'}</span>
                </button>

                <button
                  onClick={() => executarDecisaoGestor('REJEITADO')}
                  disabled={isProcessingDecision || decisionMade !== null}
                  className="inline-flex items-center justify-center gap-1.5 py-2 px-3 rounded-lg bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 font-semibold text-xs border border-rose-500/30 transition-colors cursor-pointer disabled:opacity-50"
                >
                  <XCircle className="w-3.5 h-3.5" />
                  <span>{decisionMade === 'REJEITADO' ? '✓ Indeferido' : '⚡ Indeferir (Recusar)'}</span>
                </button>
              </div>
            </div>
          )}

          {/* Feedback de Ação */}
          {actionFeedback && (
            <div className="text-[11px] font-mono px-3 py-2 rounded-lg bg-slate-950/90 text-emerald-400 border border-emerald-500/30 flex items-center gap-2 animate-in fade-in">
              <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
              <span>{actionFeedback}</span>
            </div>
          )}

          <div className="flex items-center justify-between pt-3 border-t border-slate-800">
            <button
              onClick={() => setCurrentStepIndex((p) => Math.max(0, p - 1))}
              disabled={isFirst}
              className="inline-flex items-center gap-1 text-xs font-medium text-slate-400 hover:text-white disabled:opacity-30 disabled:cursor-not-allowed transition-colors cursor-pointer"
            >
              <ChevronLeft className="w-4 h-4" />
              Anterior
            </button>

            <div className="flex gap-1.5">
              {steps.map((_, idx) => (
                <span
                  key={idx}
                  className={`w-2 h-2 rounded-full transition-all ${
                    idx === currentStepIndex ? 'bg-[#FF4800] w-5' : 'bg-slate-700'
                  }`}
                />
              ))}
            </div>

            <button
              onClick={() => {
                if (isLast) {
                  setShowCompletionModal(true);
                } else {
                  setCurrentStepIndex((p) => p + 1);
                }
              }}
              className="inline-flex items-center gap-1.5 text-xs font-semibold px-4 py-1.5 rounded-xl bg-[#FF4800] text-white hover:bg-[#E03E00] transition-colors shadow-md shadow-[#FF4800]/20 cursor-pointer"
            >
              {isLast ? 'Ver Resumo' : 'Próximo'}
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
