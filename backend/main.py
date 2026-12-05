import os, secrets, sqlite3, json, uuid, io
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Header
from fastapi.responses import StreamingResponse, HTMLResponse
from pydantic import BaseModel, Field
from backend.core import chunks, retrieve, answer
from backend.observability import METRICS, ObservabilityMiddleware
from fastapi.responses import PlainTextResponse
app=FastAPI(title='NeuroFlow development baseline')
app.add_middleware(ObservabilityMiddleware)
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(CORSMiddleware,
    allow_origins=[o for o in os.getenv('CORS_ORIGINS', '').split(',') if o],
    allow_methods=['GET', 'POST'], allow_headers=['Authorization', 'Content-Type'])
DB=os.getenv('NEUROFLOW_DB','neuroflow.db')
def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute('CREATE TABLE IF NOT EXISTS chunks (chunk_id TEXT PRIMARY KEY, document_id TEXT, title TEXT, text TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS queries (id TEXT PRIMARY KEY, result TEXT)')
    return c

def auth(authorization: str=Header(default='')):
    token=os.getenv('NEUROFLOW_TOKEN','')
    if not token: raise HTTPException(503,'Configure NEUROFLOW_TOKEN')
    if not secrets.compare_digest(authorization,'Bearer '+token): raise HTTPException(401,'Unauthorized')

@app.get('/metrics',response_class=PlainTextResponse,dependencies=[Depends(auth)])
def metrics(): return METRICS.render()

@app.get('/health')
def health(): return {'status':'ok'}

@app.post('/ingest',status_code=202,dependencies=[Depends(auth)])
async def ingest(file: UploadFile=File(...)):
    raw=await file.read(5_000_001)
    if len(raw)>5_000_000: raise HTTPException(413,'File too large')
    suffix=Path(file.filename or '').suffix.lower()
    try:
        if suffix=='.pdf':
            from pypdf import PdfReader
            text='\n'.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(raw)).pages)
        elif suffix=='.docx':
            from docx import Document
            text='\n'.join(p.text for p in Document(io.BytesIO(raw)).paragraphs)
        elif suffix in ('.txt','.csv','.md'): text=raw.decode('utf-8')
        else: raise HTTPException(415,'Unsupported file')
    except HTTPException: raise
    except Exception: raise HTTPException(422,'Cannot extract text')
    if not text.strip(): raise HTTPException(422,'No extractable text')
    doc=uuid.uuid4().hex
    with connect() as c:
        c.executemany('INSERT INTO chunks VALUES (?,?,?,?)',[(uuid.uuid4().hex,doc,file.filename,t) for t in chunks(text)])
    return {'document_id':doc,'status':'completed'}

class Query(BaseModel):
    query:str=Field(min_length=1,max_length=20000)
    top_k:int=Field(default=8,ge=1,le=50)
    context_token_limit:int=Field(default=6000,ge=1,le=12000)

@app.post('/query',status_code=202,dependencies=[Depends(auth)])
def query(body:Query):
    with connect() as c:
        records=[dict(r) for r in c.execute('SELECT * FROM chunks')]
        text,sources=answer(body.query,retrieve(body.query,records,body.top_k),body.context_token_limit)
        q=uuid.uuid4().hex
        c.execute('INSERT INTO queries VALUES (?,?)',(q,json.dumps({'answer':text,'sources':sources,'model':'extractive-baseline'})))
    return {'query_id':q,'status':'completed','stream_url':f'/query/{q}/stream','status_url':f'/query/{q}'}

@app.get('/query/{qid}',dependencies=[Depends(auth)])
def result(qid:str):
    with connect() as c: row=c.execute('SELECT result FROM queries WHERE id=?',(qid,)).fetchone()
    if not row: raise HTTPException(404,'Query not found')
    return json.loads(row[0])

@app.get('/query/{qid}/stream',dependencies=[Depends(auth)])
def stream(qid:str):
    r=result(qid)
    def events():
        for event,data in [('status',{'status':'completed'}),('sources',{'sources':r['sources']}),('token',{'text':r['answer']}),('done',r)]:
            yield f'event: {event}\ndata: {json.dumps(dict(data,query_id=qid))}\n\n'
    return StreamingResponse(events(),media_type='text/event-stream')

@app.get('/',response_class=HTMLResponse)
def home(): return Path('frontend/index.html').read_text()
