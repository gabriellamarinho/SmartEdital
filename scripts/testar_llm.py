"""Faz uma chamada real ao LLM configurado, sem enviar dados do usuário.

Uso na raiz do projeto, com o ambiente virtual ativado:
    python scripts/testar_llm.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.llmClient import LLMClient, LLMError  # noqa: E402


def main() -> int:
    try:
        llm = LLMClient()
        resposta = llm.chat(
            "Responda apenas com: CONEXAO_OK",
            temperature=0,
            max_tokens=64,
        )
    except LLMError as error:
        print(f"[FALHA] {error}", file=sys.stderr)
        return 1

    print(f"[OK] {llm.describe()}: {resposta}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
