import React, { useEffect, useState, useMemo } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { 
  ChevronRight, 
  ChevronLeft, 
  X, 
  Sparkles, 
  CheckCircle2, 
  Clock, 
  RotateCcw,
  Zap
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
      description: 'A Portaria 671 (Art. 74/80) proíbe bloquear o trabalhador. Registre um ponto com atraso e justificativa voluntária para ver a coleta livre em ação.',
      badge: 'Coleta Livre MTP 671',
      placement: 'bottom',
    },
    {
      target: '[data-tour="ptrp-justificativas"]',
      route: '/ptrp',
      title: 'Passo 2: Gestão de Exceção no PTRP',
      description: 'O ponto foi gravado instantaneamente no ledger com hash SHA-256. A justificativa do atraso já está na fila do gestor para despacho com 1 clique.',
      badge: 'Fila PTRP Despachada',
      placement: 'top',
    },
    {
      target: '[data-tour="espelho-mensal"]',
      route: '/espelho',
      title: 'Passo 3: Apuração CLT em Tempo Real',
      description: 'Observe o cálculo imediato: a jornada e o saldo do banco de horas foram recalculados pelo motor CLT na hora, sem lote noturno nem atrasos.',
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
  const [isApprovingAdjustment, setIsApprovingAdjustment] = useState(false);
  const [adjustmentApproved, setAdjustmentApproved] = useState(false);
  const [isResetting, setIsResetting] = useState(false);
  const [actionFeedback, setActionFeedback] = useState<string | null>(null);
  const [showCompletionModal, setShowCompletionModal] = useState(false);

  const steps = useMemo(() => TOUR_SCRIPTS[activePersona] || TOUR_SCRIPTS.diretor, [activePersona]);
  const currentStep = steps[currentStepIndex];

  // Garante que o índice esteja dentro dos limites ao trocar de persona ou abrir
  useEffect(() => {
    setCurrentStepIndex(0);
    setShowCompletionModal(false);
    setActionFeedback(null);
  }, [activePersona, isOpen]);

  // Navega para a rota do passo caso não esteja nela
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

  // Navegação por teclado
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

  // Ação Prática: Registrar Ponto em Atraso com Justificativa (Passo 1)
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
          colaborador_id: 2, // Mariana Costa (RH)
          senha: 'gestor123',
          tipo_coletor: '02',
          indicador_conexao: '0',
          latitude: -23.561414,
          longitude: -46.655881,
          precisao_gps: 5.0,
          idempotency_key: `tour_punch_${Date.now()}`,
          marcador_monotonico: String(Date.now()),
          data_hora_marcacao: isoLocal,
          device_id: 'demo-tour-terminal-01',
          justificativa: 'Congestionamento Rodovia Anhanguera (Atraso 18 min)',
        }),
      });

      setPunchSimulated(true);
      setActionFeedback('✓ Ponto registrado com sucesso (HTTP 200)! Coleta livre confirmada.');
      queryClient.invalidateQueries();
    } catch (err: any) {
      setActionFeedback(`Erro ao registrar: ${err.message}`);
    } finally {
      setIsSimulatingPunch(false);
    }
  };

  // Ação Prática: Aprovar o Ajuste no PTRP (Passo 2)
  const executarAprovacaoSimulada = async () => {
    try {
      setIsApprovingAdjustment(true);
      setActionFeedback(null);

      // Buscar ajustes pendentes para pegar o ID real
      const ajustes = await apiClient<any[]>('/api/ajustes');
      const pendente = ajustes?.find((a) => a.status === 'PENDENTE');

      if (pendente) {
        await apiClient(`/api/ajustes/${pendente.id}/aprovar`, {
          method: 'POST',
          body: JSON.stringify({
            justificativa: 'Aprovado via Tour Interativo: Tolerância de tráfego confirmada.',
          }),
        });
        setAdjustmentApproved(true);
        setActionFeedback('✓ Justificativa homologada com sucesso! Status alterado para APROVADO.');
        queryClient.invalidateQueries();
      } else {
        setActionFeedback('Nenhum ajuste pendente encontrado para aprovação.');
      }
    } catch (err: any) {
      setActionFeedback(`Erro ao aprovar: ${err.message}`);
    } finally {
      setIsApprovingAdjustment(false);
    }
  };

  // Resetar cenário demo ao finalizar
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
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-in fade-in">
        <div className="w-full max-w-lg bg-slate-900 text-white rounded-3xl border border-slate-800 p-8 shadow-2xl space-y-6 text-center">
          <div className="w-16 h-16 rounded-2xl bg-orange-500/20 text-orange-400 mx-auto flex items-center justify-center">
            <Sparkles className="w-8 h-8" />
          </div>

          <div className="space-y-2">
            <h2 className="font-display font-bold text-2xl text-white tracking-tight">
              Ciclo Operacional Concluído!
            </h2>
            <p className="text-xs text-slate-300 leading-relaxed max-w-md mx-auto">
              Você comprovou a integridade e execução do backend ponta a ponta:
            </p>
          </div>

          <div className="bg-slate-950/80 rounded-2xl p-4 text-left border border-slate-800/80 space-y-3 font-mono text-xs">
            <div className="flex items-center gap-2.5 text-emerald-400">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>1. Coleta Livre (REP-P): Ponto registrado sem bloqueios (MTP 671)</span>
            </div>
            <div className="flex items-center gap-2.5 text-emerald-400">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>2. Gestão PTRP: Justificativa de atraso homologada em 1 clique</span>
            </div>
            <div className="flex items-center gap-2.5 text-emerald-400">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>3. Motor CLT: Espelho e banco de horas recalculados em tempo real</span>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
            <button
              onClick={executarResetDemo}
              disabled={isResetting}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-orange-500 hover:bg-orange-600 text-white font-semibold text-xs transition-colors cursor-pointer disabled:opacity-50"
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
            background: 'rgba(2, 6, 23, 0.75)',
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
          className="fixed rounded-2xl pointer-events-none ring-3 ring-orange-500 shadow-lg shadow-orange-500/20 transition-all duration-300 animate-pulse"
          style={{
            top: `${rect.top - 8}px`,
            left: `${rect.left - 8}px`,
            width: `${rect.width + 16}px`,
            height: `${rect.height + 16}px`,
          }}
        />
      )}

      {/* Card Flutuante de Instrução e Ação Prática */}
      <div className="fixed inset-x-0 bottom-24 flex justify-center px-4 pointer-events-auto">
        <div className="w-full max-w-lg bg-slate-900/95 dark:bg-slate-900/95 text-white p-6 rounded-2xl border border-slate-700/80 shadow-2xl backdrop-blur-md animate-in fade-in slide-in-from-bottom-4 duration-200 space-y-4">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <span className="flex items-center gap-1 text-[11px] font-semibold tracking-wider uppercase px-2.5 py-0.5 rounded-full bg-orange-500/20 text-orange-400 border border-orange-500/30">
                <Sparkles className="w-3 h-3" />
                {currentStep.badge}
              </span>
              <span className="text-xs font-mono text-slate-400">
                Passo {currentStepIndex + 1} de {steps.length}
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

          <h3 className="font-display font-bold text-base text-slate-100 tracking-tight">
            {currentStep.title}
          </h3>

          <p className="text-xs text-slate-300 leading-relaxed">
            {currentStep.description}
          </p>

          {/* Área de Ação Assistida Interativa para o Diretor */}
          {activePersona === 'diretor' && currentStepIndex === 0 && (
            <div className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 space-y-2">
              <div className="text-[11px] font-mono text-slate-400 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-orange-400" />
                <span>Simulação: Mariana Costa · Justificativa de Atraso (18 min)</span>
              </div>
              <button
                onClick={executarBatidaSimulada}
                disabled={isSimulatingPunch || punchSimulated}
                className="w-full inline-flex items-center justify-center gap-2 py-2 px-3 rounded-lg bg-orange-500/20 hover:bg-orange-500/30 text-orange-300 font-semibold text-xs border border-orange-500/30 transition-colors cursor-pointer disabled:opacity-50"
              >
                <Zap className="w-3.5 h-3.5" />
                <span>{punchSimulated ? '✓ Batida Realizada no Backend' : '⚡ Disparar Batida de Teste com Atraso'}</span>
              </button>
            </div>
          )}

          {activePersona === 'diretor' && currentStepIndex === 1 && (
            <div className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 space-y-2">
              <div className="text-[11px] font-mono text-slate-400 flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                <span>Despacho PTRP: Homologar atraso com justificativa de trânsito</span>
              </div>
              <button
                onClick={executarAprovacaoSimulada}
                disabled={isApprovingAdjustment || adjustmentApproved}
                className="w-full inline-flex items-center justify-center gap-2 py-2 px-3 rounded-lg bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 font-semibold text-xs border border-emerald-500/30 transition-colors cursor-pointer disabled:opacity-50"
              >
                <Zap className="w-3.5 h-3.5" />
                <span>{adjustmentApproved ? '✓ Justificativa Aprovada no Banco' : '⚡ Homologar Ajuste Pendente Agora'}</span>
              </button>
            </div>
          )}

          {actionFeedback && (
            <div className="text-[11px] font-mono px-3 py-1.5 rounded-lg bg-slate-800/80 text-emerald-400 border border-emerald-500/20 flex items-center gap-2 animate-in fade-in">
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
                    idx === currentStepIndex ? 'bg-orange-500 w-5' : 'bg-slate-700'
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
              className="inline-flex items-center gap-1.5 text-xs font-semibold px-4 py-1.5 rounded-xl bg-orange-500 text-white hover:bg-orange-600 transition-colors shadow-md shadow-orange-500/20 cursor-pointer"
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
