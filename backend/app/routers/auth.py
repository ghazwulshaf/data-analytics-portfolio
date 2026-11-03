from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import AdminUser
from ..schemas import LoginInput, TokenOutput, PasswordChangeInput
from ..security import verify_password, hash_password, create_access_token, get_current_admin
from ..rate_limit import rate_limiter

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/login", response_model=TokenOutput)
def login(payload: LoginInput, request: Request, db: Session = Depends(get_db)):
    rate_limiter.check(request, "login", limit=5, window_seconds=15 * 60)
    user = db.query(AdminUser).filter(AdminUser.username == payload.username).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Username atau password salah.")
    return {"access_token": create_access_token(user.username), "token_type": "bearer"}

@router.get("/me")
def me(user: AdminUser = Depends(get_current_admin)):
    return {"username": user.username}

@router.post("/change-password")
def change_password(payload: PasswordChangeInput, db: Session = Depends(get_db), user: AdminUser = Depends(get_current_admin)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password saat ini tidak sesuai.")
    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=400, detail="Password baru harus berbeda dari password saat ini.")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message":"Password administrator berhasil diperbarui."}
