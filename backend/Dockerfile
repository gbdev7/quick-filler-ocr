# Usa uma imagem oficial e leve do Python
FROM python:3.11-slim

# Evita que o Python escreva arquivos .pyc e força o buffer de saída (logs em tempo real)
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Instala as dependências de sistema necessárias para OCR e leitura de PDFs
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-por \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

# Define o diretório de trabalho na imagem
WORKDIR /app

# Copia os requisitos e instala as bibliotecas Python
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copia todo o código do backend para o container
COPY . /app/

# Cria o diretório de uploads garantindo que existirá
RUN mkdir -p /app/uploads

# Expõe a porta 8000 da aplicação
EXPOSE 8000

# Comando para iniciar a API FastAPI via Uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]