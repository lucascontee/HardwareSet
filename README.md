# HardwareSet

Plataforma e configurador de hardware sob medida (**Montador de PC**) desenvolvido como laboratório prático de **Arquitetura de Microsserviços (.NET 10)**, **Persistência Poliglota**, **Mensageria Assíncrona com Saga Pattern**, **CI/CD em Nuvem** e **Agentes de IA (Hybrid Search + Corrective RAG)**.

No **HardwareSet**, o usuário navega por uma vitrine minimalista de setups pré-configurados, cadastra novos componentes no catálogo e monta seu próprio computador em 6 slots essenciais (**Processador**, **Placa-Mãe**, **Placa de Vídeo**, **Memória RAM**, **SSD** e **Fonte**), com cálculo de orçamento, validação de compatibilidade em tempo real, fechamento de pedido distribuído e auxílio de um assistente inteligente flutuante.

---

## Principais Funcionalidades

- **Vitrine & Setups Dinâmicos:** Exibição de configurações pré-montadas e catálogo filtrável por categoria.
- **Montador de PC em 6 Etapas:** Seleção interativa por slot com avanço automático opcional, soma reativa do valor total (incluindo desconto de 10% no PIX) e estimativa de consumo em Watts.
- **Motor de Compatibilidade em Tempo Real:** Valida conflitos de **Socket** (CPU × Placa-Mãe), geração de memória (**DDR4 × DDR5**), dimensionamento energético (**TDP + margem de 25%** para a fonte), compatibilidade **PCIe** e completude da montagem.
- **Cadastro Dinâmico de Peças:** Formulário com atributos técnicos customizáveis por categoria e pré-visualização instantânea.
- **Fechamento de Pedido com Saga Pattern:** Reserva atômica de estoque para todas as peças do setup, simulação de aprovação/recusa de pagamento e estorno automático de estoque em caso de falha.
- **Assistente de Chat Flutuante (CRAG):** Widget acessível em todas as telas conectado ao agente RAG para tirar dúvidas sobre garantia, devolução e brindes, além do botão **"Enviar configurações do PC ao assistente"** no montador para feedback de gargalos e estimativa de FPS médio.

---

## Arquitetura de Microsserviços e API Gateway

Todo o tráfego do front-end (`HardwareSet.Web`) passa exclusivamente por um ponto único de entrada (**`HardwareSet.Gateway`** com **YARP**), desacoplando a interface web das portas, bancos de dados e serviços internos.

```mermaid
flowchart TD
    Web["HardwareSet.Web (React 19 + Vite / Nginx)"]
    Gateway["HardwareSet.Gateway (YARP Reverse Proxy)"]
    Catalog["Catalog.Api (.NET 10)"]
    Builder["Builder.Api (.NET 10)"]
    Inventory["Inventory.Api (.NET 10)"]
    Order["Order.Api (.NET 10 + Saga)"]
    Mongo[("MongoDB (CatalogoDb)")]
    Redis[("Redis (Build Sessions)")]
    PgInv[("PostgreSQL (InventoryDb)")]
    PgOrd[("PostgreSQL (OrderDb)")]
    Rabbit["RabbitMQ + MassTransit"]
    ChatUI["FloatingChatWidget (Front-end)"]
    ChatAgent["chat-agent (aiohttp + LangGraph CRAG)"]
    Chroma[("ChromaDB + BM25")]

    Web -->|"/api/products, /api/builds, /api/inventory, /api/orders"| Gateway
    Gateway --> Catalog
    Gateway --> Builder
    Gateway --> Inventory
    Gateway --> Order

    Builder -.->|"HTTP GET /api/products/{id}"| Catalog

    Catalog --> Mongo
    Builder --> Redis
    Inventory --> PgInv
    Order --> PgOrd

    Catalog <--> Rabbit
    Inventory <--> Rabbit
    Order <--> Rabbit

    ChatUI -->|"POST /api/chat"| ChatAgent
    ChatAgent --> Chroma
```

### Projetos da Solution (`HardwareSet.slnx`)

| Projeto | Porta Local | Persistência | Responsabilidade |
| :--- | :--- | :--- | :--- |
| **`HardwareSet.Gateway`** | `5000` | — | **API Gateway (YARP)**. Roteia `/api/products`, `/api/builds`, `/api/inventory` e `/api/orders` para os respectivos clusters internos, com `/health`, CORS e `AddOriginalHost(false)` para compatibilidade com o proxy Envoy do Azure Container Apps. |
| **`HardwareSet.Api`** *(Catalog)* | `5188` | **MongoDB** (`CatalogoDb`) | CRUD do catálogo de peças com atributos técnicos flexíveis (`Dictionary<string, string>`), seed inicial automático ([DatabaseSeeder.cs](HardwareSet.Api/Data/DatabaseSeeder.cs)) e publicação de `ProductCreatedEvent` no RabbitMQ. |
| **`HardwareSet.Builder.Api`** | `5189` | **Redis** (TTL `120 min`) | Persiste sessões de montagem no Redis ([BuildRepository.cs](HardwareSet.Builder.Api/Repositories/BuildRepository.cs)), consulta peças no `Catalog.Api` via HTTP e executa o motor de regras de compatibilidade (`CpuMotherboardSocketRule`, `MemoryCompatibilityRule`, `PowerSupplyRule`, `PcieAndStorageBandwidthRule`, `MissingComponentsRule`). |
| **`HardwareSet.Inventory.Api`** | `5190` | **PostgreSQL** (`InventoryDb`) | Controla saldo disponível e reservado com EF Core e concorrência otimista nativa do PostgreSQL (`xmin`). Inicializa estoque ao receber `ProductCreatedEvent` e executa reservas em lote (transação ACID tudo-ou-nada) ou estorno. |
| **`HardwareSet.Order.Api`** | `5191` | **PostgreSQL** (`OrderDb`) | Cria pedidos (`orders` e `order_items`), hospeda o orquestrador da Saga (`OrderStateMachine`) e o consumidor simulador de pagamento (`ProcessOrderPaymentConsumer`). |
| **`HardwareSet.Contracts`** | — | — | Class Library compartilhada contendo os contratos de eventos e comandos (`ProductCreatedEvent`, `OrderSubmittedEvent`, `ReserveOrderStockCommand`, `ReleaseOrderStockCommand`, etc.). |
| **`HardwareSet.Web`** | `5173` | — | Front-end React 19 + TypeScript + Tailwind CSS v4 consumindo o Gateway via [gatewayClient.ts](HardwareSet.Web/src/services/gatewayClient.ts) e o agente de chat via [chatAgentApi.ts](HardwareSet.Web/src/services/chatAgentApi.ts). |

---

## Mensageria (RabbitMQ + MassTransit) e Saga Pattern

A comunicação assíncrona entre microsserviços usa **RabbitMQ** com **MassTransit 8.4.0** em dois fluxos principais:

### 1. Sincronização Catálogo → Estoque
1. Quando uma nova peça é cadastrada em `Catalog.Api` ([ProductService.cs](HardwareSet.Api/Services/ProductService.cs)), o serviço publica **`ProductCreatedEvent`**.
2. O `Inventory.Api` consome esse evento em [`ProductCreatedConsumer`](HardwareSet.Inventory.Api/Consumers/ProductCreatedConsumer.cs) e cria de forma idempotente o registro inicial de estoque no PostgreSQL.

### 2. Orquestração de Pedido com Saga (`OrderStateMachine`) e Transação Compensatória
Ao finalizar a montagem na tela do usuário, a [`OrderStateMachine`](HardwareSet.Order.Api/Sagas/OrderStateMachine.cs) coordena o pedido entre estoque e pagamento, realizando **rollback distribuído automático** caso o pagamento seja recusado após a reserva das peças:

```mermaid
sequenceDiagram
    participant OrderApi as Order.Api (Saga)
    participant Rabbit as RabbitMQ
    participant Inventory as Inventory.Api
    participant Payment as ProcessOrderPaymentConsumer

    OrderApi->>Rabbit: Publica OrderSubmittedEvent
    Rabbit->>OrderApi: Inicia Saga (ReservingStock)
    OrderApi->>Rabbit: Envia ReserveOrderStockCommand
    Rabbit->>Inventory: Reserva lote de peças em transação ACID

    alt Estoque indisponível
        Inventory->>Rabbit: Publica OrderStockReservationFailedEvent
        Rabbit->>OrderApi: Atualiza pedido para FailedOutOfStock
    else Estoque reservado
        Inventory->>Rabbit: Publica OrderStockReservedEvent
        Rabbit->>OrderApi: Transiciona para ProcessingPayment
        OrderApi->>Rabbit: Envia ProcessOrderPaymentCommand
        Rabbit->>Payment: Simula autorização de pagamento

        alt Pagamento aprovado
            Payment->>Rabbit: Publica OrderPaymentApprovedEvent
            Rabbit->>OrderApi: Confirma pedido (Confirmed)
        else Pagamento recusado (Transação Compensatória)
            Payment->>Rabbit: Publica OrderPaymentFailedEvent
            Rabbit->>OrderApi: Marca FailedPaymentCompensated
            OrderApi->>Rabbit: Dispara ReleaseOrderStockCommand
            Rabbit->>Inventory: Estorna peças para AvailableQuantity
        end
    end
```

---

## Agentes de IA

O repositório conta com dois agentes distintos baseados em LLMs:

### 1. Agente de Chat RAG com Busca Híbrida e Corrective RAG (`.agents/chat-agent/`)

Responsável por responder às dúvidas dos clientes no widget flutuante e avaliar configurações enviadas diretamente do Montador de PC com base nos documentos de negócio em `.agents/chat-agent/docs/` (`politica-devolucao-garantia.md`, `guia-atendimento-ia.md` e `manual-ajuda-compra-desempenho.md`).

- **Pipeline de Ingestão ([ingest.py](.agents/chat-agent/ingest.py)):** Carrega os Markdowns em UTF-8, segmenta em chunks (`chunk_size=800`, `chunk_overlap=150`) com `RecursiveCharacterTextSplitter` e indexa no **ChromaDB** usando métrica de cosseno (`hnsw:space: cosine`) e embeddings `@cf/baai/bge-m3` via Cloudflare Workers AI.
- **Busca Híbrida + RRF ([ask.py](.agents/chat-agent/ask.py)):**
  1. **Busca Vetorial (Cosseno):** recupera os 8 trechos mais próximos filtrados pelo limiar `MIN_SIMILARITY = 0.35`.
  2. **Busca Lexical (`BM25Okapi`):** tokenização normalizada sem acentos e remoção de stopwords em português (`tokenize_pt`).
  3. **Reciprocal Rank Fusion (RRF):** combina os rankings vetorial e lexical (`RRF_K = 60`) selecionando os 4 melhores trechos (`top_k = 4`).
- **Grafo Corrective RAG ([crag_graph.py](.agents/chat-agent/crag_graph.py)):** Construído com **LangGraph** (`StateGraph`) e modelo `@cf/google/gemma-4-26b-a4b-it`:
  - `retrieve` → `grade_documents` (avaliação estruturada via Pydantic `BatchGrade` filtrando apenas trechos realmente úteis)
  - Se houver trechos relevantes → `generate` (resposta citando fonte `[arquivo | Trecho N]`)
  - Se nenhum trecho passar na triagem → `rewrite_query` (reformula a busca com termos técnicos/sinônimos sem repetir tentativas anteriores, até `MAX_ATTEMPTS = 3`)
  - Se esgotar as tentativas → `fallback` seguro (`"Não encontrei evidências sobre isso nos documentos indexados."`)
- **Servidor HTTP e UI ([server.py](.agents/chat-agent/server.py) + [FloatingChatWidget.tsx](HardwareSet.Web/src/components/FloatingChatWidget.tsx)):** Servidor assíncrono em `aiohttp.web` (`GET /health`, `POST /api/chat` na porta `8000` com CORS) integrado ao `<dialog>` não-modal flutuante do React e ao botão **"Enviar configurações do PC ao assistente"** no `BuilderView`.

### 2. Agente Revisor de Pull Requests ([ai_reviewer.py](ai_reviewer.py))

Executado automaticamente no job `ai-review` da esteira do GitHub Actions em um runner `self-hosted` sempre que um Pull Request é aberto para `main` ou `develop`:
- Coleta o diff exato do PR e o conteúdo integral dos arquivos alterados (`.cs`, `.ts`, `.tsx`, `.py`, `.js`) via API do GitHub.
- Envia o contexto completo para o **Gemini** (`gemini-3.8-flash`) avaliando bugs, arquitetura e consistência nas alterações do diff.
- Publica o parecer diretamente no Pull Request usando `gh pr comment`.

---

## DevOps, CI/CD e Nuvem

- **Containerização Multi-Stage:** Todas as 5 APIs .NET (`sdk:10.0-alpine` → `aspnet:10.0-alpine` na porta `8080` com `/health`) e o front-end React (`node:22-alpine` → `nginx:stable-alpine` na porta `80`) possuem `Dockerfile` próprio e orquestração em [docker-compose.yaml](docker-compose.yaml).
- **Esteira GitHub Actions ([ci.yml](.github/workflows/ci.yml)):**
  - `ai-review`: revisão automática com Gemini em Pull Requests (`self-hosted`).
  - `dotnet-ci`: restore com cache NuGet, build `Release` e testes da `HardwareSet.slnx`.
  - `frontend-ci`: `npm ci`, linter (`oxlint`) e build (`tsc -b && vite build`).
  - `docker-build-verify`: valida `docker-compose.yaml` e testa o build das imagens em Pull Requests.
  - `publish-ghcr`: publica automaticamente as 6 imagens Docker no **GitHub Container Registry (`ghcr.io`)** com tags `:latest`, branch e `:sha-<commit>`, executáveis via [docker-compose.ghcr.yaml](docker-compose.ghcr.yaml).
  - `deploy-azure`: job condicional (`AZURE_DEPLOY_ENABLED == 'true'`) para atualização contínua no **Azure Container Apps**.
- **Arquitetura em Nuvem:** Preparada para **Azure Container Apps** (Gateway com Ingress externo e os 4 microsserviços com Ingress interno), conectada a **MongoDB Atlas**, **Upstash Redis**, **Neon PostgreSQL** (`InventoryDb` e `OrderDb`) e **CloudAMQP** (RabbitMQ com suporte a `RabbitMq:VirtualHost`).

---

## Tecnologias Utilizadas

| Camada | Tecnologias e Pacotes |
| :--- | :--- |
| **Back-end & Gateway** | `.NET 10`, `ASP.NET Core Web API`, `Yarp.ReverseProxy 2.3.0`, `MassTransit.RabbitMQ 8.4.0`, `Microsoft.AspNetCore.OpenApi 10.0.12` |
| **Persistência & Drivers** | `MongoDB.Driver 3.13.0`, `StackExchange.Redis 3.4.35`, `Npgsql.EntityFrameworkCore.PostgreSQL 10.0.0`, `MongoDB`, `Redis 7`, `PostgreSQL 16` |
| **Mensageria** | `RabbitMQ 3` (Management UI), `MassTransit` (Event-Driven + State Machine Saga) |
| **Front-end** | `React 19`, `TypeScript`, `Vite 8`, `Tailwind CSS 4`, `Framer Motion`, `Lucide React`, `Oxlint` |
| **IA, RAG & Agentes** | `Python 3.12`, `LangChain`, `LangGraph`, `ChromaDB`, `rank-bm25`, `Pydantic`, `aiohttp`, `Cloudflare Workers AI` (`bge-m3`, `gemma-4-26b-a4b-it`), `Google Gemini API` (`gemini-3.8-flash`) |
| **Infra, DevOps & Nuvem** | `Docker`, `Docker Compose`, `Nginx`, `GitHub Actions`, `GHCR`, `Azure Container Apps`, `MongoDB Atlas`, `Upstash`, `Neon`, `CloudAMQP` |

---

## Estrutura do Repositório

```text
HardwareSet/
├── .agents/chat-agent/        # Agente RAG (ingest.py, ask.py, crag_graph.py, server.py, docs/)
├── .github/workflows/         # Esteira CI/CD do GitHub Actions (ci.yml)
├── HardwareSet.Api/           # Microsserviço de Catálogo (MongoDB + RabbitMQ Publisher)
├── HardwareSet.Builder.Api/   # Microsserviço de Montagem e Compatibilidade (Redis)
├── HardwareSet.Contracts/     # Contratos de eventos e comandos da mensageria e Saga
├── HardwareSet.Gateway/       # API Gateway com YARP Reverse Proxy
├── HardwareSet.Inventory.Api/ # Microsserviço de Estoque (PostgreSQL + Consumers)
├── HardwareSet.Order.Api/     # Microsserviço de Pedidos e Orquestrador da Saga (PostgreSQL)
├── HardwareSet.Web/           # Aplicação Front-end (React + TypeScript + Tailwind CSS)
├── ai_reviewer.py             # Agente revisor automático de Pull Requests via Gemini
├── docker-compose.yaml        # Orquestração local completa (bancos, broker, APIs e web)
├── docker-compose.ghcr.yaml   # Orquestração usando imagens publicadas no GHCR
└── HardwareSet.slnx           # Solution .NET 10
```

---

## Como Executar Localmente

### Opção 1: Subir todo o ecossistema via Docker Compose
A forma mais rápida de rodar bancos, RabbitMQ, APIs, Gateway e Front-end juntos:

```powershell
docker compose up -d --build
```

Para executar puxando as imagens pré-compiladas do GitHub Container Registry (`GHCR`):

```powershell
docker compose -f docker-compose.ghcr.yaml pull
docker compose -f docker-compose.ghcr.yaml up -d
```

### Opção 2: Rodar os Serviços em Desenvolvimento (Docker apenas para Infra)
Caso prefira rodar as APIs pelo Visual Studio ou `dotnet run` (configurado no `HardwareSet.slnx` e `launchSettings.json`):

1. Suba apenas a infraestrutura no Docker:
   ```powershell
   docker compose up -d mongodb redis postgres rabbitmq mongo-express redis-commander
   ```
2. Inicie as 5 aplicações .NET (`HardwareSet.Gateway`, `HardwareSet.Api`, `HardwareSet.Builder.Api`, `HardwareSet.Inventory.Api`, `HardwareSet.Order.Api`).
3. Inicie o Front-end React (`HardwareSet.Web`):
   ```powershell
   cd HardwareSet.Web
   npm install
   npm run dev
   ```
   *(Configure `HardwareSet.Web/.env` com `VITE_GATEWAY_URL=http://localhost:5000` para apontar para o Gateway local e `VITE_CHAT_AGENT_URL=http://localhost:8000` para o agente de chat).*

### Subir o Agente de Chat RAG (`.agents/chat-agent`)
Requer o arquivo `.agents/chat-agent/.env` configurado com `CLOUDFLARE_ACCOUNT_ID` e `CLOUDFLARE_API_TOKEN`:

```powershell
cd .agents\chat-agent
# 1. Indexar os documentos Markdown no ChromaDB (necessário na primeira execução ou ao alterar docs/)
.\.venv\Scripts\python.exe ingest.py

# 2. Subir o servidor HTTP conectado ao front-end (http://127.0.0.1:8000)
.\.venv\Scripts\python.exe server.py
```

---

## Endpoints e Portas Locais

| Serviço | URL Local |
| :--- | :--- |
| **Front-end (React / Nginx)** | `http://localhost:5173` |
| **API Gateway (YARP)** | `http://localhost:5000` |
| **Catalog API** | `http://localhost:5188` |
| **Builder API** | `http://localhost:5189` |
| **Inventory API** | `http://localhost:5190` |
| **Order API** | `http://localhost:5191` |
| **Agente de Chat RAG** | `http://localhost:8000` |
| **RabbitMQ Management UI** | `http://localhost:15672` *(usuário `admin` / senha `password123`)* |
| **Mongo Express** | `http://localhost:8081` |
| **Redis Commander** | `http://localhost:8082` |
