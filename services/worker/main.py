import asyncio
from nexus import db
from nexus.main import worker_loop
if __name__=="__main__":
    db.init_db()
    asyncio.run(worker_loop())
