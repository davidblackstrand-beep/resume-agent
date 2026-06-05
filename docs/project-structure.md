# 项目目录结构（Phase 2 后端骨架）

```
resume-agent/
├── .env.example
├── .gitignore
├── README.md
├── docs/
│   ├── prd.md
│   ├── phase1-design.md
│   └── project-structure.md
├── apps/
│   ├── shared/
│   │   ├── pyproject.toml
│   │   └── src/resume_agent/
│   │       ├── __init__.py
│   │       ├── config.py
│   │       ├── enums.py
│   │       ├── db/
│   │       │   ├── __init__.py
│   │       │   ├── base.py
│   │       │   └── session.py
│   │       └── models/
│   │           ├── __init__.py
│   │           ├── mixins.py
│   │           ├── job.py
│   │           ├── screening.py
│   │           ├── resume.py
│   │           ├── resume_parse.py
│   │           └── screening_result.py
│   ├── api/
│   │   ├── pyproject.toml
│   │   ├── alembic.ini
│   │   ├── alembic/
│   │   │   ├── env.py
│   │   │   ├── script.py.mako
│   │   │   ├── README
│   │   │   └── versions/
│   │   │       └── 001_initial_schema.py
│   │   ├── tests/
│   │   │   ├── __init__.py
│   │   │   └── test_health.py
│   │   └── src/resume_agent_api/
│   │       ├── __init__.py
│   │       ├── main.py
│   │       ├── api/
│   │       │   ├── __init__.py
│   │       │   ├── deps.py
│   │       │   ├── health.py
│   │       │   └── v1/
│   │       │       ├── __init__.py
│   │       │       └── router.py
│   │       ├── models/
│   │       │   └── __init__.py
│   │       ├── schemas/
│   │       │   ├── __init__.py
│   │       │   └── health.py
│   │       ├── services/
│   │       │   ├── __init__.py
│   │       │   └── health.py
│   │       └── repositories/
│   │           ├── __init__.py
│   │           ├── base.py
│   │           ├── job.py
│   │           ├── screening.py
│   │           └── resume.py
│   └── worker/
│       ├── pyproject.toml
│       └── src/resume_agent_worker/
│           ├── __init__.py
│           └── main.py
└── infrastructure/
    └── docker/
        ├── docker-compose.yml
        ├── Dockerfile.api
        └── Dockerfile.worker
```
