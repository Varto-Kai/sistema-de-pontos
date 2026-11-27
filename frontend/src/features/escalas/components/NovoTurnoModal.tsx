import React, { useState, useEffect } from 'react';
import { X, Clock, Users, Palette, Check, AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { escalasApi } from '../api';
import type { TurnoTrabalho } from '../types';

interface NovoTurnoModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
  turnoParaEditar?: TurnoTrabalho | null;
}

const PRESET_COLORS = [
  '#17352A',
  '#2F7D4F',
  '#3F6E8C',
  '#8A6D00',
  '#C2410C',
  '#BE123C',
  '#5F6157',
];

export const NovoTurnoModal: React.FC<NovoTurnoModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  turnoParaEditar,
}) => {
  const [nome, setNome] = useState('');
  const [horarioInicio, setHorarioInicio] = useState('08:00');
  const [horarioFim, setHorarioFim] = useState('17:00');
  const [intervaloMinutos, setIntervaloMinutos] = useState(60);
  const [quorumMinimo, setQuorumMinimo] = useState(4);
  const [cor, setCor] = useState('#17352A');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (turnoParaEditar) {
      setNome(turnoParaEditar.nome);
      setHorarioInicio(turnoParaEditar.horario_inicio);
      setHorarioFim(turnoParaEditar.horario_fim);
      setIntervaloMinutos(turnoParaEditar.intervalo_minutos || 60);
      setQuorumMinimo(turnoParaEditar.quorum_minimo || 4);
      setCor(turnoParaEditar.cor_identificadora || '#17352A');
    } else {
      setNome('');
      setHorarioInicio('08:00');
      setHorarioFim('17:00');
      setIntervaloMinutos(60);
      setQuorumMinimo(4);
      setCor('#17352A');
    }
    setErrorMsg(null);
  }, [turnoParaEditar, isOpen]);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!nome.trim()) {
      setErrorMsg('Informe o nome do turno de trabalho.');
      return;
    }
    if (quorumMinimo < 1) {
      setErrorMsg('O quórum mínimo da equipe deve ser de pelo menos 1 operador.');
      return;
    }

    setLoading(true);
    setErrorMsg(null);

    try {
      await escalasApi.salvarTurno({
        id: turnoParaEditar?.id,
        nome: nome.trim(),
        horario_inicio: horarioInicio,
        horario_fim: horarioFim,
        duracao_minutos: 480,
        intervalo_minutos: Number(intervaloMinutos),
        quorum_minimo: Number(quorumMinimo),
        cor_identificadora: cor,
        ativo: 1,
      });

      onSuccess();
    } catch (err: any) {
      setErrorMsg(err.message || 'Erro ao salvar turno e quórum da equipe.');
    } finally {
      setLoading(false);
    }
  };

  const inputClass =
    'w-full px-3.5 py-2.5 rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)] text-sm text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  return (
    <div
      className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className="bg-[var(--p-card)] rounded-[var(--r-xl)] border border-[var(--p-line)] shadow-[var(--shadow-float)] w-full max-w-lg overflow-hidden text-[var(--p-ink)]">
        <div className="flex items-center justify-between p-6 border-b border-[var(--p-line)] bg-[var(--p-surface)]">
          <div className="flex items-center gap-3">
            <span
              className="w-4 h-4 rounded-full border border-[var(--p-line-strong)]"
              style={{ backgroundColor: cor }}
            />
            <div>
              <h2 className="t-h3 text-[var(--p-ink)]">
                {turnoParaEditar ? 'Editar Turno & Quórum' : 'Novo Turno & Quórum do Time'}
              </h2>
              <p className="text-xs text-[var(--p-muted)]">
                Defina os horários, pausas e a capacidade mínima requerida da equipe.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar"
            className="p-2 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:text-[var(--p-ink)] hover:bg-[var(--p-card)] transition-colors cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {errorMsg && (
            <div className="p-3.5 rounded-[var(--r-md)] bg-[var(--danger)]/10 border border-[var(--danger)]/35 text-[var(--danger)] text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-[var(--p-ink)]">
              Nome do Turno de Trabalho
            </label>
            <input
              type="text"
              required
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              placeholder="Ex: Comercial 8h (CLT), Suporte ISP N1, Plantão 12x36"
              className={inputClass}
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-[var(--p-ink)] flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-[var(--p-accent)]" />
                Horário de Início
              </label>
              <input
                type="text"
                required
                value={horarioInicio}
                onChange={(e) => setHorarioInicio(e.target.value)}
                placeholder="08:00"
                pattern="^\d{2}:\d{2}$"
                className={`${inputClass} t-mono`}
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-[var(--p-ink)] flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-[var(--p-accent)]" />
                Horário de Término
              </label>
              <input
                type="text"
                required
                value={horarioFim}
                onChange={(e) => setHorarioFim(e.target.value)}
                placeholder="17:00"
                pattern="^\d{2}:\d{2}$"
                className={`${inputClass} t-mono`}
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-[var(--p-ink)] flex items-center gap-1.5">
                <Users className="w-3.5 h-3.5 text-[var(--p-accent)]" />
                Quórum Mínimo do Time
              </label>
              <input
                type="number"
                min="1"
                max="100"
                required
                value={quorumMinimo}
                onChange={(e) => setQuorumMinimo(parseInt(e.target.value) || 1)}
                className={`${inputClass} t-mono`}
              />
              <span className="t-micro text-[var(--p-muted)]">Operadores requeridos</span>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-[var(--p-ink)]">
                Pausa Intrajornada (CLT)
              </label>
              <select
                value={intervaloMinutos}
                onChange={(e) => setIntervaloMinutos(parseInt(e.target.value))}
                className={`${inputClass} cursor-pointer`}
              >
                <option value={15}>15 minutos (Jornada até 6h)</option>
                <option value={60}>60 minutos (Jornada padrão 8h)</option>
                <option value={90}>90 minutos (Almoço estendido)</option>
                <option value={120}>120 minutos (2 horas)</option>
              </select>
              <span className="t-micro text-[var(--p-muted)]">Conforme Art. 71 CLT</span>
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-[var(--p-ink)] flex items-center gap-1.5">
              <Palette className="w-3.5 h-3.5 text-[var(--p-accent)]" />
              Cor de Destaque no Heatmap
            </label>
            <div className="flex items-center gap-2 pt-1">
              {PRESET_COLORS.map((c) => (
                <button
                  key={c}
                  type="button"
                  onClick={() => setCor(c)}
                  className={`w-7 h-7 rounded-[var(--r-md)] flex items-center justify-center transition-transform cursor-pointer ${
                    cor === c
                      ? 'ring-2 ring-[var(--p-accent)] ring-offset-2 ring-offset-[var(--p-card)] scale-110'
                      : 'opacity-80 hover:opacity-100'
                  }`}
                  style={{ backgroundColor: c }}
                >
                  {cor === c && <Check className="w-3.5 h-3.5 text-[var(--p-bg)]" />}
                </button>
              ))}
            </div>
          </div>

          <div className="flex items-center justify-end gap-3 pt-4 border-t border-[var(--p-line)]">
            <Button type="button" variant="outline" size="sm" onClick={onClose} disabled={loading}>
              Cancelar
            </Button>
            <Button type="submit" size="sm" disabled={loading}>
              {loading ? 'Salvando...' : 'Salvar Turno & Quórum'}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
