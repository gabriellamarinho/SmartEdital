import logging
import re
from typing import Dict, Iterator, List, Optional

from openai import APIConnectionError, APIStatusError, APITimeoutError, BadRequestError, OpenAI

from app.core.config import settings

Message = Dict[str, str]

log = logging.getLogger("smartedital.llm")
_THINK_RE = re.compile(r"<think>.*?</think>", flags=re.DOTALL)
_DICAS = {
    400: "o provedor rejeitou a requisição; confira o modelo/base URL e os parâmetros enviados",
    401: "chave de API inválida ou expirada",
    403: "a chave não tem permissão para este modelo",
    404: "modelo ou endpoint não encontrado",
    422: "parâmetro inválido para este modelo",
    429: "limite de requisições ou créditos atingido; aguarde e tente novamente",
}


class LLMError(RuntimeError):
    """Falha na chamada ao provedor, com status HTTP apropriado para a API."""

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        http_status: int = 502,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.http_status = http_status


def normalizar_mensagens(messages: List[Message]) -> List[Message]:
    """Normaliza mensagens consecutivas e garante que a conversa comece com user."""
    system: List[str] = []
    resto: List[Message] = []
    for message in messages:
        content = (message.get("content") or "").strip()
        if not content:
            continue
        if message.get("role") == "system":
            system.append(content)
        else:
            resto.append({"role": message["role"], "content": content})

    while resto and resto[0]["role"] != "user":
        resto.pop(0)

    fundidas: List[Message] = []
    for message in resto:
        if fundidas and fundidas[-1]["role"] == message["role"]:
            fundidas[-1]["content"] += "\n\n" + message["content"]
        else:
            fundidas.append(message)

    if system:
        return [{"role": "system", "content": "\n\n".join(system)}, *fundidas]
    return fundidas


def _corpo_do_erro(error: APIStatusError) -> str:
    try:
        error.response.read()
        text = (error.response.text or "").strip()
    except Exception:
        text = ""
    if not text and error.body:
        text = str(error.body)
    return re.sub(r"\s+", " ", text)[:600]


class LLMClient:
    def __init__(self):
        provider = settings.LLM_PROVIDER
        self.provider = provider
        self.extra_body = None

        if provider == "nvidia":
            if not settings.NVIDIA_API_KEY:
                raise LLMError("NVIDIA_API_KEY não definida. Copie .env.example para .env e preencha a chave.")
            base_url, api_key, self.model = settings.NVIDIA_BASE_URL, settings.NVIDIA_API_KEY, settings.NVIDIA_MODEL
            self.extra_body = {
                "chat_template_kwargs": {"enable_thinking": settings.LLM_ENABLE_THINKING}
            }
        elif provider == "huggingface":
            if not settings.HF_TOKEN:
                raise LLMError("HF_TOKEN não definido no .env.")
            base_url, api_key, self.model = settings.HF_BASE_URL, settings.HF_TOKEN, settings.HF_MODEL
        elif provider == "ollama":
            base_url = settings.OLLAMA_BASE_URL.rstrip("/") + "/v1"
            api_key, self.model = "ollama", settings.OLLAMA_MODEL
        else:
            raise LLMError(f"LLM_PROVIDER inválido: '{provider}'. Use nvidia, huggingface ou ollama.")

        self.client = OpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=settings.LLM_TIMEOUT,
            max_retries=settings.LLM_MAX_RETRIES,
        )

    def _kwargs(self, messages: List[Message], temperature: float, max_tokens: int, stream: bool) -> dict:
        kwargs = {
            "model": self.model,
            "messages": normalizar_mensagens(messages),
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }
        if self.extra_body:
            kwargs["extra_body"] = self.extra_body
        return kwargs

    @staticmethod
    def _clean(text: Optional[str]) -> str:
        return _THINK_RE.sub("", text or "").strip()

    def _as_llm_error(self, error: Exception) -> LLMError:
        if isinstance(error, APITimeoutError):
            return LLMError(
                f"Tempo limite excedido ao chamar o LLM ({self.provider}/{self.model}). "
                "Aumente LLM_TIMEOUT ou tente novamente.",
                http_status=504,
            )
        if isinstance(error, APIConnectionError):
            return LLMError(
                f"Não foi possível conectar ao LLM ({self.provider}/{self.model}): {error}",
                http_status=502,
            )
        if isinstance(error, APIStatusError):
            status_code = error.status_code
            dica = _DICAS.get(status_code, "verifique a disponibilidade do provedor")
            corpo = _corpo_do_erro(error)
            detalhe = f" Resposta do provedor: {corpo}" if corpo else ""
            return LLMError(
                f"Falha ao chamar o LLM ({self.provider}/{self.model}), HTTP {status_code}: "
                f"{dica}.{detalhe}",
                status_code=status_code,
            )
        return LLMError(f"Falha ao chamar o LLM ({self.provider}/{self.model}): {error}")

    def _criar(self, kwargs: dict):
        try:
            return self.client.chat.completions.create(**kwargs)
        except BadRequestError as error:
            corpo = _corpo_do_erro(error).lower()
            menciona_extra_body = "extra_body" in corpo or "chat_template_kwargs" in corpo
            if not self.extra_body or not menciona_extra_body:
                raise

            log.warning(
                "Provedor rejeitou extra_body; repetindo sem ele: %s",
                _corpo_do_erro(error) or "sem corpo",
            )
            retry_kwargs = {key: value for key, value in kwargs.items() if key != "extra_body"}
            response = self.client.chat.completions.create(**retry_kwargs)
            self.extra_body = None
            return response

    def complete(self, messages: List[Message], temperature: float = 0.1, max_tokens: int = 4096) -> str:
        """Resposta completa (usada na extração estruturada)."""
        try:
            response = self._criar(self._kwargs(messages, temperature, max_tokens, False))
        except Exception as error:
            llm_error = self._as_llm_error(error)
            log.warning("LLM request failed: provider=%s model=%s status=%s", self.provider, self.model, llm_error.status_code)
            raise llm_error from error
        choice = response.choices[0]
        texto = self._clean(choice.message.content)
        if not texto:
            motivo = (
                "o modelo terminou os tokens antes de responder; aumente max_tokens ou desative o thinking"
                if choice.finish_reason == "length"
                else f"resposta vazia (finish_reason={choice.finish_reason})"
            )
            raise LLMError(f"Falha ao chamar o LLM ({self.provider}/{self.model}): {motivo}.")
        return texto

    def complete_with_tools(self, messages: List[dict], tools: List[dict]):
        """Executa uma resposta compatível com chamadas de ferramentas OpenAI."""
        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": 2048,
            "stream": False,
            "tools": tools,
            "tool_choice": "auto",
        }
        if self.extra_body:
            kwargs["extra_body"] = self.extra_body
        try:
            return self._criar(kwargs)
        except Exception as error:
            llm_error = self._as_llm_error(error)
            log.warning(
                "LLM tool request failed: provider=%s model=%s status=%s",
                self.provider,
                self.model,
                llm_error.status_code,
            )
            raise llm_error from error

    def stream(self, messages: List[Message], temperature: float = 0.1, max_tokens: int = 2048) -> Iterator[str]:
        """Streaming token a token (usado no chat). Ignora o 'reasoning_content'."""
        try:
            stream = self._criar(self._kwargs(messages, temperature, max_tokens, True))
            for chunk in stream:
                if not chunk.choices:
                    continue
                piece = chunk.choices[0].delta.content
                if piece:
                    yield piece
        except Exception as error:
            llm_error = self._as_llm_error(error)
            log.warning("LLM stream failed: provider=%s model=%s status=%s", self.provider, self.model, llm_error.status_code)
            raise llm_error from error

    def describe(self) -> str:
        return f"{self.provider} · {self.model}"

    def chat(self, prompt: str, temperature: float = 0.1, max_tokens: int = 4096) -> str:
        """Atalho para receber uma string simples e retornar texto limpo."""
        return self.complete(
            [{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
