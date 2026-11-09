import React, { useState, useMemo } from 'react';
import { EscalaMembro } from '../types';
import { Search, Users } from 'lucide-react';

interface TeamPresenceTableProps {
  liderados: EscalaMembro[];
  isLoading?: boolean;
}

export const TeamPresenceTable: React.FC<TeamPresenceTableProps> = ({
  liderados,
  isLoading = false,
}) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [scaleFilter, setScaleFilter] = useState<'TODAS' | '5x2' | '12x36'>('TODAS');

  const filteredMembers = useMemo(() => {
    return liderados.filter((m) => {
      const matchesSearch =
        m.nome.toLowerCase().includes(searchTerm.toLowerCase()) ||
        m.cargo.toLowerCase().includes(searchTerm.toLowerCase());

      const matchesScale =
        scaleFilter === 'TODAS'
          ? true
          : scaleFilter === '5x2'
          ? m.escala.includes('5x2')
          : m.escala.includes('12x36');

      return matchesSearch && matchesScale;
    });
  }, [liderados, searchTerm, scaleFilter]);

  return (
    <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#1A1A22] shadow-sm space-y-4">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-100 dark:border-slate-800/80">
        <div>
          <div className="flex items-center gap-2">
            <Users className="w-5 h-5 text-[#141CC9] dark:text-indigo-400" />
            <h2 className="font-display font-bold text-base text-slate-900 dark:text-white">
              Quadro de Presença & Escala
            </h2>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-100 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300">
              Tempo Real
            </span>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Diretrizes contratuais e situação diária dos colaboradores
          </p>
        </div>

        {/* Filtro Rápido de Escalas */}
        <div className="flex items-center gap-1.5 self-start sm:self-auto">
          {(['TODAS', '5x2', '12x36'] as const).map((scale) => (
            <button
              key={scale}
              type="button"
              onClick={() => setScaleFilter(scale)}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium transition cursor-pointer ${
                scaleFilter === scale
                  ? 'bg-[#141CC9] text-white shadow-sm'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700'
              }`}
            >
              {scale === 'TODAS' ? 'Todas' : scale}
            </button>
          ))}
        </div>
      </div>

      {/* Barra de Pesquisa */}
      <div className="relative">
        <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
        <input
          type="text"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          placeholder="Buscar por nome ou cargo..."
          className="w-full pl-9 pr-4 py-2 text-xs rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-[#FF4800] focus:ring-1 focus:ring-[#FF4800]"
        />
      </div>

      {/* Tabela de Colaboradores */}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-100 dark:border-slate-800 text-slate-400 font-medium">
              <th className="py-2.5 px-3">Colaborador</th>
              <th className="py-2.5 px-3">Escala</th>
              <th className="py-2.5 px-3">Horário Previsto</th>
              <th className="py-2.5 px-3 text-right">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800/50">
            {isLoading ? (
              <tr>
                <td colSpan={4} className="py-8 text-center text-slate-400 italic">
                  Carregando quadro de equipe...
                </td>
              </tr>
            ) : filteredMembers.length > 0 ? (
              filteredMembers.map((m) => (
                <tr key={m.id} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/30 transition">
                  <td className="py-3 px-3">
                    <div className="font-semibold text-slate-900 dark:text-slate-100">{m.nome}</div>
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">{m.cargo}</div>
                  </td>
                  <td className="py-3 px-3 font-mono text-slate-700 dark:text-slate-300">
                    {m.escala}
                  </td>
                  <td className="py-3 px-3 font-mono text-slate-700 dark:text-slate-300">
                    {m.horario_previsto}
                  </td>
                  <td className="py-3 px-3 text-right">
                    <span
                      className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                        m.status === 'Ok'
                          ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                          : 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300'
                      }`}
                    >
                      {m.status}
                    </span>
                  </td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={4} className="py-6 text-center text-slate-400 italic">
                  Nenhum colaborador encontrado com os filtros aplicados.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
