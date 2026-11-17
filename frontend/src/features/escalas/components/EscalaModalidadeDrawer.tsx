import React, { useState, useEffect } from 'react';
import {
  X,
  Search,
  Users,
  Clock,
  Briefcase,
  ExternalLink,
  Loader2,
  CalendarDays,
  ShieldCheck,
  AlertCircle,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { escalasApi } from '../api';
import type { ColaboradorModalidadeItem } from '../types';

interface EscalaModalidadeDrawerProps {
  modalidade: string | null;
  isOpen: boolean;
  onClose: () => void;
}

export const EscalaModalidadeDrawer: React.FC<EscalaModalidadeDrawerProps> = ({
  modalidade,
  isOpen,
  onClose,
}) => {
  const [loading, setLoading] = useState(false);
  const [colaboradores, setColaboradores] = useState<ColaboradorModalidadeItem[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!isOpen || !modalidade) {
      setColaboradores([]);
      setSearchTerm('');
      setError(null);
      return;
    }

    setLoading(true);
    setError(null);
    escalasApi
      .getColaboradoresModalidade(modalidade)
      .then((res) => {
        setColaboradores(res.colaboradores || []);
      })
      .catch((err) => {
        setError(err.message || 'Erro ao carregar colaboradores da escala.');
      })
      .finally(() => {
        setLoading(false);
      });
  }, [isOpen, modalidade]);

  if (!isOpen) return null;

  const filtered = colaboradores.filter((c) => {
    const q = searchTerm.toLowerCase();
    const nome = (c.nome || '').toLowerCase();
    const mat = (c.matricula || '').toLowerCase();
    const cargo = (c.cargo || '').toLowerCase();
    const depto = (c.departamento || '').toLowerCase();
    return nome.includes(q) || mat.includes(q) || cargo.includes(q) || depto.includes(q);
  });

  const getStatusBadge = (status: ColaboradorModalidadeItem['status_hoje']) => {
    switch (status) {
      case 'TRABALHANDO':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
            Trabalhando Hoje
          </span>
        );
      case 'FOLGA':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-sky-500/15 text-sky-600 dark:text-sky-400 border border-sky-500/30">
            <span className="w-1.5 h-1.5 rounded-full bg-sky-500" />
            Folga Escalar
          </span>
        );
      case 'FERIAS':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-purple-500/15 text-purple-600 dark:text-purple-400 border border-purple-500/30">
            <CalendarDays className="w-3 h-3" />
            Em Férias
          </span>
        );
      case 'ATESTADO':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30">
            <ShieldCheck className="w-3 h-3" />
            Afastamento / Atestado
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300">
            {status}
          </span>
        );
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex justify-end">
      <div
        className="w-full max-w-xl bg-white dark:bg-[#0D1524] h-full shadow-2xl flex flex-col border-l border-slate-200/90 dark:border-[#1E2D44] animate-in slide-in-from-right duration-200 overflow-hidden"
        role="dialog"
        aria-modal="true"
      >
        {/* Header do Drawer */}
        <div className="p-5 sm:p-6 border-b border-slate-100 dark:border-[#1E2D44] flex items-center justify-between bg-slate-50/70 dark:bg-[#131E33]/70">
          <div className="flex items-center gap-3">
            <span className="p-2.5 rounded-2xl bg-sky-500/10 text-sky-600 dark:text-sky-400 shrink-0">
              <Users className="w-6 h-6" />
            </span>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg font-display font-extrabold text-slate-900 dark:text-white">
                  Escala {modalidade}
                </h2>
                <span className="px-2.5 py-0.5 rounded-full text-xs font-mono font-bold bg-sky-500/10 text-sky-600 dark:text-sky-400 border border-sky-500/20">
                  {colaboradores.length} {colaboradores.length === 1 ? 'colaborador' : 'colaboradores'}
                </span>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Detalhamento dos colaboradores vinculados e telemetria de plantão hoje
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="btn-pressable p-2 rounded-xl text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            aria-label="Fechar painel"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Barra de Pesquisa */}
        <div className="p-4 border-b border-slate-100 dark:border-[#1E2D44] bg-slate-50/40 dark:bg-[#0A101D]/40">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Buscar por nome, matrícula, cargo ou departamento..."
              className="w-full pl-10 pr-4 py-2 text-xs rounded-xl bg-white dark:bg-[#131E33] border border-slate-200 dark:border-[#1E2D44] text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-sky-500/30 focus:border-sky-500"
            />
          </div>
        </div>

        {/* Lista de Colaboradores */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-3">
          {loading ? (
            <div className="py-20 flex flex-col items-center justify-center gap-3 text-slate-400">
              <Loader2 className="w-6 h-6 animate-spin text-sky-500" />
              <span className="text-xs font-mono">Carregando colaboradores da modalidade...</span>
            </div>
          ) : error ? (
            <div className="p-4 rounded-2xl bg-rose-500/10 border border-rose-500/30 text-rose-600 dark:text-rose-400 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          ) : filtered.length === 0 ? (
            <div className="py-16 text-center text-slate-400">
              <Users className="w-8 h-8 mx-auto mb-2 opacity-40" />
              <p className="text-sm font-semibold">Nenhum colaborador encontrado</p>
              <p className="text-xs text-slate-500 mt-1">
                {searchTerm
                  ? 'Nenhum resultado corresponde à sua pesquisa.'
                  : `Nenhum colaborador alocado na modalidade ${modalidade}.`}
              </p>
            </div>
          ) : (
            filtered.map((colab) => (
              <div
                key={colab.id}
                className="p-4 rounded-2xl bg-slate-50/70 dark:bg-[#131E33] border border-slate-200/80 dark:border-[#1E2D44] hover:border-sky-500/40 transition-all flex flex-col gap-3 group"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-sky-500/20 to-cyan-500/20 text-sky-600 dark:text-sky-400 flex items-center justify-center font-display font-bold text-sm shrink-0 border border-sky-500/20">
                      {colab.nome.charAt(0).toUpperCase()}
                    </div>
                    <div className="min-w-0">
                      <h4 className="text-sm font-display font-bold text-slate-900 dark:text-white truncate group-hover:text-sky-600 dark:group-hover:text-sky-400 transition-colors">
                        {colab.nome}
                      </h4>
                      <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                        {colab.matricula && (
                          <span className="font-mono">#{colab.matricula}</span>
                        )}
                        {colab.matricula && colab.cargo && <span>•</span>}
                        {colab.cargo && (
                          <span className="truncate flex items-center gap-1">
                            <Briefcase className="w-3 h-3 shrink-0" />
                            {colab.cargo}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                  <div className="shrink-0">{getStatusBadge(colab.status_hoje)}</div>
                </div>

                <div className="flex items-center justify-between pt-2 border-t border-slate-200/50 dark:border-[#1E2D44]/50 text-xs text-slate-500 dark:text-slate-400">
                  <div className="flex items-center gap-1.5 font-mono">
                    <Clock className="w-3.5 h-3.5 text-sky-500" />
                    <span>
                      {colab.horario_entrada && colab.horario_saida
                        ? `${colab.horario_entrada} às ${colab.horario_saida}`
                        : colab.carga_horaria_diaria
                        ? `${colab.carga_horaria_diaria}h/dia`
                        : 'Horário padrão'}
                    </span>
                  </div>
                  {colab.departamento && (
                    <span className="px-2 py-0.5 rounded-md bg-slate-200/60 dark:bg-slate-800 text-[11px]">
                      {colab.departamento}
                    </span>
                  )}
                </div>
              </div>
            ))
          )}
        </div>

        {/* Footer com link para Gestão de Colaboradores */}
        <div className="p-4 sm:p-5 border-t border-slate-100 dark:border-[#1E2D44] bg-slate-50/70 dark:bg-[#131E33]/70 flex items-center justify-between">
          <span className="text-xs text-slate-500 dark:text-slate-400">
            Total filtrado: <strong className="text-slate-900 dark:text-white">{filtered.length}</strong>
          </span>
          <Link
            to="/colaboradores"
            onClick={onClose}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold text-sky-600 dark:text-sky-400 hover:bg-sky-500/10 border border-sky-500/20 transition-colors"
          >
            <span>Ver Gestão de Pessoas</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>
    </div>
  );
};
