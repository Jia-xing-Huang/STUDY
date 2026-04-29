import re
from typing import List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ai_ask import ask_ai
from pdf_parser import build_graph_from_paragraphs, parse_pdf

app = FastAPI(title="MVP AI助教后端")

# CORS 设置，允许前端访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class GraphPreviewRequest(BaseModel):
    text: Optional[str] = None
    paragraphs: Optional[List[str]] = None


@app.post("/api/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="只支持 PDF 文件")
    graph_data = parse_pdf(file)
    return {"success": True, "graph_data": graph_data}


@app.post("/api/graph/preview")
async def preview_graph(payload: GraphPreviewRequest):
    paragraphs = payload.paragraphs or []
    if not paragraphs and payload.text:
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n+", payload.text) if part.strip()]

    if not paragraphs:
        raise HTTPException(status_code=400, detail="请提供 paragraphs 或 text 进行预览")

    graph_data = build_graph_from_paragraphs(
        [
            {"id": f"node_{index}", "content": paragraph, "type": "paragraph"}
            for index, paragraph in enumerate(paragraphs, start=1)
        ]
    )
    return {"success": True, "graph_data": graph_data}


@app.post("/api/ask")
async def ask_node(node_text: str, node_id: str, node_label: str = None):
    if not node_text:
        raise HTTPException(status_code=400, detail="必须提供节点文本")
    try:
        question = ask_ai(node_text, node_label)
        return {"success": True, "question": question}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
