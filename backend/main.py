import hashlib
import hmac
import os
import secrets
import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field, TypeAdapter
from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads"))).resolve()
UPLOAD_DIR.mkdir(exist_ok=True)
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{PROJECT_ROOT / 'civilhub.db'}")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
engine_options = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=engine_options, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(30), default="customer")
    token: Mapped[Optional[str]] = mapped_column(String(64), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Supplier(Base):
    __tablename__ = "suppliers"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    business_name: Mapped[str] = mapped_column(String(180))
    contact_person: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(40))
    address: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    categories: Mapped[str] = mapped_column(String(255))
    logo: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    documents: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    approved: Mapped[bool] = mapped_column(Boolean, default=False)


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(180))
    category: Mapped[str] = mapped_column(String(80), index=True)
    description: Mapped[str] = mapped_column(Text)
    image: Mapped[str] = mapped_column(String(500))
    supplier: Mapped[str] = mapped_column(String(180), default="CivilHub Verified Suppliers")
    specifications: Mapped[str] = mapped_column(String(255), default="Available on request")
    price: Mapped[str] = mapped_column(String(100), default="Request a quotation")
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)


class Quotation(Base):
    __tablename__ = "quotations"
    id: Mapped[int] = mapped_column(primary_key=True)
    request_type: Mapped[str] = mapped_column(String(80))
    item: Mapped[str] = mapped_column(String(180))
    details: Mapped[str] = mapped_column(Text)
    location: Mapped[str] = mapped_column(String(255))
    preferred_supplier: Mapped[str] = mapped_column(String(180), default="")
    contact_person: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(30), default="New")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ServiceRequest(Base):
    __tablename__ = "service_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    service: Mapped[str] = mapped_column(String(120))
    details: Mapped[str] = mapped_column(Text)
    location: Mapped[str] = mapped_column(String(255))
    contact_person: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(30), default="New")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PasswordReset(Base):
    __tablename__ = "password_resets"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)


class RegisterInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: str = "customer"


class LoginInput(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordInput(BaseModel):
    email: EmailStr


class ResetPasswordInput(BaseModel):
    email: EmailStr
    token: str = Field(min_length=20, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class ProfileInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr


class ProductInput(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    category: str = Field(min_length=2, max_length=80)
    description: str
    image: str = ""
    supplier: str = "CivilHub Verified Suppliers"
    specifications: str = "Available on request"
    price: str = "Request a quotation"


class QuotationInput(BaseModel):
    request_type: str
    item: str
    details: str
    location: str
    preferred_supplier: str = ""
    contact_person: str
    email: EmailStr
    phone: str


class ServiceInput(BaseModel):
    service: str
    details: str
    location: str
    contact_person: str
    email: EmailStr
    phone: str


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 240_000).hex()
    return f"{salt}${digest}"


def password_matches(password: str, stored: str) -> bool:
    salt, digest = stored.split("$", 1)
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 240_000).hex()
    return hmac.compare_digest(actual, digest)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def user_view(user: User) -> dict:
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


def require_user(db: Session = Depends(get_db), authorization: Optional[str] = Header(None)) -> User:
    if authorization and authorization.startswith("Bearer "):
        user = db.scalar(select(User).where(User.token == authorization[7:]))
        if user:
            return user
    raise HTTPException(status_code=401, detail="Please sign in to continue.")


def require_admin(user: User = Depends(require_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required.")
    return user


def product_view(p: Product) -> dict:
    return {key: getattr(p, key) for key in ("id", "name", "category", "description", "image", "supplier", "specifications", "price")}


def record_view(record) -> dict:
    return {column.name: getattr(record, column.name) for column in record.__table__.columns if column.name != "password_hash" and column.name != "token"}


app = FastAPI(title="CivilHub", description="Construction marketplace and engineering services")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

SEED_PRODUCTS = [
    ("Portland Cement", "Cement", "High-quality general purpose cement for reliable concrete and masonry work.", "https://images.unsplash.com/photo-1513467655676-561b7d489a88?auto=format&fit=crop&w=800&q=80", "50 kg bags · Grade 42.5", "Request a quotation"),
    ("Reinforcing Steel Bars", "Steel", "Ribbed reinforcement bars for strong, durable structural concrete.", "https://images.unsplash.com/photo-1504917595217-d4dc5ebe6122?auto=format&fit=crop&w=800&q=80", "Multiple diameters · Grade 60", "Request a quotation"),
    ("Washed River Sand", "Aggregates", "Clean, screened sand suitable for concrete, mortar and blockwork.", "https://images.unsplash.com/photo-1504307651254-35680f356dfd?auto=format&fit=crop&w=800&q=80", "Bulk delivery available", "Request a quotation"),
    ("Crushed Stone Aggregate", "Aggregates", "Consistent, quality-tested aggregate for concrete and site preparation.", "https://images.unsplash.com/photo-1518005020951-eccb494ad742?auto=format&fit=crop&w=800&q=80", "Multiple sizes available", "Request a quotation"),
    ("Concrete Roofing Tiles", "Roofing Materials", "Durable weather-resistant roofing tiles with a clean architectural finish.", "https://images.unsplash.com/photo-1635424710928-7f3bde5a0eae?auto=format&fit=crop&w=800&q=80", "Color and profile options", "Request a quotation"),
    ("Hollow Concrete Blocks", "Concrete Products", "Precision-made blocks for efficient, dependable wall construction.", "https://images.unsplash.com/photo-1590725140246-20acdee442be?auto=format&fit=crop&w=800&q=80", "Standard and custom sizes", "Request a quotation"),
    ("Structural Steel Sections", "Steel", "Versatile steel beams and sections for commercial and residential projects.", "https://images.unsplash.com/photo-1531834685032-c34bf0d84c77?auto=format&fit=crop&w=800&q=80", "Cut-to-length options", "Request a quotation"),
    ("Porcelain Floor Tiles", "Finishing Materials", "Hardwearing porcelain floor tiles in contemporary finishes and sizes.", "https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?auto=format&fit=crop&w=800&q=80", "Indoor and outdoor ranges", "Request a quotation"),
    ("Excavator Rental", "Construction Equipment", "Reliable excavators with experienced operators for earthmoving and site work.", "https://images.unsplash.com/photo-1580901368919-7738efb0f87e?auto=format&fit=crop&w=800&q=80", "Flexible daily and weekly hire", "Request availability"),
]
SERVICES = [
    {"name": "Structural Engineering", "icon": "⌂", "description": "Safe, practical structural design, analysis and engineering reviews for your project."},
    {"name": "CAD Drafting", "icon": "▧", "description": "Clear, accurate construction drawings and professional 2D and 3D drafting."},
    {"name": "Quantity Surveying", "icon": "▤", "description": "Detailed cost estimates, bills of quantities and construction cost planning."},
    {"name": "Project Management", "icon": "◷", "description": "Expert project coordination to keep construction on schedule and on budget."},
]


@app.on_event("startup")
def startup():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        admin_email = os.getenv("ADMIN_EMAIL", "admin@civilhub.example.com").lower()
        admin = db.scalar(select(User).where(User.email == admin_email))
        if not admin and "ADMIN_EMAIL" not in os.environ:
            admin = db.scalar(select(User).where(User.email == "admin@civilhub.local"))
            if admin:
                admin.email = admin_email
        admin_password = os.getenv("ADMIN_PASSWORD")
        if not admin:
            if not admin_password and DATABASE_URL.startswith("sqlite"):
                admin_password = secrets.token_urlsafe(18)
                print(f"CivilHub local admin: {admin_email} / {admin_password}")
            if admin_password:
                db.add(User(name="CivilHub Admin", email=admin_email, password_hash=hash_password(admin_password), role="admin"))
        elif admin_password:
            admin.password_hash = hash_password(admin_password)
            admin.token = None
        if not db.scalar(select(Product.id)):
            db.add_all(Product(name=n, category=c, description=d, image=i, specifications=s, price=p) for n, c, d, i, s, p in SEED_PRODUCTS)
        db.commit()


@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/bootstrap")
def bootstrap(db: Session = Depends(get_db)):
    products = db.scalars(select(Product).order_by(Product.id)).all()
    return {"products": [product_view(p) for p in products], "categories": sorted({p.category for p in products}), "services": SERVICES}


@app.get("/api/products")
def list_products(search: str = "", category: str = "", db: Session = Depends(get_db)):
    query = select(Product)
    if search.strip():
        term = f"%{search.strip()}%"
        query = query.where((Product.name.ilike(term)) | (Product.description.ilike(term)) | (Product.category.ilike(term)))
    if category and category.lower() != "all":
        query = query.where(Product.category == category)
    return [product_view(p) for p in db.scalars(query.order_by(Product.id)).all()]


@app.get("/api/products/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(404, "Product not found.")
    return product_view(product)


@app.post("/api/auth/register", status_code=201)
def register(payload: RegisterInput, db: Session = Depends(get_db)):
    role = payload.role.lower()
    if role not in {"customer", "contractor", "supplier", "engineer"}:
        raise HTTPException(400, "Choose a valid account type.")
    email = str(payload.email).lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists.")
    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password), role=role, token=secrets.token_urlsafe(32))
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"user": user_view(user), "token": user.token}


@app.post("/api/auth/login")
def login(payload: LoginInput, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if not user or not password_matches(payload.password, user.password_hash):
        raise HTTPException(401, "Email or password is incorrect.")
    user.token = secrets.token_urlsafe(32)
    db.commit()
    return {"user": user_view(user), "token": user.token}


@app.post("/api/auth/forgot-password")
def forgot_password(payload: ForgotPasswordInput, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    response = {"message": "If that email belongs to an account, password reset instructions are on their way."}
    if not user:
        return response
    token = secrets.token_urlsafe(32)
    db.add(PasswordReset(user_id=user.id, token_hash=hashlib.sha256(token.encode()).hexdigest(), expires_at=datetime.utcnow() + timedelta(minutes=30)))
    db.commit()
    smtp_host = os.getenv("SMTP_HOST")
    if smtp_host:
        message = EmailMessage()
        message["Subject"] = "Reset your CivilHub password"
        message["From"] = os.getenv("SMTP_FROM", os.getenv("SMTP_USERNAME", "noreply@civilhub.local"))
        message["To"] = user.email
        message.set_content(f"Use this one-time code to reset your CivilHub password: {token}\n\nThis code expires in 30 minutes.")
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
        if os.getenv("SMTP_SSL", "").lower() == "true":
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=15) as smtp:
                if os.getenv("SMTP_USERNAME"):
                    smtp.login(os.environ["SMTP_USERNAME"], os.environ.get("SMTP_PASSWORD", ""))
                smtp.send_message(message)
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as smtp:
                smtp.starttls()
                if os.getenv("SMTP_USERNAME"):
                    smtp.login(os.environ["SMTP_USERNAME"], os.environ.get("SMTP_PASSWORD", ""))
                smtp.send_message(message)
    elif DATABASE_URL.startswith("sqlite"):
        response["development_token"] = token
    else:
        db.delete(db.scalar(select(PasswordReset).where(PasswordReset.token_hash == hashlib.sha256(token.encode()).hexdigest())))
        db.commit()
        raise HTTPException(503, "Password recovery email is not configured.")
    return response


@app.post("/api/auth/reset-password")
def reset_password(payload: ResetPasswordInput, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    reset = db.scalar(select(PasswordReset).where(PasswordReset.token_hash == token_hash, PasswordReset.expires_at > datetime.utcnow()))
    if not reset:
        raise HTTPException(400, "The reset code is invalid or has expired.")
    user = db.get(User, reset.user_id)
    if not user or user.email != str(payload.email).lower():
        raise HTTPException(400, "The reset code is invalid or has expired.")
    user.password_hash = hash_password(payload.new_password)
    user.token = None
    db.delete(reset)
    db.commit()
    return {"message": "Your password has been updated. Please sign in with your new password."}


@app.get("/api/auth/me")
def me(user: User = Depends(require_user)):
    return user_view(user)


@app.patch("/api/auth/me")
def update_profile(payload: ProfileInput, user: User = Depends(require_user), db: Session = Depends(get_db)):
    email = str(payload.email).lower()
    existing = db.scalar(select(User).where(User.email == email, User.id != user.id))
    if existing:
        raise HTTPException(409, "An account with this email already exists.")
    user.name = payload.name.strip()
    user.email = email
    db.commit()
    return user_view(user)


@app.post("/api/auth/logout")
def logout(user: User = Depends(require_user), db: Session = Depends(get_db)):
    user.token = None
    db.commit()
    return {"message": "Signed out."}


async def store_upload(upload: Optional[UploadFile]) -> Optional[str]:
    if not upload or not upload.filename:
        return None
    suffix = Path(upload.filename).suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp", ".pdf"}:
        raise HTTPException(400, "Uploads must be JPG, PNG, WEBP, or PDF files.")
    content = await upload.read(5 * 1024 * 1024 + 1)
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(400, "Each upload must be no larger than 5 MB.")
    filename = f"{secrets.token_hex(16)}{suffix}"
    (UPLOAD_DIR / filename).write_bytes(content)
    return filename


@app.post("/api/suppliers", status_code=201)
async def apply_supplier(
    business_name: str = Form(min_length=2),
    contact_person: str = Form(min_length=2),
    email: str = Form(),
    phone: str = Form(),
    address: str = Form(),
    description: str = Form(),
    categories: str = Form(),
    logo: Optional[UploadFile] = File(None),
    documents: Optional[UploadFile] = File(None),
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
):
    try:
        TypeAdapter(EmailStr).validate_python(email)
    except Exception as exc:
        raise HTTPException(422, "Enter a valid email address.") from exc
    normalized_email = email.strip().lower()
    linked_user = db.scalar(select(User).where(User.email == normalized_email)) if authorization and authorization.startswith("Bearer ") else None
    supplier = Supplier(
        user_id=linked_user.id if linked_user else None,
        business_name=business_name.strip(), contact_person=contact_person.strip(), email=normalized_email,
        phone=phone.strip(), address=address.strip(), description=description.strip(), categories=categories.strip(),
        logo=await store_upload(logo), documents=await store_upload(documents),
    )
    db.add(supplier)
    db.commit()
    return {"message": "Supplier application received. Our team will review it shortly.", "id": supplier.id}


@app.post("/api/quotations", status_code=201)
def create_quotation(payload: QuotationInput, db: Session = Depends(get_db)):
    q = Quotation(**payload.model_dump())
    db.add(q)
    db.commit()
    db.refresh(q)
    return {"message": "Your quotation request has been submitted.", "id": q.id}


@app.post("/api/service-requests", status_code=201)
def create_service_request(payload: ServiceInput, db: Session = Depends(get_db)):
    request = ServiceRequest(**payload.model_dump())
    db.add(request)
    db.commit()
    db.refresh(request)
    return {"message": "Your service request has been submitted.", "id": request.id}


@app.get("/api/supplier/products")
def supplier_products(user: User = Depends(require_user), db: Session = Depends(get_db)):
    if user.role not in {"supplier", "admin"}:
        raise HTTPException(403, "Supplier access required.")
    return [product_view(p) for p in db.scalars(select(Product).where(Product.user_id == user.id)).all()]


@app.post("/api/supplier/products", status_code=201)
def supplier_add_product(payload: ProductInput, user: User = Depends(require_user), db: Session = Depends(get_db)):
    if user.role != "supplier":
        raise HTTPException(403, "Supplier access required.")
    if not db.scalar(select(Supplier.id).where(Supplier.user_id == user.id, Supplier.approved.is_(True))):
        raise HTTPException(403, "Your supplier application must be approved before listing products.")
    product = Product(**payload.model_dump(), user_id=user.id)
    db.add(product)
    db.commit()
    db.refresh(product)
    return product_view(product)


@app.patch("/api/supplier/products/{product_id}")
def supplier_edit_product(product_id: int, payload: ProductInput, user: User = Depends(require_user), db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if user.role != "supplier" or not product or product.user_id != user.id:
        raise HTTPException(404, "Your product listing was not found.")
    for key, value in payload.model_dump().items():
        setattr(product, key, value)
    db.commit()
    return product_view(product)


@app.delete("/api/supplier/products/{product_id}")
def supplier_delete_product(product_id: int, user: User = Depends(require_user), db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if user.role != "supplier" or not product or product.user_id != user.id:
        raise HTTPException(404, "Your product listing was not found.")
    db.delete(product)
    db.commit()
    return {"message": "Product removed."}


@app.get("/api/admin/dashboard")
def admin_dashboard(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    return {
        "users": db.scalar(select(func.count(User.id))) or 0,
        "suppliers": db.scalar(select(func.count(Supplier.id))) or 0,
        "products": db.scalar(select(func.count(Product.id))) or 0,
        "quotations": db.scalar(select(func.count(Quotation.id))) or 0,
        "service_requests": db.scalar(select(func.count(ServiceRequest.id))) or 0,
    }


@app.get("/api/admin/users")
def admin_users(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [user_view(u) for u in db.scalars(select(User).order_by(User.id.desc())).all()]


@app.get("/api/admin/suppliers")
def admin_suppliers(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [record_view(s) for s in db.scalars(select(Supplier).order_by(Supplier.id.desc())).all()]


@app.patch("/api/admin/suppliers/{supplier_id}")
def approve_supplier(supplier_id: int, approved: bool, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    supplier = db.get(Supplier, supplier_id)
    if not supplier:
        raise HTTPException(404, "Supplier application not found.")
    supplier.approved = approved
    db.commit()
    return {"id": supplier.id, "approved": supplier.approved}


@app.get("/api/admin/quotations")
def admin_quotations(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [record_view(q) for q in db.scalars(select(Quotation).order_by(Quotation.created_at.desc())).all()]


@app.get("/api/admin/service-requests")
def admin_service_requests(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [record_view(r) for r in db.scalars(select(ServiceRequest).order_by(ServiceRequest.created_at.desc())).all()]


@app.post("/api/admin/products", status_code=201)
def admin_add_product(payload: ProductInput, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    product = Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product_view(product)


@app.patch("/api/admin/products/{product_id}")
def admin_edit_product(product_id: int, payload: ProductInput, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(404, "Product not found.")
    for key, value in payload.model_dump().items():
        setattr(product, key, value)
    db.commit()
    return product_view(product)


@app.delete("/api/admin/products/{product_id}")
def admin_delete_product(product_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(404, "Product not found.")
    db.delete(product)
    db.commit()
    return {"message": "Product removed."}
