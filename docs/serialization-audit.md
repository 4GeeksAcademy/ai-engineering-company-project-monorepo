# Backend Serialization Audit

## Scope

This audit covers the FastAPI routes in `services/api/`. User and profile records remain in TinyDB. Inventory and incident resources remain SQLModel resources. Sensitive values such as password hashes, reset-token hashes, and private identifiers must not be returned by HTTP payloads.

## Endpoint inventory

| Method | Path                                                   | Purpose                        | Before | After |
| ------ | ------------------------------------------------------ | ------------------------------ | ------ | ----- |
| POST   | `/users`                                               | Register user                  | ⚠️     | ✅    |
| GET    | `/users`                                               | List users                     | ❌     | ✅    |
| GET    | `/users/{user_id}`                                     | Read user                      | ❌     | ✅    |
| PUT    | `/users/{user_id}`                                     | Update user                    | ❌     | ✅    |
| DELETE | `/users/{user_id}`                                     | Delete user                    | ⚠️     | ✅    |
| POST   | `/auth/login`                                          | Issue bearer token             | ✅     | ✅    |
| GET    | `/auth/me`                                             | Current identity and profile   | ⚠️     | ✅    |
| POST   | `/auth/forgot-password`                                | Request reset                  | ✅     | ✅    |
| POST   | `/auth/reset-password`                                 | Reset password                 | ✅     | ✅    |
| POST   | `/auth/change-password`                                | Change password                | ✅     | ✅    |
| GET    | `/profiles/me`                                         | Read profile                   | ✅     | ✅    |
| PUT    | `/profiles/me`                                         | Update profile                 | ✅     | ✅    |
| POST   | `/suppliers`                                           | Create supplier                | ✅     | ✅    |
| GET    | `/suppliers`                                           | List suppliers                 | ✅     | ✅    |
| GET    | `/suppliers/{supplier_id}`                             | Read supplier                  | ✅     | ✅    |
| PATCH  | `/suppliers/{supplier_id}/rate`                        | Update supplier rate           | ✅     | ✅    |
| PATCH  | `/suppliers/{supplier_id}/status`                      | Update supplier status         | ✅     | ✅    |
| DELETE | `/suppliers/{supplier_id}`                             | Delete supplier                | ⚠️     | ✅    |
| GET    | `/inventory/products`                                  | List inventory products        | ✅     | ✅    |
| POST   | `/inventory/products`                                  | Create inventory product       | ✅     | ✅    |
| GET    | `/inventory/products/{supply_id}`                      | Read inventory product         | ✅     | ✅    |
| POST   | `/inventory/orders/inbound`                            | Create inbound order           | ✅     | ✅    |
| POST   | `/inventory/orders/outbound`                           | Create outbound order          | ✅     | ✅    |
| GET    | `/inventory/orders`                                    | List inventory orders          | ✅     | ✅    |
| POST   | `/api/incidents/analyze`                               | Analyze aggregate incident CSV | ❌     | ✅    |
| GET    | `/api/incidents/results/export`                        | Export aggregate CSV           | ⚠️     | ✅    |
| POST   | `/api/incident-manager/incidents`                      | Create managed incident        | ✅     | ✅    |
| GET    | `/api/incident-manager/incidents`                      | List managed incidents         | ✅     | ✅    |
| GET    | `/api/incident-manager/incidents/{incident_id}`        | Read managed incident          | ✅     | ✅    |
| PATCH  | `/api/incident-manager/incidents/{incident_id}/status` | Change incident status         | ✅     | ✅    |
| GET    | `/api/incident-manager/summary`                        | Incident summary               | ✅     | ✅    |

Legend: ✅ explicit serialized contract · ⚠️ partial or special-purpose response · ❌ raw/untyped response.

## Findings

### User registration and user projections

Registration previously used `UserResponse`, which could expose email and account metadata outside the identity endpoint. Registration now returns `UserPublic` with `id` and `role`. List, get, and update operations use `UserListItem` and omit email and credentials. Email remains available only in `AuthMeResponse`, while profile fields are returned separately.

### Incident aggregate upload

`POST /api/incidents/analyze` previously returned `dict` from `result.to_dict()`. It now validates the aggregate payload as `IncidentAnalysisResponse` and exposes no source rows or patient identifiers.

### Binary and empty responses

The CSV export route explicitly declares `response_model=None` and `text/csv`. Supplier and user deletes explicitly declare `response_model=None` with `204 No Content`.

### Inventory and incident ORM resources

Inventory rows are serialized through named Pydantic response models. Managed incident rows use `from_attributes=True` response models. No SQLModel row or TinyDB document is returned directly.

## Post-implementation checklist

- [x] Endpoint inventory recorded
- [x] Sensitive user fields removed from public/list projections
- [x] `/auth/me` remains the identity/profile view
- [x] Incident aggregate upload has a named response model
- [x] Binary and 204 routes are explicitly handled
- [x] OpenAPI and regression tests verify contracts
