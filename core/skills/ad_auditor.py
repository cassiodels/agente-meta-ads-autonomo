"""
Skill 1: AdAuditor — Arquitetura Estratégica em 2 Camadas.
- Camada 1 (Triagem Determinística, 0 tokens):
  1. COLD_START (conta virgem: plano inicial PAUSED com criativos ou roteiro simples do 1º criativo).
  2. ADEQUAR_ORCAMENTO (conta existente acima do teto consolidado: identifica conjunto ativo para pausar).
  3. AGUARDAR (janela de aprendizado 48-72h / status LEARNING / falta de massa crítica estatística; ignora LEARNING_LIMITED se CPA saudável).
  4. Sinais por objetivo ODAX + Stop-Loss com massa crítica + Fadiga Andromeda (freq 2.5 / 3.5).
  5. SUGERIR_ORCAMENTO ou MANTER (0 tokens).
- Camada 2 (Estrategista de IA via ModelManager):
  Acionada apenas quando há sinal real na Camada 1 e use_ai_council=True + api_key.
  Lê docs/playbook_meta.md, métricas por anúncio, catálogo de criativos e memória rankeada.
"""
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.model_manager import ModelManager, AIUnavailableError

BASE_DIR = Path(__file__).resolve().parent.parent.parent
PLAYBOOK_PATH = BASE_DIR / "docs" / "playbook_meta.md"


def _extract_conversions(insight_row: Dict[str, Any]) -> int:
    total = 0
    for act in insight_row.get("actions", []):
        if act.get("action_type") in ("purchase", "lead", "contact", "onsite_conversion.lead_grouped"):
            total += int(float(act.get("value", 0)))
    return total


class AdAuditor:
    def __init__(self, config: Dict[str, Any], memory: Dict[str, Any], folder_name: str = ""):
        self.config = config
        self.memory = memory
        self.folder_name = folder_name
        self.account_name = config.get("account_name", folder_name or "Cliente")
        self.guardrails = config.get("guardrails", {})
        self.max_cpa = float(self.guardrails.get("max_acceptable_cpa_brl", 10.0))
        self.min_learning_days = int(self.guardrails.get("min_learning_phase_days", 3))
        self.objective = (config.get("campaign_defaults") or {}).get("objective", "OUTCOME_LEADS")

    def _check_learning_lock(self, adsets: Optional[List[Dict[str, Any]]], current_cpa: float, conversions: int) -> Optional[Dict[str, Any]]:
        """Verifica se algum conjunto ativo está em LEARNING ou editado recentemente (< min_learning_days).
        LEARNING_LIMITED NÃO trava se o CPA estiver saudável (<= max_cpa)."""
        for adset in adsets or []:
            is_active = adset.get("effective_status") == "ACTIVE" or adset.get("status") == "ACTIVE"
            if not is_active:
                continue
            name = adset.get("name", adset.get("id", "Conjunto"))
            learning_status = (adset.get("learning_stage_info") or {}).get("status", "")

            if learning_status == "LEARNING_LIMITED":
                # Não é erro nem punição em verbas pequenas se CPA está saudável
                if conversions > 0 and current_cpa <= self.max_cpa:
                    continue

            if learning_status == "LEARNING":
                return {
                    "action": "AGUARDAR",
                    "reason": (
                        f"Conjunto '{name}' está em fase de aprendizado (LEARNING) na Meta. "
                        "Nenhuma alteração recomendada hoje para não reiniciar o algoritmo."
                    ),
                    "briefing": None,
                }

            updated_str = adset.get("updated_time")
            if updated_str:
                try:
                    dt_clean = updated_str.replace("+0000", "+00:00")
                    updated_dt = datetime.fromisoformat(dt_clean)
                    days_since = (datetime.now(timezone.utc) - updated_dt).total_seconds() / 86400.0
                    if days_since < self.min_learning_days:
                        hours_left = max(1, int(round((self.min_learning_days - days_since) * 24)))
                        return {
                            "action": "AGUARDAR",
                            "reason": (
                                f"Conjunto '{name}' foi editado há {days_since:.1f} dia(s). "
                                f"Regra de estabilização exige {self.min_learning_days} dias — aguardar ~{hours_left}h antes de otimizar."
                            ),
                            "briefing": None,
                        }
                except Exception:
                    pass
        return None

    def _find_adset_to_pause_for_budget(self, adsets: Optional[List[Dict[str, Any]]]) -> Optional[Dict[str, Any]]:
        active_adsets = [
            a for a in (adsets or [])
            if a.get("effective_status") == "ACTIVE" or a.get("status") == "ACTIVE"
        ]
        if not active_adsets:
            return None
        # Prioriza pausar o conjunto ativo com maior orçamento diário para aliviar rapidamente a projeção
        return max(active_adsets, key=lambda a: float(a.get("daily_budget") or 0.0))

    def _default_creative_briefing(self, folder: str, context_reason: str) -> str:
        upload_hint = f"pelo Painel Web (aba Visão Geral & Criativos) ou em `accounts/{folder}/assets/`" if folder else "pelo Painel Web"
        return (
            f"💡 *BRIEFING SIMPLES DE NOVO CRIATIVO — {self.account_name}*\n"
            f"• *Por que criar:* {context_reason}\n"
            f"• *Formato recomendado:* Vídeo vertical 9:16 (15s–20s) ou imagem quadrada 1:1 com alto contraste.\n"
            f"• *Gancho nos primeiros 3s:* Abra com uma pergunta ou dor direta do seu público (e use o 1º frame como capa legível).\n"
            f"• *O que mostrar + texto na tela:* Demonstre o benefício/oferta principal na prática com frase curta de destaque e chamada para ação.\n"
            f"👉 Envie o arquivo {upload_hint}."
        )

    def _run_strategic_council(
        self,
        signal_verdict: Dict[str, Any],
        insights_7d: Dict[str, Any],
        ad_insights: Optional[List[Dict[str, Any]]],
        budget_status: Optional[Dict[str, Any]],
        catalog_entries: Optional[Dict[str, Any]],
        persona_text: str,
        api_key: str,
        folder: str,
    ) -> Dict[str, Any]:
        """Camada 2: Estrategista de IA acionado apenas quando há sinal real na Camada 1."""
        playbook = PLAYBOOK_PATH.read_text(encoding="utf-8")[:2600] if PLAYBOOK_PATH.exists() else ""
        top_insights = [
            i.get("text", "") for i in sorted(
                self.memory.get("insights_rankeados", []),
                key=lambda x: x.get("score", 5),
                reverse=True,
            )[:8]
        ]

        compact_ads = [
            {
                "ad_id": row.get("ad_id"),
                "ad_name": row.get("ad_name"),
                "spend": row.get("spend"),
                "impressions": row.get("impressions"),
                "ctr": row.get("ctr"),
                "frequency": row.get("frequency"),
                "conversions": _extract_conversions(row),
            }
            for row in (ad_insights or [])[:10]
        ]
        compact_catalog = {
            k: {"theme": v.get("theme"), "best_for": v.get("best_for"), "media_type": v.get("media_type")}
            for k, v in (catalog_entries or {}).items()
        }

        prompt = f"""
Você é um Gestor Sênior de Tráfego Pago Meta Ads.
A Camada 1 detectou um sinal que merece análise estratégica. Avalie o dossiê abaixo seguindo o Playbook oficial e recomende a melhor ação (ou AGUARDAR se ainda for cedo para mexer).

SINAL DETECTADO PELA TRIAGEM:
{signal_verdict}

OBJETIVO DO CLIENTE (ODAX): {self.objective} | CPA MÁXIMO ALVO: R$ {self.max_cpa:.2f}
ORÇAMENTO CONSOLIDADO: {budget_status}
MÉTRICAS DA CONTA (7d): {insights_7d}
ANÚNCIOS (7d): {compact_ads}
CATÁLOGO DE CRIATIVOS DISPONÍVEIS: {compact_catalog}
PERSONA (RESUMO): {persona_text[:900]}
MEMÓRIA (TOP APRENDIZADOS): {top_insights}

PLAYBOOK OFICIAL:
{playbook}

Responda em JSON estrito escolhendo UMA action entre:
["AGUARDAR", "MANTER", "PAUSAR_ANUNCIO", "ADEQUAR_ORCAMENTO", "SOLICITAR_NOVO_CRIATIVO", "BRIEFING_NOVO_CRIATIVO", "AJUSTAR_COPY", "SUGERIR_ORCAMENTO"]
{{
  "action": "...",
  "reason": "Explicação objetiva em português (2-3 frases) citando números reais e o porquê da escolha",
  "briefing": "Se nenhum criativo do catálogo servir ou action for BRIEFING_NOVO_CRIATIVO, escreva roteiro simples (formato, gancho 3s, o que mostrar, texto na tela); senão null"
}}
"""
        try:
            res = ModelManager(api_key).generate_json(prompt)
            action = res.get("action") or signal_verdict["action"]
            merged = dict(signal_verdict)
            merged["action"] = action
            if res.get("reason"):
                merged["reason"] = res["reason"]
            if res.get("briefing"):
                merged["briefing"] = res["briefing"]
            elif action == "BRIEFING_NOVO_CRIATIVO" and not merged.get("briefing"):
                merged["briefing"] = self._default_creative_briefing(folder, merged["reason"])
            merged["decided_by"] = "Camada 2 (Estrategista IA)"
            return merged
        except AIUnavailableError:
            signal_verdict["decided_by"] = "Camada 1 (Fallback Determinístico)"
            return signal_verdict

    def evaluate_account_strategy(
        self,
        insights_7d: Dict[str, Any],
        campaigns: List[Dict[str, Any]],
        available_assets: List[Path],
        ad_insights: Optional[List[Dict[str, Any]]] = None,
        active_ads: Optional[List[Dict[str, Any]]] = None,
        adsets: Optional[List[Dict[str, Any]]] = None,
        budget_status: Optional[Dict[str, Any]] = None,
        catalog_entries: Optional[Dict[str, Any]] = None,
        folder_name: str = "",
        persona_text: str = "",
        api_key: str = "",
        use_ai_council: bool = False,
    ) -> Dict[str, Any]:
        folder = folder_name or self.folder_name

        # 1. Conta Virgem (COLD_START)
        if not campaigns:
            if available_assets:
                return {
                    "action": "COLD_START",
                    "reason": (
                        f"Conta virgem sem campanhas. Já existem {len(available_assets)} criativo(s) prontos na pasta: "
                        "crie a campanha e conjunto iniciais PAUSADOS respeitando o teto e suba os 1–2 primeiros anúncios para teste."
                    ),
                    "briefing": None,
                    "decided_by": "Camada 1 (Cold Start)",
                }
            return {
                "action": "COLD_START",
                "reason": "Conta virgem sem campanhas e sem criativos na pasta assets.",
                "briefing": self._default_creative_briefing(folder, "Primeira campanha da conta ainda sem criativos."),
                "decided_by": "Camada 1 (Cold Start)",
            }

        # 2. Adequação de orçamento em conta existente acima do teto consolidado
        if budget_status and budget_status.get("status") in ("EXCEEDED", "PROJECTED_EXCEEDED"):
            candidate_adset = self._find_adset_to_pause_for_budget(adsets)
            if candidate_adset:
                daily_v = float(candidate_adset.get("daily_budget") or 0.0) / 100.0
                return {
                    "action": "ADEQUAR_ORCAMENTO",
                    "target_object_id": candidate_adset.get("id"),
                    "target_object_name": candidate_adset.get("name", candidate_adset.get("id")),
                    "reason": (
                        f"{budget_status.get('alert')} "
                        f"Sugerido pausar o conjunto '{candidate_adset.get('name')}' (R$ {daily_v:.2f}/dia) "
                        "para adequar a conta ao teto mensal."
                    ),
                    "briefing": None,
                    "decided_by": "Camada 1 (Hard Guardrail)",
                }

        spend_7d = float(insights_7d.get("spend", 0.0))
        impressions = int(float(insights_7d.get("impressions", 0) or 0))
        ctr = float(insights_7d.get("ctr", 0.0))
        frequency = float(insights_7d.get("frequency", 1.0))
        conversions = _extract_conversions(insights_7d)
        current_cpa = (spend_7d / conversions) if conversions > 0 else 0.0

        # 3. Trava de Aprendizado & Massa Crítica Estatística -> AGUARDAR (0 tokens)
        learning_lock = self._check_learning_lock(adsets, current_cpa, conversions)
        if learning_lock:
            learning_lock["decided_by"] = "Camada 1 (Aprendizado)"
            return learning_lock

        has_active_campaign = any(
            c.get("effective_status") == "ACTIVE" or c.get("status") == "ACTIVE" for c in campaigns
        )
        if has_active_campaign and impressions < 1000 and spend_7d < (self.max_cpa * 1.5) and conversions == 0:
            return {
                "action": "AGUARDAR",
                "reason": (
                    f"Massa crítica insuficiente ({impressions} impressões e R$ {spend_7d:.2f} gastos em 7d). "
                    "Aguardar atingir pelo menos 1.000 impressões ou 1,5x o CPA alvo antes de otimizar."
                ),
                "briefing": None,
                "decided_by": "Camada 1 (Massa Crítica)",
            }

        # 4. Sinais de Stop-Loss, Objetivo ODAX e Fadiga Andromeda
        signal_verdict = None
        if ad_insights and self.objective in ("OUTCOME_LEADS", "OUTCOME_SALES"):
            active_ids = None
            if active_ads is not None:
                active_ids = {
                    ad.get("id") for ad in active_ads
                    if ad.get("effective_status") == "ACTIVE" or ad.get("status") == "ACTIVE"
                }
            for ad_row in ad_insights:
                ad_id = ad_row.get("ad_id", "")
                if active_ids is not None and ad_id not in active_ids:
                    continue
                ad_name = ad_row.get("ad_name", ad_id)
                ad_spend = float(ad_row.get("spend", 0.0))
                ad_impr = int(float(ad_row.get("impressions", 0) or 0))
                ad_conv = _extract_conversions(ad_row)

                if ad_conv == 0 and ad_spend >= (self.max_cpa * 2.0) and ad_impr >= 1000:
                    signal_verdict = {
                        "action": "PAUSAR_ANUNCIO",
                        "target_ad_id": ad_id,
                        "target_ad_name": ad_name,
                        "reason": (
                            f"Stop-Loss: '{ad_name}' gastou R$ {ad_spend:.2f} (>= 2x CPA alvo) "
                            f"com {ad_impr} impressões e 0 conversões."
                        ),
                        "briefing": None,
                    }
                    break
                if ad_conv > 0:
                    ad_cpa = ad_spend / ad_conv
                    if ad_cpa > (self.max_cpa * 1.5) and ad_spend >= (self.max_cpa * 2.0):
                        signal_verdict = {
                            "action": "PAUSAR_ANUNCIO",
                            "target_ad_id": ad_id,
                            "target_ad_name": ad_name,
                            "reason": (
                                f"Stop-Loss: '{ad_name}' está com CPA de R$ {ad_cpa:.2f} "
                                f"(> 1,5x do limite R$ {self.max_cpa:.2f}) após R$ {ad_spend:.2f} gastos."
                            ),
                            "briefing": None,
                        }
                        break

        if not signal_verdict and self.objective in ("OUTCOME_TRAFFIC", "OUTCOME_ENGAGEMENT"):
            if impressions >= 1000 and 0 < ctr < 1.2:
                signal_verdict = {
                    "action": "AJUSTAR_COPY",
                    "reason": f"Objetivo {self.objective} com CTR baixo ({ctr:.2f}% em {impressions} impressões). Renovar gancho/copy.",
                    "briefing": None,
                }

        if not signal_verdict and frequency >= 3.5 and (current_cpa > self.max_cpa or (conversions == 0 and spend_7d >= self.max_cpa) or (0 < ctr < 1.5)):
            if available_assets:
                signal_verdict = {
                    "action": "SOLICITAR_NOVO_CRIATIVO",
                    "reason": f"Fadiga criativa (Andromeda): frequência em {frequency:.2f} (>= 3.5). Recomendamos renovar com criativo do catálogo.",
                    "briefing": None,
                }
            else:
                signal_verdict = {
                    "action": "BRIEFING_NOVO_CRIATIVO",
                    "reason": f"Fadiga criativa detectada (Frequência {frequency:.2f}), sem criativos novos disponíveis.",
                    "briefing": self._default_creative_briefing(folder, f"Frequência atingiu {frequency:.2f} e eficiência caiu."),
                }

        if not signal_verdict and 2.5 <= frequency < 3.5 and 0 < ctr < 1.5:
            signal_verdict = {
                "action": "AJUSTAR_COPY",
                "reason": f"Atenção à fadiga: frequência em {frequency:.2f} e CTR em {ctr:.2f}%. Recomendamos variar o gancho/título.",
                "briefing": None,
            }

        # 5. Escala ou Saudável -> MANTER (0 tokens se saudável)
        if not signal_verdict:
            monthly_max = float(self.config.get("budget", {}).get("monthly_max_brl", 200.0))
            if self.objective in ("OUTCOME_LEADS", "OUTCOME_SALES") and 0 < current_cpa < (self.max_cpa * 0.3) and conversions >= 15:
                suggested_increase = round(monthly_max * 1.2, 2) if monthly_max >= 500 else monthly_max + 100.0
                signal_verdict = {
                    "action": "SUGERIR_ORCAMENTO",
                    "reason": (
                        f"🚀 Oportunidade de escala gradual: CPA excelente (R$ {current_cpa:.2f}) com {conversions} conversões. "
                        f"Sugerido elevar teto mensal de R$ {monthly_max:.2f} para R$ {suggested_increase:.2f} pelo Painel Web."
                    ),
                    "briefing": None,
                }
            else:
                return {
                    "action": "MANTER",
                    "reason": f"Campanhas saudáveis (CPA: R$ {current_cpa:.2f} | CTR: {ctr:.2f}% | Freq: {frequency:.2f}). Nenhuma mudança hoje.",
                    "briefing": None,
                    "decided_by": "Camada 1 (0 tokens)",
                }

        # Aciona Camada 2 (Estrategista IA) apenas quando houve sinal real e for solicitado
        if use_ai_council and api_key:
            return self._run_strategic_council(
                signal_verdict=signal_verdict,
                insights_7d=insights_7d,
                ad_insights=ad_insights,
                budget_status=budget_status,
                catalog_entries=catalog_entries,
                persona_text=persona_text,
                api_key=api_key,
                folder=folder,
            )

        signal_verdict["decided_by"] = "Camada 1 (Triagem)"
        return signal_verdict
