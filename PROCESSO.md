# Documentação do Processo & Uso de IA — Quick Filler

## 🛠️ Ferramentas Utilizadas e Suas Aplicações

* **Assistente IA (LLM / Gemini):** Utilizado do início ao fim como copiloto de desenvolvimento para:
  * Estruturação inicial do servidor FastAPI e endpoints REST exigidos no contrato HTTP.
  * Criação e ajuste de Expressões Regulares (`regex`) complexas para captura de valores monetários no formato brasileiro (`R$ X.XXX,XX`) e tolerância a caracteres duvidosos (`?`).
  * Estilização da interface legada em `index.html` e implementação da lógica de realce visual em CSS/JS (linhas amarelas para avisos/dúvidas e vermelhas para quebras de sequência lógica).
  * Escrita das configurações de containerização (`Dockerfile` e `docker-compose.yml`) com as dependências do Tesseract OCR e Poppler.
* **pdfplumber:** Extração de texto vetorial nativo em documentos PDF.
* **pytesseract & Tesseract OCR (Pacote `por`):** Motor de reconhecimento óptico de caracteres para páginas digitalizadas/imagem.
* **pandas & openpyxl:** Manipulação e geração dinâmica das planilhas de saída (`.xlsx` e `.csv`).

---

## 🛑 Pontos onde o Agente/IA Errou e Diagnóstico do Desvio

1. **Tentativa de Unificar `fields` e `bases` no Holerite:**
   * **O erro:** A IA inicialmente gerou um parser que jogava todas as linhas extraídas do Holerite na chave `fields`.
   * **Como percebi:** Ao revisar o contrato da API e a especificação do desafio, percebi que havia uma regra explícita proibindo que informações da seção de totais/bases contaminassem a lista de verbas principais (`fields`).
   * **Ação:** Intervim para separar rigidamente a busca, criando uma lista de palavras-chave (`BASE INSS`, `BASE IR`, `FGTS`, `VALOR LÍQUIDO`, etc.) para direcionar esses pares obrigatoriamente para a chave `bases`.

2. **Sugestão de Conversão para `float` em Valores Monetários:**
   * **O erro:** O modelo sugeriu converter valores extraídos como `"3.059,94"` para `float` (`3059.94`) sob a justificativa de facilitar os cálculos e exportações.
   * **Como percebi:** Identifiquei dois problemas críticos: 1) o contrato exigia a preservação exata da string original; 2) o Tesseract por vezes insere o caractere `?` em dígitos duvidosos (ex: `3.05?9,94`), o que quebraria qualquer conversão para número primitivo.
   * **Ação:** Rejeitei a conversão numérica e forcei a manutenção do dado como `string` com a máscara original.

3. **Mapeamento Genérico dos Rótulos de Verba (Concatenação de Linha):**
   * **O erro:** Para linhas de tabela no PDF com mais de uma coluna, o prompt inicial da IA fez com que ela juntasse múltiplos textos de uma mesma linha em um único `label` gigante (ex: `"REMUNERAÇÕES 290 VA Funcionario 0 BASEDECALCULODOINSS"`).
   * **Como percebi:** Ao visualizar a tabela gerada no frontend (`index.html`), o cabeçalho ficou ilegível e com múltiplos conceitos misturados em uma só coluna.
   * **Ação:** Ajustei a lógica de quebra de linha para isolar os códigos das verbas e truncar padrões de totais residuais.

---

## ✍️ O que foi Reescrevendo/Ajustado à Mão e Por Quê

1. **Algoritmo de Destaque Visual no Frontend (`index.html`):**
   * *Por quê:* A IA gerou condicionais genéricas de estilização. Reescrevi a lógica em JavaScript para garimpar a estrutura do JSON e aplicar a prioridade estrita de cores: o destaque de **vermelho (`.danger`)** para quebras na sequência de meses/datas sobressai sobre o **amarelo (`.warning`)** de caracteres duvidosos (`?`) ou batidas ímpares.
2. **Exportador Dinâmico Multi-formato (`/planilha`):**
   * *Por quê:* A sugestão inicial da IA tratava apenas a geração de `.xlsx`. Reescrevi o endpoint para aceitar o parâmetro `?formato=xlsx|csv|json`, permitindo o download direto no formato especificado pelo cliente conforme o contrato HTTP.
3. **Regex de Captura Monetária com Tolerância a Falhas:**
   * *Por quê:* O padrão de `regex` nativo não cobria cenários em que o OCR errava um único dígito. Reescrevi a classe de caracteres para aceitar explicitamente `[\d\?]`, permitindo rastrear o valor mesmo com ruído de digitalização.

---

## 💬 Perguntas Reflexivas

### 1. Cite 3 decisões em que havia mais de uma resposta razoável. Por que escolheu essa?

* **Decisão 1: Uso de Tesseract OCR Local (Docker) vs. API Externa de LLM Visual (ex: GPT-4o / Claude Vision):**
  * *Alternativas:* Usar uma API paga de visão computacional traria uma precisão de leitura próxima de 100% sem necessidade de regex.
  * *Por que escolhi o Tesseract Local:* Para garantir que a aplicação fosse **100% autônoma, gratuita e reproduzível** no ambiente do avaliador via `docker compose up`, sem dependência de chaves de API secretas, cotas de terceiros ou custos por requisição.
* **Decisão 2: Armazenamento em Memória (Dicionário Python) vs. Banco de Dados Relacional (SQLite/PostgreSQL):**
  * *Alternativas:* Implementar um banco relacional garantiria persistência após o restart do container.
  * *Por que escolhi em memória:* A especificação do desafio permitia o uso de armazenamento simplificado. Optar por dicionário em memória reduziu drasticamente o *overhead* de migrations e ORM, permitindo focar a energia no cumprimento exato das regras de parsing e na usabilidade da interface dentro do tempo do desafio.
* **Decisão 3: Estrutura da Tabela do Holerite (Colunas Dinâmicas por Verba vs. Tabela Chave-Valor Fixa):**
  * *Alternativas:* Exibir uma tabela simples de 2 colunas (`Verba` | `Valor`) para cada página.
  * *Por que escolhi Colunas Dinâmicas:* Mapear todas as verbas existentes nos documentos e transformar cada verba em uma coluna do Excel/Tabela facilita enormemente a comparação mês a mês pelo usuário final, aproximando a solução de uma ferramenta real de auditoria de folha.

---

### 2. O que na sua solução quebra primeiro em produção?

**A estratégia de parsing baseada em layout e Expressões Regulares (Regex).**

Se a solução for implantada em produção e receber um holerite de um modelo/sistema diferente (por exemplo, um layout onde o código da verba fica à direita, ou a referência fica na linha de baixo), o parser baseado em heurística de texto falhará na extração dos rótulos e colunas. Em produção, variações de fontes, documentos inclinados, rasurados ou digitalizados em baixíssima resolução (abaixo de 150 DPI) degradariam a qualidade do OCR do Tesseract, gerando excesso de `?` e exigindo intervenção manual constante na interface de revisão.

---

### 3. Onde você não confia no que entregou?

Não confio totalmente na **resiliência da extração de rótulos (`labels`) de verbas em holerites com layouts não-padronizados ou colunas sobrepostas**.

Como o Tesseract OCR nem sempre preserva o espaçamento horizontal exato em PDFs digitalizados, há cenários em que o texto da descrição da verba se funde com o valor da referência ou com o valor do provento/desconto. Embora tenhamos tratado as bases conhecidas (`Base INSS`, `Base IR`, etc.) e mantido o caractere `?` para garantir que o usuário veja a dúvida na interface (linha amarela), o parser de texto bruteforce não possui inteligência semântica para entender o contexto do documento se o layout mudar drasticamente. Para um ambiente de produção crítico, o ideal seria evoluir para um modelo de *LayoutLM* ou *Document AI*.