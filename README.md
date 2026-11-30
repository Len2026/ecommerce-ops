# 电商运营助手（M6 经营回填与闭环复盘）

面向电商运营团队的单品经营工作台。当前进度：**M6 经营回填与闭环复盘**（建档 → 诊断 → 创意 → 素材任务 → 投放审批 → 经营回填 → 复盘转诊断闭环；全部 AI 为 Mock，未接真实模型/生图/广告平台）。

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
- 想快速演示超时：启动前设 `TASK_TIMEOUT_SECONDS=3`（默认 60），超时任务约 3 秒后被标记 `timeout`。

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

## M3 验证方法（TASKS.md 验收步骤）

1. 打开防晒衣商品工作台 `/products/1`，先在 A 区生成一份诊断（创意方案依赖最新诊断）。
2. 滚到「B 区 · 创意方案与脚本」，默认为「主图方案」页签，点「生成主图方案」→ 出现 3 组方案。
3. 每组含 构图版式 / 核心文案 / 主打卖点 / 视觉呈现建议 四个字段，且三组版式与标题互不相同；内容引用本商品与诊断结论（诊断 #id 显示在卡片右上角）。
4. 切到「短视频脚本」→ 点「生成短视频脚本」→ 出现 3 套脚本，每套含开头 3 秒钩子、≥3 条分镜（画面描述 + 口播台词）、促单转化话术。
5. 任改一套脚本的钩子、增删一条分镜，点「保存」，刷新页面后修改仍在。
6. 点「确认」→ 状态「已确认」（会先保存当前编辑）；「归档」→ 状态「已归档」。
7. 接口自测：`curl -X POST http://127.0.0.1:8000/api/products/1/creative-plans/generate -H "Content-Type: application/json" -d "{\"type\":\"image\"}"`，返回 3 条 `draft` 方案。

## M4 验证方法（TASKS.md 验收步骤）

1. 打开防晒衣商品工作台 `/products/1`，滚到「B 区 · 素材任务与素材库」。
2. 点「发起素材生成」→ 类型选「图片」→ 创建任务，时间线出现任务并显示「排队中 / 生成中 / 已成功」状态流转（每 2 秒轮询，结束后自动停止轮询）。
3. 任务成功后素材自动出现在「素材库」网格（占位图由本地 SVG 生成，无外部接口）。
4. 素材卡片上点「通过」或「驳回」，标签下拉可回车打标（保存后刷新仍在）；点「归档」→ 素材出现「已归档」，再点「取消归档」恢复；归档不改变审核状态。
5. 再发起一个任务，勾选「模拟失败（force_fail）」→ 任务状态变「失败」并显示 Mock 错误；点「重试」→ 重新入队并成功（`retry_count=1`）。
6. 勾选「模拟超时（force_timeout）」发起任务 → 超过配置超时秒数后变「超时」；点「重试」可成功。建议以 `TASK_TIMEOUT_SECONDS=3` 启动后端便于演示。
7. 发起任务后立刻点「取消」→ 状态变「已取消」，不会产出素材；对已成功的任务再点取消/重试会被拒绝（409）。

## M5 验证方法（TASKS.md 验收步骤）

1. 顶栏右上角「当前角色」切到 **运营主管（admin）**，角色会存 localStorage，刷新不丢。
2. 进入防晒衣商品工作台 `/products/1`，滚到「C 区 · 投放建议与审批」，先确保 B 区至少有一个素材点过「通过」。
3. 点「生成投放建议」→ 出现建议卡，含人群定向 / 出价策略 / 预算说明 / 素材组合；素材组合只包含**已审核通过且未归档**的素材缩略图（未审核 / 已驳回 / 已归档素材不会出现，可用「素材 #id」核对）。
4. admin 角色点「确认采纳」→ 卡片状态变「已采纳」，下方「审批记录」出现审批人（运营主管 / admin）与审批时间。
5. 再生成一条建议点「驳回」→ 备注为空时「确认驳回」按钮不可点；直接提交会被拦下并提示「驳回必须填写备注」。填写备注后提交，记录里能看到备注。
6. 同一建议重复审批会被拒绝（409）；已采纳/已驳回的建议不再显示审批按钮。
7. 顶栏切回「运营人员（operator）」→ 未审批建议只显示「仅运营主管（admin）可审批」，审批按钮隐藏。
8. 红线自查：页面上只有建议与审批记录，没有任何「去投放 / 创建广告计划」入口。

## M6 验证方法（TASKS.md 验收步骤）

1. 打开防晒衣商品工作台 `/products/1`，滚到「C 区 · 经营回填与复盘」。
2. 回填一条周期汇总数据（周期写「近7天」，GMV 520、曝光 20000、点击 900、转化 12、ROI 1.6、目标 GMV 600、目标 CTR 2、目标 CVR 2），保存。
3. 表格出现该记录，**CTR / CVR 由后端计算**（4.50% / 1.33%），可编辑、可删除；一条记录就是一个周期，不会拆成 7 条。
4. 点「生成复盘报告」→ 报告区渲染 Markdown，含五段：单品全景、诊断总结、已采纳视觉/内容资产、投放实验记录、经营复盘；其中「目标 vs 实际」为表格（GMV 未达标、CTR 达标、CVR 未达标）。
5. 报告底部有行动项列表；点「行动项转入下一轮诊断」→ 提示新建的诊断草稿 id，A 区诊断看板自动刷新并切到新草稿，优化方向 = 行动项（来源留痕）。
6. 再回填一条不同周期的数据并生成报告，报告下拉出现两个版本可切换。
7. 接口侧：`POST /api/products/1/review-reports/generate`（无经营数据时返回 400 提示先回填）。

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
| POST | `/api/products/{id}/creative-plans/generate` | 生成创意方案（`type=image` / `video_script`，一次 ≥3 条） |
| GET | `/api/products/{id}/creative-plans?type=` | 创意方案列表（最新在前，可按类型过滤） |
| PUT | `/api/creative-plans/{id}` | 在线编辑标题与内容（按类型校验结构） |
| POST | `/api/creative-plans/{id}/confirm` | 确认方案 |
| POST | `/api/creative-plans/{id}/archive` | 归档方案 |
| POST | `/api/products/{id}/asset-tasks` | 创建素材生成任务（可带 `force_fail` / `force_timeout`） |
| GET | `/api/products/{id}/asset-tasks` | 任务列表（最新在前） |
| GET | `/api/asset-tasks/{id}` | 任务详情（前端轮询用） |
| POST | `/api/asset-tasks/{id}/cancel` | 取消任务（仅 pending / running） |
| POST | `/api/asset-tasks/{id}/retry` | 重试任务（仅 failed / timeout，retry_count+1） |
| GET | `/api/products/{id}/assets` | 素材库列表（`review_status` / `archived` / `tag` 过滤） |
| PATCH | `/api/assets/{id}` | 审核（pending/approved/rejected）/ 打标 / 归档（is_archived） |
| GET | `/api/placeholders/{kind}.svg` | 本地占位素材（Mock，非业务接口） |
| POST | `/api/products/{id}/ad-plans/generate` | 生成投放建议（Mock，素材组合只取 approved 素材） |
| GET | `/api/products/{id}/ad-plans` | 投放建议 + 审批记录列表（最新在前） |
| POST | `/api/ad-plans/{id}/decision` | 确认采纳 / 驳回（驳回备注必填，重复审批 409） |
| GET | `/api/products/{id}/metrics` | 经营数据列表（周期汇总，最新在前） |
| POST | `/api/products/{id}/metrics` | 回填经营数据（CTR/CVR 后端计算） |
| PUT / DELETE | `/api/metrics/{id}` | 更新（重算 CTR/CVR）/ 删除 |
| POST | `/api/products/{id}/review-reports/generate` | 生成复盘报告（Mock，SPEC 6.4 五段） |
| GET | `/api/products/{id}/review-reports` | 复盘报告列表（最新在前） |
| GET | `/api/review-reports/{id}` | 复盘报告详情 |
| POST | `/api/review-reports/{id}/to-diagnosis` | 行动项转入下一轮诊断（新建草稿） |

## 前端页面（M6）

- 全局顶栏：当前角色切换（运营人员 / 运营主管，localStorage 持久化）。
- `/` 运营大盘：概览数字、店铺卡片（点击筛选）、商品搜索与状态过滤、库存预警列表、新建店铺/商品入口。
- `/products/:id` 商品工作台：
  - A 区：档案（商品信息 + SKU + 竞品）+ 智能诊断看板（五块可编辑、保存、确认、归档、历史版本切换）。
  - B 区上半：创意工场（主图方案 / 短视频脚本页签、卡片式在线编辑、保存 / 确认 / 归档，标注依据的诊断 id）。
  - B 区下半：素材任务（发起任务、时间线、状态标签、进度条、取消 / 重试、2 秒轮询）+ 素材库网格（审核通过/驳回、打标、归档/取消归档）。
  - C 区上半：投放建议卡（人群 / 出价 / 预算 / 已审核素材组合）+ 审批按钮 + 审批记录表；operator 角色隐藏审批按钮。
  - C 区下半：经营数据回填表单与周期表（编辑/删除）+ 复盘报告（Markdown 渲染、目标 vs 实际对比表、行动项转下一轮诊断）。
- 批量导入页与系统配置页在 M7 开放。

## 已建表

`shops`、`products`、`skus`、`competitors`、`diagnoses`、`creative_plans`、`asset_tasks`、`assets`、`ad_plans`、`metric_records`、`review_reports`。

剩余表（`sys_configs`、`platform_credentials`）按 SPEC 第 13 节设计，在 M7 落地。

## Mock 与二期替换点

- `backend/app/ai_service.py`：诊断、主图方案、短视频脚本、投放建议、复盘报告均以模板 + 当前商品/诊断/竞品/已审核素材/经营数据真实字段拼装（每次延迟 0.5–1 秒），代码内标注 `MOCK`。创意生成严格使用该商品最新一条诊断，无诊断时接口返回 400；投放建议只取 `review_status=approved` 且 `is_archived=false` 的素材；复盘报告只取最新周期经营数据与已确认/已审批内容，无经营数据时返回 400。
- `backend/app/task_runner.py`：进程内队列 + 工作线程 + 任务表，默认 2 并发；`pending -> running -> succeeded|failed|timeout|cancelled`；超时由后台扫描（每秒）+ 查询时惰性判断双重兜底；成功任务写入 `assets`（占位 SVG），不调任何外部生图/生视频接口。
- 经营数据：一条记录 = 一个周期汇总；`ctr / cvr` 由后端按点击÷曝光、转化÷点击计算（百分比），`roi` 为回填值。
- 投放模块只落库建议与审批记录（`reviewer / reviewed_at / decision / remark`），无任何外部广告平台调用、无扣费逻辑。
- 二期替换点：只替换 `ai_service` 与 `task_runner` 内部实现（真实模型/真实任务队列），返回结构与表结构不变，前端不改。

## 合规红线（任何里程碑适用）

- 不存平台明文密码 / Cookie，只存接入标识与脱敏状态。
- 投放模块只做建议 + 人工审批记录，禁止任何外部广告接口调用与扣费逻辑。
- 密钥只从环境变量读取，禁止硬编码进仓库。
