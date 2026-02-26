from sqlalchemy.dialects.mysql import LONGTEXT
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.declarative import declarative_base
from typing import Optional

# ==========================================
# 1. KONFIGURASI DATABASE MYSQL
# ==========================================
SQLALCHEMY_DATABASE_URL = "mysql+pymysql://root:@localhost/simasber_db"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ==========================================
# 2. MEMBUAT STRUKTUR TABEL (Blueprint)
# ==========================================
# Tabel 1: Akun Petugas
class UserDB(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    nama = Column(String(100))
    nip = Column(String(50), unique=True)
    username = Column(String(50), unique=True)
    password = Column(String(100))

# Tabel 2: Histori Laporan (TANPA LOKASI)
class LaporanDB(Base):
    __tablename__ = "laporan"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50)) 
    room = Column(String(100))
    status = Column(String(50))
    note = Column(Text)
    time = Column(String(50))
    photoUrl = Column(LONGTEXT, nullable=True) 

# Buat tabel otomatis
Base.metadata.create_all(bind=engine)

# ==========================================
# 3. PENGATURAN FASTAPI
# ==========================================
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ==========================================
# 4. FORMAT DATA DARI REACT (Pydantic)
# ==========================================
class UserDaftar(BaseModel):
    nama: str
    nip: str
    username: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

# Format Data Laporan Baru dari React (Bersih dari lat/lon)
class LaporanBaru(BaseModel):
    username: str
    room: str
    status: str
    note: str
    time: str
    photoUrl: Optional[str] = None

# ==========================================
# 5. JALUR API (Routes)
# ==========================================
@app.post("/signup")
def daftar_user(user: UserDaftar, db: Session = Depends(get_db)):
    cek_username = db.query(UserDB).filter(UserDB.username == user.username).first()
    if cek_username:
        raise HTTPException(status_code=400, detail="Username sudah dipakai!")
    cek_nip = db.query(UserDB).filter(UserDB.nip == user.nip).first()
    if cek_nip:
        raise HTTPException(status_code=400, detail="NIP sudah terdaftar!")

    user_baru = UserDB(nama=user.nama, nip=user.nip, username=user.username, password=user.password)
    db.add(user_baru)
    db.commit()
    return {"message": "Pendaftaran berhasil!", "nama": user_baru.nama}

@app.post("/login")
def login_user(user: UserLogin, db: Session = Depends(get_db)):
    user_valid = db.query(UserDB).filter(UserDB.username == user.username, UserDB.password == user.password).first()
    if not user_valid:
        raise HTTPException(status_code=400, detail="Username atau Password salah!")
    return {"message": "Login berhasil", "nama": user_valid.nama, "username": user_valid.username}

@app.post("/laporan")
def tambah_laporan(laporan: LaporanBaru, db: Session = Depends(get_db)):
    laporan_baru = LaporanDB(
        username=laporan.username,
        room=laporan.room,
        status=laporan.status,
        note=laporan.note,
        time=laporan.time,
        photoUrl=laporan.photoUrl
        # lat dan lon sudah dihapus dari sini juga
    )
    db.add(laporan_baru)
    db.commit()
    return {"message": "Laporan berhasil disimpan ke Database!"}

@app.get("/laporan")
def ambil_semua_laporan(db: Session = Depends(get_db)):
    daftar_laporan = db.query(LaporanDB).order_by(LaporanDB.id.desc()).all()
    return daftar_laporan