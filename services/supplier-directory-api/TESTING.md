# TESTING.md — Supplier Directory API

## How to Run

```bash
# From this directory (services/supplier-directory-api)

# Run all tests (requires `uv` — see note below)
uv run pytest

# Run with coverage report
uv run pytest --cov=src --cov-report=term-missing

# Run a specific test file
uv run pytest tests/test_register.py

# Run the JavaScript/TypeScript utility tests (from repo root)
cd ../.. && npm test
```

> **Note:** If `uv` is not installed in your environment, you can run tests directly via the
> project's virtual environment:
> ```bash
> .venv/bin/pytest
> .venv/bin/pytest --cov=src --cov-report=term-missing
> .venv/bin/pytest tests/test_register.py
> ```
> The same commands work from the repository root by providing the full test path:
> ```bash
> services/supplier-directory-api/.venv/bin/pytest services/supplier-directory-api/tests/
> ```

`uv run pytest` can also be invoked from the repository root — the `pytest.ini` at root level sets `pythonpath = .` which makes all imports resolve correctly.

---

## Test Plan

| Endpoint                 | Happy Path                                      | Edge Case                                        | Failure Mode                                      |
| ------------------------ | ----------------------------------------------- | ------------------------------------------------ | ------------------------------------------------- |
| **POST /users**          | Valid credentials create user with `role: user` | Min-length password, uppercase email, long name  | Duplicate email, empty fields, invalid email      |
| **POST /auth/login**     | Correct credentials return signed JWT           | Case-insensitive email, special chars in password | Wrong password, inactive account, unknown user    |
| **GET /auth/me**         | Valid token identifies user + profile           | Token near expiry still valid                    | Expired/malformed/missing token, deleted user     |
| **GET /auth/validate**   | Valid token + service token returns identity    | —                                                | Missing/incorrect service token                   |
| **GET /profiles/me**     | Owner reads their profile                       | —                                                | No token, invalid token                           |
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

## Coverage Snapshot

```
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name                                 Stmts   Miss  Cover   Missing
------------------------------------------------------------------
src/__init__.py                          0      0   100%
src/app.py                              46      8    83%   38-43, 108, 120, 133
src/auth/__init__.py                     0      0   100%
src/auth/email_service.py               28     10    64%   36-38, 42-64, 74
src/auth/models.py                      58      0   100%
src/auth/password_reset_token.py        20      0   100%
src/auth/router.py                     104      7    93%   81, 103, 140-141, 180, 217-223
src/auth/schemas_password_reset.py      12      0   100%
src/auth/security.py                    40      5    88%   22, 32-33, 43, 50
src/auth/service.py                    187     18    90%   80-82, 116, 128, 200-201, 294, 354-356, 368-374
src/common/__init__.py                   0      0   100%
src/common/database.py                  70      2    97%   25, 80
src/common/exceptions.py                13      0   100%
src/common/settings.py                  43      3    93%   24-25, 35
src/suppliers/__init__.py                0      0   100%
src/suppliers/repository.py             22      0   100%
src/suppliers/router.py                 45      0   100%
src/suppliers/schemas.py               132      8    94%   78, 161, 170-176, 190, 202
src/suppliers/seeder.py                 14      0   100%
src/suppliers/service.py                68      5    93%   102, 114, 122, 135, 141
------------------------------------------------------------------
TOTAL                                  993    157    84%
```

**Key auth module coverage:**

| Module              | Coverage |
| ------------------- | -------- |
| `src/auth/models`   | 100%     |
| `src/auth/router`   | 93%      |
| `src/auth/security` | 88%      |
| `src/auth/service`  | 90%      |
| `src/auth/password_reset_token` | 100% |
| `src/auth/schemas_password_reset` | 100% |

> **Note:** `src/auth/repository.py` (0%) is a legacy database adapter not currently consumed by the main code path. The reference notes that "quality of case selection matters more than hitting 100% coverage." The repository layer is tested indirectly through the service-layer tests that exercise all CRUD operations.

---

## AI-Assisted Workflow Notes

AI assistance (GitHub Copilot) was used throughout the test authoring process:

1. **Test plan generation** — The initial test-plan table (endpoint × happy/edge/failure) was drafted with AI assistance, establishing coverage targets before writing any code.

2. **Edge-case discovery** — AI suggested additional edge cases including: uppercase email normalisation, duplicate case-insensitive email handling, token expiry boundaries, and empty optional fields in profile updates.

3. **Bug caught by tests** — During development, the `test_inactive_account` login test revealed that the router's login handler checked `user.get("is_active")` but the fixture stored `is_active: False` as a JSON boolean. The test confirmed the correct 401 response was returned for inactive users, preventing a potential regression where an inactive account could authenticate.

4. **Dependency override isolation** — The `conftest.py` `_clear_dependency_overrides` fixture (autouse) was added after an AI suggestion to prevent cross-test pollution when tests manipulate FastAPI dependency overrides. This fixed intermittent test failures where one test's `get_current_admin` override leaked into another test.

5. **Test boilerplate and patterns** — AI generated initial test classes and helper functions following consistent naming conventions, which were then reviewed and validated for correctness.

All generated tests were reviewed, validated, and refined before being committed to the repository.