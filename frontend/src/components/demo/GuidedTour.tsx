import React, { useEffect, useState, useMemo } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { ChevronRight, ChevronLeft, X, Sparkles, Target } from 'lucide-react';
import { PersonaRole, TourStep } from './types';

interface GuidedTourProps {
  isOpen: boolean;
  onClose: () => void;
  activePersona: PersonaRole;
}

const TOUR_SCRIPTS: Record<PersonaRole, TourStep[]> = {
  diretor: [
    {
      target: '[data-tour="ptrp-kpis"]',
      route: '/ptrp',
      title: 'Visão Operacional & Assiduidade',
      description: 'Métricas executivas em tempo real de assiduidade e jornada dos colaboradores da Vanguarda Logística, sem ruídos técnicos ou distrações visuais.',
      badge: 'Eficiência Operacional',
      placement: 'bottom',
    },
    {
      target: '[data-tour="ptrp-banco-horas"]',
      route: '/ptrp',
      title: 'Telemetria do Banco de Horas',
      description: 'Monitoramento da exposição a horas extras e saldo apurado (créditos 50%/100% e débitos), prevenindo passivos trabalhistas.',
      badge: 'Controle de Custos',
      placement: 'bottom',
    },
    {
      target: '[data-tour="ptrp-justificativas"]',
      route: '/ptrp',
      title: 'Workflow de Ajustes e Ocorrências',
      description: 'Fila de justificativas e atestados com aprovação em 1 clique pelo gestor. A Portaria 671 garante que o ponto nunca seja bloqueado.',
      badge: 'Produtividade de Gestão',
      placement: 'top',
    },
    {
      target: '[data-tour="ponto-clock"]',
      route: '/',
      title: 'Coleta de Ponto Livre & Irrestrita',
      description: 'Interface minimalista do colaborador. Conformidade plena com os artigos 74 e 80: registro instantâneo sem fricção nem travas por horário.',
      badge: 'Conformidade MTP 671',
      placement: 'bottom',
    },
    {
      target: '[data-tour="demo-health-badge"]',
      route: '/ptrp',
      title: 'Backend 100% Auditado & Operacional',
      description: 'Comprovação técnica da robustez da arquitetura: 136/136 testes automatizados validados e integridade criptográfica sem poluição de tela.',
      badge: 'Engenharia Confiável',
      placement: 'top',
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
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [rect, setRect] = useState<DOMRect | null>(null);

  const steps = useMemo(() => TOUR_SCRIPTS[activePersona] || TOUR_SCRIPTS.diretor, [activePersona]);
  const currentStep = steps[currentStepIndex];

  // Garante que o índice esteja dentro dos limites ao trocar de persona
  useEffect(() => {
    setCurrentStepIndex(0);
  }, [activePersona]);

  // Navega para a rota do passo caso não esteja nela
  useEffect(() => {
    if (!isOpen || !currentStep) return;
    if (location.pathname !== currentStep.route) {
      navigate(currentStep.route);
    }
  }, [isOpen, currentStep, location.pathname, navigate]);

  // Recalcula o bounding box do elemento alvo
  useEffect(() => {
    if (!isOpen || !currentStep) {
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

    const timer = setTimeout(updateRect, 250);
    window.addEventListener('resize', updateRect);
    window.addEventListener('scroll', updateRect, true);

    return () => {
      clearTimeout(timer);
      window.removeEventListener('resize', updateRect);
      window.removeEventListener('scroll', updateRect, true);
    };
  }, [isOpen, currentStep, location.pathname]);

  // Navegação por teclado (Esc, ArrowRight, ArrowLeft)
  useEffect(() => {
    if (!isOpen) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      } else if (e.key === 'ArrowRight') {
        if (currentStepIndex < steps.length - 1) {
          setCurrentStepIndex((prev) => prev + 1);
        } else {
          onClose();
        }
      } else if (e.key === 'ArrowLeft') {
        if (currentStepIndex > 0) {
          setCurrentStepIndex((prev) => prev - 1);
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, currentStepIndex, steps.length, onClose]);

  if (!isOpen || !currentStep) return null;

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

      {/* Card Flutuante de Instrução do Tour */}
      <div className="fixed inset-x-0 bottom-24 flex justify-center px-4 pointer-events-auto">
        <div className="w-full max-w-lg bg-slate-900/95 dark:bg-slate-900/95 text-white p-6 rounded-2xl border border-slate-700/80 shadow-2xl backdrop-blur-md animate-in fade-in slide-in-from-bottom-4 duration-200">
          <div className="flex items-center justify-between gap-3 mb-3">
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

          <h3 className="font-display font-bold text-base text-slate-100 mb-2 tracking-tight">
            {currentStep.title}
          </h3>

          <p className="text-xs text-slate-300 leading-relaxed mb-5">
            {currentStep.description}
          </p>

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
                  onClose();
                } else {
                  setCurrentStepIndex((p) => p + 1);
                }
              }}
              className="inline-flex items-center gap-1.5 text-xs font-semibold px-4 py-1.5 rounded-xl bg-orange-500 text-white hover:bg-orange-600 transition-colors shadow-md shadow-orange-500/20 cursor-pointer"
            >
              {isLast ? 'Concluir' : 'Próximo'}
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
