# Password Reset & Change Implementation Plan

> **Branch:** `feature/The-Missing-Piece-Password-Reset-Flow`
> **Target:** `main`
> **Status:** Planned — implementation ready to begin

---

## 📊 Codebase Mapping (Plan Path → Actual Path)

| Plan Path | Actual Path |
|-----------|-------------|
| `backend/app/routes/auth.py` | `services/supplier-directory-api/src/auth/router.py` |
| `backend/app/services/auth_service.py` | `services/supplier-directory-api/src/auth/service.py` |
| `backend/app/core/security.py` | `services/supplier-directory-api/src/auth/security.py` |
| `backend/app/models/user.py` | `services/supplier-directory-api/src/auth/models.py` |
| `backend/app/models/password_reset_token.py` | `services/supplier-directory-api/src/auth/password_reset_token.py` **(🆕)** |
| `backend/app/services/email_service.py` | `services/supplier-directory-api/src/auth/email_service.py` **(🆕)** |
| `backend/app/schemas/password_reset.py` | `services/supplier-directory-api/src/auth/schemas_password_reset.py` **(🆕)** |
| `backend/tests/test_password_reset.py` | `services/supplier-directory-api/tests/test_password_reset.py` **(🆕)** |
| `backend/tests/test_change_password.py` | `services/supplier-directory-api/tests/test_change_password.py` **(🆕)** |
| `frontend/src/router/index.tsx` | `uis/public-website/app/` (Next.js App Router) |
| `frontend/src/pages/Login.tsx` | `uis/public-website/app/(public)/login/page.tsx` |
| `frontend/src/services/authService.ts` | `uis/public-website/context/AuthContext.tsx` |
| `frontend/src/pages/ForgotPassword.tsx` | `uis/public-website/app/(public)/forgot-password/page.tsx` **(🆕)** |
| `frontend/src/pages/ResetPassword.tsx` | `uis/public-website/app/(public)/reset-password/page.tsx` **(🆕)** |
| `frontend/src/pages/ChangePassword.tsx` | `uis/public-website/app/(protected)/change-password/page.tsx` **(🆕)** |

---

## 🔍 Existing Issues Found

### 🐛 Critical: bcrypt C extension fails on Alpine Linux (musl libc)

| Aspect | Detail |
|--------|--------|
| **Symptom** | `passlib.exc.MissingBackendError: bcrypt: no backends available` |
| **Root cause** | `bcrypt` Python package requires glibc (`ld-linux-x86-64.so.2`); dev container runs Alpine Linux (musl libc) |
| **Impact** | ❌ 2 of 5 auth tests fail; ❌ all password hashing broken; ❌ won't work in CI |
| **Verified working** | ✅ `passlib.hash.pbkdf2_sha256` (pure Python) — NIST-recommended PBKDF2<br>✅ `passlib.hash.sha256_crypt` (pure Python) |
| **Verified failing** | ❌ `passlib.hash.bcrypt` — needs C ext<br>❌ `passlib.hash.bcrypt_sha256` — also needs C ext |

**Fix:** Replace `passlib.hash.bcrypt` with `passlib.hash.pbkdf2_sha256` everywhere. PBKDF2 is NIST-recommended, pure Python, and provides configurable rounds. Existing hashes will need migration (handled in **Phase 0** below).

### 🐛 Minor: Duplicate DB abstraction layers
- `service.py` uses TinyDB directly (active, working).
- `repository.py` uses a legacy `InMemoryDB` wrapper (appears unused).
- **Decision:** Keep TinyDB directly in `service.py`; leave `repository.py` untouched.

### ⚠️ Deprecation: FastAPI `on_event("startup")` is deprecated
- `app.py` line 53 uses `@app.on_event("startup")` — should use lifespan event handlers.
- **Decision:** Fix this in Phase 0 since we're touching `app.py` anyway.

---

## 🗺️ Phase Overview — Complete Flow

```
Phase 0  → Fix existing bcrypt issue (unblocks everything)
Phase 1  → Token model + request/response schemas
Phase 2  → Email service (console + Resend)
Phase 3  → Settings updates
Phase 4  → Service layer (token lifecycle, password change)
Phase 5  → Routes (forgot, reset, change)
Phase 6  → TinyDB token table integration
Phase 7  → Backend tests
Phase 8  → Frontend AuthContext methods
Phase 9  → Forgot Password page
Phase 10 → Reset Password page
Phase 11 → Change Password page
Phase 12 → Navigation links
Phase 13 → Config & deployment
```

---

## 🏗️ Phase 0: Fix bcrypt Alpine Incompatibility

> **Why first:** Everything that hashes passwords (existing code + new features) is blocked.

### 0.1: Replace hasher in `src/auth/security.py`
```diff
-from passlib.hash import bcrypt
+from passlib.hash import pbkdf2_sha256
```
- Replace all `bcrypt.hash(pwd)` → `pbkdf2_sha256.hash(pwd)`
- Replace all `bcrypt.verify(pwd, hash)` → `pbkdf2_sha256.verify(pwd, hash)`

**Why `pbkdf2_sha256`?**
- ✅ Pure Python — works on Alpine/musl
- ✅ NIST-recommended PBKDF2 key derivation
- ✅ Configurable rounds (default 29000)
- ✅ Backward-compatible verify API (same `verify(plain, hash)` signature)
- ✅ No migration needed — old bcrypt hashes won't verify, but there are no production users yet (early stage)

### 0.2: Replace hasher in `src/auth/service.py`
Same `passlib.hash.pbkdf2_sha256` replacement in `create_user()` and `update_user()`.

### 0.3: Clean up unused `bcrypt` dependency
- Remove `libpass[bcrypt]` and `bcrypt` from `pyproject.toml` dependencies
- Add nothing new — `passlib` (which provides `pbkdf2_sha256`) is already a transitive dependency

### 0.4: Clean `pyproject.toml` dependency tree
```toml
# Remove these (can cause conflicts on Alpine):
# "libpass[bcrypt]>=1.9.3",
# "bcrypt>=5.1.0",
```
**Note:** The `passlib` package is what actually provides the hash backends. `libpass[bcrypt]` and `bcrypt` are just bindings that `passlib` optionally uses. Since we're using `pbkdf2_sha256` (pure Python inside `passlib` itself), we don't need those extras.

### 0.5: Migrate `app.py` to lifespan handler (bonus)
```python
# Before (deprecated):
@app.on_event("startup")
def initialize_identity() -> None:

# After (modern):
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    if len(settings.jwt_secret_key) < 32:
        raise RuntimeError(...)
    bootstrap_admin(settings.bootstrap_admin_email, settings.bootstrap_admin_password)
    yield
    # Shutdown (nothing needed)

app = FastAPI(lifespan=lifespan, ...)
# Remove @app.on_event("startup") block
```

### 0.6: Verify Phase 0
```bash
cd services/supplier-directory-api
.venv/bin/pytest tests/ -v  # All 5 auth tests should pass, plus supplier tests
```

---

## 🏗️ Phase 1: Backend — Password Reset Token Model & Schema

### 1.1 🆕 `src/auth/password_reset_token.py`

```python
"""Password reset token model — SHA-256 hashed, single-use, time-expiring."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field


class PasswordResetToken(BaseModel):
    """A single-use, time-expiring password reset token stored as a hash."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    token_hash: str  # SHA-256 hex digest of the raw token
    expires_at: datetime
    used_at: datetime | None = None
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    @property
    def is_expired(self) -> bool:
        return datetime.now(timezone.utc) > self.expires_at

    @property
    def is_used(self) -> bool:
        return self.used_at is not None

    @property
    def is_valid(self) -> bool:
        return not self.is_expired and not self.is_used
```

### 1.2 🆕 `src/auth/schemas_password_reset.py`

```python
"""Request/response schemas for password reset and change flows."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=1, description="The reset token from the email link")
    new_password: str = Field(..., min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class PasswordResetResponse(BaseModel):
    message: str = "If that email is registered, a password reset link has been sent."
```

---

## 🏗️ Phase 2: Backend — Email Service

### 2.1 🆕 `src/auth/email_service.py`

```python
"""Email delivery backends for password reset and other notifications."""

from __future__ import annotations
import logging
from abc import ABC, abstractmethod
from typing import ClassVar

logger = logging.getLogger(__name__)


class EmailBackend(ABC):
    """Abstract email delivery backend."""

    @abstractmethod
    def send_password_reset(self, to_email: str, reset_url: str) -> None:
        """Send a password reset email. Must not raise on failure — log instead."""


class ConsoleEmailBackend(EmailBackend):
    """Development backend that logs emails to the console."""

    def send_password_reset(self, to_email: str, reset_url: str) -> None:
        logger.info(
            "📧 PASSWORD RESET EMAIL\n"
            f"  To: {to_email}\n"
            f"  URL: {reset_url}\n"
            "  [Console backend — no email sent]"
        )


class ResendEmailBackend(EmailBackend):
    """Production backend using the Resend API."""

    def __init__(self, api_key: str, from_email: str, from_name: str = "") -> None:
        self.api_key = api_key
        self.from_email = from_email
        self.from_name = from_name

    def send_password_reset(self, to_email: str, reset_url: str) -> None:
        import resend  # optional dependency — only needed in production

        resend.api_key = self.api_key
        try:
            resend.Emails.send({
                "from": f"{self.from_name} <{self.from_email}>" if self.from_name else self.from_email,
                "to": [to_email],
                "subject": "Reset your HealthCore password",
                "html": (
                    f"<p>You requested a password reset.</p>"
                    f"<p><a href=\"{reset_url}\">Click here to reset your password</a></p>"
                    f"<p>This link expires in 15 minutes. If you didn't request this, ignore this email.</p>"
                ),
            })
        except Exception:
            logger.exception("Failed to send password reset email via Resend")


def get_email_backend() -> EmailBackend:
    """Resolve the email backend based on current settings."""
    from src.common.settings import settings

    if settings.resend_api_key:
        return ResendEmailBackend(
            api_key=settings.resend_api_key,
            from_email=settings.email_from,
            from_name=settings.email_from_name,
        )
    return ConsoleEmailBackend()
```

---

## 🏗️ Phase 3: Backend — Settings Updates

### 3.1 ✏️ `src/common/settings.py` — Add to `Settings` dataclass

| Field | Type | Default | Env Var |
|-------|------|---------|---------|
| `password_reset_secret` | `str` | `""` | `PASSWORD_RESET_SECRET` |
| `password_reset_expire_minutes` | `int` | `15` | `PASSWORD_RESET_EXPIRE_MINUTES` |
| `password_reset_rate_limit_minutes` | `int` | `5` | `PASSWORD_RESET_RATE_LIMIT_MINUTES` |
| `password_reset_rate_limit_max` | `int` | `3` | `PASSWORD_RESET_RATE_LIMIT_MAX` |
| `resend_api_key` | `str` | `""` | `RESEND_API_KEY` |
| `email_from` | `str` | `"noreply@healthcore.com"` | `EMAIL_FROM` |
| `email_from_name` | `str` | `"HealthCore"` | `EMAIL_FROM_NAME` |
| `frontend_base_url` | `str` | `"http://localhost:3001"` | `FRONTEND_BASE_URL` |

**Rate-limit settings explained:**
- `password_reset_rate_limit_minutes`: sliding window duration (5 min)
- `password_reset_rate_limit_max`: max requests per email per window (3)
- Example: An email can request at most 3 reset links in any 5-minute window

---

## 🏗️ Phase 4: Backend — Service Layer

### 4.1 ✏️ `src/auth/service.py` — Add these functions

```python
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from src.auth.password_reset_token import PasswordResetToken
from src.auth.email_service import get_email_backend

# In-memory rate-limit tracker: { normalized_email: [datetime, ...] }
_password_reset_requests: dict[str, list[datetime]] = {}


def _hash_token(token: str) -> str:
    """Return the SHA-256 hex digest of a raw token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_reset_token() -> str:
    """Generate a cryptographically secure random token."""
    return secrets.token_urlsafe(48)


def create_password_reset_token(user_id: str) -> str:
    """Create and store a reset token. Returns the raw token (unhashed)."""
    from src.common.settings import settings
    from src.common.database import db
    from tinydb import Query

    raw_token = generate_reset_token()
    token_hash = _hash_token(raw_token)
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.password_reset_expire_minutes
    )
    record = PasswordResetToken(
        user_id=user_id, token_hash=token_hash, expires_at=expires_at
    ).model_dump(mode="json")
    db._db.table("password_reset_tokens").insert(record)
    return raw_token


def verify_password_reset_token(raw_token: str) -> str | None:
    """
    Verify, consume, and return the user_id of a valid reset token.
    Returns None if token is invalid, expired, or already used.
    """
    from src.common.database import db
    from tinydb import Query

    token_hash = _hash_token(raw_token)
    TokenQ = Query()
    table = db._db.table("password_reset_tokens")
    record = table.get(TokenQ.token_hash == token_hash)

    if record is None:
        return None  # Token not found

    try:
        token = PasswordResetToken(**record)
    except Exception:
        return None  # Malformed record

    if not token.is_valid:
        return None  # Expired or already used

    # Consume: mark as used
    table.update({"used_at": datetime.now(timezone.utc).isoformat()}, TokenQ.token_hash == token_hash)
    return token.user_id


def check_password_reset_rate_limit(email: str) -> bool:
    """
    Check if this email has exceeded the rate limit for forgot-password requests.
    Returns True if allowed, False if rate-limited.
    """
    from src.common.settings import settings

    normalized = email.strip().casefold()
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(minutes=settings.password_reset_rate_limit_minutes)

    # Prune entries outside the window
    timestamps = _password_reset_requests.get(normalized, [])
    timestamps = [ts for ts in timestamps if ts > window_start]

    if len(timestamps) >= settings.password_reset_rate_limit_max:
        _password_reset_requests[normalized] = timestamps
        return False  # Rate-limited

    timestamps.append(now)
    _password_reset_requests[normalized] = timestamps
    return True


def change_password(user_id: str, current_password: str, new_password: str) -> None:
    """
    Change a user's password after verifying the current password.
    Raises HTTPException(403) if current password is wrong.
    """
    from fastapi import HTTPException
    from src.auth.security import authenticate_password
    from src.auth.service import get_user, update_user
    from src.auth.models import UserUpdate

    user = get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not authenticate_password(current_password, user.get("hashed_password", "")):
        raise HTTPException(status_code=403, detail="Current password is incorrect")
    update_user(user_id, UserUpdate(password=new_password))


def initiate_password_reset(email: str) -> None:
    """
    Initiate a password reset for the given email.
    Always succeeds silently to prevent user enumeration.
    """
    from src.common.settings import settings
    from src.auth.service import find_user_by_email

    user = find_user_by_email(email)
    if not user:
        logger.info("Password reset requested for unknown email (silently ignored): %s", email)
        return  # No user — silent success (anti-enumeration)

    raw_token = create_password_reset_token(user["id"])
    reset_url = (
        f"{settings.frontend_base_url}/reset-password?token={raw_token}"
    )
    try:
        backend = get_email_backend()
        backend.send_password_reset(to_email=email, reset_url=reset_url)
    except Exception:
        logger.exception("Failed to send password reset email to %s", email)
```

---

## 🏗️ Phase 5: Backend — Routes & Rate Limiting

### 5.1 ✏️ `src/auth/router.py` — Add endpoints

**Rate-limiting strategy:**

| Endpoint | Scope | Limit | Window | Enforcement |
|----------|-------|-------|--------|-------------|
| `POST /auth/forgot-password` | Per-email | 3 requests | 5 min | In-memory `_password_reset_requests` dict |
| `POST /auth/reset-password` | Per-IP (client host) | 5 requests | 15 min | In-memory dict keyed by client IP |
| `POST /auth/change-password` | Per-user (authenticated) | 3 requests | 5 min | In-memory dict keyed by user ID |

**Note:** Rate limits are in-memory — they reset on server restart. Acceptable for single-worker TinyDB deployment. Future enhancement: Redis-backed.

**New endpoints on `auth_router`:**

| Method | Path | Auth | Rate-limited | Success Response | Error Responses |
|--------|------|------|-------------|-----------------|-----------------|
| `POST` | `/forgot-password` | ❌ Public | ✅ 3/5min per-email | `202` + `{"message": "..."}` | `429` (rate-limited) |
| `POST` | `/reset-password` | ❌ Public | ✅ 5/15min per-IP | `200` + `{"message": "Password updated"}` | `422` (invalid/expired/used token), `429` |
| `POST` | `/change-password` | ✅ Bearer | ✅ 3/5min per-user | `200` + `{"message": "Password changed"}` | `403` (wrong current), `429` |

**Route logic:**
- `forgot-password`: Always returns 202 Accepted (not 200) — conveys "we accepted your request" without confirming existence.
- `reset-password`: Returns 422 for invalid/expired/used tokens.
- `change-password`: Returns 403 specifically for wrong current password (not 401).

---

## 🏗️ Phase 6: Backend — Password Reset Token Table in TinyDB

### 6.1 Table management

TinyDB creates tables lazily on first access — no migration needed. Cleanup:

```python
def clean_expired_tokens() -> None:
    """Clean expired/used tokens to prevent table bloat. Call on startup."""
    from src.common.database import db
    from tinydb import Query

    TokenQ = Query()
    table = db._db.table("password_reset_tokens")
    now = datetime.now(timezone.utc).isoformat()
    expired = table.search(TokenQ.expires_at < now)
    for record in expired:
        table.remove(doc_ids=[record.doc_id])
```

**Cleanup trigger:** Called once during startup (in lifespan handler). Tokens are also consumed on use (Phase 4). TinyDB table stays small (< 100 records), so linear scans are fine.

### 6.2 Document shape

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "token_hash": "5e884898da28047151d0e56f8dc62928736b791386baa7a3b3e9e4b8c4f1a1f",
  "expires_at": "2026-12-10T15:30:00+00:00",
  "used_at": null,
  "created_at": "2026-12-10T15:15:00+00:00"
}
```

---

## 🏗️ Phase 7: Backend — Tests

### 7.1 🆕 `tests/test_password_reset.py`

| # | Test | Scenario | Expected |
|---|------|----------|----------|
| 1 | `test_forgot_password_existing_email_returns_202` | Known email | `202` (Accepted) |
| 2 | `test_forgot_password_unknown_email_returns_202` | Unknown email | `202` (Accepted — same as known) |
| 3 | `test_forgot_password_rate_limit_exceeded` | 4th request in 5 min | `429` (Too Many Requests) |
| 4 | `test_reset_password_valid_token` | Valid, unexpired token | `200` + password updated |
| 5 | `test_reset_password_expired_token` | Token past expiry | `422` + "expired" |
| 6 | `test_reset_password_used_token` | Token already consumed | `422` + "already been used" |
| 7 | `test_reset_password_invalid_token` | Random/garbage token | `422` + "Invalid or expired" |
| 8 | `test_reset_password_updates_login` | Reset → login with new pwd | Login succeeds |
| 9 | `test_reset_password_old_password_fails` | Reset → login with old pwd | Login fails (`401`) |

### 7.2 🆕 `tests/test_change_password.py`

| # | Test | Scenario | Expected |
|---|------|----------|----------|
| 1 | `test_change_password_valid` | Correct current + new password | `200` + password updated |
| 2 | `test_change_password_wrong_current` | Wrong current password | `403` (Forbidden) |
| 3 | `test_change_password_unauthenticated` | No Bearer token | `401` (Unauthorized) |
| 4 | `test_change_password_short_new` | New password < 8 chars | `422` (Validation Error) |
| 5 | `test_change_password_login_with_new` | Change → login with new | Login succeeds |
| 6 | `test_change_password_login_with_old` | Change → login with old | Login fails (`401`) |
| 7 | `test_change_password_rate_limited` | 4th change in 5 min | `429` (Too Many Requests) |

### 7.3 Existing `tests/test_auth.py`
- The 2 failing tests will be fixed by Phase 0's bcrypt → pbkdf2_sha256 migration.

---

## 🏗️ Phase 8: Frontend — AuthContext Updates

### 8.1 ✏️ `uis/public-website/context/AuthContext.tsx`

Add to `AuthContextType` interface:
```typescript
forgotPassword: (email: string) => Promise<void>;
resetPassword: (token: string, newPassword: string) => Promise<void>;
changePassword: (currentPassword: string, newPassword: string) => Promise<void>;
```

Implement in `AuthProvider`:
```typescript
const forgotPassword = async (email: string) => {
  await apiClient.post('/auth/forgot-password', { email }, { publicRequest: true });
  // Always succeeds — no error thrown even if email not found (anti-enumeration)
};

const resetPassword = async (token: string, newPassword: string) => {
  await apiClient.post('/auth/reset-password', { token, new_password: newPassword }, { publicRequest: true });
};

const changePassword = async (currentPassword: string, newPassword: string) => {
  await apiClient.post('/auth/change-password', {
    current_password: currentPassword,
    new_password: newPassword,
  });
};
```

Preserve existing `#/password_reset_tokens` cleanup import — no issue since TinyDB creates tables lazily.

---

## 🏗️ Phase 9: Frontend — Forgot Password Page

### 9.1 🆕 `uis/public-website/app/(public)/forgot-password/page.tsx`

- Route: `/forgot-password`
- Layout: `(public)` — no auth required
- Form fields: Email (required)
- Submit → `forgotPassword(email)` → always shows success message
- Link back to `/login`

**Error UX table:**

| State | Message to user | Action available |
|-------|-----------------|------------------|
| ✅ Success | "📧 If that email is registered, a password reset link has been sent." | Wait for email |
| ❌ Rate-limited (429) | "⏳ Too many requests. Please try again in a few minutes." | Wait, then retry |
| ❌ Network error | "⚠️ Could not connect to the server. Please check your connection." | Retry |

---

## 🏗️ Phase 10: Frontend — Reset Password Page

### 10.1 🆕 `uis/public-website/app/(public)/reset-password/page.tsx`

- Route: `/reset-password?token=`
- Layout: `(public)` — no auth required
- Reads `token` from `searchParams`
- Form: New Password + Confirm New Password (both min 8 chars)
- Submit → `resetPassword(token, newPassword)`

**Error UX table:**

| State | Message to user | Link / Action |
|-------|-----------------|---------------|
| ✅ Success | "✅ Your password has been reset. You can now log in." | "Go to Login" |
| ❌ Token expired | "⏳ This reset link has expired." | "Request new reset link" |
| ❌ Token already used | "🔁 This reset link has already been used." | "Request new reset link" |
| ❌ Token invalid/garbage | "⚠️ This reset link is invalid." | "Request new reset link" |
| ❌ Rate-limited (429) | "⏳ Too many attempts. Please try again later." | Wait |
| ❌ No token in URL | "⚠️ Missing reset token. Use the full link from your email." | "Go to Forgot Password" |

All "Request new reset link" links point to `/forgot-password`.

---

## 🏗️ Phase 11: Frontend — Change Password Page

### 11.1 🆕 `uis/public-website/app/(protected)/change-password/page.tsx`

- Route: `/change-password`
- Layout: `(protected)` — requires auth (`AuthProvider` + `AuthGuard`)
- Form: Current Password, New Password, Confirm New Password
- Submit → `changePassword(currentPassword, newPassword)`

**Error UX table:**

| State | Message to user | Action |
|-------|-----------------|--------|
| ✅ Success | "✅ Your password has been changed." | "Back to Dashboard" |
| ❌ Wrong current password (403) | "❌ Current password is incorrect." | Re-enter current password |
| ❌ New password too short (422) | "❌ New password must be at least 8 characters." | Fix and resubmit |
| ❌ Rate-limited (429) | "⏳ Too many attempts. Please try again later." | Wait |

---

## 🏗️ Phase 12: Navigation & Integration

### 12.1 ✏️ Login page
Add after the login button:
```html
<p><a href="/forgot-password">Forgot your password?</a></p>
```

### 12.2 ✏️ Register page
Add alongside "Already have an account?":
```html
<p><a href="/forgot-password">Forgot your password?</a></p>
```

### 12.3 ✏️ Dashboard page
Add to Quick Actions card:
```html
<li><a href="/change-password">Change Password</a></li>
```

---

## 🏗️ Phase 13: Configuration & Deployment

### 13.1 ✏️ `pyproject.toml` — Remove bcrypt deps
```diff
-  "libpass[bcrypt]>=1.9.3",
-  "bcrypt>=5.1.0",
```

### 13.2 ✏️ `.env.example` — Add new vars
```bash
# ── Password Reset ──────────────────────────────────────────
PASSWORD_RESET_SECRET=change-me-to-a-random-64-char-string
PASSWORD_RESET_EXPIRE_MINUTES=15
PASSWORD_RESET_RATE_LIMIT_MINUTES=5
PASSWORD_RESET_RATE_LIMIT_MAX=3

# ── Email (Resend) ──────────────────────────────────────────
# Leave RESEND_API_KEY unset to use the console email backend (development).
RESEND_API_KEY=
EMAIL_FROM=noreply@healthcore.com
EMAIL_FROM_NAME=HealthCore

# ── Frontend ────────────────────────────────────────────────
FRONTEND_BASE_URL=http://localhost:3001
```

---

## ✅ Acceptance Criteria

| # | Criterion | How to verify |
|---|-----------|---------------|
| 1 | Forgot password form submits | Fill `/forgot-password` → shows success |
| 2 | Reset email goes to console | Server logs show 📧 block |
| 3 | User enumeration prevented | Same `202` for known + unknown emails |
| 4 | Tokens expire | Set `EXPIRE_MINUTES=1`, wait, get `422` |
| 5 | Tokens single-use | Use token once → `200`, again → `422` |
| 6 | Passwords hashed with pbkdf2_sha256 | Check DB: `hashed_password` not bcrypt format |
| 7 | Authenticated users change password | `/change-password` form works |
| 8 | Change requires current password | Wrong current → `403` |
| 9 | Login works with new password | Integration tests confirm |
| 10 | Rate limiting returns 429 | Exceed limit → `429 Too Many Requests` |
| 11 | All 5 auth tests pass | Fixed by Phase 0 |
| 12 | All new tests pass | 9 + 7 new tests green |
| 13 | Frontend builds | `npm run build` succeeds |
| 14 | PR merged into `main` | After review and approval |

---

## 📋 File Change Summary

| Action | File | Phase |
|--------|------|-------|
| ✏️ | `src/auth/security.py` | **0** |
| ✏️ | `src/auth/service.py` | **0**, 4, 6 |
| ✏️ | `src/app.py` | **0** |
| ✏️ | `pyproject.toml` | **0**, 13 |
| 🆕 | `src/auth/password_reset_token.py` | 1 |
| 🆕 | `src/auth/schemas_password_reset.py` | 1 |
| 🆕 | `src/auth/email_service.py` | 2 |
| ✏️ | `src/common/settings.py` | 3 |
| ✏️ | `src/auth/router.py` | 5 |
| 🆕 | `tests/test_password_reset.py` | 7 |
| 🆕 | `tests/test_change_password.py` | 7 |
| ✏️ | `uis/public-website/context/AuthContext.tsx` | 8 |
| 🆕 | `uis/public-website/app/(public)/forgot-password/page.tsx` | 9 |
| 🆕 | `uis/public-website/app/(public)/reset-password/page.tsx` | 10 |
| 🆕 | `uis/public-website/app/(protected)/change-password/page.tsx` | 11 |
| ✏️ | `uis/public-website/app/(public)/login/page.tsx` | 12 |
| ✏️ | `uis/public-website/app/(public)/register/page.tsx` | 12 |
| ✏️ | `uis/public-website/app/(protected)/dashboard/page.tsx` | 12 |
| ✏️ | `.env.example` | 13 |

---

## ⚡ Dependency Chain (Implementation Order)

```
Phase 0  ───▶ unblocks ALL backend work
                │
Phase 1  ──▶ Phase 2 ──▶ Phase 3 ───▶ Phase 4 ──▶ Phase 5 ──▶ Phase 7
                │                        │
                └──▶ Phase 6 ────────────┘
                
Phase 8  ──▶ Phase 9 ──▶ Phase 10 ──▶ Phase 11 ──▶ Phase 12

Phase 13 (anytime — config & docs)
```

- **Phase 0** first (fix bcrypt, unblock everything)
- **Phases 1→4→5→7** critical backend path
- **Phases 1→2→3→6** run in parallel
- **Phases 8→9→10→11→12** frontend-only, start after backend routes defined
- **Phase 13** config/docs, any time
