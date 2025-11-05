from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, create_engine, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

app = FastAPI()

# --- Database setup ---
DATABASE_URL = "sqlite:///./users.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- Database model ---
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password = Column(String)
    texts = Column(JSON, default=list  )# ✅ array of texts

Base.metadata.create_all(bind=engine)

# --- Dependency ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Pydantic models ---
class RegisterRequest(BaseModel):
    username: str
    password: str

class LoginRequest(BaseModel):
    username: str
    password: str

class CodePush(BaseModel):
    username: str
    code: str

# --- Register route ---
@app.post("/register")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter_by(username=data.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already taken")

    new_user = User(username=data.username, password=data.password, texts=[])
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User registered successfully"}

# --- Login route ---
@app.post("/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(username=data.username).first()
    if not user or user.password != data.password:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return {
        "message": "Login successful",
        "username": user.username,
        "texts": user.texts,
    }

# --- Code push route ---
from sqlalchemy.orm.attributes import flag_modified

@app.post("/")
def transfer(data: CodePush, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(username=data.username).first()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    # Initialize list if empty
    if user.texts is None:
        user.texts = []

    # Append new code
    user.texts.append(data.code)

    # Mark the JSON field as changed
    flag_modified(user, "texts")

    # Save
    db.commit()
    db.refresh(user)

    return {
        "message": "Code added",
        "texts": user.texts
    }
