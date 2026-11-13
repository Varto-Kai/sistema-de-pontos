import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Download, FileCheck2 } from 'lucide-react';
import { apiClient } from '@/core/api/client';

interface MeuDocItem {
  id: number;
  categoria: string;
  titulo: string;
  arquivo_nome: string;
  arquivo_bytes: number;
  hash_sha256: string;
  criado_em: string;
}

export const MeusDocumentosPage: React.FC = () => {
  const [categoria, setCategoria] = useState('TODOS');
  const [erroDownload, setErroDownload] = useState<string | null>(null);

  const query = categoria === 'TODOS' ? '' : `?categoria=${encodeURIComponent(categoria)}`;
  const { data: docs = [], isLoading } = useQuery<MeuDocItem[]>({
    queryKey: ['meus-documentos', categoria],
    queryFn: () => apiClient<MeuDocItem[]>(`/api/documentos${query}`),
  });

  const handleDownload = async (doc: MeuDocItem) => {
    setErroDownload(null);
    const token = localStorage.getItem('access_token');
    const resp = await fetch(`/api/documentos/${doc.id}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!resp.ok) {
      setErroDownload('Não foi possível baixar o arquivo.');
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
            Meus Documentos
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Contratos, documentos de admissão, termos e comprovantes custodiados em prontuário seguro.
          </p>
        </div>

        <select
          value={categoria}
          onChange={(e) => setCategoria(e.target.value)}
          className="rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] px-3 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200"
        >
          {['TODOS', 'CONTRATO', 'ADMISSAO', 'ATESTADO', 'ESPELHO', 'TERMO_LGPD', 'OUTROS'].map((c) => (
            <option key={c} value={c}>
              {c === 'TODOS' ? 'Todas Categorias' : c}
            </option>
          ))}
        </select>
      </div>

      {erroDownload && (
        <div className="p-3.5 rounded-2xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 text-rose-700 text-xs">
          {erroDownload}
        </div>
      )}

      <Card className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
        {isLoading ? (
          <div className="py-12 text-center text-xs text-slate-400">Carregando seus documentos...</div>
        ) : docs.length === 0 ? (
          <div className="py-12 text-center text-xs text-slate-400 flex flex-col items-center gap-2">
            <FileCheck2 className="w-8 h-8 opacity-40" />
            <span>Nenhum documento liberado para visualização no momento.</span>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {docs.map((doc) => (
              <div
                key={doc.id}
                className="p-4 rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50/70 dark:bg-[#131E33]/50 flex items-center justify-between gap-3"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <Badge variant="outline" className="font-mono text-[10px]">
                      {doc.categoria}
                    </Badge>
                    <span className="font-mono text-[10px] text-slate-400">{doc.criado_em}</span>
                  </div>
                  <div className="font-bold text-sm text-slate-900 dark:text-white truncate mt-1">
                    {doc.titulo}
                  </div>
                  <div className="font-mono text-[10px] text-slate-400 truncate">
                    {doc.arquivo_nome} · SHA-256 {doc.hash_sha256.slice(0, 14)}…
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleDownload(doc)}
                  className="px-3 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold inline-flex items-center gap-1.5 cursor-pointer shrink-0"
                >
                  <Download className="w-3.5 h-3.5" /> Baixar
                </button>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};
