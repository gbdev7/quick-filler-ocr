import os
import uuid
import re
import json
from typing import Dict, Any, Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
import pdfplumber
from pdf2image import convert_from_path
import pytesseract
import pandas as pd
import openpyxl
from openpyxl.styles import PatternFill, Font

app = FastAPI(title="Quick Filler - Transcritor de PDFs")

# Permite acesso do Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Armazenamento em memória simples
DB: Dict[str, Dict[str, Any]] = {}
UPLOADS_DIR = "uploads"
os.makedirs(UPLOADS_DIR, exist_ok=True)

@app.get("/healthz")
def health_check():
    return {"status": "ok"}

# --- PARSERS & OCR ---

def extract_text_from_pdf_page(page, page_image=None) -> str:
    """Tenta extrair texto direto do PDF; se vazio ou insuficiente, aplica OCR."""
    text = page.extract_text() or ""
    if not text.strip() and page_image:
        text = pytesseract.image_to_string(page_image, lang='por')
    return text

def parse_cartao_ponto(file_path: str) -> Dict[str, Any]:
    pages_data = []
    images = convert_from_path(file_path)
    
    with pdfplumber.open(file_path) as pdf:
        for idx, page in enumerate(pdf.pages):
            img = images[idx] if idx < len(images) else None
            text = extract_text_from_pdf_page(page, img)
            
            days = []
            lines = text.split('\n')
            
            date_pattern = re.compile(r'(\d{2}/\d{2}/\d{2,4})')
            time_pattern = re.compile(r'([\d\?]{2}:[\d\?]{2})')
            
            for line in lines:
                date_match = date_pattern.search(line)
                if date_match:
                    date_raw = date_match.group(1)
                    times = time_pattern.findall(line[date_match.end():])
                    
                    punches = []
                    for i, t in enumerate(times):
                        kind = "IN" if i % 2 == 0 else "OUT"
                        punches.append({
                            "kind": kind,
                            "time_raw": t,
                            "time_hhmm": t
                        })
                    
                    days.append({
                        "date_raw": date_raw,
                        "punches": punches
                    })
            
            pages_data.append({
                "page": idx + 1,
                "days": days
            })
            
    return {"pages": pages_data}

def parse_holerite(file_path: str) -> Dict[str, Any]:
    pages_data = []
    images = convert_from_path(file_path)
    
    # Nomes conhecidos para identificar a seção de bases e totais
    BASE_KEYWORDS = [
        "BASE INSS", "BASE IR", "BASE CALC", "FGTS", 
        "TOTAL VENCIMENTOS", "TOTAL DESCONTOS", "VALOR LÍQUIDO", "LIQUIDO A RECEBER"
    ]
    
    # Padrão regex para valores monetários BR aceitando '?' para caracteres duvidosos
    val_pattern = re.compile(r'[\d\?]{1,3}(?:\.[\d\?]{3})*,[\d\?]{2}')
    
    with pdfplumber.open(file_path) as pdf:
        for idx, page in enumerate(pdf.pages):
            img = images[idx] if idx < len(images) else None
            text = extract_text_from_pdf_page(page, img)
            
            # Tenta identificar Mês/Ano da competência (ex: 03/2026 ou 03-2026)
            comp_match = re.search(r'(\d{2})[/-](\d{4})', text)
            if comp_match:
                month = comp_match.group(1)
                year = comp_match.group(2)
            else:
                month = "01"
                year = "2026"
            
            fields = []
            bases = []
            
            lines = text.split('\n')
            for line in lines:
                line_str = line.strip()
                if not line_str:
                    continue
                
                line_upper = line_str.upper()
                
                # Verifica se a linha pertence à seção de Bases/Totais
                is_base = any(b_key in line_upper for b_key in BASE_KEYWORDS)
                
                if is_base:
                    # Extrai todos os pares rótulo-valor na linha de bases
                    vals = list(val_pattern.finditer(line_str))
                    if vals:
                        last_idx = 0
                        for match in vals:
                            val = match.group(0)
                            start = match.start()
                            lbl = line_str[last_idx:start].strip()
                            # Limpa caracteres residuais no rótulo
                            lbl = re.sub(r'[:\-_]+$', '', lbl).strip()
                            if lbl:
                                bases.append({"label": lbl, "value": val})
                            last_idx = match.end()
                else:
                    vals = val_pattern.findall(line_str)
                    if vals:
                        # Tenta capturar código numérico do item (3 a 5 dígitos no início)
                        code_match = re.search(r'^\b\d{3,5}\b', line_str)
                        code = code_match.group(0) if code_match else ""
                        
                        val = vals[-1] # Último valor monetário costuma ser o valor da verba
                        ref = vals[-2] if len(vals) > 1 else "" # Penúltimo costuma ser a referência
                        
                        # Extrai a descrição (label) removendo código e valores
                        label = line_str
                        if code:
                            label = label.replace(code, "", 1)
                        for v in vals:
                            label = label.replace(v, "")
                        
                        # Limpeza de caracteres soltos
                        label = re.sub(r'\s+', ' ', label).strip()
                        
                        if label:
                            fields.append({
                                "code": code,
                                "label": label,
                                "reference": ref,
                                "value": val
                            })
            
            pages_data.append({
                "page": idx + 1,
                "year": year,
                "month": month,
                "fields": fields,
                "bases": bases
            })
            
    return {"pages": pages_data}

def process_file_task(job_id: str, file_path: str, tipo: str):
    try:
        if tipo == "cartao-ponto":
            result = parse_cartao_ponto(file_path)
        else:
            result = parse_holerite(file_path)
            
        DB[job_id]["status"] = "concluido"
        DB[job_id]["value"] = result
    except Exception as e:
        DB[job_id]["status"] = "erro"
        DB[job_id]["erro"] = str(e)

# --- ROTAS OBRIGATÓRIAS DO CONTRATO HTTP ---

@app.post("/api/transcricoes", status_code=202)
async def create_transcricao(
    background_tasks: BackgroundTasks,
    arquivo: UploadFile = File(...),
    tipo: str = Form(...)
):
    if not arquivo.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Apenas arquivos PDF são permitidos.")
        
    job_id = str(uuid.uuid4())
    save_path = os.path.join(UPLOADS_DIR, f"{job_id}.pdf")
    
    content = await arquivo.read()
    if len(content) > 15 * 1024 * 1024: # Limite de 15MB
        raise HTTPException(status_code=400, detail="Arquivo muito grande (Máximo 15MB).")
        
    with open(save_path, "wb") as f:
        f.write(content)
        
    DB[job_id] = {
        "id": job_id,
        "tipo": tipo,
        "status": "processando",
        "erro": None,
        "value": None,
        "file_path": save_path
    }
    
    background_tasks.add_task(process_file_task, job_id, save_path, tipo)
    return {"id": job_id}

@app.get("/api/transcricoes/{job_id}")
def get_transcricao(job_id: str):
    if job_id not in DB:
        raise HTTPException(status_code=404, detail="Transcrição não encontrada.")
    job = DB[job_id]
    return {
        "id": job["id"],
        "tipo": job["tipo"],
        "status": job["status"],
        "erro": job["erro"],
        "value": job["value"]
    }

@app.put("/api/transcricoes/{job_id}")
def update_transcricao(job_id: str, payload: Dict[str, Any]):
    if job_id not in DB:
        raise HTTPException(status_code=404, detail="Transcrição não encontrada.")
    if "value" in payload:
        DB[job_id]["value"] = payload["value"]
    return {"status": "ok"}

@app.get("/api/transcricoes/{job_id}/planilha")
def export_planilha(job_id: str, formato: str = "xlsx"):
    if job_id not in DB or DB[job_id]["status"] != "concluido":
        raise HTTPException(status_code=400, detail="Transcrição não concluída ou inválida.")
        
    data = DB[job_id]["value"]
    tipo = DB[job_id]["tipo"]
    fmt = formato.lower()
    
    # Exportação em formato JSON puro
    if fmt == "json":
        return Response(
            content=json.dumps(data, ensure_ascii=False, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=transcricao_{job_id}.json"}
        )

    # Construção da tabela de dados
    rows = []
    if tipo == "cartao-ponto":
        for page in data.get("pages", []):
            for day in page.get("days", []):
                r = {"Data": day.get("date_raw", "")}
                punches = day.get("punches", [])
                for idx, p in enumerate(punches):
                    col_label = f"{'Entrada' if p.get('kind') == 'IN' else 'Saída'} {(idx // 2) + 1}"
                    r[col_label] = p.get("time_hhmm", "")
                rows.append(r)
        df = pd.DataFrame(rows)
    else:
        # Holerite
        verbas_labels = []
        for page in data.get("pages", []):
            for f in page.get("fields", []):
                lbl = f.get("label")
                if lbl and lbl not in verbas_labels:
                    verbas_labels.append(lbl)
                    
        for page in data.get("pages", []):
            r = {
                "Pág.": page.get("page"),
                "Mês": page.get("month"),
                "Ano": page.get("year")
            }
            fields_map = {f.get("label"): f.get("value") for f in page.get("fields", [])}
            for lbl in verbas_labels:
                r[lbl] = fields_map.get(lbl, "")
            rows.append(r)
        df = pd.DataFrame(rows)

    # Exportação em CSV
    if fmt == "csv":
        csv_data = df.to_csv(index=False, encoding="utf-8-sig")
        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=transcricao_{job_id}.csv"}
        )

    # Exportação em XLSX (Excel)
    file_output = os.path.join(UPLOADS_DIR, f"{job_id}_export.xlsx")
    wb = openpyxl.Workbook()
    ws = wb.active
    
    header_fill = PatternFill(start_color="173772", end_color="173772", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    
    # Escreve cabeçalho
    headers = list(df.columns)
    ws.append(headers)
    
    # Escreve linhas
    for _, row in df.iterrows():
        ws.append(list(row.values))
        
    # Estiliza cabeçalho
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        
    wb.save(file_output)
    return FileResponse(file_output, filename=f"transcricao_{job_id}.xlsx")