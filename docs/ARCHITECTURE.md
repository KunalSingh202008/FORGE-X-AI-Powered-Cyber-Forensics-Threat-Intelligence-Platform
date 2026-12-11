# Architecture

FORGE-X separates presentation (`apps/web` and eventually `apps/desktop`), API/domain services (`backend/app`), forensic parsers (`forensic_engine`), and reproducible research (`ml`, `research`). The Phase 1 backend is deliberately minimal: configuration enters through `core`, persistence through `database`, and HTTP endpoints through `api`. Later domain modules must not execute uploaded files and must analyze working copies only.

