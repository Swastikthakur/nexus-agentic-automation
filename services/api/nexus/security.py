import hashlib, hmac, secrets, time
from sqlalchemy import select
from fastapi import HTTPException, Header
from nexus import db

def password_hash(password, salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+":"+hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=2**14,r=8,p=1).hex()

def check(password, stored):
    return hmac.compare_digest(password_hash(password,stored.split(":")[0]),stored)

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def new_token(session,user,tenant):
    token=secrets.token_urlsafe(32)
    session.add(db.SessionToken(digest=digest(token),user_id=user,workspace_id=tenant,expires=time.time()+8*3600))
    return token

def actor(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401,"Authentication required")
    with db.Session() as s:
        token=s.get(db.SessionToken,digest(authorization[7:]))
        if not token or token.expires<time.time():
            raise HTTPException(401,"Invalid or expired session")
        role=s.get(db.Membership,(token.user_id,token.workspace_id))
        if not role: raise HTTPException(403,"Workspace membership required")
        return {"user":token.user_id,"tenant":token.workspace_id,"role":role.role}
