# 🤖 Agente de IA para Gestão de Tráfego Meta Ads

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![Meta API](https://img.shields.io/badge/Meta-Marketing%20API%20v19-0668E1?logo=meta&logoColor=white)
![Gemini](https://img.shields.io/badge/Google-Gemini%20Multimodal-8E75B2?logo=google&logoColor=white)
![Telegram](https://img.shields.io/badge/Interface-Telegram%20Bot-26A5E4?logo=telegram&logoColor=white)
![Streamlit](https://img.shields.io/badge/Painel-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Docker](https://img.shields.io/badge/Deploy-Docker%20Compose-2496ED?logo=docker&logoColor=white)

> **Copiloto Multi-Contas de Tráfego Pago com Arquitetura *Human-in-the-Loop*** — une travas financeiras determinísticas, visão computacional para imagens/vídeos e aprovação interativa via Telegram antes de qualquer gasto real.

---

## 🎯 O Problema & A Solução

Dar autonomia cega para um script de IA gerenciar contas do **Meta Ads** envolve riscos reais: estouro de orçamento mensal por bugs, reinício constante da fase de aprendizado e bloqueios por violação de políticas publicitárias.

Este projeto resolve esse dilema separando **Decisão Determinística (0 tokens)**, **Inteligência Estratégica (IA)** e **Execução Supervisionada**:

```mermaid
flowchart LR
    A["Painel Web Streamlit<br/>(Multi-Tenant + Catálogo IA)"] --> B["Camada 1: Triagem Python<br/>(Orçamento Global & Aprendizado)"]
    B -->|Saudável ou < 3 dias| C["AGUARDAR / MANTER<br/>(0 tokens gastos)"]
    B -->|Sinal Real Detectado| D["Camada 2: Estrategista IA<br/>(Playbook + Catálogo + Memória)"]
    D --> E["Bot Telegram Interativo<br/>Aprovar / Ajustar / Trocar"]
    E -->|1º Clique: Aprovar| F["Meta Ads: PAUSED<br/>(Gasto Zero)"]
    F -->|2º Clique: Ativar| G["Hard Stop Global -> ACTIVE"]
```

---

## ✨ Diferenciais de Engenharia (v1 MVP)

- **🏢 Arquitetura Multi-Tenant Isolada:** Cada cliente possui pasta própria em `accounts/<cliente>/` (`config.json`, `persona.md`, `memory.json`, `assets/`, `assets_catalog.json`, `reports/`, `state.json`). Dados reais e `.env` são blindados pelo `.gitignore` e `.dockerignore`.
- **🛡️ Trava Orçamentária Global Consolidada (`act_...`):** Calcula em tempo real o gasto realizado no mês + comprometido ativo das campanhas CBO e conjuntos ABO (sem dupla contagem), bloqueando via *Hard Stop* qualquer criação ou ativação que projete ultrapassar o teto mensal.
- **🧠 Decisão Estratégica em 2 Camadas (`AdAuditor`):**
  - **Camada 1 (0 tokens):** detecta conta virgem (`COLD_START`), adequação de verba (`ADEQUAR_ORCAMENTO`), trava explícita de **`AGUARDAR`** (janela de estabilização de 48h–72h e massa crítica de 1.000 impressões), tratamento correto de `LEARNING_LIMITED` e Stop-Loss por anúncio individual.
  - **Camada 2 (Estrategista IA):** acionada apenas quando há sinal real, cruzando o Playbook oficial (Andromeda/ODAX), catálogo de criativos e Top 10 da memória rankeada.
- **🎬 Imagens e Vídeos com Economia de Tokens (`video_utils.py` + `assets_catalog.json`):**
  - Para vídeos (`.mp4`/`.mov`), extrai obrigatoriamente o **1º frame** (capa oficial na Meta e preview no Telegram) + 2 frames ao longo do vídeo.
  - Cada mídia é analisada **uma única vez** na catalogação pelo painel; na hora de sugerir anúncios no Telegram, o agente escolhe o melhor criativo pelo catálogo textual e oferece **`[🔀 Trocar Criativo]`** e **`[✏️ Ajustar]`**.
- **📲 Publicação Segura em 2 Etapas (`MetaPublisher`):** Primeiro cria campanha/conjunto/anúncio em status **`PAUSED`** (gasto R$ 0,00) e libera um segundo botão **`[🚀 Ativar Anúncio Agora]`**.
- **🔄 Auto-Atualização Inteligente (`ModelManager` + `PlaybookUpdater`):** Descoberta automática de modelos ativos no Gemini (`gemini-4-hydrogen` + fallback `flash-lite`), log de tokens e lembrete a cada **90 dias** para pesquisar novidades de Meta Ads via Google Search Grounding com aprovação humana.
- **🖥️ Painel 100% Sem Código (`app.py`):** Funciona localmente (`INICIAR_PAINEL.bat`) ou na VPS via túnel SSH seguro (`127.0.0.1:8501`), com upload múltiplo, Persona estruturada em 10 campos revisável por IA e autodetecção de ativos (`ColdStart`).

---

## 📁 Estrutura do Projeto

```text
Agente de IA MetaADS/
├── Dockerfile & docker-compose.yml  # Containerização completa (Bot 24/7 + Painel Web)
├── INICIAR_PAINEL.bat               # Atalho 1-clique para Windows
├── app.py                           # Painel Web completo (Streamlit, PC & VPS)
├── main.py                          # Orquestrador diário (Central + lembrete 90 dias)
├── config/
│   └── models.json                  # Cadeia de modelos Gemini e limites de saída
├── core/
│   ├── meta_client.py               # Leitura Meta API (conta, anúncios, frequency, erro 190)
│   ├── rules_engine.py              # Travas rígidas (teto consolidado e fase de aprendizado)
│   ├── model_manager.py             # Descoberta de modelos, retries e auditoria de tokens
│   ├── memory_manager.py            # Memória rankeada por nota de importância (Top 10)
│   ├── asset_manager.py             # Scanner, remoção limpa e catálogo de criativos
│   ├── video_utils.py               # Extração do 1º frame (capa) + 2 frames para IA
│   ├── agency_hub.py                # Consolidado multi-cliente para o Telegram
│   ├── telegram_notifier.py         # Envio de relatórios e alertas
│   ├── telegram_interactive_bot.py  # Bot polling (aprovar/ajustar/trocar/pausar/ativar)
│   └── skills/
│       ├── ad_auditor.py            # Auditor estratégico em 2 camadas
│       ├── cold_start.py            # Autodetecção de ativos da conta Meta
│       ├── compliance_guard.py      # Validador de políticas globais da Meta
│       ├── copy_refiner.py          # Catalogação, seleção autônoma, Persona e feedback
│       ├── meta_publisher.py        # Upload imagem/vídeo e publicação em 2 etapas
│       ├── playbook_updater.py      # Pesquisa trimestral de diretrizes via Gemini Search
│       ├── monthly_report.py        # Relatório mensal simplificado
│       └── audience_manager.py      # Base preparatória de públicos (expansão na v2)
├── accounts/
│   └── cliente_modelo/              # Template público (padrão R$ 200/mês | CPA R$ 10)
├── deploy/                          # Templates nativos systemd e crontab
└── docs/
    ├── architecture_decision.md     # Decisões técnicas e backlog v2
    ├── playbook_meta.md             # Diretrizes atuais (Andromeda, Advantage+, ODAX)
    └── vps_deploy_and_qa.md         # Guia completo de instalação na VPS + Checklist QA
```

---

## 🚀 Quick Start

### 1. Na VPS Linux com Docker (Recomendado)
Siga o passo a passo detalhado (incluindo obtenção das 4 chaves e roteiro completo de QA) em **[docs/vps_deploy_and_qa.md](docs/vps_deploy_and_qa.md)**:
```bash
git clone https://github.com/cassiodels/agente-meta-ads-autonomo.git
cd agente-meta-ads-autonomo
cp .env.example .env   # preencha suas 4 chaves
docker compose up -d --build
```
Acesse o painel com segurança pelo túnel SSH no seu PC:
```bash
ssh -L 8501:localhost:8501 usuario@IP_DA_SUA_VPS
# Abra http://localhost:8501
```

### 2. Localmente no Windows
```bash
pip install -r requirements.txt
copy .env.example .env
```
Dê dois cliques em **`INICIAR_PAINEL.bat`** para abrir o painel e execute `python -m core.telegram_interactive_bot` para ligar o bot do Telegram.

---

## 🗺️ Roadmap

- **v1 (MVP Concluído):** Multi-tenant isolado, trava global consolidada de orçamento, decisão em 2 camadas (`AGUARDAR` / `COLD_START` / `ADEQUAR_ORCAMENTO` / Stop-Loss), suporte a imagem e vídeo (1º frame como capa), catálogo pré-analisado, memória rankeada, publicação `PAUSED → ACTIVE`, painel sem código, relatório mensal e deploy Docker.
- **v2 (Planejado):**
  - **Gestão Avançada de Públicos:** Remarketing de engajamento (30d/90d), Lookalike 1%–2%, segmentação por Cidade/Raio (km) e interesses via Meta API.
  - **Nota de Otimização / Saúde da Conta (Score 0–100):** Termômetro visual de performance.
  - **Automação de Direct & Comentários** e **Análise de Conteúdo Orgânico** no Instagram.
