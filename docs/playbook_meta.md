# 📘 Playbook de Estratégias Meta Ads (Andromeda, Advantage+ & ODAX)

> **Base de Diretrizes Oficiais do Agente Estrategista**  
> *Última atualização: 2026-11-28 | Ciclo de revisão: a cada 90 dias*

---

## 1. ⏳ Quando `AGUARDAR` (Regra Absoluta contra Ansiedade)
1. **Janela de Estabilização (48h–72h):** Edições significativas (trocar criativo, adicionar anúncio, alterar público ou variar orçamento > 20%) reiniciam o aprendizado. Se houve alteração relevante há menos de `min_learning_phase_days` (padrão 3 dias) ou o conjunto está em `LEARNING`, a decisão obrigatória é **`AGUARDAR`**.
2. **Massa Crítica Estatística:** Nunca reagir a ruído de poucas impressões. Só avaliar Stop-Loss após pelo menos **1.000 impressões** ou **2x o CPA alvo** investidos no anúncio.
3. **`LEARNING_LIMITED` (Aprendizado Limitado):** Em verbas enxutas (ex.: R$ 200/mês), é normal a Meta exibir *Learning Limited* por não atingir ~50 eventos em 7 dias. **Isso não é punição nem defeito.** Se o CPA estiver saudável, manter rodando normalmente sem mexer.

---

## 2. 🔥 Fadiga Criativa (Motor Andromeda) & Stop-Loss
Na entrega atual da Meta, a fadiga segue a ordem: `Queda de CTR / retenção 3s` → `CPM sobe` → `Conversão cai` → `CPA dispara`.
- **Frequência < 2.5:** Saudável (`MANTER`).
- **Frequência 2.5 a 3.4:** Zona de atenção — monitorar queda de CTR (>= 25% semana contra semana).
- **Frequência >= 3.5 + CPA acima do limite (ou CTR em queda):** Fadiga confirmada (`SOLICITAR_NOVO_CRIATIVO` do catálogo ou `BRIEFING_NOVO_CRIATIVO`).
- **Stop-Loss por Anúncio Individual:** Pausar anúncio apenas após massa crítica (`gasto >= 2x CPA alvo` com 0 conversões e `>= 1.000 impressões`, ou `CPA > 1.5x` do limite após `>= 2x CPA` gasto).
- **Escala Segura:** Sugerir aumento gradual de **15% a 20%** a cada poucos dias (sempre mediante confirmação do usuário no Painel Web).

---

## 3. 🏗️ Conta Existente vs. Conta Virgem (`COLD_START`)
- **Consolidação (Verbas Enxutas):** Concentrar em **1 campanha por objetivo** e **1 conjunto amplo (Advantage+ Audience)** com **2 a 3 criativos distintos** (ex.: vídeo vertical 9:16 + imagem estática). A diversidade criativa atua como segmentação no algoritmo Andromeda.
- **Conta Existente:** Primeiro adequar o orçamento consolidado da conta ao teto mensal (`ADEQUAR_ORCAMENTO` se a projeção estourar) e pausar anúncios perdedores antes de propor novos criativos.
- **Conta Virgem (`COLD_START`):** Se não houver campanhas, criar 1 campanha + 1 conjunto amplo inicial **`PAUSED`** respeitando o teto e usar os primeiros criativos da pasta `assets/`. Se não houver criativos, enviar briefing simples para o usuário produzir.

---

## 4. 🎯 Métricas por Objetivo (ODAX)
| Objetivo na Meta | Métrica Principal | Regra de Julgamento |
| :--- | :--- | :--- |
| **`OUTCOME_LEADS`** | CPL (Custo por Cadastro) | Prioridade para Grupos VIP/Serviços; usar formulário nativo se não houver site. |
| **`OUTCOME_SALES`** | CPA de Compra / ROAS | Avaliar custo por conversão dentro da margem; se volume for baixo, subir evento temporário. |
| **`OUTCOME_ENGAGEMENT`** | Custo por Conversa / CTR | Ideal para WhatsApp direto ou automação de Direct. |
| **`OUTCOME_TRAFFIC`** | CPC / CTR (> 1.7%) | Alerta caso o negócio busque conversões reais (evitar cliques ociosos). |

---

## 5. 💡 Briefing Simples Quando Nenhum Criativo Atende
Se o catálogo não possuir criativo aderente à estratégia atual, **nunca forçar um anúncio inadequado**. Entregar ao usuário um roteiro direto com:
1. **Formato recomendado** (ex.: vídeo 9:16 de 15s ou imagem 1:1/4:5).
2. **Gancho dos primeiros 3 segundos** (frase ou cena para parar o scroll).
3. **O que mostrar na tela + texto curto na imagem/vídeo**.
