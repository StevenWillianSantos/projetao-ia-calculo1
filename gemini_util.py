"""
Acesso centralizado ao Gemini, usado pelo agente neuro-simbólico e pelo agente LLM.

- Tenta o modelo principal e, se falhar, o modelo de reserva.
- Repete a chamada em erros transitórios (503 / UNAVAILABLE).
- Registra qual modelo produziu cada resposta (declaração de uso de LLM).
- Guarda as respostas em cache no disco (cache_llm/respostas.json): o mesmo prompt
  não é enviado duas vezes, o que economiza a cota gratuita e torna os testes reproduzíveis.
"""
import hashlib
import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from google import genai
    GEMINI_AVAILABLE = True
except ImportError:
    genai = None
    GEMINI_AVAILABLE = False

MODELO_PRINCIPAL = "gemini-3.8-flash"
MODELO_RESERVA = "gemini-3.5-flash-lite"
CACHE_PATH = Path(__file__).resolve().parent / "cache_llm" / "respostas.json"


class ClienteGemini:
    def __init__(self, api_key: Optional[str] = None, modelo: str = MODELO_PRINCIPAL,
                 usar_cache: bool = True, max_retries: int = 3, espera_s: float = 3.0,
                 verbose: bool = True):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self.modelos = [modelo] + ([MODELO_RESERVA] if modelo != MODELO_RESERVA else [])
        self.usar_cache = usar_cache
        self.max_retries = max_retries
        self.espera_s = espera_s
        self.verbose = verbose
        self.client = None
        if GEMINI_AVAILABLE and self.api_key and self.api_key != "SUA_CHAVE_AQUI":
            self.client = genai.Client(api_key=self.api_key)
        self._cache: Optional[Dict[str, Any]] = None

    @property
    def motivo_indisponivel(self) -> Optional[str]:
        if self.client:
            return None
        if not GEMINI_AVAILABLE:
            return "Pacote `google-genai` ausente. Instale com `pip install google-genai`"
        return "Chave da API não informada (defina GEMINI_API_KEY ou passe api_key)"

    # ------------------------------------------------------------------ cache
    def _carregar_cache(self) -> Dict[str, Any]:
        if self._cache is None:
            if CACHE_PATH.exists():
                self._cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
            else:
                self._cache = {}
        return self._cache

    def _salvar_cache(self) -> None:
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(self._cache, ensure_ascii=False, indent=1), encoding="utf-8")

    @staticmethod
    def _chave(prompt: str) -> str:
        return hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    def _log(self, msg: str) -> None:
        if self.verbose:
            print(msg)

    # ------------------------------------------------------------------ chamada
    def gerar(self, prompt: str, tarefa: str) -> Dict[str, Any]:
        """
        Retorna {"texto": str | None, "modelo": str | None, "do_cache": bool, "erros": [str]}.
        texto = None quando nenhum modelo respondeu.
        """
        chave = self._chave(prompt)
        if self.usar_cache:
            item = self._carregar_cache().get(chave)
            if item:
                return {"texto": item["texto"], "modelo": item["modelo"], "do_cache": True, "erros": []}

        erros = []
        if not self.client:
            return {"texto": None, "modelo": None, "do_cache": False, "erros": [self.motivo_indisponivel]}

        for modelo in self.modelos:
            for tentativa in range(1, self.max_retries + 1):
                try:
                    resposta = self.client.models.generate_content(model=modelo, contents=prompt)
                    texto = resposta.text
                    if self.usar_cache:
                        self._carregar_cache()[chave] = {
                            "tarefa": tarefa, "modelo": modelo, "texto": texto,
                            "data": datetime.now().isoformat(timespec="seconds"),
                        }
                        self._salvar_cache()
                    return {"texto": texto, "modelo": modelo, "do_cache": False, "erros": erros}
                except Exception as e:
                    msg = str(e)
                    if "503" in msg or "UNAVAILABLE" in msg:
                        erros.append(f"{modelo}: 503 (tentativa {tentativa})")
                        self._log(f"⏳ [{tarefa}] Servidor instável (503) no modelo {modelo}. "
                                  f"Tentativa {tentativa}/{self.max_retries}. Aguardando {self.espera_s:.0f}s...")
                        time.sleep(self.espera_s)
                    else:
                        resumo = msg.split(".")[0][:120]
                        erros.append(f"{modelo}: {resumo}")
                        self._log(f"⚠️ [{tarefa}] Falha no modelo {modelo}: {resumo}")
                        break  # erro não transitório (ex.: 429 cota, 404): tenta o próximo modelo

        return {"texto": None, "modelo": None, "do_cache": False, "erros": erros}
