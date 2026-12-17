<div align="center">

**🌐 Choose Language / Selecione o Idioma / Elija el Idioma**

[![🇺🇸 English](https://img.shields.io/badge/🇺🇸%20English-README.md-005CA5?style=for-the-badge)](README.md)&nbsp;&nbsp;&nbsp;[![🇧🇷 Português](https://img.shields.io/badge/🇧🇷%20Português-README__PT.md-009C3B?style=for-the-badge)](README_PT.md)&nbsp;&nbsp;&nbsp;[![🇪🇸 Español](https://img.shields.io/badge/🇪🇸%20Español-README__ES.md-C60B1E?style=for-the-badge)](README_ES.md)

</div>

---

<div align="center">

[![🇧🇷 Português-Atual](https://img.shields.io/badge/Português-Atual-009C3B?style=for-the-badge)](README_PT.md)&nbsp;&nbsp;&nbsp;[![🇺🇸 English](https://img.shields.io/badge/English-README.md-005CA5?style=for-the-badge)](README.md)&nbsp;&nbsp;&nbsp;[![🇪🇸 Español](https://img.shields.io/badge/Espa%C3%B1ol-README__ES.md-C60B1E?style=for-the-badge)](README_ES.md)

```text
████████████████████████████████████████
██ DATA GOVERNANCE & PRIVACY PLATFORM ██
████████████████████████████████████████
```

**Data Governance & Privacy Platform**

Fluxos locais para inventário, qualidade e operações de privacidade com dados sintéticos.

---

<br/>

> **Um espaço local de operações para uma governança responsável dos dados.**
> Catalogue ativos, revise a qualidade e preserve evidências para decisões humanas.

<br/>

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](#technology-stack) [![SQLite](https://img.shields.io/badge/SQLite-local-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](#data-model) [![Dependencies](https://img.shields.io/badge/runtime_dependencies-0-2E7D32?style=for-the-badge)](#technology-stack) [![Testes](https://img.shields.io/badge/tests-146-6A1B9A?style=for-the-badge)](#automated-tests) [![Connector mode](https://img.shields.io/badge/connectors-simulated-BF360C?style=for-the-badge)](#system-modules) [![API](https://img.shields.io/badge/API-loopback_only-1565C0?style=for-the-badge)](#security)

![Primary package](https://img.shields.io/badge/packages-2-005CA5?style=flat-square) ![Audit files](https://img.shields.io/badge/audit_files-43-6A1B9A?style=flat-square) ![Files meeting 101 lines](https://img.shields.io/badge/files_%E2%89%A5101_lines-37-BF360C?style=flat-square) ![Scale target](https://img.shields.io/badge/scale_target-1001_not_met-C62828?style=flat-square) ![Connectors](https://img.shields.io/badge/simulated_connectors-2-2E7D32?style=flat-square)

</div>

---

## 📑 Índice

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

| Coluna esquerda | Coluna direita |
|---|---|
| **🏗️ Sistema** | **💼 Negócio** |
|---|---|
| [Visão Geral](#visão-geral) · [Arquitetura do Sistema](#arquitetura-do-sistema) · [Stack Tecnológica](#stack-tecnológica) · [Estrutura do Projeto](#estrutura-do-projeto) | [Regras de Negócio](#regras-de-negócio) · [Requisitos Funcionais](#requisitos-funcionais) · [Requisitos Não Funcionais](#requisitos-não-funcionais) |
| **📦 Módulos**<br/>[Módulos do Sistema](#módulos-do-sistema) · [Modelo de Dados](#modelo-de-dados) · [Fluxos do Sistema](#fluxos-do-sistema) | **📐 Projeto**<br/>[Padrões de Projeto Aplicados](#padrões-de-projeto-aplicados) · [Testes Automatizados](#testes-automatizados) · [Métricas & Monitoramento](#métricas-monitoramento) |
|  | **🔐 Segurança & Operação**<br/>[Segurança](#segurança) · [Instalação & Execução](#instalação-execução) · [Limitações Conhecidas](#limitações-conhecidas) |

---

</details>

## 🌟 Visão Geral

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

Este projeto é um ambiente operacional local para catalogar ativos de dados sintéticos, revisar qualidade e acompanhar solicitações de privacidade. A interface de navegador usa uma API HTTP em Python, enquanto o SQLite persiste metadados isolados por organização e evidências de auditoria.
Os conectores simulados aparecem claramente na API e na interface. As amostras incluídas são determinísticas e sintéticas; nenhum sistema de origem, serviço de rede ou pessoa real é acessado. O produto apoia decisões da equipe e não determina conformidade legal automaticamente.
A distribuição contém atualmente dois pacotes Python: `dgpp` é a aplicação integrada principal e `govprivacy` é uma segunda implementação local, com API e interface próprias. Esta documentação e os comandos padrão se concentram em `dgpp`; os testes cobrem ambos os pacotes.

### 🎯 Objetivos do Sistema

| Objetivo | Descrição |
|---|---|
| 🧭 Inventário | Manter metadados de fontes, conjuntos, campos, responsáveis, glossário, linhagem e contratos versionados. |
| 🧪 Qualidade | Executar regras limitadas sobre linhas sintéticas e persistir resultados agregados. |
| 🔏 Privacidade | Registrar solicitações com referências sintéticas, aprovações, consentimentos, avaliações e exceções. |
| 🧰 Controles | Avaliar acesso por papel e classificação, configurar retenção e pré-visualizar mascaramento. |
| 🧾 Evidências | Manter eventos de auditoria somente de acréscimo, resumos de evidências e exportações por organização. |
| 🧱 Isolamento | Vincular pessoas usuárias, registros e eventos de auditoria ao limite de uma organização. |
| 🖥️ Uso local | Oferecer fluxos no navegador em loopback sem instalar dependências de execução. |
| 🧑‍⚖️ Revisão humana | Manter decisões explícitas e vinculadas a uma pessoa revisora autorizada. |

---

</details>

## 🏗️ Arquitetura do Sistema

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

### Diagrama de Módulos

```mermaid
flowchart TB
  subgraph UI["Interface do navegador"]
    Browser["Fluxo HTML\ncliente JavaScript"]
  end
  subgraph HTTP["Limite HTTP"]
    API["dgpp.api\nrotas fixas e limites JSON"]
    Auth["dgpp.security\nsessões bearer locais"]
  end
  subgraph Domain["Camada de serviço"]
    Service["GovernanceService\nvalidação e capacidades"]
    Connectors["SyntheticConnector\nfixtures locais determinísticas"]
  end
  subgraph Persistência["Persistência local"]
    SQLite[("dgpp.storage\nregistros SQLite e cadeia de auditoria")]
  end
  Browser --> API
  API --> Auth
  API --> Service
  Service --> Connectors
  Service --> SQLite
  style UI fill:#1e3a5f,color:#fff
  style HTTP fill:#1a3a1a,color:#fff
  style Domain fill:#3a1a1a,color:#fff
  style Persistência fill:#3a2a1a,color:#fff
```

### Camadas da Arquitetura

```mermaid
flowchart LR
  L1["Formulários do navegador"] --> L2["API HTTP e autenticação"] --> L3["Serviço de governança"] --> L4[("Armazenamento SQLite")]
  style L1 fill:#1565C0,color:#fff
  style L2 fill:#2E7D32,color:#fff
  style L3 fill:#6A1B9A,color:#fff
  style L4 fill:#BF360C,color:#fff
```

Os dois pacotes Python têm interfaces de navegador e serviços separados. `dgpp` é a interface principal documentada; `govprivacy` também permanece no repositório e na suíte de testes.

---

</details>

## 🛠️ Stack Tecnológica

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

<table>
<thead><tr><th>Camada</th><th>Tecnologia</th><th>Versão</th><th>Finalidade</th></tr></thead>
<tbody>
<tr><td rowspan="3">Aplicação</td><td>Python</td><td>3.11+</td><td>Serviço, API HTTP, validação, CLI e testes</td></tr>
<tr><td>Standard library</td><td>Integrado</td><td>Servidor HTTP, JSON, hashes, logs e unittest</td></tr>
<tr><td>Setuptools</td><td>&gt;=70 (build requirement)</td><td>Gerar o wheel e disponibilizar comandos CLI</td></tr>
<tr><td rowspan="2">Persistência</td><td>SQLite via sqlite3</td><td>Módulo incluído no Python</td><td>Registros por organização e eventos de auditoria append-only</td></tr>
<tr><td>SQLite schema</td><td>user_version inicializado pelo código</td><td>Estado local persistente sem servidor de banco</td></tr>
<tr><td rowspan="3">Interface de usuário</td><td>HTML</td><td>HTML5</td><td>Formulários, navegação, fluxo demo e aviso sem JavaScript</td></tr>
<tr><td>CSS</td><td>Folha de estilos simples</td><td>Layout adaptável e retorno de estado visível</td></tr>
<tr><td>JavaScript</td><td>Nativo do navegador</td><td>Cliente de API via fetch, sem pacote ou bundler</td></tr>
<tr><td>Verificação</td><td>unittest e ferramenta de auditoria</td><td>92 testes; auditoria local do repositório</td><td>Fluxos, limites, escala do código e integridade</td></tr>
</tbody>
</table>

Nenhuma dependência de execução é instalada de um índice de pacotes. O backend de build é necessário somente para empacotar; os módulos da aplicação vêm da biblioteca padrão do Python.

---

</details>

## 🎨 Padrões de Projeto Aplicados

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

| Padrão | Onde | Motivo |
|---|---|---|
| Limite em camadas do serviço | `src/dgpp/api.py` → `src/dgpp/service.py` → `src/dgpp/storage.py` | Parsing HTTP, operações de domínio e persistência podem ser testados em separado. |
| Repositório | `src/dgpp/storage.py`, `Storage` | Operações CRUD por organização e transações são centralizadas. |
| Mapa de políticas e capacidades | `src/dgpp/security.py`, `ROLE_CAPABILITIES` | Operações verificam capacidades nomeadas. |
| Estratégia | `SyntheticConnector` providers in `src/dgpp/connectors.py` | Provedores de fixture compartilham contrato e indicador de simulação visível. |
| Log de eventos somente de acréscimo | `Storage.append_audit` and SQLite triggers | Eventos encadeiam hashes anteriores e rejeitam atualização/exclusão. |
| Ponto de entrada da linha de comando | `src/dgpp/cli.py`, `main` | Diagnósticos e servidor loopback usam modos explícitos. |
| Cliente estático do navegador | `src/dgpp/web/app.js` | Um cliente sem dependências chama rotas JSON e atualiza as telas. |
| Fixtures de teste | `tests/test_workflow.py`, `tests/test_workflows.py` | Bancos temporários isolados mantêm cenários reproduzíveis. |

---

</details>

## 📁 Estrutura do Projeto

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

```text
📦 data-governance-privacy-platform/
├── 📄 .gitignore               # exclusões de estado local e build
├── 📄 PLAN.md                   # etapas de entrega e progresso verificado
├── 📄 pyproject.toml            # empacotamento e comandos de console
├── 📁 src/
│   ├── 📁 dgpp/                 # pacote local principal da plataforma
│   │   ├── 📄 __init__.py       # descrição pública do pacote e diagnósticos
│   │   ├── 📄 api.py            # rotas HTTP limitadas e interface estática
│   │   ├── 📄 cli.py            # ponto de entrada do comando dgpp
│   │   ├── 📄 connectors.py     # duas fontes simuladas determinísticas
│   │   ├── 📄 models.py         # validação de domínio e identificadores
│   │   ├── 📄 security.py       # papéis, senhas, sessões e limites
│   │   ├── 📄 service.py        # fluxos de inventário e privacidade
│   │   ├── 📄 storage.py        # persistência SQLite e cadeia de auditoria
│   │   └── 📁 web/              # recursos do navegador incluídos no pacote
│   │       ├── 📄 index.html  # página principal da aplicação
│   │       ├── 📄 app.js      # cliente de API do navegador
│   │       └── 📄 styles.css  # estilos da aplicação principal
│   └── 📁 govprivacy/           # segunda implementação local
│       ├── 📄 api.py           # limite HTTP alternativo
│       ├── 📄 auth.py          # autenticação alternativa
│       ├── 📄 cli.py           # comando de console alternativo
│       ├── 📄 config.py        # valores de configuração local
│       ├── 📄 connectors.py    # fixtures sintéticas locais
│       ├── 📄 db.py            # schema SQLite alternativo
│       ├── 📄 errors.py        # tipos de erro de domínio
│       ├── 📄 quality.py       # motor de qualidade alternativo
│       ├── 📄 security.py      # recursos de segurança alternativos
│       ├── 📄 service.py       # fluxos de governança alternativos
│       └── 📄 validation.py    # validação de entrada alternativa
├── 📁 web/                      # recursos web de govprivacy
│   ├── 📄 app.js                # cliente do navegador govprivacy
│   ├── 📄 index.html            # página govprivacy
│   └── 📄 styles.css             # estilos govprivacy
├── 📁 tests/                    # HTTP, políticas, segurança, fluxos e auditoria
│   ├── 📄 test_api.py          # limite HTTP de govprivacy
│   ├── 📄 test_http_api.py     # integração HTTP de dgpp
│   ├── 📄 test_policies.py     # fluxos de políticas
│   ├── 📄 test_quality_security.py # controles de qualidade e privacidade
│   ├── 📄 test_scale_audit.py  # reproducible line-count audit
│   ├── 📄 test_security.py     # isolamento de papéis e organizações
│   ├── 📄 test_workflow.py     # fluxo principal
│   └── 📄 test_workflows.py    # fluxos completos estendidos
├── 📁 tools/                    # ferramentas de auditoria e documentação
│   ├── 📄 audit_scale.py        # ferramenta de inventário de linhas efetivas
│   └── 📄 render_readmes.py     # guias multilíngues sincronizados
├── 📄 README.md                 # guia principal em inglês
├── 📄 README_PT.md              # guia em português brasileiro
└── 📄 README_ES.md              # guia em espanhol
```

A estrutura mostra as duas implementações porque ambas estão incluídas em `pyproject.toml`. `dgpp` é a entrada principal documentada; cada pacote mantém estado e recursos web separados.

---

</details>

## 📦 Módulos do Sistema

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

### API HTTP e navegador

`src/dgpp/api.py` implementa o limite HTTP e serve o cliente estático de `src/dgpp/web/`. O servidor aceita somente hosts loopback. Operações POST exigem JSON; rotas protegidas exigem sessão bearer e capacidade do papel.

| Método | Rota | Comportamento |
|---|---|---|
| `GET` | `/api/health` | Estado de saúde sem identidade |
| `GET` | `/api/demo-info` | Orientação sintética para contas demo |
| `POST` | `/api/login` | Criar sessão bearer local ao processo |
| `POST` | `/api/logout` | Revogar sessão atual |
| `GET` | `/api/me` | Principal e papel atuais |
| `GET` | `/api/dashboard` | Resumo do inventário da organização |
| `GET` | `/api/collections` | Registros visíveis por coleção |
| `GET` | `/api/connectors` | Descritores de conectores simulados |
| `GET` | `/api/reports/export` | Relatório minimizado da organização |
| `GET` | `/api/audit/export` | Eventos e evidências da cadeia de auditoria |
| `POST` | `/api/sources` | Cadastrar fonte simulada |
| `POST` | `/api/datasets` | Cadastrar schema de conjunto |
| `POST` | `/api/datasets/{id}/classify` | Definir classificação dos campos |
| `POST` | `/api/datasets/{id}/masking-preview` | Pré-visualizar mascaramento aprovado |
| `POST` | `/api/glossary` | Adicionar termo de negócio |
| `POST` | `/api/contracts` | Criar próxima versão do contrato |
| `POST` | `/api/lineage` | Registrar relação upstream |
| `POST` | `/api/quality/rules` | Cadastrar regra limitada |
| `POST` | `/api/quality/run` | Executar regras em linhas sintéticas |
| `POST` | `/api/access-policies` | Cadastrar política por papel e rótulo |
| `POST` | `/api/access/evaluate` | Avaliar solicitação de acesso |
| `POST` | `/api/retention-policies` | Definir prazo de retenção |
| `POST` | `/api/retention/{id}/prune` | Podar registros vencidos elegíveis |
| `POST` | `/api/masking-policies` | Cadastrar estratégia segura de mascaramento |
| `POST` | `/api/consents` | Registrar consentimento sintético |
| `POST` | `/api/consents/{id}/status` | Alterar estado do ciclo de consentimento |
| `POST` | `/api/privacy-requests` | Cadastrar solicitação de acesso ou eliminação |
| `POST` | `/api/privacy-requests/{id}/decide` | Aprovar ou negar com código de motivo |
| `POST` | `/api/impact-assessments` | Registrar avaliação estruturada |
| `POST` | `/api/exceptions` | Solicitar exceção com prazo |
| `POST` | `/api/exceptions/{id}/decide` | Registrar decisão autorizada da exceção |

---

### Domínio e validação

`src/dgpp/models.py` define coleções, papéis, classificações, tipos de regras de qualidade e de solicitação, UUIDs e limites de campos. Rejeita dados de contato em texto protegido e aceita somente referências sintéticas de titulares.

| Conceito | Valores aceitos |
|---|---|
| Roles | `admin`, `steward`, `privacy`, `approver`, `viewer` |
| Classifications | `public`, `internal`, `confidential`, `personal` |
| Quality | `not_null`, `unique`, `minimum_length`, `allowed_values` |
| Privacy request | `access`, `deletion`; decisions `approve`, `deny` |

---

### Serviço de governança

`GovernanceService`, em `src/dgpp/service.py`, coordena catálogo, contratos, qualidade, acesso, retenção, mascaramento, consentimento, impacto, exceções, aprovações e exportações. Cada operação verifica capacidades e organização, persiste o registro e acrescenta evidência de auditoria.

| Grupo de fluxo | Operações representativas | Saída persistida |
|---|---|---|
| Inventory | source, dataset, glossary, lineage, contract | tenant-scoped records |
| Quality | create rule, run rule set | aggregate run record |
| Privacy | request, consent, assessment, exception, decision | state and approval evidence |
| Controls | access evaluation, masking preview, retention prune | policy result and audit event |
| Reporting | dashboard, report export, audit export | minimized response and export event |

---

### Autenticação e autorização

`Authenticator`, em `src/dgpp/security.py`, verifica hashes de senha PBKDF2, limita tentativas repetidas de login, mantém digests de tokens em memória e associa papéis a capacidades. Sessões expiram e o logout as revoga.

| Papel | Responsabilidade típica |
|---|---|
| `admin` | configuração local e administração da retenção |
| `steward` | manutenção de catálogo e políticas |
| `privacy` | revisão de solicitações e consentimentos |
| `approver` | decisão quando a capacidade permite |
| `viewer` | acesso somente para leitura |

---

### Persistência e evidências

`Storage`, em `src/dgpp/storage.py`, guarda organizações, usuários, registros tipados e eventos de auditoria. A chave dos registros inclui `organization_id`; o hash de cada evento encadeia o hash anterior e o conteúdo canônico.

| Comportamento | Implementação |
|---|---|
| Transações | SQLite connection context with foreign keys and bounded wait |
| Identidade do registro | `(organization_id, collection, id)` composite key |
| Integridade da auditoria | per-organization sequence and SHA-256 chain |
| Imutabilidade da auditoria | SQLite triggers reject update and delete |
| Arquivos | creates parent directory and restricts local permissions when supported |

---

### Catálogo de conectores sintéticos

`SyntheticConnector`, em `src/dgpp/connectors.py`, fornece linhas determinísticas, lista estável de campos, contagem de amostras e validação. `synthetic_csv` e `synthetic_events` são exemplos locais, sem leitura de arquivos ou acesso a serviços.

| Conector | Linhas | Schema de exemplo |
|---|---:|---|
| `synthetic_csv` | 5 | `record_key`, `region_code`, `account_tier`, `contact_tag` |
| `synthetic_events` | 4 | `event_key`, `channel`, `consent_state` |

---

### Interface do navegador

`src/dgpp/web/index.html`, `app.js` e `styles.css` oferecem login, formulários de inventário, controles de política, revisão de privacidade e exportações sem etapa de build. A pasta `web/` contém a interface separada de `govprivacy`.

---

### Ferramenta de auditoria de escala

`tools/audit_scale.py` inventaria arquivos próprios Python, JavaScript, CSS, HTML e scripts. Remove comentários e docstrings, informa linhas efetivas por arquivo e retorna código diferente de zero quando a meta de escala não é atingida.

`POST /api/lineage/impact` retorna caminhos de dependência e grupos de ciclos em uma amostra limitada da organização. Uma amostra parcial é sinalizada e requer revisão humana.

`GET /api/datasets/{id}/lineage-impact` resume o grafo registrado completo até 10.000 registros de linhagem; grafos maiores são rejeitados sem truncamento silencioso. Novas relações entre conjuntos são verificadas contra ciclos na mesma transação da gravação.

---

</details>

## 💼 Regras de Negócio

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

### Inventário e qualidade

| # | Regra | Aplicação |
|---|---|---|
| RN-01 | Uma fonte deve indicar um conector sintético registrado. | O catálogo valida o identificador e o sinalizador de simulação antes do cadastro. |
| RN-02 | Os campos do conjunto devem corresponder ao schema declarado pela fonte. | O serviço valida nomes, tipos e quantidade de campos antes de persistir. |
| RN-03 | Alterações de classificação podem citar somente campos existentes. | A rota valida o mapa completo de campos solicitado. |
| RN-04 | Regras de qualidade aceitam apenas tipos suportados e campos existentes. | A entrada é limitada; o executor apresenta contagens e proporções, nunca valores com falha. |
| RN-05 | Versões de contrato são crescentes e preservam o schema registrado. | Cada gravação do contrato cria um registro com nova versão. |

### Privacidade e autorização

| # | Regra | Aplicação |
|---|---|---|
| RN-06 | Titulares usam referências sintéticas reservadas. | A validação rejeita e-mail, telefone e identificadores naturais. |
| RN-07 | Somente papéis com capacidade de privacidade decidem solicitações. | A autorização ocorre antes de confirmar a transição. |
| RN-08 | Uma decisão não pode ser substituída após aprovação ou recusa. | A verificação do ciclo de vida rejeita nova decisão e preserva evidências anteriores. |

### Retenção e evidências

| # | Regra | Aplicação |
|---|---|---|
| RN-09 | A poda por retenção atinge apenas registros elegíveis vencidos. | A operação respeita a política e registra seu próprio evento de auditoria. |
| RN-10 | Exportações são limitadas à organização e auditáveis. | A resposta é minimizada e sua geração é registrada na cadeia. |

---

</details>

## ✅ Requisitos Funcionais

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

| ID | Requisito | Prioridade | Estado |
|---|---|---|---|
| RF-01 | Autenticar uma conta local de demonstração | 🔴 Alta | ✅ Implementado |
| RF-02 | Mostrar orientação de contas sem identidades reais | 🟡 Média | ✅ Implementado |
| RF-03 | Cadastrar e listar sistemas de origem simulados | 🔴 Alta | ✅ Implementado |
| RF-04 | Criar schemas e responsáveis de conjuntos | 🔴 Alta | ✅ Implementado |
| RF-05 | Classificar campos de conjuntos | 🔴 Alta | ✅ Implementado |
| RF-06 | Manter termos do glossário | 🟡 Média | ✅ Implementado |
| RF-07 | Registrar relações de linhagem | 🟡 Média | ✅ Implementado |
| RF-08 | Criar versões imutáveis de contratos | 🟡 Média | ✅ Implementado |
| RF-09 | Cadastrar e executar regras de qualidade | 🔴 Alta | ✅ Implementado |
| RF-10 | Persistir resultados agregados de qualidade | 🔴 Alta | ✅ Implementado |
| RF-11 | Criar políticas de acesso e avaliar uma solicitação | 🔴 Alta | ✅ Implementado |
| RF-12 | Pré-visualizar transformações determinísticas de mascaramento | 🟡 Média | ✅ Implementado |
| RF-13 | Configurar retenção e podar dados operacionais vencidos | 🟡 Média | ✅ Implementado |
| RF-14 | Registrar consentimento e alterar seu estado | 🟡 Média | ✅ Implementado |
| RF-15 | Cadastrar solicitações de acesso ou eliminação | 🔴 Alta | ✅ Implementado |
| RF-16 | Exigir decisão de pessoa revisora autorizada | 🔴 Alta | ✅ Implementado |
| RF-17 | Criar avaliações de impacto e exceções | 🟡 Média | ✅ Implementado |
| RF-18 | Criar exportações JSON minimizadas e de auditoria | 🟡 Média | ✅ Implementado |
| RF-19 | Verificar a integridade da cadeia de hashes | 🔴 Alta | ✅ Implementado |
| RF-20 | Isolar registros e exportações por organização | 🔴 Alta | ✅ Implementado |

A prioridade indica a importância operacional da demonstração, não uma classificação legal.

---

</details>

## ⚡ Requisitos Não Funcionais

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

| ID | Categoria | Requisito | Meta |
|---|---|---|---|
| RNF-01 | ⚡ Desempenho | Manter fixtures demonstrativas limitadas | Até 500 linhas por conector |
| RNF-02 | 🔐 Segurança | Vincular servidor HTTP embutido a loopback | Somente 127.0.0.1 ou localhost |
| RNF-03 | 🔐 Segurança | Limitar o tamanho de requisições JSON | Rejeitar corpos grandes antes do parse |
| RNF-04 | 🔐 Segurança | Não registrar corpos nem valores brutos | Registrar método, rota, status e tipo do erro |
| RNF-05 | 🔐 Segurança | Derivar senhas e tokens de sessão | PBKDF2 para senhas; digest de token em memória |
| RNF-06 | 🔐 Segurança | Aplicar o limite de organização | Toda chave de registro inclui organization_id |
| RNF-07 | 🔐 Segurança | Preservar histórico de auditoria | Triggers append-only e hashes por organização |
| RNF-08 | ♿ Acessibilidade | Usar controles nativos de formulário | Campos rotulados e operáveis por teclado |
| RNF-09 | 🧩 Compatibilidade | Oferecer suporte ao Python | Python 3.11 ou superior |
| RNF-10 | 🧩 Compatibilidade | Evitar dependências de execução | Somente biblioteca padrão do Python |
| RNF-11 | 💾 Persistência | Persistir estado operacional local | Arquivo SQLite configurável por argumento ou variável |
| RNF-12 | 🧪 Reprodutibilidade | Manter fixtures determinísticas | Amostras incluídas têm schemas estáveis |
| RNF-13 | 🧹 Retenção | Limitar prazos de retenção | Limites validados e poda explícita |
| RNF-14 | 📦 Empacotamento | Incluir assets principais no wheel | Configuração package-data do setuptools |
| RNF-15 | ⚖️ Governança | Evitar conclusões legais automáticas | Revisão e decisão são responsabilidades humanas |

As metas são limites locais e propriedades implementadas, não garantias de nível de serviço.

---

</details>

## 🗄️ Modelo de Dados

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

### Diagrama Entidade-Relacionamento

```mermaid
erDiagram
  ORGANIZATIONS ||--o{ USERS : contains
  ORGANIZATIONS ||--o{ RECORDS : scopes
  ORGANIZATIONS ||--o{ AUDIT_EVENTS : records
  USERS ||--o{ AUDIT_EVENTS : acts
  ORGANIZATIONS {
    TEXT id PK "Opaque identifier"
    TEXT name
    TEXT created_at
  }
  USERS {
    TEXT id PK "Opaque identifier"
    TEXT organization_id FK "Owning organization"
    TEXT username
    TEXT password_hash
    TEXT role
    INTEGER active
  }
  RECORDS {
    TEXT organization_id PK
    TEXT collection PK "Record type"
    TEXT id PK "Opaque identifier"
    TEXT payload "Canonical JSON record"
    TEXT created_at
    TEXT updated_at
  }
  AUDIT_EVENTS {
    TEXT organization_id PK
    INTEGER sequence PK "Tenant audit order"
    TEXT actor_id
    TEXT action
    TEXT metadata
    TEXT previous_hash
    TEXT event_hash "Digest of this event"
  }
```

### Schema de armazenamento e formato do registro

As coleções operacionais usam um nome tipado em `collection` e um payload JSON na tabela genérica `records`. O ID da organização integra a chave do banco; eventos de auditoria têm sequência própria por organização.

| Tabela | Chave | Finalidade |
|---|---|---|
| `organizations` | `id` | Organization boundary and display name |
| `users` | `id`; unique organization/name | Local demo identity, password hash, role and active state |
| `records` | organization, collection, record ID | Catalog, policy, privacy and quality records |
| `audit_events` | organization, sequence | Actor, action, resource, metadata, time and hash chain |

### Coleções de registros

| Inventário | Qualidade e controles | Privacidade e evidências |
|---|---|---|
| `sources`, `datasets`, `glossary`, `lineage`, `contracts` | `quality_rules`, `quality_runs`, `access_policies`, `retention_policies`, `masking_policies` | `consents`, `privacy_requests`, `impact_assessments`, `exceptions`, `approvals` |

A evolução do schema usa `user_version` do SQLite. JSON é codificado com ordenação estável antes do hash. Metadados de auditoria são sanitizados e exportações omitem referências de titulares.

---

</details>

## 🔄 Fluxos do Sistema

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

### Cadastro da fonte, schema e execução de qualidade

```mermaid
sequenceDiagram
  autonumber
  actor User as 🧑 Steward
  participant UI as 🖥️ Browser
  participant API as 🔌 API
  participant Svc as 🧭 Service
  participant DB as 🗄️ SQLite
  User->>UI: choose simulated connector
  UI->>API: POST source and dataset schema
  API->>Svc: authenticate, validate role and fields
  Svc->>DB: save tenant-scoped records
  User->>UI: classify fields and create rule
  UI->>API: POST quality run
  API->>Svc: evaluate bounded fixture rows
  Svc->>DB: save aggregate result and audit event
  API-->>UI: counts, pass ratio, and run reference
```

A resposta traz contagens agregadas, nunca valores individuais que falharam.

### Solicitação de privacidade, aprovação e evidências

```mermaid
sequenceDiagram
  autonumber
  actor Requester as 🧑 Requester
  actor Reviewer as 🧑‍⚖️ Privacy reviewer
  participant API as 🔌 API
  participant Svc as 🧭 Service
  participant DB as 🗄️ SQLite
  Requester->>API: submit synthetic subject reference
  API->>Svc: validate request and capability
  Svc->>DB: save minimized request and audit event
  Reviewer->>API: decide with a reason code
  API->>Svc: verify privacy role and pending state
  Svc->>DB: save decision, digest, and approval evidence
  Reviewer->>API: fulfill an approved request (simulated)
  Svc->>DB: record fulfillment and append audit evidence
  API-->>Requester: show status and evidence reference
```

A eliminação é simulada e exige aprovação; nenhum sistema de produção é acessado.

### Solicitação de acesso e prévia de mascaramento

```mermaid
flowchart TD
  A["Papel autenticado"] --> B{"A política permite o papel?"}
  B -- no --> C["Negar e auditar o resultado"]
  B -- yes --> D{"Classificação dentro do limite?"}
  D -- no --> C
  D -- yes --> E["Retornar resultado permitido minimizado"]
  E --> F["Prévia opcional de mascaramento determinístico"]
```

A decisão considera tanto a lista de papéis quanto a classificação máxima permitida.

### Ciclo de vida da solicitação de privacidade

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> approved: authorized reason code
  pending --> denied: authorized reason code
  approved --> fulfilled: simulated action and evidence
  denied --> [*]
  fulfilled --> [*]
```

Somente uma solicitação pendente recebe a primeira decisão; o registro mantém referências de evidência.

### Ciclo de retenção e auditoria

```mermaid
flowchart TD
  A["Admin seleciona política de retenção"] --> B["Validar prazo e alvo"]
  B --> C["Identificar registros elegíveis vencidos"]
  C --> D["Podar registros operacionais permitidos"]
  D --> E["Preservar evidências de auditoria"]
  E --> F["Acrescentar evento e verificar cadeia"]
```

A poda se limita a registros elegíveis e conserva a trilha para verificação.

---

</details>

## 🔐 Segurança

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

### Controles Implementados

| Controle | Implementação | Efeito |
|---|---|---|
| Escopo por organização | Consultas de persistência exigem organização e chave composta. | Evita que leituras comuns da API atravessem organizações. |
| Capacidades por papel | O autenticador verifica capacidades explícitas antes das chamadas de serviço. | Bloqueia alterações sem autorização em catálogo, políticas e aprovações. |
| Senhas | As senhas locais são derivadas com sal via PBKDF2-HMAC-SHA256. | Evita armazenar a senha reutilizável em texto simples. |
| Sessões | Tokens de curta duração têm seus digests em um mapa de sessões em memória. | Logout revoga a sessão; reiniciar o processo limpa todas. |
| Integridade de auditoria | Triggers SQLite impedem atualizar ou excluir eventos; hashes encadeiam eventos por organização. | Torna alterações detectáveis, mas não equivale a armazenamento imutável remoto. |
| Minimização | Referências de titulares usam formato sintético e campos livres rejeitam dados de contato. | Reduz a coleta de valores identificáveis nesta demonstração. |
| Logs | Logs usam rótulos fixos de rota e omitem corpo, query, titular e notas. | Erros operacionais continuam úteis sem registrar conteúdo sensível. |
| Exportações | Exportações têm escopo por organização e geram evento de auditoria. | Fornecem evidência revisável da geração do relatório. |

### Limitações de Segurança Conhecidas

> [!WARNING]
> Esta é uma demonstração local. Não exponha o servidor embutido a uma rede não confiável nem use dados pessoais reais.

| Limitação | Risco | Caminho de mitigação |
|---|---|---|
| Senhas de demonstração locais | Inadequado para autenticação de produção | Integrar provedor de identidade externo |
| Sessões somente em memória | Sessões terminam ao reiniciar e não escalam entre processos | Usar armazenamento compartilhado protegido |
| Sem terminação TLS | Proteção do tráfego depende do limite loopback | Implantar atrás de proxy HTTPS revisado |
| SQLite em repouso | Aplicativo não criptografa o arquivo do banco | Usar armazenamento e backups criptografados gerenciados |
| Somente conectores sintéticos | Sem sincronização com fontes reais | Adicionar adaptadores revisados e gestão de segredos |
| Revisão humana necessária | Sem interpretação ou certificação legal automática | Exigir revisão qualificada das obrigações aplicáveis |

---

</details>

## 🚀 Instalação & Execução

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

### Pré-requisitos

- Python 3.11 ou superior.
- Navegador moderno com JavaScript habilitado para a interface interativa.
- Sem servidor de banco ou instalação de dependências de execução.

### Build

```powershell
# Na raiz do projeto; setuptools é necessário somente para gerar o pacote.
python -m pip wheel --no-deps --no-build-isolation --wheel-dir dist .
```

### Execução

```powershell
$env:PYTHONPATH = 'src'
# Inicie o app principal em loopback com um arquivo SQLite local.
python -m dgpp.cli --host 127.0.0.1 --port 8765
# Abra http://127.0.0.1:8765 no navegador.
# Mostre a descrição legível por máquina da implementação.
python -m dgpp.cli --describe
# Inicialize banco temporário e verifique schema, fixtures e cadeia de auditoria.
python -m dgpp.cli --check
# Defina outro caminho de banco sem alterar arquivos de código.
$env:DGPP_DATABASE = '.state/demo.sqlite3'
python -m dgpp.cli
```

As contas de demonstração aparecem em `/api/demo-info`; são contas locais sintéticas. O servidor HTTP rejeita hosts fora de loopback.

| Alvo | Comando |
|---|---|
| Serve primary application | `python -m dgpp.cli` or installed `dgpp` |
| Runtime check | `python -m dgpp.cli --check` |
| Describe capabilities | `python -m dgpp.cli --describe` |
| Alternate package | `python -m govprivacy.cli` or installed `govprivacy-platform` |
| Run tests | `$env:PYTHONPATH='src'; python -m unittest discover -s tests -v` |
| Audit file scale | `python tools/audit_scale.py` |

| Configuração de build | Valor |
|---|---|
| Backend de build | `setuptools.build_meta` |
| Raiz do código do pacote | `src/` |
| Dependências de execução | none |
| Requisito Python | `>=3.11` |
| Entrada principal | `dgpp = dgpp.cli:main` |
| Recursos da interface | bundled in `dgpp/web/`; alternate data files under `share/` |

---

</details>

## 🧪 Testes Automatizados

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

### Arquitetura de Testes

```mermaid
flowchart LR
  Models["Testes de domínio e validação"] --> Service["Testes de fluxos do serviço"]
  API["Testes do limite HTTP"] --> Service
  Security["Testes de organização e papéis"] --> Store[("SQLite temporário")]
  Audit["Testes da auditoria de escala"] --> Files["Árvores de código temporárias"]
```

A suíte usa `unittest`, bancos temporários, instâncias isoladas do serviço e servidor HTTP loopback para validar os limites de ponta a ponta.

| Arquivo de teste | Escopo |
|---|---|
| `tests/test_api.py` | Limite HTTP, headers, role limits, cross-origin requests, and log minimization |
| `tests/test_http_api.py` | Real loopback requests, static files, authentication, route limits, and workflow |
| `tests/test_policies.py` | Access, consent, exceptions, impact, masking, retention, and export policies |
| `tests/test_quality_security.py` | Input bounds, rule behavior, sanitization, hashes, and connector registry |
| `tests/test_security.py` | Sessions, password storage, tenant isolation, and role authorization |
| `tests/test_workflow.py` | Primary catalog, quality, approval, and evidence workflow |
| `tests/test_workflows.py` | Versãoed contracts, privacy lifecycle, exports, lineage, and retention |
| `tests/test_scale_audit.py` | Effective-line counting, comment handling, paths, and unmet threshold status |

### Executando os Testes

```powershell
# Execute todos os testes com os pacotes locais no caminho de importação.
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -v
# Verifique a sintaxe Python sem iniciar o servidor.
python -m compileall -q src tools tests
# Verifique a sintaxe JavaScript quando Node.js estiver disponível.
node --check src/dgpp/web/app.js
node --check web/app.js
```

### Lista de Aceitação Manual

| Etapa | Resultado esperado |
|---|---|
| 1. Abra a URL raiz | O formulário de login e o aviso de simulação aparecem. |
| 2. Entre com um papel de demonstração | O painel respeita o papel e a organização. |
| 3. Cadastre uma fonte e um conjunto | Os campos do schema e o conector sintético aparecem. |
| 4. Classifique campos e execute a qualidade | As contagens agregadas de aprovação e falha aparecem. |
| 5. Cadastre uma solicitação com titular sintético | A solicitação fica pendente e sem identificador natural. |
| 6. Entre como pessoa revisora de privacidade | A pessoa revisora autorizada decide com um código de motivo. |
| 7. Revise evidências e exporte | A referência da decisão e o evento de auditoria aparecem. |
| 8. Confira outra organização | Os registros da primeira organização continuam ocultos. |

---

</details>

## 📊 Métricas & Monitoramento

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

### Métricas do Código

| Métrica | Valor verificado | Método |
|---|---:|---|
| Arquivos próprios de código, teste ou script elegíveis | 43 | `python tools/audit_scale.py` |
| Arquivos com pelo menos 101 linhas efetivas | 37 | Comentários e docstrings excluídos |
| Arquivos abaixo de 101 linhas efetivas | 6 | Listados individualmente pela ferramenta |
| Arquivos qualificáveis exigidos | 1,001 | User-requested scale threshold |
| Requisito de escala | Not met | A auditoria retorna código diferente de zero |
| Testes automatizados | 146 | `unittest discover -s tests -v` |
| Conectores simulados | 2 | Validado pelo catálogo de conectores |
| Dependências de execução | 0 | `pyproject.toml` |

### Sinais em Execução

| Sinal | Origem | Interpretação segura |
|---|---|---|
| Resposta de saúde | `GET /api/health` | O processo HTTP está atendendo. |
| Diagnóstico em execução | `python -m dgpp.cli --check` | As verificações temporárias de schema, cadeia e fixtures passam. |
| Cadeia de auditoria | `Storage.verify_audit` | Detecta sequência, vínculo ou digest divergentes. |
| Execução de qualidade | `quality_runs` collection | Resultados agregados das regras de um conjunto. |
| Avaliação de acesso | `/api/access/evaluate` | Resultado da política de papel e classificação. |
| Auditoria de exportação | audit event record | Uma exportação de relatório ou auditoria foi solicitada. |

### Comandos de Diagnóstico

```powershell
python -m dgpp.cli --check
python -m dgpp.cli --describe
python tools/audit_scale.py
python tools/audit_scale.py --json
python tools/audit_scale.py --strict
python -m unittest discover -s tests -v
python -m compileall -q src tools tests
node --check src/dgpp/web/app.js
node --check web/app.js
```

### Códigos de Retorno e Estado

| Contexto | Código / estado | Significado |
|---|---|---|
| Encerramento normal do CLI | `0` | O servidor encerrou corretamente. |
| Argumentos ou host inválidos no CLI | `2` | Configuração rejeitada. |
| Verificação do CLI | `0` / `1` | Saudável / falha no diagnóstico. |
| Auditoria de escala | `0` / `2` | Requisito cumprido / limite não atingido. |
| Sucesso da API | `2xx` | Rota concluída. |
| Entrada inválida na API | `400` | A solicitação falhou na validação. |
| API sem autenticação / proibida | `401` / `403` | Sessão ausente ou papel sem permissão. |
| API ausente / conflito | `404` / `409` | Recurso oculto/ausente ou transição de estado inválida. |

---

</details>

## ⚠️ Limitações Conhecidas

<details>
<summary>▶️ <strong>Clique para expandir / recolher esta seção</strong></summary>

> [!IMPORTANT]
> O projeto apoia operações conduzidas por pessoas. Não certifica conformidade nem substitui revisão jurídica e de segurança qualificada.

| Categoria | Problema | Estado |
|---|---|---|
| ⚠️ Identidade local | Contas de demonstração e sessões em memória não substituem provedor corporativo. | 🟠 Em aberto |
| ⚠️ Transporte | O servidor embutido não encerra TLS e só atende loopback. | 🟠 Em aberto |
| 💾 Banco | O aplicativo não criptografa o SQLite em repouso. | 🟠 Em aberto |
| 🗄️ Backup | Não há serviço gerenciado de backup ou recuperação. | 🟠 Em aberto |
| 🔌 Conectores | As duas origens incluídas são fixtures, não conectores de produção. | ➕ Intencional |
| 🧾 Revisão legal | O produto não determina se uma organização cumpre a lei. | ➕ Intencional |
| 🧩 Pacotes duplicados | `dgpp` e `govprivacy` se sobrepõem e oferecem interfaces distintas. | 🟠 Em aberto |
| 📈 Meta de escala | A meta solicitada de 1.001 arquivos qualificáveis não foi atingida. | 🟠 Em aberto |
| 🌐 Implantação | Não há proxy reverso, sessões compartilhadas entre hosts ou gerenciador de serviços. | 🟠 Em aberto |
| 📡 Telemetria | Não há exportador de métricas nem serviço remoto de alertas. | ➕ Intencional |

> [!TIP]
> O próximo passo de maior valor é consolidar os pacotes sobrepostos atrás de uma interface de compatibilidade testada antes de ampliar integrações.

---

</details>

---

<div align="center">

---

### 🛡️ Data Governance & Privacy Platform

*Clareza operacional ajuda a cuidar dos dados com responsabilidade.*

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square) ![SQLite](https://img.shields.io/badge/SQLite-local-003B57?style=flat-square) ![Testes](https://img.shields.io/badge/tests-146-6A1B9A?style=flat-square) ![Scale](https://img.shields.io/badge/scale-37_of_1001-C62828?style=flat-square)

<br/>

```text
"Clareza operacional ajuda a cuidar dos dados com responsabilidade.
Boas evidências ajudam pessoas a decidir com cuidado."
```

</div>
