import hashlib
import io
import math
import re
import os
from functools import lru_cache
from pgvector.sqlalchemy import Vector
from sqlalchemy import cast
from sqlalchemy import select, func
from pypdf import PdfReader
from nexus.db import Document, Chunk

MAX_BYTES=2*1024*1024
def parse(name, raw):
    if len(raw)>MAX_BYTES:
        raise ValueError("file exceeds 2 MiB")
    suffix=name.rsplit(".",1)[-1].lower()
    if suffix=="pdf":
        reader=PdfReader(io.BytesIO(raw))
        if len(reader.pages)>100:
            raise ValueError("PDF exceeds 100 pages")
        return "\n".join(p.extract_text() or "" for p in reader.pages)
    if suffix in {"txt","md","csv"}:
        return raw.decode("utf-8")
    raise ValueError("supported formats: PDF, TXT, MD, CSV")

def words(text):
    return re.findall(r"[a-z0-9]+",text.lower())

@lru_cache(maxsize=1)
def semantic_model():
    from fastembed import TextEmbedding
    return TextEmbedding(model_name="sentence-transformers/all-MiniLM-L6-v2",threads=2)

def embed(text):
    if os.getenv("NEXUS_EMBEDDINGS")=="semantic":
        return next(iter(semantic_model().embed([text]))).tolist()

    # Deterministic lexical feature hashing, not a learned semantic model.
    v=[0.0]*384
    for w in words(text):
        i=int.from_bytes(hashlib.sha256(w.encode()).digest()[:2],"big")%384
        v[i]+=1
    length=math.sqrt(sum(x*x for x in v)) or 1
    return [x/length for x in v]

def ingest(db, tenant, name, text, chunk_size=800):
    if not text.strip():
        raise ValueError("empty document")
    digest=hashlib.sha256(text.encode()).hexdigest()
    existing=db.scalar(select(Document).where(Document.workspace_id==tenant,Document.name==name,Document.digest==digest))
    if existing: return existing
    version=(db.scalar(select(func.max(Document.version)).where(Document.workspace_id==tenant,Document.name==name)) or 0)+1
    doc=Document(workspace_id=tenant,name=name,version=version,digest=digest)
    db.add(doc); db.flush()
    for i,start in enumerate(range(0,len(text),chunk_size-100)):
        piece=text[start:start+chunk_size]
        db.add(Chunk(document_id=doc.id,ordinal=i,text=piece,embedding=embed(piece)))
        if start+chunk_size>=len(text): break
    return doc

def retrieve(db, tenant, query, limit=4, document=None):
    query_words=set(words(query)); q=embed(query)
    statement=select(Chunk,Document).join(Document).where(Document.workspace_id==tenant)
    if document: statement=statement.where(Document.name==document)
    hits=[]
    if db.get_bind().dialect.name=="postgresql":
        # Tenant predicate applied before vector ranking in the database.
        statement=statement.order_by(cast(Chunk.embedding,Vector(384)).cosine_distance(q)).limit(100)
    else:
        statement=statement.limit(5000)
    for ch,doc in db.execute(statement):
        keyword=len(query_words & set(words(ch.text)))/max(1,len(query_words))
        vector=sum(a*b for a,b in zip(q,ch.embedding))
        score=(0.25*keyword+0.75*vector) if os.getenv("NEXUS_EMBEDDINGS")=="semantic" else (0.6*keyword+0.4*vector)
        if score>0:
            hits.append({"source":doc.name,"document_id":doc.id,"version":doc.version,"chunk":ch.ordinal,"text":ch.text,"score":round(score,4),"untrusted":True})
    return sorted(hits,key=lambda h:h["score"],reverse=True)[:limit]
