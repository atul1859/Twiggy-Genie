# import hashlib
# import secrets
# from datetime import datetime, timedelta, timezone
# from uuid import uuid4

# from fastapi import APIRouter, Depends, Header, HTTPException
# from pwdlib import PasswordHash
# from pymongo.errors import DuplicateKeyError

# from app.config import env
# from app.database import db
# from models.user import Profile, UserLogin, UserRegister
# from services.safety import normalize_allergens

# router = APIRouter(tags=["Authentication"])

# password_hash = PasswordHash.recommended()
# SESSION_DAYS = 7


# def hash_token(token: str) -> str:
#     return hashlib.sha256(token.encode()).hexdigest()


# def read_token(authorization: str) -> str:
#     scheme, _, token = (authorization or "").partition(" ")
#     return token.strip() if scheme.lower() == "bearer" else ""


# def public_user(user: dict) -> dict:
#     return {"name": user["name"], "email": user["email"],
#             **{k: user.get(k) for k in Profile.model_fields}}


# def user_for_token(token: str) -> dict | None:
#     if not token:
#         return None
#     session = db().sessions.find_one({"token": hash_token(token)})
#     if not session or session["expires_at"] < datetime.now(timezone.utc):
#         return None
#     return db().users.find_one({"id": session["user_id"]})


# def current_user(authorization: str = Header(default="")) -> dict:
#     user = user_for_token(read_token(authorization))
#     if not user:
#         raise HTTPException(status_code=401, detail="Please log in again")
#     return user


# def start_session(user: dict) -> dict:
#     token = secrets.token_urlsafe(32)
#     db().sessions.insert_one({
#         "token": hash_token(token),
#         "user_id": user["id"],
#         "expires_at": datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS),
#     })
#     return {"token": token, **public_user(user)}


# def create_user(name: str, email: str, password: str | None, profile: Profile) -> dict:
#     data = profile.model_dump(include=set(Profile.model_fields))
#     data["allergens"] = normalize_allergens(data["allergens"])
#     user = {"id": uuid4().hex, "name": name.strip(), "email": email.lower(),
#             "password": password_hash.hash(password) if password else None, **data}
#     try:
#         db().users.insert_one(user)
#     except DuplicateKeyError:
#         raise HTTPException(status_code=400, detail="Email already registered")
#     return user


# @router.post("/auth/register", status_code=201)
# def register_user(body: UserRegister):
#     return start_session(create_user(body.name, body.email, body.password, body))


# @router.post("/auth/login")
# def login_user(credentials: UserLogin):
#     user = db().users.find_one({"email": credentials.email.lower()})
#     if not user or not user.get("password") or not password_hash.verify(credentials.password, user["password"]):
#         raise HTTPException(status_code=401, detail="Wrong email or password")
#     return start_session(user)


# @router.get("/auth/me")
# def me(user: dict = Depends(current_user)):
#     return public_user(user)


# @router.put("/auth/profile")
# def update_profile(profile: Profile, user: dict = Depends(current_user)):
#     data = profile.model_dump()
#     data["allergens"] = normalize_allergens(data["allergens"])
#     db().users.update_one({"id": user["id"]}, {"$set": data})
#     db().carts.delete_one({"_id": user["id"]})  # old cart may break the new rules
#     return public_user({**user, **data})


# @router.post("/auth/logout")
# def logout_user(authorization: str = Header(default="")):
#     db().sessions.delete_one({"token": hash_token(read_token(authorization))})
#     return {"message": "Logged out"}


# @router.post("/api/eval/token")
# def eval_token(profile: Profile):
#     """Contract for the automated tests: a fresh user with this profile and its bearer token."""
#     if env("EVAL_TOKEN_ENABLED", "true").lower() != "true":
#         raise HTTPException(status_code=404, detail="Not found")
#     user = create_user("Eval User", f"eval-{uuid4().hex}@eval.invalid", None, profile)
#     return {"token": start_session(user)["token"]}




import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException
from pwdlib import PasswordHash
from pymongo.errors import DuplicateKeyError

from app.config import env
from app.database import db
from models.user import Profile, UserLogin, UserRegister
from services.safety import normalize_allergens

router = APIRouter(tags=["Authentication"])

password_hash = PasswordHash.recommended()
SESSION_DAYS = 7


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def read_token(authorization: str) -> str:
    scheme, _, token = (authorization or "").partition(" ")
    return token.strip() if scheme.lower() == "bearer" else ""


def public_user(user: dict) -> dict:
    return {"name": user["name"], "email": user["email"],
            **{k: user.get(k) for k in Profile.model_fields}}


def upgrade(user: dict) -> dict:
    """Accounts created by the earlier project have no id or profile. Fill them in once."""
    missing = {k: v for k, v in Profile().model_dump().items() if k not in user}
    if "id" not in user:
        missing["id"] = uuid4().hex
    if missing:
        db().users.update_one({"email": user["email"]}, {"$set": missing})
    return {**user, **missing}


def user_for_token(token: str) -> dict | None:
    if not token:
        return None
    session = db().sessions.find_one({"token": hash_token(token)})
    # Sessions from the earlier project have no user_id: treat them as logged out.
    if not session or "user_id" not in session or session["expires_at"] < datetime.now(timezone.utc):
        return None
    return db().users.find_one({"id": session["user_id"]})


def current_user(authorization: str = Header(default="")) -> dict:
    user = user_for_token(read_token(authorization))
    if not user:
        raise HTTPException(status_code=401, detail="Please log in again")
    return user


def start_session(user: dict) -> dict:
    token = secrets.token_urlsafe(32)
    db().sessions.insert_one({
        "token": hash_token(token),
        "user_id": user["id"],
        "expires_at": datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS),
    })
    return {"token": token, **public_user(user)}


def create_user(name: str, email: str, password: str | None, profile: Profile) -> dict:
    data = profile.model_dump(include=set(Profile.model_fields))
    data["allergens"] = normalize_allergens(data["allergens"])
    user = {"id": uuid4().hex, "name": name.strip(), "email": email.lower(),
            "password": password_hash.hash(password) if password else None, **data}
    try:
        db().users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(status_code=400, detail="Email already registered")
    return user


@router.post("/auth/register", status_code=201)
def register_user(body: UserRegister):
    return start_session(create_user(body.name, body.email, body.password, body))


@router.post("/auth/login")
def login_user(credentials: UserLogin):
    user = db().users.find_one({"email": credentials.email.lower()})
    if not user or not user.get("password") or not password_hash.verify(credentials.password, user["password"]):
        raise HTTPException(status_code=401, detail="Wrong email or password")
    return start_session(upgrade(user))


@router.get("/auth/me")
def me(user: dict = Depends(current_user)):
    return public_user(user)


@router.put("/auth/profile")
def update_profile(profile: Profile, user: dict = Depends(current_user)):
    data = profile.model_dump()
    data["allergens"] = normalize_allergens(data["allergens"])
    db().users.update_one({"id": user["id"]}, {"$set": data})
    db().carts.delete_one({"_id": user["id"]})  # old cart may break the new rules
    return public_user({**user, **data})


@router.post("/auth/logout")
def logout_user(authorization: str = Header(default="")):
    db().sessions.delete_one({"token": hash_token(read_token(authorization))})
    return {"message": "Logged out"}


@router.post("/api/eval/token")
def eval_token(profile: Profile):
    """Contract for the automated tests: a fresh user with this profile and its bearer token."""
    if env("EVAL_TOKEN_ENABLED", "true").lower() != "true":
        raise HTTPException(status_code=404, detail="Not found")
    user = create_user("Eval User", f"eval-{uuid4().hex}@eval.invalid", None, profile)
    return {"token": start_session(user)["token"]}