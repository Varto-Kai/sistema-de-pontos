import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/core/api/client';

export interface UseAjusteMutationsOptions {
  onSuccessAprovar?: (ajusteId: number) => void;
  onSuccessRejeitar?: (ajusteId: number) => void;
  onErrorAprovar?: (err: any, ajusteId: number) => void;
  onErrorRejeitar?: (err: any, ajusteId: number) => void;
}

export function useAjusteMutations(options?: UseAjusteMutationsOptions) {
  const queryClient = useQueryClient();
  const [processingId, setProcessingId] = useState<number | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const aprovarMutation = useMutation({
    mutationFn: ({ id, justificativa }: { id: number; justificativa?: string }) =>
      apiClient(`/api/ajustes/${id}/aprovar`, {
        method: 'POST',
        body: JSON.stringify({
          justificativa: justificativa || 'Aprovado pelo gestor no painel PTRP.',
        }),
      }),
    onSuccess: (_, variables) => {
      setFeedback('Ajuste aprovado com sucesso e encadeado no ledger fiscal PTRP.');
      queryClient.invalidateQueries({ queryKey: ['gestor-ajustes-lista'] });
      queryClient.invalidateQueries({ queryKey: ['gestor-dashboard-summary'] });
      options?.onSuccessAprovar?.(variables.id);
    },
    onError: (err: any, variables) => {
      const msg = err?.message || 'Falha ao aprovar ajuste de ponto.';
      setFeedback(`Erro ao aprovar ajuste: ${msg}`);
      options?.onErrorAprovar?.(err, variables.id);
    },
    onSettled: () => {
      setProcessingId(null);
    },
  });

  const rejeitarMutation = useMutation({
    mutationFn: ({
      id,
      justificativa,
      motivo,
    }: {
      id: number;
      justificativa?: string;
      motivo?: string;
    }) =>
      apiClient(`/api/ajustes/${id}/rejeitar`, {
        method: 'POST',
        body: JSON.stringify({
          justificativa:
            justificativa || 'Incompatibilidade com os parâmetros da jornada apurada.',
          motivo: motivo || 'Inconsistência de escala',
        }),
      }),
    onSuccess: (_, variables) => {
      setFeedback('Ajuste recusado e registrado no histórico de auditoria PTRP.');
      queryClient.invalidateQueries({ queryKey: ['gestor-ajustes-lista'] });
      queryClient.invalidateQueries({ queryKey: ['gestor-dashboard-summary'] });
      options?.onSuccessRejeitar?.(variables.id);
    },
    onError: (err: any, variables) => {
      const msg = err?.message || 'Falha ao rejeitar ajuste de ponto.';
      setFeedback(`Erro ao rejeitar ajuste: ${msg}`);
      options?.onErrorRejeitar?.(err, variables.id);
    },
    onSettled: () => {
      setProcessingId(null);
    },
  });

  const isMutating = aprovarMutation.isPending || rejeitarMutation.isPending;

  const aprovar = async (id: number, justificativa?: string) => {
    if (isMutating) return;
    setProcessingId(id);
    return aprovarMutation.mutateAsync({ id, justificativa });
  };

  const rejeitar = async (id: number, justificativa?: string, motivo?: string) => {
    if (isMutating) return;
    setProcessingId(id);
    return rejeitarMutation.mutateAsync({ id, justificativa, motivo });
  };

  return {
    processingId,
    isMutating,
    isAprovando: aprovarMutation.isPending,
    isRejeitando: rejeitarMutation.isPending,
    aprovar,
    rejeitar,
    feedback,
    setFeedback,
  };
}
