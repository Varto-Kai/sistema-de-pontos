import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Download, FileCheck2, Upload, X, ShieldAlert, CheckCircle2 } from 'lucide-react';
import { apiClient, downloadBlob } from '@/core/api/client';
import { useAuthStore } from '@/core/auth/auth-store';

interface MeuDocItem {
  id: number;
  categoria: string;
  titulo: string;
  arquivo_nome: string;
  arquivo_bytes: number;
  hash_sha256: string;
  status_auditoria?: string;
  criado_em: string;
}

export const MeusDocumentosPage: React.FC = () => {
  const user = useAuthStore((s) => s.user);
  const queryClient = useQueryClient();

  const [categoria, setCategoria] = useState('TODOS');
  const [erroDownload, setErroDownload] = useState<string | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formFeedback, setFormFeedback] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null);

  // Form State
  const [modalCat, setModalCat] = useState<'ATESTADO' | 'CONTRATO' | 'ADMISSAO' | 'ASO' | 'OUTROS'>('ATESTADO');
  const [titulo, setTitulo] = useState('');
  const [arquivo, setArquivo] = useState<File | null>(null);

  // Medical specific fields (PTRP)
  const [dataInicio, setDataInicio] = useState(new Date().toISOString().slice(0, 10));
  const [dataFim, setDataFim] = useState(new Date().toISOString().slice(0, 10));
  const [horasAbono, setHorasAbono] = useState('0');
  const [nomeMedico, setNomeMedico] = useState('');
  const [crmMedico, setCrmMedico] = useState('');
  const [cid, setCid] = useState('');
  const [justificativa, setJustificativa] = useState('');

  const query = categoria === 'TODOS' ? '' : `?categoria=${encodeURIComponent(categoria)}`;
  const { data: docs = [], isLoading } = useQuery<MeuDocItem[]>({
    queryKey: ['meus-documentos', categoria],
    queryFn: () => apiClient<MeuDocItem[]>(`/api/documentos${query}`),
  });

  const handleDownload = async (doc: MeuDocItem) => {
    setErroDownload(null);
    try {
      await downloadBlob(`/api/documentos/${doc.id}/download`, doc.arquivo_nome);
    } catch {
      setErroDownload('Não foi possível baixar o arquivo.');
    }
  };

  const resetForm = () => {
    setTitulo('');
    setArquivo(null);
    setDataInicio(new Date().toISOString().slice(0, 10));
    setDataFim(new Date().toISOString().slice(0, 10));
    setHorasAbono('0');
    setNomeMedico('');
    setCrmMedico('');
    setCid('');
    setJustificativa('');
    setFormFeedback(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!arquivo) {
      setFormFeedback({ tipo: 'erro', texto: 'Por favor, selecione um arquivo válido.' });
      return;
    }

    setIsSubmitting(true);
    setFormFeedback(null);

    try {
      const formData = new FormData();
      if (modalCat === 'ATESTADO') {
        formData.append('data_inicio', dataInicio);
        formData.append('data_fim', dataFim);
        formData.append('horas_abono', horasAbono || '0');
        formData.append('justificativa', justificativa || 'Atestado médico submetido pelo colaborador.');
        if (nomeMedico) formData.append('nome_medico', nomeMedico);
        if (crmMedico) formData.append('crm_medico', crmMedico);
        if (cid) formData.append('cid', cid);
        formData.append('arquivo', arquivo);

        await apiClient('/api/atestados', {
          method: 'POST',
          body: formData,
        });

        setFormFeedback({
          tipo: 'ok',
          texto: 'Atestado médico enviado com sucesso! Aguardando homologação do DP/RH para abono de faltas.',
        });
      } else {
        if (!titulo.trim()) {
          setFormFeedback({ tipo: 'erro', texto: 'Informe o título do documento.' });
          setIsSubmitting(false);
          return;
        }

        formData.append('colaborador_id', String(user?.colaborador_id || ''));
        formData.append('categoria', modalCat);
        formData.append('titulo', titulo.trim());
        formData.append('visivel_colaborador', 'true');
        formData.append('arquivo', arquivo);

        await apiClient('/api/documentos/upload', {
          method: 'POST',
          body: formData,
        });

        setFormFeedback({
          tipo: 'ok',
          texto: 'Documento enviado com sucesso para custódia no Prontuário Digital.',
        });
      }

      queryClient.invalidateQueries({ queryKey: ['meus-documentos'] });
      setTimeout(() => {
        setIsModalOpen(false);
        resetForm();
      }, 1500);
    } catch (err: any) {
      setFormFeedback({ tipo: 'erro', texto: err.message || 'Falha ao enviar documento.' });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white font-display">
            Meus Documentos
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Contratos, termos, atestados e comprovantes custodiados sob auditoria e conformidade legal.
          </p>
        </div>

        <div className="flex items-center gap-3 w-full sm:w-auto">
          <select
            value={categoria}
            onChange={(e) => setCategoria(e.target.value)}
            className="rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] px-3.5 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200"
          >
            {['TODOS', 'CONTRATO', 'ADMISSAO', 'ATESTADO', 'ESPELHO', 'ASO', 'TERMO_LGPD', 'OUTROS'].map((c) => (
              <option key={c} value={c}>
                {c === 'TODOS' ? 'Todas Categorias' : c}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={() => {
              resetForm();
              setIsModalOpen(true);
            }}
            className="px-4 py-2.5 rounded-2xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold inline-flex items-center gap-2 cursor-pointer shadow-sm transition-all"
          >
            <Upload className="w-4 h-4" /> Enviar Documento
          </button>
        </div>
      </div>

      {erroDownload && (
        <div className="p-3.5 rounded-2xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900/50 text-rose-700 dark:text-rose-400 text-xs">
          {erroDownload}
        </div>
      )}

      <Card className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
        {isLoading ? (
          <div className="py-12 text-center text-xs text-slate-400">Carregando seus documentos...</div>
        ) : docs.length === 0 ? (
          <div className="py-12 text-center text-xs text-slate-400 flex flex-col items-center gap-2">
            <FileCheck2 className="w-8 h-8 opacity-40" />
            <span>Nenhum documento disponível no momento.</span>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {docs.map((doc) => (
              <div
                key={doc.id}
                className="p-4 rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50/70 dark:bg-[#131E33]/50 flex items-center justify-between gap-3 hover:border-sky-500/40 transition-colors"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <Badge variant="outline" className="font-mono text-[10px] uppercase">
                      {doc.categoria}
                    </Badge>
                    {doc.status_auditoria && (
                      <Badge
                        variant="outline"
                        className={`font-mono text-[10px] ${
                          doc.status_auditoria === 'APROVADO'
                            ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30'
                            : 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30'
                        }`}
                      >
                        {doc.status_auditoria === 'APROVADO' ? 'Homologado' : 'Em Análise DP'}
                      </Badge>
                    )}
                    <span className="font-mono text-[10px] text-slate-400">{doc.criado_em.slice(0, 10)}</span>
                  </div>
                  <div className="font-bold text-sm text-slate-900 dark:text-white truncate mt-1">
                    {doc.titulo}
                  </div>
                  <div className="font-mono text-[10px] text-slate-400 truncate">
                    {doc.arquivo_nome} · SHA-256 {doc.hash_sha256.slice(0, 12)}…
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleDownload(doc)}
                  className="px-3.5 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold inline-flex items-center gap-1.5 cursor-pointer shrink-0 transition-colors"
                >
                  <Download className="w-3.5 h-3.5" /> Baixar
                </button>
              </div>
            ))}
          </div>
        )}
      </Card>

      {/* Modal Unificado de Upload */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-3xl bg-white dark:bg-[#0D1524] border border-slate-200 dark:border-[#1E2D44] shadow-2xl p-6 space-y-5 animate-in fade-in zoom-in-95">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-[#1E2D44]">
              <div>
                <h3 className="font-display font-bold text-lg text-slate-900 dark:text-white">
                  Enviar Documento ao DP/RH
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Custódia segura e auditoria compulsória no Prontuário Digital.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                className="p-1.5 rounded-xl hover:bg-slate-100 dark:hover:bg-[#131E33] text-slate-400 hover:text-white transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {formFeedback && (
              <div
                className={`p-3 rounded-2xl text-xs flex items-center gap-2 ${
                  formFeedback.tipo === 'ok'
                    ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800'
                    : 'bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 border border-rose-200 dark:border-rose-800'
                }`}
              >
                {formFeedback.tipo === 'ok' ? (
                  <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-500" />
                ) : (
                  <ShieldAlert className="w-4 h-4 shrink-0 text-rose-500" />
                )}
                <span>{formFeedback.texto}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Tipo de Documento
                </label>
                <select
                  value={modalCat}
                  onChange={(e) => setModalCat(e.target.value as any)}
                  className="w-full rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3.5 py-2.5 text-xs font-semibold text-slate-900 dark:text-white"
                >
                  <option value="ATESTADO">Atestado Médico / Afastamento (PTRP)</option>
                  <option value="CONTRATO">Contrato / Aditivo</option>
                  <option value="ADMISSAO">Documento de Admissão</option>
                  <option value="ASO">Atestado de Saúde Ocupacional (ASO)</option>
                  <option value="OUTROS">Outros Comprovantes</option>
                </select>
              </div>

              {modalCat === 'ATESTADO' ? (
                <>
                  <div className="p-3.5 rounded-2xl bg-sky-50 dark:bg-sky-950/30 border border-sky-200 dark:border-sky-800/50 text-[11px] text-sky-800 dark:text-sky-300 leading-relaxed">
                    <strong>Sigilo Médico LGPD Art. 11:</strong> Este atestado será analisado e homologado com sigilo absoluto pelo DP/RH. O abono de faltas no espelho de ponto só ocorre após aprovação formal.
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                        Data Início
                      </label>
                      <input
                        type="date"
                        required
                        value={dataInicio}
                        onChange={(e) => setDataInicio(e.target.value)}
                        className="w-full rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-xs text-slate-900 dark:text-white font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                        Data Fim
                      </label>
                      <input
                        type="date"
                        required
                        value={dataFim}
                        onChange={(e) => setDataFim(e.target.value)}
                        className="w-full rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-xs text-slate-900 dark:text-white font-mono"
                      />
                    </div>
                  </div>

                  {dataInicio === dataFim && (
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                        Horas de Abono Parcial (se não for o dia todo)
                      </label>
                      <input
                        type="number"
                        min="0"
                        max="24"
                        value={horasAbono}
                        onChange={(e) => setHorasAbono(e.target.value)}
                        placeholder="Ex: 4 (0 para dia integral)"
                        className="w-full rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-xs text-slate-900 dark:text-white"
                      />
                    </div>
                  )}

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                        Médico Emitente
                      </label>
                      <input
                        type="text"
                        value={nomeMedico}
                        onChange={(e) => setNomeMedico(e.target.value)}
                        placeholder="Dr(a). Nome Completo"
                        className="w-full rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-xs text-slate-900 dark:text-white"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                        CRM / Registro
                      </label>
                      <input
                        type="text"
                        value={crmMedico}
                        onChange={(e) => setCrmMedico(e.target.value)}
                        placeholder="Ex: CRM-SP 12345"
                        className="w-full rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-xs text-slate-900 dark:text-white font-mono"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Código CID-10 <span className="font-normal text-slate-400">(Opcional / Voluntário)</span>
                    </label>
                    <input
                      type="text"
                      value={cid}
                      onChange={(e) => setCid(e.target.value)}
                      placeholder="Ex: J06.9"
                      className="w-full rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-xs text-slate-900 dark:text-white font-mono uppercase"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Observação / Justificativa
                    </label>
                    <textarea
                      rows={2}
                      value={justificativa}
                      onChange={(e) => setJustificativa(e.target.value)}
                      placeholder="Informações adicionais para a equipe de DP..."
                      className="w-full rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] p-3 text-xs text-slate-900 dark:text-white resize-none"
                    />
                  </div>
                </>
              ) : (
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Título Descritivo do Documento
                  </label>
                  <input
                    type="text"
                    required
                    value={titulo}
                    onChange={(e) => setTitulo(e.target.value)}
                    placeholder="Ex: Comprovante de Residência Atualizado"
                    className="w-full rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3.5 py-2.5 text-xs text-slate-900 dark:text-white"
                  />
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Arquivo Digitalizado (PDF, PNG ou JPG)
                </label>
                <input
                  type="file"
                  required
                  accept=".pdf,image/png,image/jpeg"
                  onChange={(e) => setArquivo(e.target.files?.[0] || null)}
                  className="w-full text-xs text-slate-500 file:mr-3 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-sky-50 dark:file:bg-[#1E2D44] file:text-sky-700 dark:file:text-sky-300 hover:file:bg-sky-100 cursor-pointer"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="px-4 py-2.5 rounded-2xl border border-slate-200 dark:border-[#1E2D44] text-xs font-semibold text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#131E33] cursor-pointer"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="px-5 py-2.5 rounded-2xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold inline-flex items-center gap-2 cursor-pointer disabled:opacity-50 transition-colors shadow-sm"
                >
                  <Upload className="w-4 h-4" />
                  {isSubmitting ? 'Enviando...' : 'Confirmar Envio'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
