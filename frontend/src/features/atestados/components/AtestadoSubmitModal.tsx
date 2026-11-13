import React, { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Upload, X, FileText, ShieldCheck, AlertTriangle } from 'lucide-react';
import { apiClient, ApiError } from '@/core/api/client';

interface AtestadoSubmitModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: (msg: string) => void;
}

export const AtestadoSubmitModal: React.FC<AtestadoSubmitModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
}) => {
  const queryClient = useQueryClient();
  const hoje = new Date().toISOString().slice(0, 10);

  const [dataInicio, setDataInicio] = useState(hoje);
  const [dataFim, setDataFim] = useState(hoje);
  const [horasAbono, setHorasAbono] = useState('0');
  const [cid, setCid] = useState('');
  const [nomeMedico, setNomeMedico] = useState('');
  const [crmMedico, setCrmMedico] = useState('');
  const [justificativa, setJustificativa] = useState('');
  const [arquivo, setArquivo] = useState<File | null>(null);
  const [erro, setErro] = useState<string | null>(null);

  const submitMutation = useMutation({
    mutationFn: async () => {
      const formData = new FormData();
      formData.append('data_inicio', dataInicio);
      formData.append('data_fim', dataFim);
      formData.append('horas_abono', dataInicio === dataFim ? horasAbono || '0' : '0');
      formData.append('justificativa', justificativa || 'Atestado médico apresentado');
      if (cid.trim()) formData.append('cid', cid.trim().toUpperCase());
      if (nomeMedico.trim()) formData.append('nome_medico', nomeMedico.trim());
      if (crmMedico.trim()) formData.append('crm_medico', crmMedico.trim());
      if (arquivo) formData.append('arquivo', arquivo);

      return apiClient('/api/atestados', {
        method: 'POST',
        body: formData,
      });
    },
    onSuccess: () => {
      setErro(null);
      setCid('');
      setNomeMedico('');
      setCrmMedico('');
      setJustificativa('');
      setArquivo(null);
      queryClient.invalidateQueries({ queryKey: ['meus-atestados'] });
      queryClient.invalidateQueries({ queryKey: ['tratamento'] });
      onSuccess?.('Atestado médico enviado com proteção LGPD Art. 11.');
      onClose();
    },
    onError: (err: ApiError) => setErro(err.message),
  });

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-lg rounded-3xl bg-white dark:bg-[#0D1524] border border-slate-200 dark:border-[#1E2D44] shadow-2xl p-6 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-extrabold text-slate-900 dark:text-white">
              Enviar Atestado Médico
            </h2>
            <p className="text-[11px] text-slate-500 flex items-center gap-1 mt-0.5">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />
              CID e anexo restritos ao RH e titular (LGPD Art. 11)
            </p>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-xl hover:bg-slate-100 dark:hover:bg-[#131E33] cursor-pointer">
            <X className="w-4 h-4" />
          </button>
        </div>

        {erro && (
          <div className="p-3 rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-xs flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>{erro}</span>
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            submitMutation.mutate();
          }}
          className="space-y-3 text-xs"
        >
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block font-semibold mb-1">Data Início *</label>
              <input
                type="date"
                required
                value={dataInicio}
                onChange={(e) => {
                  setDataInicio(e.target.value);
                  if (e.target.value > dataFim) setDataFim(e.target.value);
                }}
                className="w-full px-3 py-2 rounded-xl font-mono border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
              />
            </div>
            <div>
              <label className="block font-semibold mb-1">Data Fim *</label>
              <input
                type="date"
                required
                min={dataInicio}
                value={dataFim}
                onChange={(e) => setDataFim(e.target.value)}
                className="w-full px-3 py-2 rounded-xl font-mono border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
              />
            </div>
          </div>

          {dataInicio === dataFim && (
            <div>
              <label className="block font-semibold mb-1">Horas de Abono (0 = dia integral)</label>
              <input
                type="number"
                min={0}
                max={24}
                value={horasAbono}
                onChange={(e) => setHorasAbono(e.target.value)}
                className="w-full px-3 py-2 rounded-xl font-mono border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
              />
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block font-semibold mb-1">CID (Opcional)</label>
              <input
                value={cid}
                onChange={(e) => setCid(e.target.value)}
                placeholder="Ex: J11"
                className="w-full px-3 py-2 rounded-xl font-mono border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
              />
            </div>
            <div>
              <label className="block font-semibold mb-1">Médico (Opcional)</label>
              <input
                value={nomeMedico}
                onChange={(e) => setNomeMedico(e.target.value)}
                placeholder="Nome do profissional"
                className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
              />
            </div>
            <div>
              <label className="block font-semibold mb-1">CRM (Opcional)</label>
              <input
                value={crmMedico}
                onChange={(e) => setCrmMedico(e.target.value)}
                placeholder="CRM-UF 00000"
                className="w-full px-3 py-2 rounded-xl font-mono border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
              />
            </div>
          </div>

          <div>
            <label className="block font-semibold mb-1">Descrição / Justificativa *</label>
            <textarea
              required
              rows={2}
              value={justificativa}
              onChange={(e) => setJustificativa(e.target.value)}
              placeholder="Ex: Afastamento médico por consulta ou repouso"
              className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33]"
            />
          </div>

          <div>
            <label className="block font-semibold mb-1">Documento Digitalizado (PDF, PNG ou JPG até 10MB)</label>
            <label className="flex items-center justify-center gap-2 px-4 py-3 rounded-2xl border border-dashed border-slate-300 dark:border-[#1E2D44] hover:border-[#0EA5E9] bg-slate-50/70 dark:bg-[#131E33]/50 cursor-pointer transition">
              {arquivo ? (
                <>
                  <FileText className="w-4 h-4 text-[#0EA5E9]" />
                  <span className="font-mono font-semibold truncate max-w-xs">{arquivo.name}</span>
                </>
              ) : (
                <>
                  <Upload className="w-4 h-4 text-slate-400" />
                  <span className="text-slate-500">Selecionar atestado (.pdf, .png, .jpg)</span>
                </>
              )}
              <input
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
                onChange={(e) => setArquivo(e.target.files?.[0] || null)}
                className="hidden"
              />
            </label>
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-200 dark:border-[#1E2D44]">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] cursor-pointer"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={submitMutation.isPending}
              className="px-5 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white font-bold cursor-pointer disabled:opacity-60"
            >
              {submitMutation.isPending ? 'Enviando...' : 'Submeter Atestado'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
