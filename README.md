# ⚡ Quick Filler — Transcritor Automático de Holerites e Cartões de Ponto

O **Quick Filler** é uma solução completa para automação de leitura, transcrição e revisão de documentos trabalhistas (Holerites e Cartões de Ponto) em formato PDF. A ferramenta combina visão computacional via OCR, parsing estruturado de dados via FastAPI e uma interface interativa para auditoria e exportação em múltiplos formatos (`.xlsx`, `.csv` e `.json`).

---

## 🚀 Principais Funcionalidades

- **Processamento Assíncrono:** Envio de arquivos sem travamento da interface com acompanhamento em tempo real via *polling*.
- **Extração Híbrida (Texto Vetorial + OCR):** Leitura nativa via `pdfplumber` e fallback para `pytesseract` em páginas digitalizadas em imagem.
- **Isolamento de Regras de Negócio:** Separação estrita entre verbas/rubricas e totais/bases de cálculo no Holerite.
- **Validação e Destaque Visual:**
  - 🟡 **Destaque Amarelo:** Identificação de incertezas (`?`), batidas ímpares no cartão de ponto ou páginas sem dados.
  - 🔴 **Destaque Vermelho:** Alerta de quebra na sequência lógica temporal dos meses/competências.
- **Interface Editável e Exportação:** Tabela responsiva com edição direta nas células e download instantâneo nos formatos Excel, CSV e JSON.

---

## 🛠️ Tecnologias Utilizadas

- **Backend:** Python 3.11, FastAPI, Uvicorn, Pydantic.
- **Leitura & OCR:** Tesseract OCR (Pacote `por`), Poppler, `pdfplumber`, `pytesseract`, `pdf2image`.
- **Exportação de Dados:** `pandas`, `openpyxl`.
- **Frontend:** HTML5, CSS3, JavaScript (Vanilla ES6+).
- **Infraestrutura:** Docker, Docker Compose.

---

## 📂 Arquitetura do Repositório

```text
PROJETO QUICKFAST/
├── backend/                # Servidor API FastAPI e rotas de OCR
│   ├── main.py             # Código principal da aplicação
│   ├── Dockerfile          # Imagem Python + Tesseract + Poppler
│   └── requirements.txt    # Dependências do projeto
├── frontend/               # Interface Web para visualização e edição
│   └── index.html          # Dashboard interativo com visualizador PDF
├── docker-compose.yml      # Orquestração do container Backend
├── PROCESSO.md             # Documentação de uso de IA, decisões e análise crítica
├── SOLUCAO.md              # Escolhas arquiteturais, limitações e retenção de dados
└── README.md               # Apresentação do projeto

## ⚙️ Como Executar a Aplicação
```
Pré-requisitos
Docker e Docker Compose instalados.

Passo a Passo
Clone o repositório:

Bash
git clone [https://github.com/SEU_USUARIO/quick-filler](https://github.com/SEU_USUARIO/quick-filler).
cd quick-filler
Suba o ambiente via Docker Compose:

Bash
docker compose up --build
Acesse a aplicação:

Backend API Docs (Swagger): http://localhost:8000/docs

Frontend (Interface): Abra o arquivo frontend/index.html em qualquer navegador.

📑 Documentação Detalhada
Para conferir a análise técnica e o racional de desenvolvimento, acesse os relatórios dedicados:

📖 PROCESSO.md: Relatório sobre o uso de Inteligência Artificial, pontos de correção manual, decisões tomadas e respostas às perguntas reflexivas da banca.

🛠️ SOLUCAO.md: Apresentação das escolhas técnicas, políticas de retenção de dados e limitações em ambiente de produção.
