"""
Guardrail de Governança Git (AGENTS.md §3 / TASK-052).

Rejeita mensagens de commit que não referenciam uma GitHub Issue
(`closes #N`, `fixes #N`, `resolves #N` ou `refs #N`).

Exceções: commits gerados pelo próprio Git (Merge, Revert, fixup!, squash!).
"""
import re
import sys

ISSUE_REF = re.compile(r"\b(closes?|fix(es)?|resolves?|refs?)\s+#\d+", re.IGNORECASE)
GIT_GENERATED = re.compile(r"^(Merge |Revert \"|fixup! |squash! )")


def mensagem_valida(mensagem: str) -> bool:
    linhas = [l for l in mensagem.splitlines() if not l.lstrip().startswith("#")]
    texto = "\n".join(linhas).strip()
    if not texto:
        return False
    if GIT_GENERATED.match(texto):
        return True
    return bool(ISSUE_REF.search(texto))


def main(caminho: str) -> int:
    with open(caminho, encoding="utf-8") as f:
        mensagem = f.read()
    if mensagem_valida(mensagem):
        return 0
    sys.stderr.write(
        "\n[GOVERNANÇA] Commit rejeitado: referencie uma GitHub Issue "
        "(ex.: 'closes #52' ou 'refs #52').\n"
        "Regra: AGENTS.md §3 — toda implementação deve ter uma issue vinculada.\n\n"
    )
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))

