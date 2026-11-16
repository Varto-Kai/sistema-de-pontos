import React, { useState, useEffect } from 'react';
import { X, Clock, Users, Palette, Check, AlertCircle } from 'lucide-react';
import { escalasApi } from '../api';
import type { TurnoTrabalho } from '../types';

interface NovoTurnoModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
  turnoParaEditar?: TurnoTrabalho | null;
}

const PRESET_COLORS = [
  '#0284C7', // Nordic Cyan / Sky 600
  '#0EA5E9', // Sky 500
  '#10B981', // Emerald 500
  '#F59E0B', // Amber 500
  '#8B5CF6', // Purple 500
  '#EC4899', // Pink 500
  '#64748B', // Slate 500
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
  const [cor, setCor] = useState('#0284C7');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (turnoParaEditar) {
      setNome(turnoParaEditar.nome);
      setHorarioInicio(turnoParaEditar.horario_inicio);
      setHorarioFim(turnoParaEditar.horario_fim);
      setIntervaloMinutos(turnoParaEditar.intervalo_minutos || 60);
      setQuorumMinimo(turnoParaEditar.quorum_minimo || 4);
      setCor(turnoParaEditar.cor_identificadora || '#0284C7');
    } else {
      setNome('');
      setHorarioInicio('08:00');
      setHorarioFim('17:00');
      setIntervaloMinutos(60);
      setQuorumMinimo(4);
      setCor('#0284C7');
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

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white dark:bg-[#0D1524] rounded-3xl border border-slate-200/90 dark:border-[#1E2D44] shadow-2xl w-full max-w-lg overflow-hidden animate-in fade-in-50 zoom-in-95 duration-200">
        {/* Header do Modal */}
        <div className="flex items-center justify-between p-6 border-b border-slate-100 dark:border-[#1E2D44]">
          <div className="flex items-center gap-3">
            <span
              className="w-4 h-4 rounded-full ring-2 ring-white dark:ring-[#0D1524] shadow-2xs"
              style={{ backgroundColor: cor }}
            />
            <div>
              <h2 className="text-lg font-display font-bold text-slate-900 dark:text-white">
                {turnoParaEditar ? 'Editar Turno & Quórum' : 'Novo Turno & Quórum do Time'}
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Defina os horários, pausas e a capacidade mínima requerida da equipe.
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Formulário */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {errorMsg && (
            <div className="p-3.5 rounded-2xl bg-rose-500/10 border border-rose-500/30 text-rose-600 dark:text-rose-400 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          {/* Nome do Turno */}
          <div className="space-y-1.5">
            <label className="text-xs font-bold text-slate-700 dark:text-slate-300">
              Nome do Turno de Trabalho
            </label>
            <input
              type="text"
              required
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              placeholder="Ex: Comercial 8h (CLT), Suporte ISP N1, Plantão 12x36"
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#131E33] text-sm text-slate-900 dark:text-white focus:outline-hidden focus:ring-2 focus:ring-sky-500"
            />
          </div>

          {/* Horários Início e Fim */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-bold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-sky-500" />
                Horário de Início
              </label>
              <input
                type="text"
                required
                value={horarioInicio}
                onChange={(e) => setHorarioInicio(e.target.value)}
                placeholder="08:00"
                pattern="^\d{2}:\d{2}$"
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#131E33] text-sm font-mono text-slate-900 dark:text-white focus:outline-hidden focus:ring-2 focus:ring-sky-500"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-bold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-sky-500" />
                Horário de Término
              </label>
              <input
                type="text"
                required
                value={horarioFim}
                onChange={(e) => setHorarioFim(e.target.value)}
                placeholder="17:00"
                pattern="^\d{2}:\d{2}$"
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#131E33] text-sm font-mono text-slate-900 dark:text-white focus:outline-hidden focus:ring-2 focus:ring-sky-500"
              />
            </div>
          </div>

          {/* Quórum Mínimo da Equipe & Intervalo */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-bold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                <Users className="w-3.5 h-3.5 text-sky-500" />
                Quórum Mínimo do Time
              </label>
              <input
                type="number"
                min="1"
                max="100"
                required
                value={quorumMinimo}
                onChange={(e) => setQuorumMinimo(parseInt(e.target.value) || 1)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#131E33] text-sm font-mono text-slate-900 dark:text-white focus:outline-hidden focus:ring-2 focus:ring-sky-500"
              />
              <span className="text-[10px] text-slate-400">Operadores requeridos</span>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-bold text-slate-700 dark:text-slate-300">
                Pausa Intrajornada (CLT)
              </label>
              <select
                value={intervaloMinutos}
                onChange={(e) => setIntervaloMinutos(parseInt(e.target.value))}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#131E33] text-sm text-slate-900 dark:text-white focus:outline-hidden focus:ring-2 focus:ring-sky-500 cursor-pointer"
              >
                <option value={15}>15 minutos (Jornada até 6h)</option>
                <option value={60}>60 minutos (Jornada padrão 8h)</option>
                <option value={90}>90 minutos (Almoço estendido)</option>
                <option value={120}>120 minutos (2 horas)</option>
              </select>
              <span className="text-[10px] text-slate-400">Conforme Art. 71 CLT</span>
            </div>
          </div>

          {/* Cor Identificadora */}
          <div className="space-y-1.5">
            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
              <Palette className="w-3.5 h-3.5 text-sky-500" />
              Cor de Destaque no Heatmap
            </label>
            <div className="flex items-center gap-2 pt-1">
              {PRESET_COLORS.map((c) => (
                <button
                  key={c}
                  type="button"
                  onClick={() => setCor(c)}
                  className={`w-7 h-7 rounded-xl flex items-center justify-center transition-all cursor-pointer ${
                    cor === c ? 'ring-2 ring-sky-500 ring-offset-2 dark:ring-offset-[#0D1524] scale-110' : 'opacity-80 hover:opacity-100'
                  }`}
                  style={{ backgroundColor: c }}
                >
                  {cor === c && <Check className="w-3.5 h-3.5 text-white" />}
                </button>
              ))}
            </div>
          </div>

          {/* Rodapé com Ações */}
          <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-100 dark:border-[#1E2D44]">
            <button
              type="button"
              onClick={onClose}
              disabled={loading}
              className="px-4 py-2.5 text-xs font-bold rounded-xl text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors cursor-pointer"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={loading}
              className="btn-pressable px-5 py-2.5 text-xs font-bold rounded-xl bg-sky-600 hover:bg-sky-500 text-white shadow-xs shadow-sky-600/20 flex items-center gap-2 transition-all cursor-pointer disabled:opacity-50"
            >
              {loading ? 'Salvando...' : 'Salvar Turno & Quórum'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
