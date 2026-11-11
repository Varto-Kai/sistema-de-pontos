import React, { useState } from 'react';
import { Send, CheckCircle2 } from 'lucide-react';

interface TeamMember {
  id: number;
  nome: string;
  cargo: string;
  status: 'Ok' | 'Pendente' | 'Folga' | string;
  iniciais: string;
}

interface QuickTeamActionsCardProps {
  equipe?: TeamMember[];
  onAprovarRapido?: (memberId: number, nota: string) => void;
}

export const QuickTeamActionsCard: React.FC<QuickTeamActionsCardProps> = ({
  equipe,
  onAprovarRapido,
}) => {
  const defaultEquipe: TeamMember[] = [
    { id: 1, nome: 'Livia Bator', cargo: 'Dev Frontend', status: 'Ok', iniciais: 'LB' },
    { id: 2, nome: 'Randy Press', cargo: 'Analista Fiscal', status: 'Pendente', iniciais: 'RP' },
    { id: 3, nome: 'Workman Silva', cargo: 'Suporte NOC', status: 'Ok', iniciais: 'WS' },
    { id: 4, nome: 'Elena Rostova', cargo: 'RH & DP', status: 'Folga', iniciais: 'ER' },
  ];

  const members = equipe && equipe.length > 0 ? equipe : defaultEquipe;
  const [selectedMember, setSelectedMember] = useState<number>(members[0]?.id ?? 1);
  const [nota, setNota] = useState('');
  const [feedback, setFeedback] = useState<string | null>(null);

  const currentMember = members.find((m) => m.id === selectedMember) || members[0];

  const handleAction = () => {
    if (onAprovarRapido) {
      onAprovarRapido(selectedMember, nota);
    }
    setFeedback('Despacho registrado no livro-razão PTRP.');
    setTimeout(() => setFeedback(null), 3000);
    setNota('');
  };

  return (
    <div className="card-taste rounded-2xl bg-white dark:bg-[#111622] p-6 shadow-xs border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between">
      <div className="pb-3 border-b border-slate-100 dark:border-slate-800/80 flex items-center justify-between">
        <div>
          <h3 className="font-display font-bold text-base text-slate-900 dark:text-white tracking-tight">
            Despacho Ágil de Equipe
          </h3>
          <p className="text-xs text-slate-400">
            Aprovação e anotação imediata de tolerâncias e escala
          </p>
        </div>
        <span className="text-xs font-mono font-medium text-slate-600 dark:text-slate-300 bg-slate-100 dark:bg-slate-800/80 px-2.5 py-0.5 rounded-full border border-slate-200 dark:border-slate-700">
          {members.length} liderados
        </span>
      </div>

      {/* Seletor de Membros da Equipe */}
      <div className="my-auto py-3">
        <div className="flex items-center gap-3 overflow-x-auto pb-2 scrollbar-none">
          {members.map((m) => {
            const isSelected = selectedMember === m.id;
            return (
              <button
                key={m.id}
                type="button"
                onClick={() => setSelectedMember(m.id)}
                className={`flex flex-col items-center gap-1.5 p-2 rounded-xl transition-all duration-150 shrink-0 cursor-pointer border ${
                  isSelected
                    ? 'bg-orange-50/70 dark:bg-orange-950/25 border-[#FF4800]/40 dark:border-orange-500/50 shadow-2xs'
                    : 'border-transparent opacity-80 hover:opacity-100 hover:bg-slate-50 dark:hover:bg-slate-800/40'
                }`}
              >
                <div
                  className={`relative w-11 h-11 rounded-full flex items-center justify-center font-display font-semibold text-xs shadow-2xs transition-colors ${
                    isSelected
                      ? 'bg-gradient-to-tr from-[#FF4800] to-[#FF671C] text-white ring-2 ring-[#FF4800]/25'
                      : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700'
                  }`}
                >
                  {m.iniciais}
                  {m.status === 'Pendente' && (
                    <span className="absolute top-0 right-0 w-2.5 h-2.5 rounded-full bg-[#FF4800] ring-2 ring-white dark:ring-slate-900" />
                  )}
                </div>
                <div className="text-center w-20">
                  <div className="text-xs font-semibold text-slate-900 dark:text-white truncate">
                    {m.nome.split(' ')[0]}
                  </div>
                  <div className="text-[10px] font-mono text-slate-400 truncate">
                    {m.status}
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Caixa de Ação Rápida */}
      <div className="pt-2">
        <div className="flex items-center gap-2">
          <input
            type="text"
            value={nota}
            onChange={(e) => setNota(e.target.value)}
            placeholder={`Nota para ${currentMember?.nome.split(' ')[0] || 'colaborador'}...`}
            className="flex-1 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:border-[#141CC9] focus:ring-1 focus:ring-[#141CC9]/30 transition-all font-sans"
          />
          <button
            type="button"
            onClick={handleAction}
            className="btn-pressable inline-flex items-center gap-1.5 bg-[#141CC9] hover:bg-[#5646CE] text-white px-4 py-2 rounded-xl text-xs font-semibold shadow-xs cursor-pointer shrink-0"
          >
            <span>Despachar</span>
            <Send className="w-3.5 h-3.5" />
          </button>
        </div>

        {feedback && (
          <div className="mt-2 text-[11px] font-medium text-slate-700 dark:text-slate-300 flex items-center gap-1">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
            <span>{feedback}</span>
          </div>
        )}
      </div>
    </div>
  );
};
