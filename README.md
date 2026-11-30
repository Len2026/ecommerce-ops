# 电商运营助手（M0 脚手架）

面向电商运营团队的单品经营工作台。当前进度：**M0 脚手架 + 示例数据**（不含业务功能，未接 AI）。

- 需求精简施工图：`SPEC.md`（含第 13 节「决策记录」，冲突已拍板）
- 里程碑清单：`TASKS.md`
- 原始需求：`docs/PRD.md`

## 技术栈

| 层 | 选型 |
|---|---|
| 前端 | Vue 3 + Vite + TypeScript + **Element Plus**（全程统一，不混用原生组件样式） |
| 后端 | Python 3.11+ / FastAPI，REST 前缀 `/api` |
| 数据库 | SQLite 单文件（SQLAlchemy，表结构按可迁移 PostgreSQL 设计） |
| 异步任务 | 一期：后端进程内队列 + 任务表 + 前端 2 秒轮询（无 Redis/Celery） |
| AI | 一期全部 Mock，接口签名按真实调用设计 |

## 启动方式

### 1. 后端（8000 端口）

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

- 数据库自动建表在 `backend/data/ecommerce.db`（首次启动自动写入防晒衣示例数据，重复启动不重复写）。
- 接口文档：http://127.0.0.1:8000/docs
- 可选：复制 `backend/.env.example` 为 `backend/.env` 调整配置（密钥只放环境变量，禁止硬编码）。

### 2. 前端（5173 端口）

```powershell
cd frontend
npm install
npm run dev
```

打开 http://localhost:5173 ，Vite 已把 `/api` 代理到 `http://127.0.0.1:8000`。

## M0 验证方法

1. `curl http://127.0.0.1:8000/api/health` 返回 `status=ok`、`database=ok`。
2. `curl http://127.0.0.1:8000/api/products` 返回「夏季防晒衣」。
3. 浏览器打开 http://localhost:5173 ，大盘页「服务状态」两块均为绿色，表格出现「示例服饰店 / 夏季防晒衣 / 服饰 / ¥129.00」。

## 当前 API（M0 仅两个）

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/api/health` | 健康检查 + 数据库连通性 |
| GET | `/api/products` | 只读商品列表，支持 `shop_id` / `keyword` / `status` 过滤 |

## M0 已建表

`shops`、`products`、`skus`、`competitors`。

其余表（`diagnoses`、`creative_plans`、`asset_tasks`、`assets`、`ad_plans`、`metric_records`、`review_reports`、`sys_configs`、`platform_credentials`）按 SPEC 第 13 节设计，在 M1–M7 对应里程碑落地。

## Mock 与二期替换点

M0 无任何 AI 调用。M2 起 `ai_service` 以模板 + 当前商品/竞品字段拼装结构化假数据（延迟 0.5–1 秒），二期只替换 `ai_service` 与任务执行器内部，前端与表结构不变。

## 合规红线（任何里程碑适用）

- 不存平台明文密码 / Cookie，只存接入标识与脱敏状态。
- 投放模块只做建议 + 人工审批记录，禁止任何外部广告接口调用与扣费逻辑。
- 密钥只从环境变量读取，禁止硬编码进仓库。
