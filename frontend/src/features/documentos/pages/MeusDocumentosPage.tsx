import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Download } from 'lucide-react';
import { apiClient, downloadBlob } from '@/core/api/client';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { EmptyState } from '@/components/cockpit/EmptyState';
import { Skeleton } from '@/components/cockpit/Skeleton';
import { HashCopy } from '@/components/cockpit/HashCopy';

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
    try {
      await downloadBlob(`/api/documentos/${doc.id}/download`, doc.arquivo_nome);
    } catch {
      setErroDownload('Não foi possível baixar o arquivo.');
    }
  };

  const mastheadVisual = (
    <div className="p-4 space-y-3">
      <div className="flex items-center justify-between pb-3 border-b border-[var(--p-line)]">
        <span className="t-label text-[var(--p-muted)]">Prontuário Pessoal</span>
        <span className="t-micro text-[var(--p-accent)]">{categoria}</span>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Documentos</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)]">{docs.length}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Custódia</span>
          <span className="t-stat-sm font-mono text-[var(--ok)]">SHA-256</span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-8">
      <PageMasthead
        eyebrow="GED & Prontuário · Titular"
        title="Meus Documentos"
        lead="Contratos, documentos de admissão, termos e comprovantes custodiados em prontuário seguro."
        factLabel="arquivos disponíveis"
        factValue={docs.length}
        action={
          <select
            value={categoria}
            onChange={(e) => setCategoria(e.target.value)}
            className="rounded-[var(--r-btn)] border border-[var(--p-line)] bg-[var(--p-card)] px-4 py-2 text-xs font-medium text-[var(--p-ink)] cursor-pointer"
          >
            {['TODOS', 'CONTRATO', 'ADMISSAO', 'ATESTADO', 'ESPELHO', 'TERMO_LGPD', 'OUTROS'].map((c) => (
              <option key={c} value={c}>
                {c === 'TODOS' ? 'Todas Categorias' : c}
              </option>
            ))}
          </select>
        }
        visual={mastheadVisual}
      />

      {erroDownload && (
        <div className="p-3.5 rounded-[var(--r-lg)] bg-[var(--danger)]/10 border border-[var(--danger)]/35 text-[var(--danger)] text-xs">
          {erroDownload}
        </div>
      )}

      <Card className="p-5 rounded-[var(--r-xl)] border-[var(--p-line)] bg-[var(--p-card)]">
        {isLoading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Skeleton className="h-24" />
            <Skeleton className="h-24" />
          </div>
        ) : docs.length === 0 ? (
          <EmptyState
            title="Nenhum documento liberado"
            description="Nenhum documento liberado para visualização no momento."
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {docs.map((doc) => (
              <div
                key={doc.id}
                className="p-4 rounded-[var(--r-lg)] border border-[var(--p-line)] bg-[var(--p-surface)] flex items-center justify-between gap-3"
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex items-center gap-2">
                    <Badge variant="outline" className="t-micro">
                      {doc.categoria}
                    </Badge>
                    <span className="t-micro text-[var(--p-muted)]">{doc.criado_em}</span>
                  </div>
                  <div className="font-semibold text-sm text-[var(--p-ink)] truncate">
                    {doc.titulo}
                  </div>
                  <div className="t-micro text-[var(--p-muted)] truncate">{doc.arquivo_nome}</div>
                  {doc.hash_sha256 && <HashCopy hash={doc.hash_sha256} label="SHA-256" />}
                </div>
                <Button
                  type="button"
                  size="sm"
                  onClick={() => handleDownload(doc)}
                  className="shrink-0"
                >
                  <Download className="w-3.5 h-3.5 mr-1.5" /> Baixar
                </Button>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};
