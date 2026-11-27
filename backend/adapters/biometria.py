"""
backend/adapters/biometria.py: Implementações da porta BiometriaFacialPort (ADR-007).

A biometria facial simulada foi desativada até a integração de um motor biométrico real,
mantendo a porta BiometriaFacialPort pronta e orientando o uso de Matrícula/CPF + PIN.
"""
from typing import List, Tuple
from ..core.exceptions import ServiceUnavailableError
from ..core.ports import BiometriaFacialPort


class DisabledBiometriaAdapter(BiometriaFacialPort):
    """
    Adaptador que desativa temporariamente o reconhecimento facial e a prova de vida
    até a integração de um motor biométrico real.
    """

    MENSAGEM_INDISPONIVEL = (
        "Reconhecimento facial temporariamente desativado. "
        "Utilize Matrícula/CPF + PIN de Ponto no Totem."
    )

    def extrair_embedding(self, foto_base64: str) -> List[float]:
        raise ServiceUnavailableError(self.MENSAGEM_INDISPONIVEL)

    def calcular_similaridade(self, vetor_a: List[float], vetor_b: List[float]) -> float:
        raise ServiceUnavailableError(self.MENSAGEM_INDISPONIVEL)

    def validar_liveness(self, foto_base64: str) -> Tuple[bool, float, str]:
        raise ServiceUnavailableError(self.MENSAGEM_INDISPONIVEL)
