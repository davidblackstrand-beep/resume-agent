# HR 简历筛选 Agent — 第一阶段设计文档

> 基于 [prd.md](./prd.md) | 目标：MVP 快速上线 | 本文档不含实现代码

---

## 1. 系统架构设计

### 1.1 设计原则

| 原则 | 说明 |
|------|------|
| **MVP 优先** | 单体应用 + 模块化分包，避免微服务拆分 |
| **异步批处理** | 批量简历解析与评分走任务队列，接口快速返回 |
| **AI 可替换** | 解析、匹配、理由生成统一走 LLM 适配层，便于换模型 |
| **可追溯** | 保留原始文件、解析结果、评分明细，便于 HR 复核 |

### 1.2 总体架构（逻辑视图）

```mermaid
flowchart TB
    subgraph Client["客户端"]
        Web["Web 控制台<br/>JD 上传 / 简历批量上传 / 结果查看"]
    end

    subgraph API["应用层 — API Server"]
        Auth["认证（可选 MVP）"]
        JobAPI["岗位 JD 管理"]
        ScreenAPI["筛选任务管理"]
        ResultAPI["结果查询"]
    end

    subgraph Core["领域服务层"]
        DocSvc["文档服务<br/>上传校验 / 存储 / 文本抽取"]
        ParseSvc["简历解析服务<br/>结构化提取"]
        MatchSvc["匹配评分服务<br/>规则 + LLM 增强"]
        RankSvc["排序推荐服务<br/>Top10"]
    end

    subgraph AI["AI 层"]
        LLM["LLM Provider<br/>OpenAI / Claude / 国产大模型"]
        Prompt["Prompt 模板管理"]
    end

    subgraph Data["数据层"]
        PG[(PostgreSQL)]
        OSS[(对象存储<br/>MinIO / S3)]
        Redis[(Redis<br/>队列 + 缓存)]
    end

    subgraph Worker["异步 Worker"]
        TaskQ["任务队列"]
        Pipeline["解析 → 评分 → 持久化"]
    end

    Web --> API
    API --> Core
    Core --> AI
    Core --> Data
    API --> TaskQ
    TaskQ --> Worker
    Worker --> Core
    Worker --> Data
```

### 1.3 核心业务流程

#### 1.3.1 筛选任务主流程

```mermaid
sequenceDiagram
    participant HR as HR 用户
    participant API as API Server
    participant Q as 任务队列
    participant W as Worker
    participant LLM as LLM
    participant DB as PostgreSQL

    HR->>API: 创建 JD + 批量上传简历
    API->>DB: 保存 JD、简历元数据
    API->>OSS: 存储原始文件
    API->>Q: 投递 screening 任务
    API-->>HR: 返回 screening_id（处理中）

    loop 每份简历
        W->>OSS: 读取文件
        W->>W: PDF/DOCX → 纯文本
        W->>LLM: 结构化解析（技能/经历/学历）
        W->>LLM: JD 匹配 + 分项评分 + 推荐理由
        W->>DB: 写入解析结果与评分
    end

    W->>W: 全量排序，取 Top10
    W->>DB: 更新 screening 状态 = completed
    HR->>API: 轮询/查询 screening 结果
    API-->>HR: Top10 + 匹配度 + 推荐等级 + 理由
```

#### 1.3.2 评分流水线（与 PRD 对齐）

```
原始简历文本
    → LLM 结构化提取（skills, experiences, education, bonus_signals）
    → 与 JD 维度对齐
    → 分项打分：
         技能匹配 40 分
         工作经验 30 分
         学历       20 分
         加分项     10 分
    → 总分（0–100）+ 推荐等级映射
    → 生成自然语言推荐理由
```

**推荐等级映射（建议 MVP 默认）**

| 总分区间 | 推荐等级 | 含义 |
|----------|----------|------|
| ≥ 80 | A — 强烈推荐 | 优先安排面试 |
| 60–79 | B — 推荐 | 可进入复试池 |
| 40–59 | C — 待定 | 储备或人工复核 |
| < 40 | D — 不推荐 | 不建议推进 |

### 1.4 模块职责划分

| 模块 | 职责 | MVP 实现方式 |
|------|------|----------------|
| **Web 控制台** | JD 录入/上传、简历批量上传、任务状态、Top10 结果展示 | 单页或多页 React 应用 |
| **API Server** | REST API、鉴权、参数校验、任务创建 | FastAPI 单体 |
| **Document Service** | 文件类型校验、大小限制、OSS 读写、文本抽取 | `pymupdf` + `python-docx` |
| **Parse Service** | 调用 LLM 将非结构化简历转为 JSON Schema | 固定 Prompt + JSON 输出 |
| **Match Service** | 按 PRD 四维规则打分，LLM 输出分项与理由 | 规则模板 + 一次 LLM 调用 |
| **Rank Service** | 按总分排序，截取 Top10，写入结果表 | SQL `ORDER BY` + `LIMIT 10` |
| **Worker** | 消费队列，串行/有限并发处理简历 | Celery 或 ARQ |

### 1.5 非功能需求（MVP 基线）

| 维度 | MVP 目标 |
|------|----------|
| **并发** | 单 screening 支持 ≤ 50 份简历（可配置） |
| **单次上传** | 单文件 ≤ 10MB；格式 PDF、DOCX |
| **延迟** | 接口响应 < 500ms（异步任务除外）；单份简历处理 15–60s（视 LLM） |
| **可用性** | 任务失败可重试；单份失败不影响同批其他简历 |
| **安全** | HTTPS；文件私有存储；敏感字段不落日志 |

### 1.6 部署架构（MVP）

```
┌─────────────────────────────────────────────┐
│  Docker Compose（开发 / 小规模生产）          │
│  ┌─────────┐ ┌─────────┐ ┌──────────────┐  │
│  │  Web    │ │  API    │ │  Worker × N  │  │
│  └─────────┘ └─────────┘ └──────────────┘  │
│  ┌─────────┐ ┌─────────┐ ┌──────────────┐  │
│  │ Postgres│ │  Redis  │ │  MinIO       │  │
│  └─────────┘ └─────────┘ └──────────────┘  │
└─────────────────────────────────────────────┘
```

后续扩展：API 与 Worker 水平扩展；对象存储换云厂商；引入 API Gateway 与独立鉴权服务。

---

## 2. 技术栈建议

### 2.1 推荐方案（MVP 首选）

兼顾 **AI 生态**、**文档处理**、**开发效率** 与 **部署简单**。

| 层级 | 技术选型 | 理由 |
|------|----------|------|
| **前端** | React 18 + Vite + TypeScript + Ant Design | 表单/表格/上传组件成熟，上手快 |
| **后端** | Python 3.11+ **FastAPI** | 异步友好、OpenAPI 自动生成、AI 库丰富 |
| **任务队列** | **Redis** + **ARQ**（或 Celery） | 轻量；ARQ 基于 asyncio 与 FastAPI 契合 |
| **数据库** | **PostgreSQL 15+** | JSONB 存解析结果；关系型便于筛选任务建模 |
| **对象存储** | **MinIO**（开发）/ **AWS S3 兼容**（生产） | 简历文件与 JD 附件 |
| **文档解析** | `pymupdf`（PDF）+ `python-docx`（DOCX） | 无商业依赖，MVP 足够 |
| **LLM** | **OpenAI GPT-4o-mini** 或 **Claude Haiku** | 成本低、结构化输出稳定；预留多 Provider 接口 |
| **配置** | `pydantic-settings` + `.env` | 密钥与模型参数外置 |
| **容器化** | Docker + Docker Compose | 一键本地与演示环境 |

### 2.2 备选方案

| 场景 | 备选 | 权衡 |
|------|------|------|
| 团队以 Node 为主 | NestJS + BullMQ + Prisma | AI SDK 生态弱于 Python，文档解析需额外服务 |
| 极速无前端 MVP | FastAPI + Swagger UI 仅后端 | 上线最快，体验差，适合内测 |
| 更强 OCR | 扫描版 PDF 接入 Azure Document Intelligence | 成本与集成复杂度上升，二期考虑 |
| 国产合规 | 通义 / 文心 / DeepSeek API | 需单独 Adapter，数据不出境 |

### 2.3 LLM 使用策略（控制成本与稳定性）

1. **两次调用 / 每份简历（MVP）**
   - 调用 1：简历 → 结构化 JSON（技能、经历、学历、加分项线索）
   - 调用 2：结构化数据 + JD → 四维分数 + 推荐理由 + 推荐等级
2. **输出约束**：`response_format: json_schema` 或 Prompt 内嵌 JSON Schema，失败重试 1 次
3. **JD 侧**：创建时解析一次 JD 为 `jd_parsed` 缓存，批量简历共用，避免重复解析
4. **Token 控制**：简历文本截断（如前 8000 字符）+ JD 摘要字段

### 2.4 开发工具链

| 用途 | 工具 |
|------|------|
| API 文档 | FastAPI 自带 Swagger `/docs` |
| 迁移 | Alembic |
| 代码质量 | Ruff + mypy（后端）；ESLint + Prettier（前端） |
| 测试 | pytest（后端）；Vitest（前端，二期） |

---

## 3. 数据库设计

### 3.1 ER 关系概览

```mermaid
erDiagram
    jobs ||--o{ screenings : "1 JD 用于多次筛选"
    screenings ||--|{ resumes : "一次任务含多份简历"
    resumes ||--|| resume_parses : "解析结果 1:1"
    screenings ||--|{ screening_results : "汇总排名"
    resumes ||--o| screening_results : "入选 Top10"

    jobs {
        uuid id PK
        string title
        text raw_content
        jsonb parsed_requirements
        timestamptz created_at
    }

    screenings {
        uuid id PK
        uuid job_id FK
        string status
        int resume_count
        timestamptz completed_at
    }

    resumes {
        uuid id PK
        uuid screening_id FK
        string file_name
        string storage_key
        string mime_type
        string status
    }

    resume_parses {
        uuid resume_id PK_FK
        jsonb structured_data
        text raw_text
    }

    screening_results {
        uuid id PK
        uuid screening_id FK
        uuid resume_id FK
        int rank
        decimal total_score
        string recommendation_level
        text recommendation_reason
        jsonb score_breakdown
    }
```

### 3.2 表结构明细

#### `jobs` — 岗位 JD

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | UUID PK | 主键 |
| `title` | VARCHAR(200) | 岗位名称 |
| `raw_content` | TEXT | JD 原文（粘贴或上传解析后） |
| `parsed_requirements` | JSONB | LLM 解析后的结构化 JD（技能、年限、学历等） |
| `created_at` | TIMESTAMPTZ | 创建时间 |
| `updated_at` | TIMESTAMPTZ | 更新时间 |

**`parsed_requirements` JSON 示例结构**

```json
{
  "required_skills": ["Python", "FastAPI", "PostgreSQL"],
  "preferred_skills": ["Docker", "LLM"],
  "experience_years_min": 3,
  "education_min": "本科",
  "responsibilities": ["负责后端 API 开发"],
  "bonus_keywords": ["开源贡献", "技术博客"]
}
```

#### `screenings` — 筛选任务（一次 JD + 一批简历）

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | UUID PK | 主键 |
| `job_id` | UUID FK → jobs | 关联 JD（MVP 单 JD） |
| `status` | VARCHAR(20) | `pending` / `processing` / `completed` / `failed` |
| `resume_count` | INT | 上传简历总数 |
| `processed_count` | INT | 已处理数（进度展示） |
| `error_message` | TEXT NULL | 整体失败信息 |
| `created_at` | TIMESTAMPTZ | 创建时间 |
| `completed_at` | TIMESTAMPTZ NULL | 完成时间 |

#### `resumes` — 简历文件

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | UUID PK | 主键 |
| `screening_id` | UUID FK → screenings | 所属筛选任务 |
| `file_name` | VARCHAR(255) | 原始文件名 |
| `storage_key` | VARCHAR(500) | 对象存储路径 |
| `mime_type` | VARCHAR(100) | `application/pdf` 等 |
| `file_size` | INT | 字节数 |
| `status` | VARCHAR(20) | `uploaded` / `parsing` / `scored` / `failed` |
| `error_message` | TEXT NULL | 单份失败原因 |
| `created_at` | TIMESTAMPTZ | 上传时间 |

#### `resume_parses` — 简历结构化解析结果

| 字段 | 类型 | 说明 |
|------|------|------|
| `resume_id` | UUID PK/FK → resumes | 与简历 1:1 |
| `raw_text` | TEXT | 抽取的纯文本（审计用） |
| `structured_data` | JSONB | 技能、经历、学历等 |
| `parsed_at` | TIMESTAMPTZ | 解析完成时间 |

**`structured_data` JSON 示例**

```json
{
  "candidate_name": "张三",
  "skills": ["Python", "Django", "MySQL"],
  "work_experiences": [
    {
      "company": "某科技",
      "title": "后端工程师",
      "start": "2020-06",
      "end": "2024-03",
      "description": "负责 API 与数据层"
    }
  ],
  "education": [
    {
      "school": "某大学",
      "degree": "本科",
      "major": "计算机科学",
      "graduation_year": 2020
    }
  ],
  "bonus_signals": ["ACM 区域赛银奖"]
}
```

#### `screening_results` — 评分与推荐（仅 Top10 或全量由配置决定）

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | UUID PK | 主键 |
| `screening_id` | UUID FK | 筛选任务 |
| `resume_id` | UUID FK | 简历 |
| `rank` | INT | 排名 1–10（MVP 只持久化 Top10） |
| `total_score` | DECIMAL(5,2) | 总分 0–100 |
| `recommendation_level` | VARCHAR(10) | A / B / C / D |
| `recommendation_reason` | TEXT | 推荐理由（自然语言） |
| `score_breakdown` | JSONB | 四维得分明细 |
| `created_at` | TIMESTAMPTZ | 生成时间 |

**`score_breakdown` JSON 示例（对齐 PRD）**

```json
{
  "skill_match": { "score": 32, "max": 40, "comment": "匹配 Python、FastAPI，缺少 PostgreSQL 实操描述" },
  "work_experience": { "score": 24, "max": 30, "comment": "3 年后端经验，与 JD 年限要求一致" },
  "education": { "score": 18, "max": 20, "comment": "本科学历，计算机相关专业" },
  "bonus": { "score": 6, "max": 10, "comment": "有竞赛获奖经历" }
}
```

### 3.3 索引设计

| 表 | 索引 | 用途 |
|----|------|------|
| `screenings` | `(job_id)`, `(status, created_at DESC)` | 按岗位查历史任务、列表页 |
| `resumes` | `(screening_id)`, `(screening_id, status)` | 任务内简历列表与进度 |
| `screening_results` | `(screening_id, rank)` UNIQUE | Top10 查询 |

### 3.4 MVP 数据范围说明

- **不做多租户**：单组织使用，无 `tenant_id`（二期加）
- **不做用户表**：MVP 可无登录或单 API Key（`api_keys` 表可二期加）
- **Top10 策略**：全量评分后只 INSERT 排名前 10 的 `screening_results`；完整分数可二期存 `screening_result_details` 或全量写入

---

## 4. API 设计

### 4.1 约定

| 项 | 说明 |
|----|------|
| Base URL | `/api/v1` |
| 格式 | JSON；文件上传 `multipart/form-data` |
| 错误 | RFC 7807 风格 `{ "detail": "...", "code": "..." }` |
| 分页 | `?page=1&page_size=20`（列表接口） |
| ID | UUID 字符串 |

### 4.2 资源一览

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/jobs` | 创建 JD（文本或文件） |
| GET | `/jobs/{job_id}` | 获取 JD 详情 |
| GET | `/jobs` | JD 列表 |
| POST | `/screenings` | 创建筛选任务（指定 job_id + 上传简历） |
| GET | `/screenings/{screening_id}` | 任务状态与进度 |
| GET | `/screenings/{screening_id}/results` | Top10 推荐结果 |
| GET | `/screenings/{screening_id}/resumes` | 任务内简历列表（含状态） |
| GET | `/screenings` | 筛选任务历史列表 |
| DELETE | `/screenings/{screening_id}` | 删除任务及关联数据（可选） |

### 4.3 接口详情

#### `POST /api/v1/jobs` — 创建岗位 JD

**Request（二选一）**

```json
// 方式 A：纯文本
{
  "title": "高级后端工程师",
  "content": "岗位职责：...\n任职要求：..."
}
```

```
// 方式 B：multipart
title: 高级后端工程师
file: jd.pdf | jd.docx | jd.txt
```

**Response `201`**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "高级后端工程师",
  "parsed_requirements": { "required_skills": ["Python"], "..." : "..." },
  "created_at": "2026-06-04T10:00:00Z"
}
```

---

#### `GET /api/v1/jobs/{job_id}`

**Response `200`**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "高级后端工程师",
  "raw_content": "...",
  "parsed_requirements": { },
  "created_at": "2026-06-04T10:00:00Z"
}
```

---

#### `POST /api/v1/screenings` — 创建筛选任务（核心）

**Request `multipart/form-data`**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `job_id` | string | 是 | 已创建的 JD ID |
| `resumes` | file[] | 是 | 批量 PDF/DOCX，MVP 上限建议 50 |

**Response `202 Accepted`**

```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "resume_count": 12,
  "message": "筛选任务已创建，正在后台处理"
}
```

---

#### `GET /api/v1/screenings/{screening_id}` — 任务状态

**Response `200`**

```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing",
  "resume_count": 12,
  "processed_count": 8,
  "progress_percent": 67,
  "created_at": "2026-06-04T10:05:00Z",
  "completed_at": null
}
```

`status` 枚举：`pending` | `processing` | `completed` | `failed`

---

#### `GET /api/v1/screenings/{screening_id}/results` — Top10 推荐

**前置条件**：`status === completed`，否则 `409` 或返回空数组 + 状态说明。

**Response `200`**

```json
{
  "screening_id": "660e8400-e29b-41d4-a716-446655440001",
  "job_title": "高级后端工程师",
  "total_resumes": 12,
  "top_candidates": [
    {
      "rank": 1,
      "resume_id": "770e8400-e29b-41d4-a716-446655440002",
      "file_name": "zhangsan.pdf",
      "candidate_name": "张三",
      "total_score": 86.5,
      "match_rate": "86.5%",
      "recommendation_level": "A",
      "recommendation_level_label": "强烈推荐",
      "recommendation_reason": "技能栈与 JD 高度重合，3 年以上相关后端经验，本科学历符合要求，且有技术竞赛加分。",
      "score_breakdown": {
        "skill_match": { "score": 35, "max": 40 },
        "work_experience": { "score": 27, "max": 30 },
        "education": { "score": 18, "max": 20 },
        "bonus": { "score": 6.5, "max": 10 }
      }
    }
  ]
}
```

---

#### `GET /api/v1/screenings/{screening_id}/resumes` — 简历处理明细

**Response `200`**

```json
{
  "items": [
    {
      "resume_id": "770e8400-e29b-41d4-a716-446655440002",
      "file_name": "zhangsan.pdf",
      "status": "scored",
      "in_top10": true
    },
    {
      "resume_id": "880e8400-e29b-41d4-a716-446655440003",
      "file_name": "lisi.docx",
      "status": "failed",
      "error_message": "无法解析文档内容"
    }
  ]
}
```

---

#### `GET /api/v1/screenings` — 任务列表

**Query**：`job_id?`, `status?`, `page`, `page_size`

**Response `200`**

```json
{
  "items": [
    {
      "id": "660e8400-e29b-41d4-a716-446655440001",
      "job_id": "550e8400-e29b-41d4-a716-446655440000",
      "job_title": "高级后端工程师",
      "status": "completed",
      "resume_count": 12,
      "top_score": 86.5,
      "created_at": "2026-06-04T10:05:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20
}
```

### 4.4 错误码（节选）

| HTTP | code | 场景 |
|------|------|------|
| 400 | `INVALID_FILE_TYPE` | 非 PDF/DOCX |
| 400 | `FILE_TOO_LARGE` | 超过大小限制 |
| 404 | `JOB_NOT_FOUND` | JD 不存在 |
| 404 | `SCREENING_NOT_FOUND` | 任务不存在 |
| 409 | `SCREENING_NOT_COMPLETED` | 结果未就绪 |
| 422 | `RESUME_LIMIT_EXCEEDED` | 超过批量上限 |
| 500 | `LLM_PARSE_FAILED` | 模型调用失败（可重试） |

### 4.5 MVP 不做的 API（二期）

- 多 JD 对比、简历库复用、导出 Excel、WebSocket 实时推送、细粒度权限与组织架构

---

## 5. 项目目录结构

### 5.1 仓库顶层

```
resume-agent/
├── docs/                          # 产品与设计文档
│   ├── prd.md
│   └── phase1-design.md           # 本文档
├── apps/
│   ├── api/                       # FastAPI 后端
│   └── web/                       # React 前端
├── packages/                      # 可选：前后端共享类型（二期）
├── infrastructure/
│   ├── docker/
│   │   ├── Dockerfile.api
│   │   ├── Dockerfile.web
│   │   └── Dockerfile.worker
│   └── docker-compose.yml
├── scripts/                       # 初始化、种子数据、本地启动
├── .env.example
├── README.md
└── Makefile                       # 常用命令封装（可选）
```

### 5.2 后端 `apps/api/`

```
apps/api/
├── pyproject.toml                 # 依赖：fastapi, uvicorn, sqlalchemy, arq, httpx, pymupdf, python-docx
├── alembic/                       # 数据库迁移
│   └── versions/
├── src/
│   └── resume_agent/
│       ├── main.py                # FastAPI 入口、路由挂载
│       ├── config.py              # 环境变量与配置
│       ├── api/
│       │   ├── v1/
│       │   │   ├── router.py
│       │   │   ├── jobs.py        # JD 相关端点
│       │   │   └── screenings.py  # 筛选任务与结果
│       │   └── deps.py            # 依赖注入（DB session 等）
│       ├── models/                # SQLAlchemy ORM
│       │   ├── job.py
│       │   ├── screening.py
│       │   ├── resume.py
│       │   └── screening_result.py
│       ├── schemas/               # Pydantic 请求/响应模型
│       │   ├── job.py
│       │   └── screening.py
│       ├── services/
│       │   ├── document.py        # 文件存储与文本抽取
│       │   ├── job.py             # JD 创建与解析
│       │   ├── screening.py       # 任务创建与状态
│       │   ├── parse.py           # 简历结构化
│       │   ├── match.py           # 评分与推荐等级
│       │   └── rank.py            # Top10 排序
│       ├── ai/
│       │   ├── base.py            # LLM 抽象接口
│       │   ├── openai_provider.py
│       │   └── prompts/           # Prompt 模板（.md 或 .yaml）
│       │       ├── parse_resume.txt
│       │       ├── parse_jd.txt
│       │       └── score_match.txt
│       ├── repositories/          # 数据访问层（可选，小项目可合并到 services）
│       ├── worker/
│       │   ├── settings.py        # ARQ 配置
│       │   └── tasks.py             # 异步任务：process_screening
│       └── db/
│           ├── session.py
│           └── base.py
└── tests/
    ├── test_jobs.py
    └── test_screening_flow.py
```

### 5.3 前端 `apps/web/`

```
apps/web/
├── package.json
├── vite.config.ts
├── index.html
└── src/
    ├── main.tsx
    ├── App.tsx
    ├── api/                       # 封装 fetch / axios
    │   ├── client.ts
    │   ├── jobs.ts
    │   └── screenings.ts
    ├── pages/
    │   ├── JobCreate.tsx          # 上传/粘贴 JD
    │   ├── ScreeningCreate.tsx    # 选择 JD + 批量上传简历
    │   ├── ScreeningDetail.tsx    # 进度轮询
    │   └── ScreeningResults.tsx   # Top10 表格与详情
    ├── components/
    │   ├── FileUploader.tsx
    │   ├── ScoreBreakdown.tsx
    │   └── RecommendationBadge.tsx
    ├── types/                     # TS 类型（与 API 响应对齐）
    └── hooks/
        └── useScreeningPoll.ts    # 轮询任务状态
```

### 5.4 配置与基础设施

```
infrastructure/
├── docker-compose.yml             # postgres, redis, minio, api, worker, web
└── docker/
    ├── Dockerfile.api
    ├── Dockerfile.worker          # 与 api 同镜像，不同 entrypoint
    └── Dockerfile.web
```

### 5.5 模块依赖方向（便于二期拆分）

```
api/v1  →  services  →  repositories / ai
                ↓
            worker/tasks  →  同一套 services（禁止在 worker 重复业务逻辑）
```

---

## 6. MVP 实施路线图（建议）

| 阶段 | 周期（估） | 交付物 |
|------|------------|--------|
| **Sprint 1** | 3–5 天 | 项目骨架、Docker、JD CRUD、文件上传 OSS |
| **Sprint 2** | 5–7 天 | 文档抽取 + LLM 解析 + 评分流水线 + Worker |
| **Sprint 3** | 3–5 天 | Top10 结果 API、Web 三页流程、联调 |
| **Sprint 4** | 2–3 天 | 错误处理、限流、日志、演示数据 |

**MVP 验收标准（对齐 PRD）**

1. 支持单个 JD 创建与解析缓存  
2. 支持批量上传简历（PDF/DOCX）并异步处理  
3. 输出 Top10：匹配度、推荐等级（A/B/C/D）、推荐理由及四维得分  
4. HR 可在 Web 端完成「创建 JD → 上传简历 → 查看 Top10」全流程  

---

## 7. 风险与缓解

| 风险 | 缓解 |
|------|------|
| LLM 输出不稳定 | JSON Schema + 校验 + 重试；分项分数范围校验 |
| 扫描版 PDF 无法抽取 | MVP 仅支持可选文本层 PDF；失败明确提示 |
| 批量成本高 | JD 预解析；选用 mini 模型；限制批量数 |
| 评分主观性 | 保留 `score_breakdown` 与原文，便于 HR 人工复核 |

---

*文档版本：v1.0 | 阶段：Phase 1 架构设计 | 下一步：按 Sprint 拆分任务并开始实现*
