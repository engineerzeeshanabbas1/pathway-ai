from __future__ import annotations
import hashlib, hmac, re, secrets
from datetime import datetime, timedelta
import streamlit as st
from core import store
from core.models import Profile
_EMAIL=re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_DUMMY="scrypt$16384$8$1$"+("00"*16)+"$"+("00"*64)

def hash_password(password: str) -> str:
    salt=secrets.token_bytes(16)
    digest=hashlib.scrypt(password.encode(),salt=salt,n=16384,r=8,p=1,dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${digest.hex()}"

def verify_password(password: str, stored: str) -> bool:
    if len(password) > 1024:
        return False
    try:
        scheme, n, r, p, salt_hex, digest_hex = stored.split("$")
        if scheme != "scrypt" or (int(n), int(r), int(p)) != (16384, 8, 1):
            return False
        if len(salt_hex) != 32 or len(digest_hex) != 64:
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False

def register(email: str, password: str, display_name: str) -> tuple[bool,str]:
    attempts=int(st.session_state.get("_registration_attempts",0))
    if attempts>=3: return False,"Registration limit reached for this session."
    st.session_state["_registration_attempts"]=attempts+1
    normalized=email.strip().lower()
    if not _EMAIL.fullmatch(normalized): return False,"Enter a valid email address."
    if len(password)<10 or len(password)>1024 or password.lower()==normalized: return False,"Use a password of 10 to 1024 characters that is not your email."
    if not display_name.strip(): return False,"Enter your display name."
    uid=store.create_user(normalized,hash_password(password),display_name.strip())
    return (True,"Account created. Please sign in.") if uid else (False,"That email cannot be used.")

def login(email: str, password: str) -> tuple[bool,str]:
    if len(password) > 1024:
        verify_password("", _DUMMY)
        return False, "Incorrect email or password"
    normalized=email.strip().lower(); user=store.get_user_by_email(normalized)
    if user:
        locked=user.get("locked_until")
        if locked:
            try:
                if datetime.fromisoformat(locked)>datetime.utcnow(): return False,"Incorrect email or password"
            except ValueError: pass
        valid=verify_password(password,user["password_hash"])
        if not valid:
            failures=int(user["failed_attempts"])+1
            until=(datetime.utcnow()+timedelta(minutes=10)).isoformat() if failures>=5 else None
            store.set_login_state(user["id"],failures,until)
            if failures >= 5:
                return False, "Incorrect email or password"
            return False,"Incorrect email or password"
        store.set_login_state(user["id"],0,None)
        st.session_state["user_id"]=st.session_state["profile_id"]=user["id"]
        return True,"Signed in."
    verify_password(password,_DUMMY)
    return False,"Incorrect email or password"

def login_demo(profile_id: str) -> None:
    if not profile_id.startswith("demo-") or not store.get_profile(profile_id): raise ValueError("Unknown demo account.")
    st.session_state.clear(); st.session_state["user_id"]=st.session_state["profile_id"]=profile_id

def logout() -> None: st.session_state.clear()
def current_user_id() -> str | None: return st.session_state.get("user_id")

def delete_account(password: str) -> tuple[bool,str]:
    uid=current_user_id()
    if not uid or uid.startswith("demo-"): return False,"This account cannot be deleted."
    profile=store.get_profile(uid)
    # Email lookup is intentionally performed only for the signed-in identity.
    user=None
    with store._connect() as c:
        row=c.execute("SELECT email,password_hash FROM users WHERE id=?",(uid,)).fetchone()
        user=dict(row) if row else None
    if not user or not verify_password(password,user["password_hash"]): return False,"Incorrect password."
    store.delete_user_data(uid); return True,"Account deleted."

def export_my_data() -> dict:
    uid=current_user_id()
    if not uid: return {}
    profile=store.get_profile(uid)
    return {"profile":profile.model_dump(mode="json") if profile else None,
            "applications":[a.model_dump(mode="json") for a in store.list_applications(uid)],
            "events":[e.model_dump(mode="json") for e in store.list_events(uid)]}
