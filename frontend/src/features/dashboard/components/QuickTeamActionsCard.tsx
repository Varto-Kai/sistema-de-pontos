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

  const handleAction = () => {
    if (onAprovarRapido) {
      onAprovarRapido(selectedMember, nota);
    }
    setFeedback('Ação despachada com sucesso!');
    setTimeout(() => setFeedback(null), 3000);
    setNota('');
  };

  return (
    <div className="rounded-2xl bg-white dark:bg-slate-900 p-6 shadow-sm border border-slate-200/90 dark:border-slate-800 flex flex-col justify-between">
      <div className="pb-3 border-b border-slate-100 dark:border-slate-800/80 flex items-center justify-between">
        <div>
          <h3 className="font-display font-bold text-base text-slate-900 dark:text-white">
            Despacho Rápido de Equipe
          </h3>
          <p className="text-xs text-slate-400">
            Aprovação ágil de tolerâncias e alinhamento PTRP
          </p>
        </div>
        <span className="text-xs font-mono font-semibold text-[#141CC9] dark:text-blue-400 bg-blue-50 dark:bg-blue-950/50 px-2 py-0.5 rounded-full">
          {members.length} liderados
        </span>
      </div>

      {/* Carrossel de Membros da Equipe estilo BankDash */}
      <div className="my-auto py-3">
        <div className="flex items-center gap-4 overflow-x-auto pb-2 scrollbar-none">
          {members.map((m) => {
            const isSelected = selectedMember === m.id;
            return (
              <button
                key={m.id}
                type="button"
                onClick={() => setSelectedMember(m.id)}
                className={`flex flex-col items-center gap-1.5 p-2 rounded-2xl transition-all duration-200 shrink-0 cursor-pointer ${
                  isSelected
                    ? 'bg-slate-100 dark:bg-slate-800 scale-105'
                    : 'opacity-70 hover:opacity-100'
                }`}
              >
                <div
                  className={`relative w-12 h-12 rounded-full flex items-center justify-center font-display font-bold text-sm text-white shadow-xs ${
                    isSelected
                      ? 'bg-gradient-to-tr from-[#FF4800] to-[#FF671C] ring-2 ring-orange-500/50'
                      : 'bg-gradient-to-tr from-[#141CC9] to-[#5646CE]'
                  }`}
                >
                  {m.iniciais}
                  {m.status === 'Pendente' && (
                    <span className="absolute top-0 right-0 w-3 h-3 rounded-full bg-[#FF4800] border-2 border-white dark:border-slate-900" />
                  )}
                </div>
                <div className="text-center w-20">
                  <div className="text-xs font-bold text-slate-900 dark:text-white truncate">
                    {m.nome.split(' ')[0]}
                  </div>
                  <div className="text-[10px] text-slate-400 truncate">
                    {m.cargo}
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Ação com Input e Botão estilo BankDash */}
      <div className="pt-2">
        {feedback ? (
          <div className="p-2.5 rounded-full bg-emerald-50 dark:bg-emerald-950/50 text-[#46C655] text-xs font-semibold text-center flex items-center justify-center gap-1.5">
            <CheckCircle2 className="w-4 h-4" />
            <span>{feedback}</span>
          </div>
        ) : (
          <div className="flex items-center gap-2 bg-[#F5F7FA] dark:bg-slate-800/80 rounded-full p-1.5 pl-4 border border-slate-200/60 dark:border-slate-700/60 focus-within:border-orange-500/50">
            <input
              type="text"
              placeholder="Justificativa ou nota rápida..."
              value={nota}
              onChange={(e) => setNota(e.target.value)}
              className="w-full text-xs bg-transparent text-slate-800 dark:text-slate-100 placeholder-slate-400 focus:outline-hidden"
            />
            <button
              type="button"
              onClick={handleAction}
              className="flex items-center gap-1.5 px-4 py-2 rounded-full bg-gradient-to-r from-[#FF4800] to-[#FF671C] text-white text-xs font-bold shadow-md shadow-orange-500/20 hover:scale-105 active:scale-95 transition-all cursor-pointer shrink-0"
            >
              <span>Despachar</span>
              <Send className="w-3.5 h-3.5" />
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
