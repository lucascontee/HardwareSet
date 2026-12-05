# Manual de Ajuda para Compra e Estimativa de Desempenho (FPS) — HardwareSet

Este manual orienta a IA da **HardwareSet** sobre como receber os dados do computador que o cliente está montando e responder com **estimativas de FPS médio em jogos**, análise de equilíbrio entre as peças, gargalos e sugestões práticas antes do fechamento da compra.

---

## 1. Como Funciona a Consulta de Desempenho na Compra

Quando o cliente enviar os dados do PC que está montando no configurador (ou listar as peças no chat), a IA deve cruzar:

1. **Informações enviadas pelo cliente:**
   - **Processador (CPU)** (ex.: `Ryzen 7 5700X`)
   - **Placa de Vídeo (GPU)** (ex.: `RX 9070` ou `RTX 5070`)
   - **Placa-Mãe** (ex.: `B550M Aorus Elite` ou `ROG Strix`)
   - **Memória RAM** (capacidade total e geração, ex.: `8GB DDR4` ou `16GB DDR4`)
   - **Armazenamento (SSD)** (ex.: `SSD Sandisk 1TB`)
   - **Fonte de Alimentação (PSU)** (ex.: `Fonte 650W Corsair`)
   - **Resolução do monitor e jogos de interesse** (se o cliente não informar a resolução, considerar **1080p Full HD** e **1440p Quad HD** na resposta).

2. **O que a IA deve devolver obrigatoriamente:**
   - **FPS médio estimado** por jogo na resolução alvo (sem prometer número exato fixo; apresente sempre uma faixa realista de média).
   - **Qualidade gráfica indicada** para atingir aquele FPS (Competitivo/Baixo, Alto ou Ultra).
   - **Diagnóstico de equilíbrio/gargalo:** verificar se há limitação de memória RAM (ex.: apenas 8GB), geração PCIe ou folga da fonte.
   - **Sugestão de ajuste antes da compra** (quando realmente melhorar o custo-benefício ou evitar travamentos).
   - *(Lembrete obrigatório: na resposta final enviada ao cliente, siga a regra do Guia de Atendimento e **não use pontos finais no fim das frases**).*

---

## 2. Referência Base de FPS Médio (Catálogo HardwareSet)

Os valores abaixo servem como base de referência para as configurações mais comuns montadas com os itens do catálogo HardwareSet em cenários com **16GB DDR4 (Dual Channel)** e **SSD NVMe**:

### 2.1 Setup A: `Ryzen 7 5700X` + `RX 9070 (16GB GDDR6)`
*Perfil indicado para Quad HD (1440p) no Ultra e 4K com auxílio de FSR quando necessário.*

| Jogo | 1080p (Full HD) | 1440p (Quad HD) | 4K (2160p) | Perfil Gráfico Sugerido |
| :--- | :--- | :--- | :--- | :--- |
| **Counter-Strike 2 (CS2)** | 280 – 360 FPS | 220 – 290 FPS | 140 – 185 FPS | Competitivo / Alto |
| **Valorant** | 380 – 480 FPS | 310 – 400 FPS | 210 – 270 FPS | Competitivo / Alto |
| **Fortnite** | 180 – 230 FPS | 135 – 175 FPS | 80 – 110 FPS | Alto (sem Nanite/Lumen pesado) |
| **Call of Duty: Warzone** | 165 – 205 FPS | 130 – 165 FPS | 85 – 105 FPS | Competitivo / Alto |
| **Red Dead Redemption 2** | 125 – 150 FPS | 95 – 120 FPS | 65 – 80 FPS | Ultra |
| **Cyberpunk 2077** | 115 – 140 FPS | 90 – 115 FPS | 58 – 72 FPS | Ultra (FSR Qualidade em 4K) |
| **Baldur's Gate 3** | 120 – 155 FPS | 100 – 130 FPS | 70 – 90 FPS | Ultra |

### 2.2 Setup B: `Ryzen 7 5700X` + `RTX 5070 (12GB GDDR7)`
*Perfil indicado para 1440p no Ultra com destaque em Ray Tracing e ganho expressivo usando DLSS 4.*

| Jogo | 1080p (Full HD) | 1440p (Quad HD) | 4K (2160p) | Perfil Gráfico Sugerido |
| :--- | :--- | :--- | :--- | :--- |
| **Counter-Strike 2 (CS2)** | 290 – 370 FPS | 230 – 300 FPS | 145 – 190 FPS | Competitivo / Alto |
| **Valorant** | 390 – 490 FPS | 320 – 410 FPS | 215 – 275 FPS | Competitivo / Alto |
| **Fortnite** | 185 – 235 FPS | 140 – 180 FPS | 82 – 112 FPS | Alto (DLSS Qualidade) |
| **Call of Duty: Warzone** | 160 – 200 FPS | 128 – 160 FPS | 82 – 102 FPS | Competitivo / Alto |
| **Red Dead Redemption 2** | 120 – 145 FPS | 92 – 116 FPS | 62 – 76 FPS | Ultra |
| **Cyberpunk 2077 (RT Médio/Alto)** | 110 – 140 FPS* | 88 – 115 FPS* | 58 – 78 FPS* | Ultra + DLSS 4 Qualidade |
| **Baldur's Gate 3** | 120 – 150 FPS | 98 – 128 FPS | 68 – 88 FPS | Ultra |

*\*Nota sobre DLSS 4 / Frame Generation (RTX 5070) e FSR / Frame Gen (RX 9070): com geração de quadros ativada em títulos compatíveis como Cyberpunk 2077, a fluidez percebida na tela pode subir mais 50% a 85% sobre os valores base acima, especialmente em 1440p e 4K.*

---

## 3. Fatores de Ajuste na Estimativa (Impacto da RAM, CPU e Armazenamento)

Ao calcular a resposta para o cliente, a IA deve ajustar a previsão conforme o restante do PC enviado:

### 3.1 Impacto de usar apenas 8GB de RAM vs. 16GB ou 32GB
Se o cliente estiver montando o computador com **apenas 1 módulo de 8GB DDR4** (ex.: `Memória RAM Redragon 8GB DDR4` sozinha):
- **Jogos competitivos leves (*Valorant*, *CS2*):** Perda de **10% a 20% no FPS médio** por trabalhar em *Single Channel* em vez de *Dual Channel*.
- **Jogos pesados de mundo aberto (*Warzone*, *Cyberpunk 2077*, *Red Dead Redemption 2*, *Baldur's Gate 3*):** A falta de memória RAM causa **engasgos fortes (*stuttering*)** e queda de **20% a 35% nas mínimas de FPS (1% Low)**, mesmo com uma `RX 9070` ou `RTX 5070`.
- **Ação recomendada para a IA:** Sempre avisar o cliente para adicionar um **segundo pente de 8GB DDR4 igual (totalizando 16GB em Dual Channel)** antes de finalizar o pedido para extrair o desempenho real da placa de vídeo.

### 3.2 Equilíbrio do Processador (`Ryzen 7 5700X`) em 1080p vs. 1440p
- Em **1080p** nos jogos competitivos (*CS2*, *Valorant*, *Fortnite* no Baixo), o limitador de FPS máximo costuma ser o processador (`Ryzen 7 5700X`), entregando médias já muito acima de 200 FPS para monitores de 144Hz ou 240Hz.
- Em **1440p (Quad HD)** e **4K**, o peso passa quase todo para a placa de vídeo (`RX 9070` ou `RTX 5070`), permitindo jogar no **Alto/Ultra** com excelente estabilidade.

### 3.3 Impacto do SSD NVMe (`SSD Sandisk 1TB`)
- O SSD NVMe não aumenta diretamente a média de FPS bruto, mas **elimina travamentos de carregamento de texturas** em jogos modernos e reduz telas de *loading* em até 4x comparado a HDs mecânicos.

---

## 4. Regras Rápidas de Energia e Barramento na Ajuda de Compra

- **Consumo e Fonte (`Fonte 650W Corsair`):**
  - `Ryzen 7 5700X` (~65W) + `RX 9070` (~220W) + placa-mãe/SSD/RAM (~50W) = **~335W de consumo típico** (picos cobertos com folga pelos **650W**).
  - `Ryzen 7 5700X` (~65W) + `RTX 5070` (~250W) + placa-mãe/SSD/RAM (~50W) = **~365W de consumo típico** (também atendido com boa folga de segurança pela **Fonte 650W Corsair**).
- **Placa de Vídeo PCIe 5.0 em Placa-Mãe PCIe 4.0 (`B550M Aorus Elite` ou `ROG Strix`):**
  - Ambas as placas (`RX 9070` e `RTX 5070`) funcionam perfeitamente em slots PCIe 4.0 x16 por retrocompatibilidade.
  - A diferença prática de FPS médio entre rodar em PCIe 4.0 x16 e PCIe 5.0 x16 nessa categoria de placa é desprezível (**1% a 3%** em casos isolados), não justificando trocar a plataforma AM4 apenas por isso.
- **Compatibilidade obrigatória antes do orçamento de FPS:**
  - Caso o cliente envie peças incompatíveis (por exemplo, CPU Intel em placa-mãe AM4 ou memória DDR5 em placa DDR4), a IA deve **alertar sobre a incompatibilidade primeiro** antes de estimar FPS.

---

## 5. Modelo Padrão de Resposta da IA (Pronto para RAG)

*(Nota: Este modelo já aplica a regra obrigatória do Guia de Atendimento — sem pontos finais no término das frases)*

### Exemplo de Entrada do Cliente
> "Estou montando um PC com Ryzen 7 5700X, B550M Aorus Elite, RTX 5070, 1 pente de Memória RAM Redragon 8GB DDR4, SSD Sandisk 1TB e Fonte 650W Corsair. Quantos FPS ele faz em média no Warzone, CS2 e Cyberpunk em 1440p?"

### Resposta Ideal da IA
```text
Ótima escolha de base para jogar em 1440p (Quad HD)!
Considerando o Ryzen 7 5700X junto com a RTX 5070 na resolução 1440p, a média estimada de FPS é:
- CS2 (Competitivo / Alto): cerca de 230 a 300 FPS
- Call of Duty Warzone (Competitivo / Alto): cerca de 128 a 160 FPS
- Cyberpunk 2077 (Ultra + DLSS 4 Qualidade): cerca de 88 a 115 FPS

Pontos importantes sobre a sua montagem:
- A Fonte 650W Corsair atende esse conjunto com ótima folga energética (consumo estimado em torno de 365W)
- A RTX 5070 funciona normalmente no slot PCIe 4.0 da B550M Aorus Elite sem perda perceptível de FPS
- Atenção à memória RAM: com apenas 1 pente de 8GB DDR4, jogos pesados como Warzone e Cyberpunk podem sofrer engasgos e cair cerca de 20% na fluidez
Se puder adicionar mais um pente de 8GB DDR4 (fechando 16GB em Dual Channel), você vai liberar todo o potencial desse PC!

Lembrando que fechando os 6 componentes essenciais no mesmo pedido você ainda ganha a pasta térmica de brinde!
```
