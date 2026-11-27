import React, { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Upload, X, FileText, ShieldCheck, AlertTriangle } from 'lucide-react';
import { apiClient, ApiError } from '@/core/api/client';
import { Button } from '@/components/ui/button';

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

  const inputClass =
    'w-full px-3 py-2 rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)] text-[var(--p-ink)] text-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  return (
    <div
      className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="atestado-modal-title"
    >
      <div className="w-full max-w-lg rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)] shadow-[var(--shadow-float)] p-6 space-y-4 text-[var(--p-ink)]">
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="t-label text-[var(--p-muted)] mb-1">Afastamento &amp; Abono</p>
            <h2 id="atestado-modal-title" className="t-h3 text-[var(--p-ink)]">
              Enviar Atestado Médico
            </h2>
            <p className="t-micro text-[var(--p-muted)] flex items-center gap-1.5 mt-1">
              <ShieldCheck className="w-3.5 h-3.5 text-[var(--ok)] shrink-0" />
              CID e anexo restritos ao RH e titular (LGPD Art. 11)
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar"
            className="p-2 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:text-[var(--p-ink)] hover:bg-[var(--p-surface)] transition-colors cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {erro && (
          <div className="p-3 rounded-[var(--r-md)] bg-[var(--danger)]/10 border border-[var(--danger)]/35 text-[var(--danger)] text-xs flex items-center gap-2">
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
              <label className="block t-micro text-[var(--p-muted)] mb-1">Data Início *</label>
              <input
                type="date"
                required
                value={dataInicio}
                onChange={(e) => {
                  setDataInicio(e.target.value);
                  if (e.target.value > dataFim) setDataFim(e.target.value);
                }}
                className={`${inputClass} t-mono`}
              />
            </div>
            <div>
              <label className="block t-micro text-[var(--p-muted)] mb-1">Data Fim *</label>
              <input
                type="date"
                required
                min={dataInicio}
                value={dataFim}
                onChange={(e) => setDataFim(e.target.value)}
                className={`${inputClass} t-mono`}
              />
            </div>
          </div>

          {dataInicio === dataFim && (
            <div>
              <label className="block t-micro text-[var(--p-muted)] mb-1">
                Horas de Abono (0 = dia integral)
              </label>
              <input
                type="number"
                min={0}
                max={24}
                value={horasAbono}
                onChange={(e) => setHorasAbono(e.target.value)}
                className={`${inputClass} t-mono`}
              />
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block t-micro text-[var(--p-muted)] mb-1">CID (Opcional)</label>
              <input
                value={cid}
                onChange={(e) => setCid(e.target.value)}
                placeholder="Ex: J11"
                className={`${inputClass} t-mono`}
              />
            </div>
            <div>
              <label className="block t-micro text-[var(--p-muted)] mb-1">Médico (Opcional)</label>
              <input
                value={nomeMedico}
                onChange={(e) => setNomeMedico(e.target.value)}
                placeholder="Nome do profissional"
                className={inputClass}
              />
            </div>
            <div>
              <label className="block t-micro text-[var(--p-muted)] mb-1">CRM (Opcional)</label>
              <input
                value={crmMedico}
                onChange={(e) => setCrmMedico(e.target.value)}
                placeholder="CRM-UF 00000"
                className={`${inputClass} t-mono`}
              />
            </div>
          </div>

          <div>
            <label className="block t-micro text-[var(--p-muted)] mb-1">
              Descrição / Justificativa *
            </label>
            <textarea
              required
              rows={2}
              value={justificativa}
              onChange={(e) => setJustificativa(e.target.value)}
              placeholder="Ex: Afastamento médico por consulta ou repouso"
              className={inputClass}
            />
          </div>

          <div>
            <label className="block t-micro text-[var(--p-muted)] mb-1">
              Documento Digitalizado (PDF, PNG ou JPG até 10MB)
            </label>
            <label className="flex items-center justify-center gap-2 px-4 py-3 rounded-[var(--r-lg)] border border-dashed border-[var(--p-line-strong)] hover:border-[var(--p-accent)] bg-[var(--p-surface)] cursor-pointer transition-colors">
              {arquivo ? (
                <>
                  <FileText className="w-4 h-4 text-[var(--p-accent)] shrink-0" />
                  <span className="t-mono font-medium truncate max-w-xs text-[var(--p-ink)]">
                    {arquivo.name}
                  </span>
                </>
              ) : (
                <>
                  <Upload className="w-4 h-4 text-[var(--p-muted)] shrink-0" />
                  <span className="text-[var(--p-muted)]">
                    Selecionar atestado (.pdf, .png, .jpg)
                  </span>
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

          <div className="flex justify-end gap-2 pt-3 border-t border-[var(--p-line)]">
            <Button type="button" variant="outline" size="sm" onClick={onClose}>
              Cancelar
            </Button>
            <Button type="submit" size="sm" disabled={submitMutation.isPending}>
              {submitMutation.isPending ? 'Enviando...' : 'Submeter Atestado'}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
