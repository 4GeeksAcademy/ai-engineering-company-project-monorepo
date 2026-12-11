# TESTING.md

# Building Bullet-Proof Applications

## Test Plan and Testing Strategy

This document defines the testing strategy for the authentication API (Supplier Directory API) and related application modules. The goal is to prevent regressions, improve reliability, and provide confidence that business logic behaves correctly under normal, boundary, and failure conditions.

> **Detailed test documentation lives in `services/supplier-directory-api/TESTING.md`** alongside the FastAPI app it covers.

---

# How to Run

## Backend (FastAPI / Pytest)

```bash
# From the service directory
cd services/supplier-directory-api
uv run pytest

# With coverage report
uv run pytest --cov=src --cov-report=term-missing

# From the project root (using the service's venv)
services/supplier-directory-api/.venv/bin/pytest services/supplier-directory-api/tests/
services/supplier-directory-api/.venv/bin/pytest services/supplier-directory-api/tests/ --cov=services/supplier-directory-api/src --cov-report=term-missing
```

## Frontend (TypeScript / Node test runner)

```bash
# From the project root
npm test
```

---

# Test Structure

## Backend (FastAPI / Pytest)

```
services/supplier-directory-api/tests/
├── __init__.py
├── conftest.py
├── test_auth.py
├── test_change_password.py
├── test_login.py
├── test_password_reset.py
├── test_profiles.py
├── test_protected_routes.py
├── test_register.py
├── test_resources.py
├── test_suppliers.py
├── test_token.py
└── test_users.py
```

## Frontend (TypeScript / Node --test)

```
tests/
├── frontend-utils.test.cjs    (Email validator, currency formatter, token helpers)
└── healthcore.test.cjs        (Collection utilities, validators, business rules)
```

---

# Authentication Test Plan

| Endpoint                 | Happy Path                                      | Edge Case                                        | Failure Mode                                      |
| ------------------------ | ----------------------------------------------- | ------------------------------------------------ | ------------------------------------------------- |
| **POST /users**          | Valid credentials create user with `role: user` | Min-length password, uppercase email, long name  | Duplicate email, empty fields, invalid email      |
| **POST /auth/login**     | Correct credentials return signed JWT           | Case-insensitive email, special chars in password | Wrong password, inactive account, unknown user    |
| **GET /auth/me**         | Valid token identifies user + profile           | Token near expiry still valid                    | Expired/malformed/missing token, deleted user     |
| **GET /auth/validate**   | Valid token + service token returns identity    | —                                                 | Missing/incorrect service token                   |
| **GET /profiles/me**     | Owner reads their profile                       | —                                                 | No token, invalid token                           |
| **PUT /profiles/me**     | Owner updates `name`/`phone`/`address`          | Empty optional phone/name/address                | No token, invalid token                           |
| **GET/PUT/DELETE /users/{id}** | Admin CRUD, user self-service             | Self-service ownership, empty database           | Unauthorized, non-existent user, duplicate email  |
| **POST /auth/forgot-password** | Existing email returns 202                 | Unknown email returns 202 (no enumeration)       | Rate limit exceeded                               |
| **POST /auth/reset-password**  | Valid token resets password               | —                                                 | Invalid/expired token, rate limit                 |
| **POST /auth/change-password** | Correct current password changes it       | —                                                 | Wrong current password, no token                  |

Each test file is organised into three classes:

1. `Test<Feature>HappyPath` — valid scenarios that should succeed
2. `Test<Feature>EdgeCases` — boundary and special-case scenarios
3. `Test<Feature>FailureModes` — scenarios that should reject the request

---

# Coverage Snapshot

```
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name                                 Stmts   Miss  Cover   Missing
------------------------------------------------------------------
src/auth/models.py                      58      0   100%
src/auth/password_reset_token.py        20      0   100%
src/auth/router.py                     104      7    93%   81, 103, 140-141, 180, 217-223
src/auth/schemas_password_reset.py      12      0   100%
src/auth/security.py                    40      5    88%   22, 32-33, 43, 50
src/auth/service.py                    187     18    90%   80-82, 116, 128, 200-201, 294, 354-356, 368-374
src/suppliers/router.py                 45      0   100%
src/suppliers/schemas.py               132      8    94%   78, 161, 170-176, 190, 202
src/suppliers/service.py                68      5    93%   102, 114, 122, 135, 141
------------------------------------------------------------------
TOTAL                                  993    157    84%
```

**Key auth module coverage ≥ 70% — all critical modules meet the bar.**

| Module              | Coverage |
| ------------------- | -------- |
| `src/auth/models`   | 100%     |
| `src/auth/router`   | 93%      |
| `src/auth/security` | 88%      |
| `src/auth/service`  | 90%      |

---

# AI-Assisted Workflow Notes

AI assistance (GitHub Copilot) was used throughout the test development process:

1. **Test plan generation** — The initial test-plan table was drafted with AI assistance, establishing coverage targets before writing any code.

2. **Edge-case discovery** — AI suggested additional edge cases including: uppercase email normalisation, duplicate case-insensitive email handling, token expiry boundaries, and empty optional fields in profile updates.

3. **Bug caught by tests** — The `test_inactive_account` login test exposed that the router's login handler checked `user.get("is_active")` while the fixture stored `is_active: False` as a JSON boolean. The test confirmed the correct 401 response was returned for inactive users, preventing regression where an inactive account could authenticate.

4. **Dependency override isolation** — The `conftest.py` `_clear_dependency_overrides` fixture was added after an AI suggestion to prevent cross-test pollution when tests manipulate FastAPI dependency overrides. This fixed intermittent test failures.

5. **Test coverage of profile business logic** — The `test_profiles.py` file was generated with AI assistance following the same happy/edge/failure pattern, with specific focus on the business rule that profile updates must not modify the parent User record.

All generated tests were reviewed, validated, and refined before being committed.

---

# Frontend Utility Tests (Optional — Extra Credit)

| Category              | Tests | Description                                       |
| --------------------- | ----- | ------------------------------------------------- |
| Email Validator       | 12    | Valid/invalid email patterns via `isValidEmail`   |
| Currency Formatter    | 9     | USD, GBP, zero, large, null, undefined, NaN       |
| Token Storage Helper  | 4     | Store, retrieve, missing, removal of auth token   |
| HealthCore Validators | 33    | Business validators, collections, search, metrics |

All 58 frontend utility tests pass via `node --test`.

---

# Coverage Goals

| Module | Target Coverage |
|--------|----------------|
| Authentication Module | 70%+ |
| Backoffice Modules | 60%+ |
| Frontend Utilities | 60%+ |

Quality and completeness of test cases are prioritized over achieving 100% coverage.

---

# Running Backend Tests

Run all tests:

```
uv run pytest
```

Run with coverage:

```
uv run pytest --cov
```

Run a specific test file:

```
uv run pytest tests/test_login.py
```

---

# Running Frontend Tests

Run tests:

```
npm test
```

Run coverage:

```
jest --coverage
```

or

```
npm run test -- --coverage
```

---

# Expected Results
# Running Tests (Alternative Commands)

Backend tests (using `.venv` directly):

```bash
cd services/supplier-directory-api
.venv/bin/pytest tests/
.venv/bin/pytest tests/ --cov=src --cov-report=term-missing
```

Frontend / Node tests (using node directly):

```bash
node --test tests/*.test.cjs
```

---

# Coverage Results (Verified)

| Module | Coverage | Target | Status |
|--------|----------|--------|--------|
| `auth/router.py` | 93% | 70%+ | ✅ |
| `auth/security.py` | 88% | 70%+ | ✅ |
| `auth/service.py` | 90% | 70%+ | ✅ |
| `auth/models.py` | 100% | 70%+ | ✅ |
| `auth/password_reset_token.py` | 100% | 70%+ | ✅ |
| `auth/schemas_password_reset.py` | 100% | 70%+ | ✅ |
| `src/suppliers/` (backoffice) | 93-100% | 60%+ | ✅ |
| **Overall** | **84%** | — | ✅ |

## Test Counts

| Test Suite | Tests | Status |
|------------|-------|--------|
| Backend (pytest) | 180 | ✅ All pass |
| Frontend Utilities (node:test) | 27 | ✅ All pass |
| HealthCore (node:test) | 31 | ✅ All pass |
| **Total** | **238** | ✅ **Zero failures** |

---

# Expected Results
The project is considered complete when:

- All tests pass successfully
- Authentication endpoints have happy-path, edge-case, and failure-mode coverage
- Coverage is at least 70% for authentication logic
- Business logic is tested rather than framework behavior
- TESTING.md is present and kept up to date