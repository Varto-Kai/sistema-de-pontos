import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Download, FolderLock, Plus, Search, Upload, X } from 'lucide-react';
import { apiClient } from '@/core/api/client';
import { useAuthStore } from '@/core/auth/auth-store';

interface DocumentoItem {
  id: number;
  colaborador_id: number;
  colaborador_nome: string | null;
  colaborador_matricula: string | null;
  colaborador_departamento: string | null;
  categoria: string;
  titulo: string;
  arquivo_nome: string;
  arquivo_mime: string;
  arquivo_bytes: number;
  hash_sha256: string;
  visivel_colaborador: number;
  criado_em: string;
}

interface ColaboradorOpt {
  id: number;
  nome: string;
  matricula: string;
}

const CATEGORIAS = ['TODOS', 'CONTRATO', 'ADMISSAO', 'ATESTADO', 'ESPELHO', 'ADVERTENCIA', 'ASO', 'TERMO_LGPD', 'OUTROS'];

export const ProntuarioDigitalPage: React.FC = () => {
  const user = useAuthStore((s) => s.user);
  const isAdmin = user?.role === 'admin';
  const queryClient = useQueryClient();

  const [categoria, setCategoria] = useState('TODOS');
  const [busca, setBusca] = useState('');
  const [colabFiltro, setColabFiltro] = useState('');
  const [isUploadOpen, setIsUploadOpen] = useState(false);

  const [uploadColabId, setUploadColabId] = useState('');
  const [uploadCategoria, setUploadCategoria] = useState('CONTRATO');
  const [uploadTitulo, setUploadTitulo] = useState('');
  const [uploadVisivel, setUploadVisivel] = useState(true);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [feedback, setFeedback] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null);

  const queryParams = new URLSearchParams();
  if (categoria !== 'TODOS') queryParams.set('categoria', categoria);
  if (busca.trim()) queryParams.set('busca', busca.trim());
  if (colabFiltro) queryParams.set('colaborador_id', colabFiltro);

  const { data: docs = [], isLoading } = useQuery<DocumentoItem[]>({
    queryKey: ['ged-documentos', categoria, busca, colabFiltro],
    queryFn: () => apiClient<DocumentoItem[]>(`/api/documentos?${queryParams.toString()}`),
  });

  const { data: colaboradores = [] } = useQuery<ColaboradorOpt[]>({
    queryKey: ['ged-colaboradores'],
    queryFn: () => apiClient<ColaboradorOpt[]>('/api/colaboradores'),
  });

  const uploadMutation = useMutation({
    mutationFn: () => {
      const fd = new FormData();
      fd.append('colaborador_id', uploadColabId);
      fd.append('categoria', uploadCategoria);
      fd.append('titulo', uploadTitulo);
      fd.append('visivel_colaborador', String(uploadVisivel));
      if (uploadFile) fd.append('arquivo', uploadFile);
      return apiClient<DocumentoItem>('/api/documentos/upload', {
        method: 'POST',
        body: fd,
      });
    },
    onSuccess: () => {
      setIsUploadOpen(false);
      setUploadTitulo('');
      setUploadFile(null);
      setFeedback({ tipo: 'ok', texto: 'Documento armazenado com SHA-256 no Prontuário Digital.' });
      queryClient.invalidateQueries({ queryKey: ['ged-documentos'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const baixarDocumento = async (doc: DocumentoItem) => {
    const token = localStorage.getItem('access_token');
    const resp = await fetch(`/api/documentos/${doc.id}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!resp.ok) {
      setFeedback({ tipo: 'erro', texto: 'Permissão insuficiente ou arquivo indisponível para download.' });
      return;
    }
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    window.open(url, '_blank', 'noopener,noreferrer');
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white font-display">
            Prontuário Digital (GED)
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Custódia criptográfica SHA-256 de contratos, documentos admissionais e laudos com auditoria LGPD.
          </p>
        </div>

        {isAdmin && (
          <button
            type="button"
            onClick={() => {
              if (!uploadColabId && colaboradores.length > 0) setUploadColabId(String(colaboradores[0].id));
              setIsUploadOpen(true);
            }}
            className="px-4 py-2.5 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold inline-flex items-center gap-1.5 shadow-sm cursor-pointer transition"
          >
            <Plus className="w-4 h-4" />
            <span>Anexar Documento</span>
          </button>
        )}
      </div>

      {feedback && (
        <div
          className={`p-3.5 rounded-2xl text-xs font-semibold flex items-center justify-between border ${
            feedback.tipo === 'ok'
              ? 'bg-emerald-50 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300'
              : 'bg-rose-50 dark:bg-rose-950/30 border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300'
          }`}
        >
          <span>{feedback.texto}</span>
          <button type="button" onClick={() => setFeedback(null)} className="hover:underline cursor-pointer">
            Fechar
          </button>
        </div>
      )}

      <Card className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Buscar por título, arquivo ou colaborador..."
              className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] text-slate-900 dark:text-white"
            />
          </div>

          <select
            value={categoria}
            onChange={(e) => setCategoria(e.target.value)}
            className="rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
          >
            {CATEGORIAS.map((cat) => (
              <option key={cat} value={cat}>
                {cat === 'TODOS' ? 'Todas as Categorias' : cat}
              </option>
            ))}
          </select>

          <select
            value={colabFiltro}
            onChange={(e) => setColabFiltro(e.target.value)}
            className="rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
          >
            <option value="">Todos os Colaboradores</option>
            {colaboradores.map((c) => (
              <option key={c.id} value={c.id}>
                {c.nome} ({c.matricula})
              </option>
            ))}
          </select>
        </div>

        {isLoading ? (
          <div className="py-12 text-center text-xs text-slate-400">Carregando documentos custodiados...</div>
        ) : docs.length === 0 ? (
          <div className="py-12 text-center text-xs text-slate-400 flex flex-col items-center gap-2">
            <FolderLock className="w-8 h-8 opacity-40" />
            <span>Nenhum documento encontrado para os filtros aplicados.</span>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-[#1E2D44] text-[11px] font-mono uppercase text-slate-400">
                  <th className="py-2.5 px-3">Documento</th>
                  <th className="py-2.5 px-3">Colaborador</th>
                  <th className="py-2.5 px-3">Categoria</th>
                  <th className="py-2.5 px-3">Hash SHA-256</th>
                  <th className="py-2.5 px-3 text-right">Custódia</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-[#1E2D44]">
                {docs.map((doc) => (
                  <tr key={doc.id}>
                    <td className="py-3 px-3">
                      <div className="font-bold text-slate-900 dark:text-white">{doc.titulo}</div>
                      <div className="font-mono text-[11px] text-slate-400">
                        {doc.arquivo_nome} · {Math.max(1, Math.round(doc.arquivo_bytes / 1024))} KB
                      </div>
                    </td>
                    <td className="py-3 px-3">
                      <div>{doc.colaborador_nome || `Colab #${doc.colaborador_id}`}</div>
                      <div className="font-mono text-[10px] text-slate-400">{doc.colaborador_departamento}</div>
                    </td>
                    <td className="py-3 px-3">
                      <Badge variant="outline" className="font-mono text-[10px]">
                        {doc.categoria}
                      </Badge>
                    </td>
                    <td className="py-3 px-3 font-mono text-[10px] text-slate-500">
                      {doc.hash_sha256.slice(0, 20)}…
                    </td>
                    <td className="py-3 px-3 text-right">
                      <button
                        type="button"
                        onClick={() => baixarDocumento(doc)}
                        className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-[#131E33] hover:bg-[#0284C7] hover:text-white text-slate-700 dark:text-slate-200 text-[11px] font-bold inline-flex items-center gap-1 cursor-pointer transition"
                      >
                        <Download className="w-3.5 h-3.5" /> Baixar
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {isUploadOpen && isAdmin && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
                <Upload className="w-4 h-4 text-[#0284C7]" /> Upload no Prontuário Digital
              </h3>
              <button
                type="button"
                onClick={() => setIsUploadOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-[#131E33] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Colaborador</label>
                <select
                  value={uploadColabId}
                  onChange={(e) => setUploadColabId(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                >
                  {colaboradores.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.nome} ({c.matricula})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Categoria</label>
                <select
                  value={uploadCategoria}
                  onChange={(e) => setUploadCategoria(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                >
                  {CATEGORIAS.filter((c) => c !== 'TODOS').map((cat) => (
                    <option key={cat} value={cat}>
                      {cat}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Título</label>
                <input
                  type="text"
                  value={uploadTitulo}
                  onChange={(e) => setUploadTitulo(e.target.value)}
                  placeholder="Ex.: Contrato de Trabalho Assinado"
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">
                  Arquivo (PDF, PNG ou JPEG até 10 MB)
                </label>
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg"
                  onChange={(e) => setUploadFile(e.target.files?.[0] ?? null)}
                  className="w-full text-xs text-slate-500"
                />
              </div>

              <label className="inline-flex items-center gap-2 font-semibold text-slate-700 dark:text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={uploadVisivel}
                  onChange={(e) => setUploadVisivel(e.target.checked)}
                  className="rounded border-slate-300"
                />
                Disponibilizar na pasta &ldquo;Meus Documentos&rdquo; do colaborador
              </label>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setIsUploadOpen(false)}
                className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] text-xs font-semibold cursor-pointer"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={!uploadColabId || !uploadTitulo.trim() || !uploadFile || uploadMutation.isPending}
                onClick={() => uploadMutation.mutate()}
                className="px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold cursor-pointer disabled:opacity-40"
              >
                {uploadMutation.isPending ? 'Enviando...' : 'Salvar no GED'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
