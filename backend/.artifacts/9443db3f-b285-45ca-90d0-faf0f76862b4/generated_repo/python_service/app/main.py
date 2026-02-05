import os
from fastapi import FastAPI, Depends, HTTPException, status, Security
from fastapi.security import OAuth2PasswordBearer, SecurityScopes
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ValidationError
from typing import List, Optional
from datetime import datetime, timedelta
import jwt
from passlib.context import CryptContext
from starlette.requests import Request
import logging
from logging.handlers import RotatingFileHandler
from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session
from dotenv import load_dotenv

load_dotenv()

# Setup logging for audit trails
logger = logging.getLogger("audit")
logger.setLevel(logging.INFO)
handler = RotatingFileHandler("audit.log", maxBytes=10485760, backupCount=5)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost/procurementdb")

engine = create_engine(DATABASE_URL, connect_args={})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = os.getenv("SECRET_KEY", "supersecretkey")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token", scopes={
    "admin": "Admin access",
    "user": "User access"
})

# Models
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, nullable=False)  # e.g., 'admin', 'user'

class PurchaseRequest(Base):
    __tablename__ = "purchase_requests"
    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(String, nullable=False)
    product_id = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)
    requested_by = Column(String, ForeignKey('users.username'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

# Pydantic schemas
class TokenData(BaseModel):
    username: Optional[str] = None
    scopes: List[str] = []

class Token(BaseModel):
    access_token: str
    token_type: str

class UserInDB(User):
    hashed_password: str

class UserCreate(BaseModel):
    username: str
    password: str
    role: str

class PurchaseItem(BaseModel):
    productId: str
    quantity: int

class PurchaseRequestCreate(BaseModel):
    vendorId: str
    items: List[PurchaseItem]
    requestedBy: str

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Utility functions

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def get_user(db: Session, username: str):
    return db.query(User).filter(User.username == username).first()

def authenticate_user(db: Session, username: str, password: str):
    user = get_user(db, username)
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(security_scopes: SecurityScopes, token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    if security_scopes.scopes:
        authenticate_value = f'Bearer scope="{' '.join(security_scopes.scopes)}"'
    else:
        authenticate_value = f"Bearer"
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": authenticate_value},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_scopes = payload.get("scopes", [])
        token_data = TokenData(username=username, scopes=token_scopes)
    except (jwt.PyJWTError, ValidationError):
        raise credentials_exception
    user = get_user(db, username=token_data.username)
    if user is None:
        raise credentials_exception
    for scope in security_scopes.scopes:
        if scope not in token_data.scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions",
                headers={"WWW-Authenticate": authenticate_value},
            )
    return user

app = FastAPI()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://localhost", "https://yourfrontenddomain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: Request, db: Session = Depends(get_db)):
    form = await form_data.form()
    username = form.get("username")
    password = form.get("password")
    # Authenticate user
    user = authenticate_user(db, username, password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Here implement MFA check - for prototype, assume MFA passed
    # In production, integrate TOTP or hardware token verification

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username, "scopes": [user.role]}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/purchase-requests", status_code=201)
async def create_purchase_request(purchase_request: PurchaseRequestCreate, current_user: User = Security(get_current_user, scopes=["user"]), db: Session = Depends(get_db)):
    # RBAC enforcement: only users with 'user' or 'admin' role can create
    if current_user.role not in ["user", "admin"]:
        raise HTTPException(status_code=403, detail="Not authorized to create purchase requests")

    # Create purchase requests for each item
    for item in purchase_request.items:
        pr = PurchaseRequest(
            vendor_id=purchase_request.vendorId,
            product_id=item.productId,
            quantity=item.quantity,
            requested_by=current_user.username
        )
        db.add(pr)
    db.commit()

    # Audit logging
    logger.info(f"Purchase request created by {current_user.username} for vendor {purchase_request.vendorId} with items {purchase_request.items}")

    return {"message": "Purchase request created successfully"}

@app.get("/purchase-requests/latest")
async def get_latest_purchase_request(current_user: User = Security(get_current_user, scopes=["user"]), db: Session = Depends(get_db)):
    pr = db.query(PurchaseRequest).order_by(PurchaseRequest.created_at.desc()).first()
    if not pr:
        raise HTTPException(status_code=404, detail="No purchase requests found")
    # RBAC: only admin or user can read
    if current_user.role not in ["user", "admin"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    return {
        "id": pr.id,
        "vendorId": pr.vendor_id,
        "productId": pr.product_id,
        "quantity": pr.quantity,
        "requestedBy": pr.requested_by,
        "createdAt": pr.created_at.isoformat()
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
