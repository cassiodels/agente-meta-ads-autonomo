"""
Skill: PlaybookUpdater (Atualização Trimestral das Diretrizes via Gemini Search Grounding).
A cada 90 dias (ou sob demanda no Painel Web), pesquisa novidades atuais de Meta Ads
na internet e gera um rascunho de atualização para aprovação humana antes de substituir o playbook oficial.
"""
import json
from datetime import datetime, date
from pathlib import Path
from typing import Any, Dict, Tuple

from google import genai
from google.genai import types

from core.model_manager import ModelManager, AIUnavailableError

BASE_DIR = Path(__file__).resolve().parent.parent.parent
PLAYBOOK_PATH = BASE_DIR / "docs" / "playbook_meta.md"
DRAFT_PATH = BASE_DIR / "docs" / ".playbook_draft.md"
META_FILE = BASE_DIR / "config" / ".playbook_meta.json"
DEFAULT_INITIAL_DATE = "2026-11-28"


def _load_meta() -> Dict[str, Any]:
    if META_FILE.exists():
        try:
            return json.loads(META_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"last_updated": DEFAULT_INITIAL_DATE}


def _save_meta(data: Dict[str, Any]) -> None:
    META_FILE.parent.mkdir(parents=True, exist_ok=True)
    META_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def get_playbook_status() -> Dict[str, Any]:
    meta = _load_meta()
    last_str = meta.get("last_updated", DEFAULT_INITIAL_DATE)
    try:
        last_dt = date.fromisoformat(last_str)
    except Exception:
        last_dt = date.fromisoformat(DEFAULT_INITIAL_DATE)
    days_elapsed = max(0, (date.today() - last_dt).days)
    return {
        "last_updated": last_dt.isoformat(),
        "days_elapsed": days_elapsed,
        "has_draft": DRAFT_PATH.exists(),
    }


def needs_quarterly_update(days: int = 90) -> Tuple[bool, int]:
    """Retorna (precisa_atualizar, dias_desde_ultima_atualizacao) com 0 tokens."""
    st = get_playbook_status()
    return st["days_elapsed"] >= days, st["days_elapsed"]


def fetch_playbook_update_proposal(api_key: str, current_playbook: str = "") -> Dict[str, Any]:
    """
    Pesquisa na internet via Gemini Google Search Grounding por mudanças recentes na Meta Ads
    (Andromeda, Advantage+, fase de aprendizado, políticas, Graph API) e salva rascunho para revisão.
    """
    if not api_key:
        raise AIUnavailableError("GEMINI_API_KEY não configurada.")

    if not current_playbook and PLAYBOOK_PATH.exists():
        current_playbook = PLAYBOOK_PATH.read_text(encoding="utf-8")

    mm = ModelManager(api_key)
    client = genai.Client(api_key=api_key)
    today_str = date.today().isoformat()

    prompt = f"""
Hoje é {today_str}. Pesquise na internet por atualizações recentes e melhores práticas oficiais atuais de Meta Ads
(algoritmo Andromeda, Advantage+, fase de aprendizado, limites de frequência/fadiga criativa, políticas publicitárias e versões da Marketing API).

Compare com o Playbook atual abaixo e proponha uma versão atualizada em Markdown mantendo a mesma estrutura clara e prática.
Se não houver mudanças drásticas, preserve as boas regras atuais e atualize apenas a data e eventuais novidades confirmadas.

PLAYBOOK ATUAL:
{current_playbook[:3500]}

Responda em JSON estrito:
{{
  "changes_summary": "Resumo objetivo do que foi encontrado na busca e do que mudou (ou 'Nenhuma mudança crítica encontrada')",
  "proposed_markdown": "# 📘 Playbook de Estratégias Meta Ads... (conteúdo completo atualizado com data {today_str})"
}}
"""

    last_err = None
    for model_name in mm.chain():
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    tools=[types.Tool(google_search=types.GoogleSearch())],
                    response_mime_type="application/json",
                    max_output_tokens=2500,
                ),
            )
            data = json.loads(resp.text)
            if isinstance(data, list) and data and isinstance(data[0], dict):
                data = data[0]
            proposed_md = (data.get("proposed_markdown") or "").strip()
            if proposed_md:
                DRAFT_PATH.write_text(proposed_md, encoding="utf-8")
                return {
                    "model_used": model_name,
                    "changes_summary": data.get("changes_summary", "Proposta gerada."),
                    "proposed_markdown": proposed_md,
                }
        except Exception as e:
            last_err = e
            continue

    raise AIUnavailableError(f"Não foi possível consultar atualizações via Gemini Search: {str(last_err)[:180]}")


def load_playbook_draft() -> str:
    if DRAFT_PATH.exists():
        return DRAFT_PATH.read_text(encoding="utf-8")
    return ""


def approve_playbook_draft(edited_markdown: str = "") -> bool:
    """Aprova e grava o novo Playbook oficial em docs/playbook_meta.md e zera o contador de 90 dias."""
    content = edited_markdown.strip() if edited_markdown.strip() else load_playbook_draft().strip()
    if not content:
        return False
    PLAYBOOK_PATH.write_text(content + "\n", encoding="utf-8")
    if DRAFT_PATH.exists():
        DRAFT_PATH.unlink(missing_ok=True)
    _save_meta({"last_updated": date.today().isoformat(), "approved_at": datetime.now().isoformat()})
    return True
