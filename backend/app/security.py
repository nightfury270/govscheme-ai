import os
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .database import get_db
from .models import User

SECRET_KEY = os.getenv('SECRET_KEY', 'govscheme-local-development-only-change-before-deployment')
if os.getenv('ENVIRONMENT', 'development').lower() == 'production' and len(SECRET_KEY) < 32:
    raise RuntimeError('Set a strong SECRET_KEY (at least 32 characters) in production')
ALGORITHM = 'HS256'
pwd = CryptContext(schemes=['bcrypt'], deprecated='auto')
oauth = OAuth2PasswordBearer(tokenUrl='/api/auth/login')
def hash_password(p): return pwd.hash(p)
def verify_password(p, h): return pwd.verify(p, h)
def create_token(user):
    return jwt.encode({'sub': str(user.id), 'exp': datetime.now(timezone.utc)+timedelta(hours=12), 'role': user.role}, SECRET_KEY, algorithm=ALGORITHM)
def current_user(token: str = Depends(oauth), db: Session = Depends(get_db)):
    try: uid = int(jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])['sub'])
    except (Exception,): raise HTTPException(401, 'Invalid or expired session')
    user = db.get(User, uid)
    if not user: raise HTTPException(401, 'Account not found')
    return user
def admin_user(user=Depends(current_user)):
    if user.role != 'admin': raise HTTPException(403, 'Administrator access required')
    return user
