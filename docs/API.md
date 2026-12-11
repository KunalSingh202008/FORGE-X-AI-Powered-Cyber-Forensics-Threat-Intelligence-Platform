# API

All endpoints are namespaced at `/api/v1`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Service liveness |
| POST | `/cases` | Register an investigation case |
| GET | `/cases` | List non-archived cases (`include_archived=true` includes all) |
| GET | `/cases/{id}` | Read a case by UUID |
| PATCH | `/cases/{id}` | Update title, description, or status |

Case references are unique and must use 3–64 characters from letters, digits, `.`, `_`, and `-`. Authentication and case-level authorization are planned before evidence endpoints are exposed.
