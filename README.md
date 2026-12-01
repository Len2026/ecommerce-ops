# 电商运营助手（M12 · 收尾补齐）

面向电商运营团队的单品经营工作台，围绕一个商品走完闭环：
**建档与竞品录入 → 智能诊断 → 创意方案 → 异步素材制作与审核 → 投放建议与人工确认 → 经营数据回填 → 复盘报告 → 行动项转入下一轮诊断**。

一期交付（M1–M7）已完整可跑；二期 M8 文本生成接入真实千问（`AI_MODE=real`），M9 图片素材接入真实万相（`ASSET_MODE=real`），M10 增加登录与角色权限（JWT），M11 批量导入支持 `.xlsx`，M12 补齐库存流水、平台规格映射与场景 2 演示；生视频与投放仍不接真实平台。

- 精简施工图：`SPEC.md`（含第 13 节「决策记录」）
- 里程碑：`TASKS.md`
- 原始需求：`docs/PRD.md`

## 技术栈

| 层 | 选型 |
|---|---|
| 前端 | Vue 3 + Vite + TypeScript + Element Plus（全程统一） |
| 后端 | Python 3.11+ / FastAPI，REST 前缀 `/api` |
| 数据库 | SQLite 单文件（SQLAlchemy，表结构按可迁移 PostgreSQL 设计） |
| 异步任务 | 进程内队列 + 任务表 + 前端 2 秒轮询（无 Redis / Celery） |
| AI | M8 文本生成支持真实千问；M9 图片素材支持真实万相；默认 mock，接口签名不变 |

## 启动方式

### 后端（8000 端口）

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

- 首次启动自动建表并写入防晒衣示例数据（`backend/data/ecommerce.db`），重复启动不重复写。
- 接口文档：http://127.0.0.1:8000/docs
- 可选：复制 `backend/.env.example` 为 `backend/.env` 调整配置（密钥只放环境变量，禁止硬编码）。
- 想快速演示超时：启动前设 `TASK_TIMEOUT_SECONDS=3`；也可在「系统配置」页把超时秒数改成 2 并保存（立即对超时检测生效）。
- 登录 JWT 密钥：`backend/.env` 可设 `JWT_SECRET=...`；不设则用开发默认值并在启动日志告警。
- 首启自动创建演示账号 `operator / operator123`、`admin / admin123`。

### 前端（5173 端口）

```powershell
cd frontend
npm install
npm run dev
```

打开 http://localhost:5173 ，Vite 已把 `/api` 代理到 `http://127.0.0.1:8000`。

## 真文本模型（M8）

文本生成的四处场景（诊断 / 主图 / 脚本 / 投放建议 / 复盘）支持阿里云百炼 DashScope（千问，OpenAI 兼容协议）。

### 切换方式

1. `backend/.env` 增加：
   ```
   AI_MODE=real
   DASHSCOPE_API_KEY=sk-你的key
   ```
   key 只从环境变量读取，不入库、不进配置页、不进仓库、不进日志。
2. base_url / model / timeout / retry 在「系统配置」页填写，留空时用默认
   （`https://dashscope.aliyuncs.com/compatible-mode/v1`、`qwen-plus`、30 秒、重试 2 次）。
3. 重启后端生效。`AI_MODE` 非法值会直接启动失败，不会静默降级。

### 行为约定

- `AI_MODE=mock`（默认）：完全走一期模板，**不加载 openai 依赖**，行为与 M1–M7 一致。
- `AI_MODE=real`：
  - 模型必须返回 JSON，服务端用 Pydantic 契约校验（诊断五块、3 组主图、3 套脚本、投放四要素、复盘五段）；
  - JSON 或结构不合格时把错误回喂模型重试，总尝试次数 = `1 + retry`；
  - 失败（未配 key / 鉴权失败 / 结构不合格 / 网络错误）统一返回 **502**，且**不写任何半成品记录**；
  - 投放素材组合：模型只能从服务端给的「已审核通过且未归档」清单里选 asset_id，服务端落库前再过滤一次并回填 url；
  - 复盘：商品/诊断/素材/投放/经营数据与对比表由服务端计算，模型只生成「归因」与「行动项」，避免编造数字；
  - 真实调用耗时通常 5–20 秒，接口同步等待，前端无需改动。

## 真实生图（M9）

图片素材任务支持通义万相文生图（DashScope 异步任务接口）。

### 切换方式

1. `backend/.env` 增加：
   ```
   ASSET_MODE=real
   DASHSCOPE_API_KEY=sk-你的key
   ```
2. 「系统配置」页的「生图接口占位」参数在 M9 起真实生效：
   - base_url 填 DashScope **API 根地址**（默认 `https://dashscope.aliyuncs.com`，不要带 `/api/v1`）；
   - model 决定服务商分支：`qwen-image` 开头走同步接口（`multimodal-generation/generation`），`wanx` 开头走万相异步接口；其他前缀任务直接失败并提示「不支持的生图模型」；
   - timeout / retry 用于提交、轮询、下载的 HTTP 重试。
3. 重启后端。`ASSET_MODE` 非法值会直接启动失败。

### 行为约定

- `ASSET_MODE=mock`（默认）：与 M4 完全一致，本地 SVG 占位图，四条状态机路径不变。
- `ASSET_MODE=real`：
  - 仅 `image` 任务走万相；`video_script` 任务仍走 Mock 执行器（产出占位图）。
  - 提交流程：关联方案存在时用方案的构图/文案/卖点/视觉建议拼 prompt，否则用商品 + 最新诊断卖点；提交后把服务商 `task_id` 存进 `asset_tasks.provider_task_id`。
  - 轮询映射：`PENDING → pending`、`RUNNING → running`、`SUCCEEDED → succeeded`、`FAILED → failed`；`CANCELED → cancelled`；未知状态保持 running。
  - 成功后下载图片到 `backend/data/assets_files/`（Git 忽略），`Asset.url` 为 `/api/assets-files/<文件名>`，由 FastAPI 静态路由对外提供。
  - 超时沿用队列 `timeout_seconds`；服务商错误写入 `task.error`；失败/超时重试会清空 `provider_task_id` 重新提交。
  - 重启恢复：running 任务按一期规则标失败可重试；若中断时本地仍是 pending 且已有 `provider_task_id`，重新入队后会继续轮询而不是重复提交。
  - 取消：本地置 cancelled 后停止轮询，服务商侧任务不主动取消（可在其控制台查看）。
- 新增列 `asset_tasks.provider_task_id` 由启动时的轻量迁移自动补齐，无需手工改库。

## 场景 2：无线充爆款防守（端到端）

数据自拟，目标：低价新竞品出现后，用「安全 / 温控」差异防守，并形成备货与定价动作。

1. **建档**：商品「磁吸无线充电器 15W」，品类 数码配件，售价 ¥169，主推说明「15W 快充 / 温控保护 / 磁吸对位」；SKU「曜石黑」库存 80、预警阈值 20（A 区「SKU 与库存」）。
2. **低价竞品**：竞品「低价磁吸无线充」¥99，卖点「价格低、轻便」，备注「充电发热明显、对位不稳」。
3. **诊断**：A 区生成诊断 → 卖点矩阵围绕 15W 快充 / 温控保护 / 磁吸对位；价格带显示高于竞品均价；卡点引用低价竞品与发热问题（输出中含「温控」）。
4. **主图**：B 区生成主图方案 → 3 组，其中对比式方案可用「温控 / 安全」正面对位低价竞品。
5. **素材**：发起图片任务 → 素材库「通过」并打标（如「温控对比」）；可在「A 区 · 库存流水与平台映射」看到 SKU 的 create / manual 流水，并给 SKU 添加淘宝 / 京东平台映射。
6. **投放**：生成投放建议 → 素材组合自动引用已通过素材 → admin 确认采纳（促销打法，出价与预算按客单价给出）。
7. **回填**：C 区回填「双11大促近7天」：GMV 3200、曝光 50000、点击 1500、转化 40、ROI 1.5、目标 GMV 4000、目标 CTR 3%、目标 CVR 3%。
8. **复盘**：生成复盘报告 → 归因指出 CVR 未达标与 GMV 差距，行动项 4 条（详情页承接 / 素材扩量 / 目标补差 / 转入下一轮诊断）；点「行动项转入下一轮诊断」生成草稿。
9. **备货与定价**：诊断「优化方向」已给出价格锚定（对标 ¥99 竞品、强调温控价值）与规格库存建议（维持规格梯度、按周监控库存水位）；转入的下一轮诊断可在此基础上补充具体备货量与调价幅度。

> 说明：一期 Mock 复盘的行动项文案为模板生成（不含「备货 / 定价」字面），备货与定价结论落在诊断优化方向与下一轮诊断草稿中；如需复盘文案直接输出这两条，需要调整 AI Mock（M6 范围），本次未改。

## 登录与权限（M10）

### 演示账号（首启自动创建，密码加盐哈希存库）

| 账号 | 密码 | 角色 | 权限 |
|---|---|---|---|
| `operator` | `operator123` | 运营人员 | 全部业务操作（不含审批/配置保存） |
| `admin` | `admin123` | 运营主管 | 全部业务 + 投放审批 + 系统配置保存 |

### 行为约定

- `POST /api/auth/login` 返回 JWT（HS256，24 小时有效）；前端存 localStorage，请求自动带 `Authorization: Bearer <token>`。
- 除 `/api/health` 与 `/api/auth/login` 外，所有业务接口未登录返回 **401**，前端自动清理登录态并跳 `/login`。
- `POST /api/ad-plans/{id}/decision`（审批）、`PUT /api/settings`、`POST /api/settings/platforms` 仅 admin，operator 调用返回 **403**。
- 审批记录的 `reviewer` 由服务端从当前登录用户写入（display_name），请求体不再接受该字段。
- 密码只存 `pbkdf2_sha256$iterations$salt$hash`，任何接口不返回 `password_hash`；登录失败统一提示「用户名或密码错误」。
- JWT 密钥读环境变量 `JWT_SECRET`（未配置时用开发默认值并在启动日志告警）；生产必须配置。
- 静态素材 `/api/assets-files/*` 保持公开，便于 `<img>` 直接加载。

## 场景 1 演示脚本（防晒衣 · 端到端）

> 默认 seed 已含店铺「示例服饰店」与商品「夏季防晒衣」（3 个 SKU，其中「雾霾蓝 / L」库存 5 触发预警，1 个头部竞品）。

1. **登录** `/login`：用 `admin / admin123` 登录（审批与配置保存需要运营主管），登录后进入大盘，看到概览数字、店铺卡片、库存预警（雾霾蓝 / L）、商品表格。
2. **建档**：点进「夏季防晒衣」工作台，A 区可改商品信息、增删 SKU（含预警标记）、维护竞品。
3. **诊断**：A 区「生成诊断」→ 五块结构可编辑 → 改一段文字「保存」→ 刷新仍在 →「确认」。
4. **创意**：B 区上半「生成主图方案」（3 组）/「生成短视频脚本」（3 套）→ 任改一套并保存 → 把一组方案「确认」。
5. **素材**：B 区下半「发起素材生成」（可关联刚确认的方案）→ 时间线走 `排队中 → 生成中 → 已成功` → 素材入素材库 →「通过」并打标。可演示「模拟失败/超时 → 重试」「取消」。
6. **投放**：C 区上半「生成投放建议」→ 素材组合只含已通过且未归档素材 → admin「确认采纳」；再生成一条「驳回」，备注必填。切回「运营人员」审批按钮隐藏。
7. **回填**：C 区下半回填周期「近7天」（GMV 520 / 曝光 20000 / 点击 900 / 转化 12 / ROI 1.6 / 目标 GMV 600、CTR 2%、CVR 2%），CTR / CVR 自动算出。
8. **复盘**：点「生成复盘报告」→ Markdown 五段 + 目标 vs 实际表 → 点「行动项转入下一轮诊断」→ A 区自动出现新的诊断草稿（优化方向 = 行动项）。
9. **导入** `/import`：下载商品模板 → 填写 2 行合法 + 1 行错误（如店铺ID 不存在）→「解析预览」看到第 4 行错误原因 →「确认导入」成功 2 行、跳过 1 行；SKU / 经营数据模板同理。
10. **走势**：回填数据后回大盘，「经营指标走势」柱状图出现对应周期；鼠标悬停可看商品、周期、GMV/CTR/CVR。
11. **配置** `/settings`：改 LLM / 生图 / 生视频占位参数与队列并发/超时/重试并保存；平台授权只录「接入标识」，列表显示脱敏值（如 `sh*********45`）。

## 页面与功能

- `/login` 登录：用户名 + 密码，登录后跳转原页面；顶栏显示当前用户与「退出登录」。
- `/` 运营大盘：概览数字、经营指标走势（SVG 柱状图）、店铺卡片（点击筛选）、商品搜索/状态过滤、库存预警、新建店铺/商品入口。
- `/products/:id` 商品工作台：
  - A 区：商品档案 + SKU（预警标记）+ 库存流水 + 平台规格映射 + 竞品对比 + 智能诊断看板（五块可编辑、保存、确认、归档、历史版本）。
  - B 区上半：创意工场（主图方案 / 短视频脚本，卡片式在线编辑、保存、确认、归档）。
  - B 区下半：素材任务时间线（2 秒轮询、取消、重试）+ 素材库（审核、打标、归档）。
  - C 区上半：投放建议卡 + 人工审批（采纳 / 驳回备注必填）+ 审批记录表。
  - C 区下半：经营数据回填与周期表 + 复盘报告（Markdown 渲染、目标 vs 实际、行动项转诊断）。
- `/import` 批量导入：三类模板下载（CSV）、拖拽上传 `.csv` / `.xlsx`、解析预览、逐行错误明细、确认后落库。
- `/settings` 系统配置：模型接口占位参数、队列参数、平台授权脱敏占位。

## API 清单（前缀 `/api`）

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/health` | 健康检查 + 数据库连通性（无需登录） |
| POST | `/auth/login` | 登录获取 JWT（无需登录） |
| GET | `/auth/me` | 当前登录用户（需登录） |
| GET | `/dashboard/overview` | 店铺数 / 商品总数 / 在售数 / 库存预警数 |
| GET | `/dashboard/stock-alerts` | 库存预警 SKU 列表 |
| GET | `/dashboard/metric-trends?limit=` | 经营指标走势（已回填数据，时间正序） |
| GET / POST | `/shops` | 店铺列表（含商品数）/ 新建 |
| GET / PUT / DELETE | `/shops/{id}` | 详情 / 更新 / 删除（有商品时拒绝） |
| GET / POST | `/products` | 商品列表（`shop_id`/`keyword`/`status`）/ 新建 |
| GET / PUT / DELETE | `/products/{id}` | 详情（含 SKU/竞品）/ 更新 / 级联删除 |
| GET / POST | `/products/{id}/skus` | SKU 列表 / 新增 |
| PUT / DELETE | `/skus/{id}` | 更新 / 删除（改库存写 manual 流水） |
| GET | `/skus/{id}/movements` | 库存流水（最新在前） |
| GET / POST | `/skus/{id}/mappings` | 平台规格映射列表 / 新增 |
| DELETE | `/platform-mappings/{id}` | 删除平台映射 |
| GET / POST | `/products/{id}/competitors` | 竞品列表 / 新增 |
| PUT / DELETE | `/competitors/{id}` | 更新 / 删除 |
| POST | `/products/{id}/diagnoses/generate` | 生成诊断（Mock） |
| GET | `/products/{id}/diagnoses` | 诊断列表（最新在前） |
| GET / PUT | `/diagnoses/{id}` | 详情 / 在线编辑保存 |
| POST | `/diagnoses/{id}/confirm` \| `/archive` | 确认 / 归档 |
| POST | `/products/{id}/creative-plans/generate` | 生成创意方案（`type=image`/`video_script`，≥3 条） |
| GET | `/products/{id}/creative-plans?type=` | 创意方案列表 |
| PUT | `/creative-plans/{id}` | 在线编辑（按类型校验结构，缺字段/空字段 422） |
| POST | `/creative-plans/{id}/confirm` \| `/archive` | 确认 / 归档 |
| POST | `/products/{id}/asset-tasks` | 创建素材任务（`force_fail` / `force_timeout`） |
| GET | `/products/{id}/asset-tasks` | 任务列表 |
| GET | `/asset-tasks/{id}` | 任务详情（轮询） |
| POST | `/asset-tasks/{id}/cancel` \| `/retry` | 取消 / 重试 |
| GET | `/products/{id}/assets` | 素材库（`review_status` / `archived` / `tag`） |
| PATCH | `/assets/{id}` | 审核 / 打标 / 归档 |
| GET | `/placeholders/{kind}.svg` | 本地占位素材（Mock，非业务接口） |
| POST | `/products/{id}/ad-plans/generate` | 生成投放建议（只取 approved 且未归档素材） |
| GET | `/products/{id}/ad-plans` | 建议 + 审批记录列表 |
| POST | `/ad-plans/{id}/decision` | 采纳 / 驳回（驳回备注必填，重复审批 409） |
| GET / POST | `/products/{id}/metrics` | 经营数据列表 / 回填（CTR、CVR 后端计算） |
| PUT / DELETE | `/metrics/{id}` | 更新（重算 CTR/CVR）/ 删除 |
| POST | `/products/{id}/review-reports/generate` | 生成复盘报告（五段） |
| GET | `/products/{id}/review-reports` | 报告列表 |
| GET | `/review-reports/{id}` | 报告详情 |
| POST | `/review-reports/{id}/to-diagnosis` | 行动项转入下一轮诊断 |
| GET | `/imports/templates/{type}.csv` | 模板下载（product / sku / metric） |
| POST | `/imports/{type}/preview` | 上传解析预览（`.csv` / `.xlsx`，逐行校验，不落库） |
| POST | `/imports/{type}/commit` | 确认导入（错误行跳过并报告） |
| GET / PUT | `/settings` | 读取 / 保存模型与队列配置 |
| GET / POST | `/settings/platforms` | 平台授权占位（只存脱敏标识） |

## 导入模板说明（CSV · UTF-8 / XLSX）

- 商品：`店铺ID,商品名称,品类,售价,主推SKU说明,状态`（状态支持 `on_sale/paused` 或 `在售/暂停`）
- SKU：`商品ID,规格名称,库存,库存预警阈值,售价`
- 经营数据：`商品ID,周期说明,GMV,曝光,点击,转化,ROI,目标GMV,目标CTR,目标CVR`

校验规则示例：店铺/商品 ID 必须存在、名称为空报错、数字列必须为非负数、点击不能大于曝光；`状态` 非法值报错。预览不落库，确认后才写入，错误行跳过并在结果中给出行号与原因。

`.xlsx` 说明（M11）：读取第一个工作表，表头需与 CSV 模板完全一致（中文列名），行号按表格实际行号（表头为第 1 行，数据从第 2 行起）；数字单元格自动转文本、整数值不带 `.0`，之后**复用同一套逐行校验与 preview/commit 管线**，不另写校验。模板下载仍为 CSV，可直接用 Excel 另存为 xlsx。

## Mock 与二期替换点

- 文本生成已拆包为 `backend/app/ai/`：
  - `mock_generators.py`：一期模板实现（逻辑未改），mock 模式默认走这里；
  - `real_generators.py`：真实千问调用与结果后处理（延迟导入，mock 不加载 openai）；
  - `llm_client.py`：DashScope 调用 / JSON 解析 / 重试 / 错误分类；
  - `prompts.py`、`contracts.py`、`context.py`、`errors.py`：四场景 prompt、结构契约、上下文整形、异常类型。
- `backend/app/task_runner.py`：进程内队列 + 工作线程 + 任务表，`pending -> running -> succeeded|failed|timeout|cancelled`；超时秒数取配置页 `queue_params.timeout_seconds`（兜底环境变量），后台每秒扫描 + 查询时惰性判断；mock 模式成功写入 `assets`（本地 SVG 占位图），real 模式图片走 `wanx_client` 并落盘到 `data/assets_files`。
- `backend/app/wanx_client.py`：万相异步生图客户端（提交 / 轮询 / 下载），只由 `ASSET_MODE=real` 的 image 任务调用。
- 经营数据：一条记录 = 一个周期汇总；CTR / CVR 由后端计算（百分比），**ROI 为回填项**（本系统不产生真实投放消耗，无法推导）。
- 投放模块只落库建议与审批记录，无任何外部广告平台调用与扣费逻辑。
- 库存流水（M12）：SKU 创建（create）、手动改库存（manual）、导入（import）自动落流水；期初 seed 数据不落流水；负库存仍由校验拦截。
- 平台映射（M12）：同一 SKU 同平台唯一，同一平台下外部规格编码唯一；商品详情接口按 SKU 带回映射列表。
- 二期里程碑 M8–M12 已全部完成。

## 数据表

`shops`、`products`、`skus`、`competitors`、`diagnoses`、`creative_plans`、`asset_tasks`、`assets`、`ad_plans`、`metric_records`、`review_reports`、`sys_configs`、`platform_credentials`、`users`、`stock_movements`、`sku_platform_mappings`。

## 自检与验收对照（SPEC 第 12 节 8 条）

| # | 验收项 | 实现位置 |
|---|---|---|
| 1 | 店铺创建、单品建档、多规格 SKU 与库存维护 | M1：大盘 + 工作台 A 区 |
| 2 | 竞品录入 + 结构化诊断报告 | M1 竞品表 / M2 诊断看板 |
| 3 | ≥3 组主图方案 + ≥3 套脚本 + 在线编辑 | M3 创意工场 |
| 4 | 异步图片/视频任务：状态、失败重试、取消 | M4 任务时间线 |
| 5 | 素材审核、打标、归档 | M4 素材库 |
| 6 | 投放建议 + 人工确认/驳回记录 | M5 C 区上半 |
| 7 | 经营数据录入/导入 + 自动复盘 | M6 回填与复盘 / M7 CSV 导入 |
| 8 | 单品端到端全流程演示 | 本 README「场景 1 演示脚本」 |

- 前端类型检查：`cd frontend && npm run type-check`
- 前端构建：`cd frontend && npm run build`
- 后端语法自检：`cd backend && .\.venv\Scripts\python.exe -m compileall -q main.py app`

## 合规红线（任何里程碑适用）

- 不存平台明文密码 / Cookie，只存接入标识与脱敏状态；登录密码只存加盐哈希。
- JWT 签名密钥只读环境变量 `JWT_SECRET`，不入库、不进代码仓库。
- 投放模块只做建议 + 人工审批记录，禁止任何外部广告接口调用与扣费逻辑。
- 密钥只从环境变量读取，禁止硬编码进仓库。
