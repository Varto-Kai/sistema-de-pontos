import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Download,
  Search,
  Upload,
  X,
  Folder,
  FolderPlus,
  Trash2,
  MoveRight,
  FileText,
  Eye,
  EyeOff,
  PenTool,
  Send,
  Users,
} from 'lucide-react';
import { apiClient, downloadBlob } from '@/core/api/client';
import { useAuthStore } from '@/core/auth/auth-store';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { HashCopy } from '@/components/cockpit/HashCopy';
import { EmptyState } from '@/components/cockpit/EmptyState';
import { Skeleton } from '@/components/cockpit/Skeleton';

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

interface PastaConfig {
  id: number;
  slug: string;
  nome: string;
  descricao: string;
  sigilo_nivel: string;
  retencao_anos: number;
  criptografar_em_repouso: number;
  total_documentos: number;
}

interface ColaboradorOpt {
  id: number;
  nome: string;
  matricula: string;
}

export const ProntuarioDigitalPage: React.FC = () => {
  const user = useAuthStore((s) => s.user);
  const canManage = user?.role === 'admin' || user?.role === 'gestor';
  const queryClient = useQueryClient();

  const [pastaAtiva, setPastaAtiva] = useState<string>('TODOS');
  const [busca, setBusca] = useState('');
  const [colabFiltro, setColabFiltro] = useState('');

  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [isNovaPastaOpen, setIsNovaPastaOpen] = useState(false);
  const [docParaMover, setDocParaMover] = useState<DocumentoItem | null>(null);
  const [docParaAssinatura, setDocParaAssinatura] = useState<DocumentoItem | null>(null);

  const [assinaturaTitulo, setAssinaturaTitulo] = useState('');
  const [assinaturaPrazoDias, setAssinaturaPrazoDias] = useState(5);
  const [signatarioColabId, setSignatarioColabId] = useState('');
  const [incluirGestor, setIncluirGestor] = useState(true);

  const [uploadColabId, setUploadColabId] = useState('');
  const [uploadCategoria, setUploadCategoria] = useState('contratos');
  const [uploadTitulo, setUploadTitulo] = useState('');
  const [uploadVisivel, setUploadVisivel] = useState(true);
  const [uploadFile, setUploadFile] = useState<File | null>(null);

  const [novaPastaSlug, setNovaPastaSlug] = useState('');
  const [novaPastaNome, setNovaPastaNome] = useState('');
  const [novaPastaDesc, setNovaPastaDesc] = useState('');
  const [novaPastaSigilo, setNovaPastaSigilo] = useState('GERAL');
  const [novaPastaRetencao, setNovaPastaRetencao] = useState(5);

  const [destinoPasta, setDestinoPasta] = useState('');
  const [novoTituloDoc, setNovoTituloDoc] = useState('');

  const [feedback, setFeedback] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null);

  const { data: pastas = [] } = useQuery<PastaConfig[]>({
    queryKey: ['ged-pastas'],
    queryFn: () => apiClient<PastaConfig[]>('/api/documentos/pastas'),
  });

  const queryParams = new URLSearchParams();
  if (pastaAtiva !== 'TODOS') queryParams.set('categoria', pastaAtiva);
  if (busca.trim()) queryParams.set('busca', busca.trim());
  if (colabFiltro) queryParams.set('colaborador_id', colabFiltro);

  const { data: docs = [], isLoading } = useQuery<DocumentoItem[]>({
    queryKey: ['ged-documentos', pastaAtiva, busca, colabFiltro],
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
      queryClient.invalidateQueries({ queryKey: ['ged-pastas'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const criarPastaMutation = useMutation({
    mutationFn: () => {
      return apiClient<PastaConfig>('/api/documentos/pastas', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug: novaPastaSlug,
          nome: novaPastaNome,
          descricao: novaPastaDesc,
          sigilo_nivel: novaPastaSigilo,
          retencao_anos: Number(novaPastaRetencao),
        }),
      });
    },
    onSuccess: () => {
      setIsNovaPastaOpen(false);
      setNovaPastaSlug('');
      setNovaPastaNome('');
      setNovaPastaDesc('');
      setFeedback({ tipo: 'ok', texto: 'Nova pasta criada com sucesso!' });
      queryClient.invalidateQueries({ queryKey: ['ged-pastas'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const moverDocMutation = useMutation({
    mutationFn: () => {
      if (!docParaMover) return Promise.reject(new Error('Nenhum documento selecionado.'));
      return apiClient<DocumentoItem>(`/api/documentos/${docParaMover.id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          categoria: destinoPasta,
          titulo: novoTituloDoc.trim() || undefined,
        }),
      });
    },
    onSuccess: () => {
      setDocParaMover(null);
      setFeedback({ tipo: 'ok', texto: 'Documento movido/atualizado com sucesso!' });
      queryClient.invalidateQueries({ queryKey: ['ged-documentos'] });
      queryClient.invalidateQueries({ queryKey: ['ged-pastas'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const excluirDocMutation = useMutation({
    mutationFn: (docId: number) => {
      return apiClient<{ sucesso: boolean; mensagem: string }>(`/api/documentos/${docId}`, {
        method: 'DELETE',
      });
    },
    onSuccess: () => {
      setFeedback({ tipo: 'ok', texto: 'Documento excluído com sucesso.' });
      queryClient.invalidateQueries({ queryKey: ['ged-documentos'] });
      queryClient.invalidateQueries({ queryKey: ['ged-pastas'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const excluirPastaMutation = useMutation({
    mutationFn: (pastaId: number) => {
      return apiClient<{ sucesso: boolean; mensagem: string }>(`/api/documentos/pastas/${pastaId}`, {
        method: 'DELETE',
      });
    },
    onSuccess: () => {
      setFeedback({ tipo: 'ok', texto: 'Pasta excluída com sucesso.' });
      queryClient.invalidateQueries({ queryKey: ['ged-pastas'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const enviarAssinaturaMutation = useMutation({
    mutationFn: () => {
      if (!docParaAssinatura) return Promise.reject(new Error('Nenhum documento selecionado.'));
      const colabAlvo = colaboradores.find((c) => String(c.id) === String(signatarioColabId));
      if (!colabAlvo) return Promise.reject(new Error('Selecione o colaborador que irá assinar o documento.'));

      const signatarios: Array<{
        ordem: number;
        papel: string;
        colaborador_id: number;
        nome: string;
        email: string;
        cpf: string;
      }> = [
        {
          ordem: 1,
          papel: 'ASSINANTE_PRINCIPAL',
          colaborador_id: colabAlvo.id,
          nome: colabAlvo.nome,
          email: `${colabAlvo.nome.toLowerCase().replace(/\s+/g, '.')}@kairos.com.br`,
          cpf: '12345678901',
        },
      ];

      if (incluirGestor && user) {
        signatarios.push({
          ordem: 2,
          papel: 'EMITENTE',
          colaborador_id: user.colaborador_id || 2,
          nome: user.colaborador_nome || 'Gestor Responsável',
          email: user.email,
          cpf: '23456789012',
        });
      }

      const prazo = new Date();
      prazo.setDate(prazo.getDate() + Number(assinaturaPrazoDias));

      return apiClient(`/api/documentos/${docParaAssinatura.id}/enviar-assinatura`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          titulo: assinaturaTitulo.trim() || docParaAssinatura.titulo,
          signatarios,
          prazo_limite: prazo.toISOString(),
        }),
      });
    },
    onSuccess: () => {
      setDocParaAssinatura(null);
      setFeedback({
        tipo: 'ok',
        texto: 'Envelope de assinatura criado e disparado com sucesso! Acompanhe em Assinatura de Folha / GED.',
      });
      queryClient.invalidateQueries({ queryKey: ['ged-documentos'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const baixarDocumento = async (doc: DocumentoItem) => {
    try {
      await downloadBlob(`/api/documentos/${doc.id}/download`, doc.arquivo_nome);
    } catch {
      setFeedback({ tipo: 'erro', texto: 'Permissão insuficiente ou arquivo indisponível para download.' });
    }
  };

  const abrirMoverDoc = (doc: DocumentoItem) => {
    setDocParaMover(doc);
    setDestinoPasta(doc.categoria);
    setNovoTituloDoc(doc.titulo);
  };

  const abrirEnviarAssinatura = (doc: DocumentoItem) => {
    setDocParaAssinatura(doc);
    setAssinaturaTitulo(`Assinatura de Ciência: ${doc.titulo}`);
    if (doc.colaborador_id) {
      setSignatarioColabId(String(doc.colaborador_id));
    } else if (colaboradores.length > 0) {
      setSignatarioColabId(String(colaboradores[0].id));
    }
  };

  const inputClass =
    'w-full rounded-[var(--r-md)] border border-[var(--p-line)] bg-[var(--p-surface)] px-3 py-2 text-xs text-[var(--p-ink)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  const mastheadVisual = (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-[var(--p-line)]">
        <span className="t-label text-[var(--p-muted)]">Custódia Digital GED</span>
        <StatusChip variant="ok" label="SHA-256 ativo" />
      </div>
      <div className="grid grid-cols-3 gap-3">
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Pastas</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)]">{pastas.length}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Documentos</span>
          <span className="t-stat-sm font-mono text-[var(--p-accent)]">{docs.length}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Filtro</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)] truncate">{pastaAtiva}</span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-8">
      <PageMasthead
        eyebrow="GED & Governança LGPD · SHA-256"
        title="Prontuário Digital (GED)"
        lead="Custódia centralizada, pastas de governança LGPD, assinaturas eletrônicas e trilha de auditoria SHA-256."
        factLabel="arquivos custodiados"
        factValue={docs.length}
        action={
          canManage ? (
            <div className="flex items-center gap-2">
              <Button type="button" variant="outline" size="sm" onClick={() => setIsNovaPastaOpen(true)}>
                <FolderPlus className="w-4 h-4 mr-1.5 text-[var(--p-accent)]" />
                Nova Pasta
              </Button>
              <Button
                type="button"
                size="sm"
                onClick={() => {
                  if (colaboradores.length > 0 && !uploadColabId) setUploadColabId(String(colaboradores[0].id));
                  setIsUploadOpen(true);
                }}
              >
                <Upload className="w-4 h-4 mr-1.5" />
                Inserir Documento
              </Button>
            </div>
          ) : (
            <StatusChip variant="info" label="Consulta" />
          )
        }
        visual={mastheadVisual}
      />

      {feedback && (
        <div
          className={`p-3.5 rounded-[var(--r-lg)] text-xs flex items-center justify-between border ${
            feedback.tipo === 'ok'
              ? 'bg-[var(--ok)]/10 border-[var(--ok)]/35 text-[var(--ok)]'
              : 'bg-[var(--danger)]/10 border-[var(--danger)]/35 text-[var(--danger)]'
          }`}
        >
          <div className="font-medium">{feedback.texto}</div>
          <button
            type="button"
            onClick={() => setFeedback(null)}
            aria-label="Fechar"
            className="cursor-pointer opacity-80 hover:opacity-100"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      <div>
        <div className="flex items-center justify-between mb-2">
          <span className="t-label text-[var(--p-muted)]">
            Pastas de Governança ({pastas.length})
          </span>
          <button
            type="button"
            onClick={() => setPastaAtiva('TODOS')}
            className={`text-xs font-medium cursor-pointer ${
              pastaAtiva === 'TODOS'
                ? 'text-[var(--p-accent)] underline font-semibold'
                : 'text-[var(--p-muted)] hover:text-[var(--p-ink)]'
            }`}
          >
            Ver Todas ({docs.length})
          </button>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-3">
          {pastas.map((p) => {
            const isSelected = pastaAtiva.toUpperCase() === p.slug.toUpperCase();
            return (
              <div
                key={p.id}
                onClick={() => setPastaAtiva(isSelected ? 'TODOS' : p.slug)}
                className={`relative group p-3 rounded-[var(--r-lg)] border transition-colors cursor-pointer ${
                  isSelected
                    ? 'bg-[var(--p-surface)] border-[var(--p-accent)] ring-1 ring-[var(--p-accent)]/30'
                    : 'bg-[var(--p-card)] border-[var(--p-line)] hover:border-[var(--p-line-strong)]'
                }`}
              >
                <div className="flex items-start justify-between mb-2">
                  <div
                    className={`h-8 w-8 rounded-[var(--r-md)] flex items-center justify-center ${
                      isSelected
                        ? 'bg-[var(--p-action)] text-[var(--p-action-ink)]'
                        : 'bg-[var(--p-surface)] border border-[var(--p-line)] text-[var(--p-muted)]'
                    }`}
                  >
                    <Folder className="w-4 h-4" />
                  </div>
                  {p.sigilo_nivel === 'MEDICO_SENSIVEL' && (
                    <Badge variant="outline" className="text-[9px] px-1.5 py-0 border-[var(--danger)]/40 text-[var(--danger)]">
                      Médico
                    </Badge>
                  )}
                  {p.sigilo_nivel === 'CONFIDENCIAL_RH' && (
                    <Badge variant="outline" className="text-[9px] px-1.5 py-0 border-[var(--warn)]/40 text-[var(--warn)]">
                      Sigilo
                    </Badge>
                  )}
                </div>
                <div className="font-semibold text-xs text-[var(--p-ink)] truncate" title={p.nome}>
                  {p.nome}
                </div>
                <div className="flex items-center justify-between mt-1 t-micro text-[var(--p-muted)]">
                  <span>{p.total_documentos || 0} docs</span>
                  <span>{p.retencao_anos}a</span>
                </div>

                {canManage && p.total_documentos === 0 && (
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      if (confirm(`Deseja excluir a pasta vazia '${p.nome}'?`)) {
                        excluirPastaMutation.mutate(p.id);
                      }
                    }}
                    className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 p-1 text-[var(--p-muted)] hover:text-[var(--danger)] rounded-[var(--r-sm)] bg-[var(--p-card)] border border-[var(--p-line)] cursor-pointer"
                    title="Excluir Pasta Vazia"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>

      <Card className="p-4 rounded-[var(--r-xl)] bg-[var(--p-card)] border-[var(--p-line)]">
        <div className="grid grid-cols-1 sm:grid-cols-12 gap-3 items-center">
          <div className="sm:col-span-6 relative">
            <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--p-muted)]" />
            <input
              type="text"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Buscar por título, nome do arquivo ou colaborador..."
              className={`${inputClass} pl-9`}
            />
          </div>

          <div className="sm:col-span-3">
            <select
              value={colabFiltro}
              onChange={(e) => setColabFiltro(e.target.value)}
              className={inputClass}
            >
              <option value="">Todos os Colaboradores</option>
              {colaboradores.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nome} ({c.matricula})
                </option>
              ))}
            </select>
          </div>

          <div className="sm:col-span-3 flex items-center justify-end">
            <span className="t-micro text-[var(--p-muted)]">
              {docs.length} arquivo(s) encontrado(s)
            </span>
          </div>
        </div>
      </Card>

      <Card className="rounded-[var(--r-xl)] border-[var(--p-line)] overflow-hidden bg-[var(--p-card)]">
        {isLoading ? (
          <div className="p-6 space-y-2">
            <Skeleton className="h-12" />
            <Skeleton className="h-12" />
          </div>
        ) : docs.length === 0 ? (
          <div className="p-6">
            <EmptyState
              title="Nenhum documento encontrado"
              description="Nenhum documento encontrado na pasta selecionada."
              action={
                canManage ? (
                  <Button
                    type="button"
                    size="sm"
                    onClick={() => {
                      if (colaboradores.length > 0 && !uploadColabId) setUploadColabId(String(colaboradores[0].id));
                      if (pastaAtiva !== 'TODOS') setUploadCategoria(pastaAtiva.toLowerCase());
                      setIsUploadOpen(true);
                    }}
                  >
                    <Upload className="w-3.5 h-3.5 mr-1.5" />
                    Inserir Documento Nesta Pasta
                  </Button>
                ) : undefined
              }
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--p-surface)] text-[var(--p-muted)] t-label border-b border-[var(--p-line)]">
                <tr>
                  <th className="py-3 px-4 font-medium">Documento / Título</th>
                  <th className="py-3 px-4 font-medium">Colaborador</th>
                  <th className="py-3 px-4 font-medium">Pasta / Categoria</th>
                  <th className="py-3 px-4 font-medium">Tamanho &amp; Hash SHA-256</th>
                  <th className="py-3 px-4 font-medium">Acesso</th>
                  <th className="py-3 px-4 font-medium">Data Inclusão</th>
                  <th className="py-3 px-4 text-right font-medium">Ações</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--p-line)]">
                {docs.map((d) => (
                  <tr key={d.id} className="hover:bg-[var(--p-surface)] transition-colors">
                    <td className="py-3 px-4">
                      <div className="font-semibold text-[var(--p-ink)] flex items-center gap-2">
                        <FileText className="w-4 h-4 text-[var(--p-accent)] shrink-0" />
                        <span className="truncate max-w-[200px] sm:max-w-[260px]" title={d.titulo}>
                          {d.titulo}
                        </span>
                      </div>
                      <div className="t-micro text-[var(--p-muted)] mt-0.5">{d.arquivo_nome}</div>
                    </td>
                    <td className="py-3 px-4">
                      {d.colaborador_nome ? (
                        <div>
                          <div className="font-medium text-[var(--p-ink)]">{d.colaborador_nome}</div>
                          <div className="t-micro text-[var(--p-muted)]">
                            Mat: {d.colaborador_matricula || '—'} · {d.colaborador_departamento || ''}
                          </div>
                        </div>
                      ) : (
                        <span className="text-[var(--p-muted)] italic">Corporativo / Geral</span>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      <Badge variant="outline" className="t-micro">
                        {d.categoria}
                      </Badge>
                    </td>
                    <td className="py-3 px-4 t-mono text-[11px] text-[var(--p-muted)]">
                      <div>{(d.arquivo_bytes / 1024).toFixed(1)} KB</div>
                      {d.hash_sha256 ? (
                        <HashCopy hash={d.hash_sha256} label="" />
                      ) : (
                        <span>—</span>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      {d.visivel_colaborador ? (
                        <span className="inline-flex items-center gap-1 text-[11px] text-[var(--ok)]">
                          <Eye className="w-3 h-3" /> Colaborador
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[11px] text-[var(--warn)]">
                          <EyeOff className="w-3 h-3" /> Apenas RH
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-[var(--p-muted)] t-micro">
                      {d.criado_em ? d.criado_em.split(' ')[0] : '—'}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <div className="flex items-center justify-end gap-1">
                        <button
                          type="button"
                          onClick={() => baixarDocumento(d)}
                          className="p-1.5 rounded-[var(--r-sm)] text-[var(--p-ink)] hover:bg-[var(--p-bg)] cursor-pointer"
                          title="Baixar Arquivo Auditado"
                        >
                          <Download className="w-4 h-4" />
                        </button>
                        {canManage && (
                          <>
                            <button
                              type="button"
                              onClick={() => abrirEnviarAssinatura(d)}
                              className="p-1.5 rounded-[var(--r-sm)] text-[var(--p-accent)] hover:bg-[var(--p-bg)] cursor-pointer"
                              title="Enviar para Assinatura Eletrônica"
                            >
                              <PenTool className="w-4 h-4" />
                            </button>
                            <button
                              type="button"
                              onClick={() => abrirMoverDoc(d)}
                              className="p-1.5 rounded-[var(--r-sm)] text-[var(--p-ink)] hover:bg-[var(--p-bg)] cursor-pointer"
                              title="Mover Pasta ou Renomear"
                            >
                              <MoveRight className="w-4 h-4" />
                            </button>
                            <button
                              type="button"
                              onClick={() => {
                                if (confirm(`Deseja realmente excluir o documento '${d.titulo}'?`)) {
                                  excluirDocMutation.mutate(d.id);
                                }
                              }}
                              className="p-1.5 rounded-[var(--r-sm)] text-[var(--p-muted)] hover:text-[var(--danger)] hover:bg-[var(--danger)]/10 cursor-pointer"
                              title="Excluir Documento"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {isUploadOpen && (
        <div
          className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-lg bg-[var(--p-card)] rounded-[var(--r-xl)] border border-[var(--p-line)] p-6 shadow-[var(--shadow-float)] space-y-4 text-[var(--p-ink)]">
            <div className="flex justify-between items-center border-b border-[var(--p-line)] pb-3">
              <h2 className="t-h3 text-[var(--p-ink)]">Inserir Documento no GED</h2>
              <button
                type="button"
                onClick={() => setIsUploadOpen(false)}
                aria-label="Fechar"
                className="text-[var(--p-muted)] hover:text-[var(--p-ink)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Colaborador Vinculado</label>
                <select
                  value={uploadColabId}
                  onChange={(e) => setUploadColabId(e.target.value)}
                  className={inputClass}
                >
                  {colaboradores.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.nome} ({c.matricula})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Pasta de Destino</label>
                <select
                  value={uploadCategoria}
                  onChange={(e) => setUploadCategoria(e.target.value)}
                  className={inputClass}
                >
                  {pastas.map((p) => (
                    <option key={p.id} value={p.slug}>
                      {p.nome} ({p.sigilo_nivel})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Título do Documento</label>
                <input
                  type="text"
                  value={uploadTitulo}
                  onChange={(e) => setUploadTitulo(e.target.value)}
                  placeholder="Ex.: Contrato de Trabalho Assinado"
                  className={inputClass}
                />
              </div>

              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">
                  Arquivo (PDF, PNG ou JPEG até 10 MB)
                </label>
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg"
                  onChange={(e) => setUploadFile(e.target.files?.[0] ?? null)}
                  className="w-full text-xs text-[var(--p-muted)]"
                />
              </div>

              <label className="inline-flex items-center gap-2 font-medium text-[var(--p-ink)] cursor-pointer pt-1">
                <input
                  type="checkbox"
                  checked={uploadVisivel}
                  onChange={(e) => setUploadVisivel(e.target.checked)}
                  className="rounded accent-[var(--p-accent)]"
                />
                Disponibilizar no portal &ldquo;Meus Documentos&rdquo; do colaborador
              </label>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-[var(--p-line)]">
              <Button type="button" variant="outline" size="sm" onClick={() => setIsUploadOpen(false)}>
                Cancelar
              </Button>
              <Button
                type="button"
                size="sm"
                disabled={!uploadColabId || !uploadTitulo.trim() || !uploadFile || uploadMutation.isPending}
                onClick={() => uploadMutation.mutate()}
              >
                {uploadMutation.isPending ? 'Enviando...' : 'Salvar no GED'}
              </Button>
            </div>
          </div>
        </div>
      )}

      {isNovaPastaOpen && (
        <div
          className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-md bg-[var(--p-card)] rounded-[var(--r-xl)] border border-[var(--p-line)] p-6 shadow-[var(--shadow-float)] space-y-4 text-[var(--p-ink)]">
            <div className="flex justify-between items-center border-b border-[var(--p-line)] pb-3">
              <h2 className="t-h3 text-[var(--p-ink)] flex items-center gap-2">
                <FolderPlus className="w-4 h-4 text-[var(--p-accent)]" />
                Criar Nova Pasta de Documentos
              </h2>
              <button
                type="button"
                onClick={() => setIsNovaPastaOpen(false)}
                aria-label="Fechar"
                className="text-[var(--p-muted)] hover:text-[var(--p-ink)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Nome da Pasta</label>
                <input
                  type="text"
                  value={novaPastaNome}
                  onChange={(e) => {
                    setNovaPastaNome(e.target.value);
                    if (!novaPastaSlug) {
                      setNovaPastaSlug(
                        e.target.value
                          .toLowerCase()
                          .normalize('NFD')
                          .replace(/[\u0300-\u036f]/g, '')
                          .replace(/[^a-z0-9]/g, '_')
                      );
                    }
                  }}
                  placeholder="Ex.: Treinamentos & Certificados"
                  className={inputClass}
                />
              </div>

              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">
                  Identificador Único (Slug)
                </label>
                <input
                  type="text"
                  value={novaPastaSlug}
                  onChange={(e) => setNovaPastaSlug(e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, ''))}
                  placeholder="Ex.: treinamentos_certificados"
                  className={`${inputClass} t-mono`}
                />
              </div>

              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Nível de Sigilo (LGPD)</label>
                <select
                  value={novaPastaSigilo}
                  onChange={(e) => setNovaPastaSigilo(e.target.value)}
                  className={inputClass}
                >
                  <option value="GERAL">Geral (Visível a Gestores e RH)</option>
                  <option value="RESTRITO_GESTOR">Restrito ao Gestor Imediato</option>
                  <option value="CONFIDENCIAL_RH">Confidencial (Apenas RH / Admin)</option>
                  <option value="MEDICO_SENSIVEL">Sigilo Médico Art. 11 LGPD (Estritamente RH)</option>
                </select>
              </div>

              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">
                  Prazo de Retenção Trabalhista (Anos)
                </label>
                <input
                  type="number"
                  min={1}
                  max={30}
                  value={novaPastaRetencao}
                  onChange={(e) => setNovaPastaRetencao(Number(e.target.value))}
                  className={`${inputClass} t-mono`}
                />
              </div>

              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Descrição</label>
                <textarea
                  value={novaPastaDesc}
                  onChange={(e) => setNovaPastaDesc(e.target.value)}
                  placeholder="Finalidade desta categoria de documentos..."
                  rows={2}
                  className={inputClass}
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-[var(--p-line)]">
              <Button type="button" variant="outline" size="sm" onClick={() => setIsNovaPastaOpen(false)}>
                Cancelar
              </Button>
              <Button
                type="button"
                size="sm"
                disabled={!novaPastaNome.trim() || !novaPastaSlug.trim() || criarPastaMutation.isPending}
                onClick={() => criarPastaMutation.mutate()}
              >
                {criarPastaMutation.isPending ? 'Criando...' : 'Criar Pasta'}
              </Button>
            </div>
          </div>
        </div>
      )}

      {docParaMover && (
        <div
          className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-md bg-[var(--p-card)] rounded-[var(--r-xl)] border border-[var(--p-line)] p-6 shadow-[var(--shadow-float)] space-y-4 text-[var(--p-ink)]">
            <div className="flex justify-between items-center border-b border-[var(--p-line)] pb-3">
              <h2 className="t-h3 text-[var(--p-ink)] flex items-center gap-2">
                <MoveRight className="w-4 h-4 text-[var(--p-accent)]" />
                Mover ou Editar Documento
              </h2>
              <button
                type="button"
                onClick={() => setDocParaMover(null)}
                aria-label="Fechar"
                className="text-[var(--p-muted)] hover:text-[var(--p-ink)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Título</label>
                <input
                  type="text"
                  value={novoTituloDoc}
                  onChange={(e) => setNovoTituloDoc(e.target.value)}
                  className={inputClass}
                />
              </div>

              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">Mover para Pasta</label>
                <select
                  value={destinoPasta}
                  onChange={(e) => setDestinoPasta(e.target.value)}
                  className={`${inputClass} t-mono`}
                >
                  {pastas.map((p) => (
                    <option key={p.id} value={p.slug}>
                      {p.nome} ({p.slug})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-[var(--p-line)]">
              <Button type="button" variant="outline" size="sm" onClick={() => setDocParaMover(null)}>
                Cancelar
              </Button>
              <Button
                type="button"
                size="sm"
                disabled={moverDocMutation.isPending}
                onClick={() => moverDocMutation.mutate()}
              >
                {moverDocMutation.isPending ? 'Salvando...' : 'Confirmar Mudança'}
              </Button>
            </div>
          </div>
        </div>
      )}

      {docParaAssinatura && (
        <div
          className="fixed inset-0 z-50 bg-[var(--p-ink)]/60 backdrop-blur-xs flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-lg bg-[var(--p-card)] rounded-[var(--r-xl)] border border-[var(--p-line)] p-6 shadow-[var(--shadow-float)] space-y-4 text-[var(--p-ink)]">
            <div className="flex justify-between items-center border-b border-[var(--p-line)] pb-3">
              <h2 className="t-h3 text-[var(--p-ink)] flex items-center gap-2">
                <PenTool className="w-4 h-4 text-[var(--p-accent)]" />
                Enviar Documento para Assinatura Eletrônica
              </h2>
              <button
                type="button"
                onClick={() => setDocParaAssinatura(null)}
                aria-label="Fechar"
                className="text-[var(--p-muted)] hover:text-[var(--p-ink)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)] space-y-1">
                <div className="font-semibold text-[var(--p-ink)]">Documento Vinculado:</div>
                <div className="t-mono text-[11px] text-[var(--p-accent)] truncate">
                  {docParaAssinatura.arquivo_nome}
                </div>
                {docParaAssinatura.hash_sha256 && (
                  <HashCopy hash={docParaAssinatura.hash_sha256} label="SHA-256" />
                )}
              </div>

              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">
                  Título do Envelope / Termo
                </label>
                <input
                  type="text"
                  value={assinaturaTitulo}
                  onChange={(e) => setAssinaturaTitulo(e.target.value)}
                  className={inputClass}
                />
              </div>

              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">
                  Colaborador Signatário Principal
                </label>
                <select
                  value={signatarioColabId}
                  onChange={(e) => setSignatarioColabId(e.target.value)}
                  className={inputClass}
                >
                  {colaboradores.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.nome} ({c.matricula})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block t-micro text-[var(--p-muted)] mb-1">
                  Prazo Limite para Assinatura (Dias Corridos)
                </label>
                <input
                  type="number"
                  min={1}
                  max={30}
                  value={assinaturaPrazoDias}
                  onChange={(e) => setAssinaturaPrazoDias(Number(e.target.value))}
                  className={`${inputClass} t-mono`}
                />
              </div>

              <div className="pt-1">
                <label className="inline-flex items-center gap-2 font-medium text-[var(--p-ink)] cursor-pointer">
                  <input
                    type="checkbox"
                    checked={incluirGestor}
                    onChange={(e) => setIncluirGestor(e.target.checked)}
                    className="rounded accent-[var(--p-accent)]"
                  />
                  Incluir Gestor Responsável / Emitente no fluxo de assinatura
                </label>
              </div>

              <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)] text-[11px] text-[var(--p-muted)] space-y-1">
                <div className="font-semibold text-[var(--p-ink)] flex items-center gap-1.5">
                  <Users className="w-3.5 h-3.5 text-[var(--p-accent)]" />
                  Mecanismo de Assinatura Eletrônica (MP 2.200-2/2001 &amp; Lei 14.063/2020)
                </div>
                <p>
                  O signatário receberá convocação para validação via CPF + OTP temporário de 6 dígitos com carimbo probatório.
                </p>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-[var(--p-line)]">
              <Button type="button" variant="outline" size="sm" onClick={() => setDocParaAssinatura(null)}>
                Cancelar
              </Button>
              <Button
                type="button"
                size="sm"
                disabled={enviarAssinaturaMutation.isPending || !signatarioColabId}
                onClick={() => enviarAssinaturaMutation.mutate()}
              >
                <Send className="w-3.5 h-3.5 mr-1.5" />
                {enviarAssinaturaMutation.isPending ? 'Disparando...' : 'Disparar Envelope'}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
