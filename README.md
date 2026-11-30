# 电商运营助手（M2 智能诊断）

面向电商运营团队的单品经营工作台。当前进度：**M2 智能诊断**（M1 建档闭环 + Mock 结构化诊断，未接真实大模型）。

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

## M1 验证方法（TASKS.md 验收步骤）

1. 打开 http://localhost:5173 ，点「新建店铺」，填店铺名 + 平台，保存后店铺卡片出现。
2. 点「新建商品」，选刚建的店铺，填名称 / 品类 / 售价并保存，商品表格出现该行。
3. 点该行「工作台」，在 A 区「SKU 与库存」新增 3 个 SKU，其中一个库存填 5（阈值保持 10）。
4. 在同一页「竞品对比」新增 1 个竞品（名称必填）。
5. 返回大盘：概览「库存预警」数字 +1，下方「库存预警」列表出现该商品 + 规格 + 库存 5。
6. 大盘可用搜索框按商品名筛选，点店铺卡片可按店铺过滤，点「清除/关闭标签」恢复全量。
7. 删除校验：店铺下有商品时删除店铺会被拒绝（提示先删除商品）；删除商品会级联删除其 SKU 与竞品。

## M2 验证方法（TASKS.md 验收步骤）

1. 打开防晒衣商品工作台 `/products/1`，滚到「A 区 · 智能诊断」，点「生成诊断」（约 0.5–1 秒 Mock 延迟）。
2. 看板出现五块结构：目标客群、价格带分析、核心卖点矩阵（卖点 / 证据 / 与竞品差异）、转化卡点、优化方向；内容引用当前商品名、SKU、竞品名称与价格，并突出「凉感透气」方向。
3. 随便改一段文字（如目标客群），点「保存」，刷新页面后修改仍在。
4. 点「确认」→ 状态变「已确认」且先自动保存当前编辑；点「归档」→ 状态变「已归档」。
5. 再点一次「生成诊断」，历史上方下拉出现两个版本，可切换查看与编辑（默认最新）。
6. 接口自测：`curl -X POST http://127.0.0.1:8000/api/products/1/diagnoses/generate`，返回体含五块字段且 `status=draft`。

## 当前 API

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/api/health` | 健康检查 + 数据库连通性 |
| GET | `/api/dashboard/overview` | 店铺数 / 商品总数 / 在售数 / 库存预警数 |
| GET | `/api/dashboard/stock-alerts` | 库存预警 SKU 列表 |
| GET | `/api/shops` | 店铺列表（含商品数） |
| POST | `/api/shops` | 新建店铺 |
| GET / PUT / DELETE | `/api/shops/{id}` | 店铺详情 / 更新 / 删除（有商品时拒绝） |
| GET | `/api/products` | 商品列表，支持 `shop_id` / `keyword` / `status` 过滤 |
| POST | `/api/products` | 新建商品 |
| GET / PUT / DELETE | `/api/products/{id}` | 详情（含 SKU / 竞品）/ 更新 / 级联删除 |
| GET / POST | `/api/products/{id}/skus` | SKU 列表 / 新增 |
| PUT / DELETE | `/api/skus/{id}` | 更新 / 删除 SKU |
| GET / POST | `/api/products/{id}/competitors` | 竞品列表 / 新增 |
| PUT / DELETE | `/api/competitors/{id}` | 更新 / 删除竞品 |
| POST | `/api/products/{id}/diagnoses/generate` | 生成诊断（Mock，0.5–1 秒） |
| GET | `/api/products/{id}/diagnoses` | 该商品诊断列表（最新在前） |
| GET / PUT | `/api/diagnoses/{id}` | 诊断详情 / 在线编辑保存 |
| POST | `/api/diagnoses/{id}/confirm` | 确认诊断 |
| POST | `/api/diagnoses/{id}/archive` | 归档诊断 |

## 前端页面（M2）

- `/` 运营大盘：概览数字、店铺卡片（点击筛选）、商品搜索与状态过滤、库存预警列表、新建店铺/商品入口。
- `/products/:id` 商品工作台：A 区档案（商品信息 + SKU 表格 + 库存预警标记 + 竞品对比表）+ 智能诊断看板（五块可编辑、保存、确认、归档、历史版本切换）。
- B 区（创意/素材）与 C 区（投放/复盘）分别在 M3–M6 开放；批量导入页在 M7 开放。

## 已建表

`shops`、`products`、`skus`、`competitors`、`diagnoses`。

其余表（`creative_plans`、`asset_tasks`、`assets`、`ad_plans`、`metric_records`、`review_reports`、`sys_configs`、`platform_credentials`）按 SPEC 第 13 节设计，在后续里程碑落地。

## Mock 与二期替换点

诊断已由 `backend/app/ai_service.py` 提供 Mock：用模板 + 当前商品/竞品真实字段拼装结构化假数据（延迟 0.5–1 秒），代码内标注 `MOCK`。二期接真实大模型时只替换该模块内部实现，返回结构不变，前端与表结构均不动。

## 合规红线（任何里程碑适用）

- 不存平台明文密码 / Cookie，只存接入标识与脱敏状态。
- 投放模块只做建议 + 人工审批记录，禁止任何外部广告接口调用与扣费逻辑。
- 密钥只从环境变量读取，禁止硬编码进仓库。
