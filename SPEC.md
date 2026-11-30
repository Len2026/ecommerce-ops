# SPEC.md — 电商运营助手（精简施工图）

> 用法：本文件放项目根目录，原需求文档放 `docs/PRD.md`。CodeBuddy 每次开工前先读本文件 + `TASKS.md`，只做当前里程碑，不超前实现。
> 来源：由 PRD 2.6 节精简，原文有冲突时以本文件为准。

## 1. 项目一句话

面向电商运营团队的单品经营工作台，围绕一个商品走完闭环：
`建档与竞品录入 -> 智能诊断 -> 创意方案 -> 异步素材制作与审核 -> 投放建议与人工确认 -> 经营数据回填 -> 复盘报告 -> 建议转入下一轮诊断`

交付：可运行的前端 + 后端 + 示例数据（防晒衣场景）+ 导入模板 + 一条端到端可演示的完整链路。

## 2. 技术栈（定死，不要自行更换）

- 前端：Vue 3 + Vite + TypeScript，单页应用，普通 CSS / 组件库二选一后全程统一，不要混用
- 后端：Python 3.11 + FastAPI，REST API，前缀 `/api`
- 数据库：SQLite（本地单文件，SQLAlchemy），表结构预留迁移到 PostgreSQL 的可能，不要写 SQLite 专属 SQL
- 异步任务：一期用后端进程内队列 + 数据库任务表 + 前端轮询（每 2 秒），不要引入 Redis/Celery
- AI：一期全部 Mock（见第 7 节），接口签名按真实调用设计，方便二期替换为 DeepSeek 等真实模型
- 运行：前端 `npm run dev`，后端 `uvicorn main:app --reload --port 8000`，README 写清两条启动命令

## 3. 用户角色（简化版，不要做复杂权限系统）

- `operator` 运营人员：建档、竞品、发起诊断/创意/素材任务、编辑 AI 内容、审核素材、回填数据、看复盘
- `admin` 运营主管/管理员：额外可审批投放建议、改系统配置页参数
- 实现方式：一期只做前端角色切换下拉（存 localStorage），后端接口不做真实鉴权，但投放审批接口必须记录 `reviewer + reviewed_at + decision`

## 4. 页面清单（4 页，不要多建）

### P1 运营大盘 `/`
- 店铺卡片列表（店铺名、平台、商品数）
- 概览数字：商品总数、在售数、库存预警数（SKU 库存 < 阈值，默认 10）
- 库存预警列表、商品搜索、快捷入口：新建商品 / 批量导入

### P2 商品工作台 `/products/:id`（核心页，三区）
- A 区 档案与诊断：商品基础信息、SKU 表格、竞品对比表、「生成诊断」按钮、诊断看板（见 6.1 结构，全部可编辑保存）
- B 区 创意与素材：主图方案（≥3 组）、视频脚本（≥3 套）、「发起素材生成」按钮、任务状态时间线、素材库网格（审核/打标/归档）
- C 区 投放与复盘：投放建议卡、「确认采纳 / 驳回」按钮 + 审批记录、经营数据回填表单、复盘报告（Markdown 渲染 + 结构化对比表）

### P3 批量导入 `/import`
- 三类导入：商品 / SKU 库存 / 经营数据
- 每类提供：模板下载（.csv）、拖拽上传、解析预览、字段校验、错误行明细（行号 + 原因）、确认后才落库，错误行跳过并报告

### P4 系统配置 `/settings`
- LLM / 生图 / 生视频接口参数占位表单（名称、base_url、model、timeout、retry），只存配置不真调用
- 任务队列参数：并发数、超时秒数、最大重试次数
- 平台授权占位：只存接入标识 + 脱敏状态显示

## 5. 核心数据对象（字段下限，可加不可减）

- `Shop`: id, name, platform, created_at
- `Product`: id, shop_id, name, category, price, main_sku_note, status(on_sale/paused), created_at
- `SKU`: id, product_id, spec_name, stock, stock_threshold(默认10), price
- `Competitor`: id, product_id, name, price, selling_points, notes
- `Diagnosis`: id, product_id, audience, price_band_analysis, selling_point_matrix(JSON), conversion_blockers, optimization_directions, status(draft/confirmed/archived), created_at
- `CreativePlan`: id, product_id, type(image/video_script), title, content(JSON，结构见 6.2/6.3), status(draft/confirmed/archived)
- `AssetTask`: id, product_id, plan_id, type(image/video), status(pending/running/succeeded/failed/timeout/cancelled), progress, result_url/placeholder, error, retry_count, created_at, updated_at
- `Asset`: id, product_id, task_id, url/placeholder, tags, review_status(pending/approved/rejected/archived)
- `AdPlan`: id, product_id, audience, bid_strategy, budget_note, material_combo, decision(pending/approved/rejected), reviewer, reviewed_at, remark
- `MetricRecord`: id, product_id, period_note, gmv, impressions, clicks, conversions, ctr, cvr, roi, target_gmv, target_ctr, target_cvr
- `ReviewReport`: id, product_id, content(JSON，结构见 6.4), created_at

规则：Diagnosis / CreativePlan / AssetTask / Asset / AdPlan / MetricRecord / ReviewReport 必须带 `product_id` 并严格按单品隔离查询，禁止跨商品串数据。

## 6. AI 生成结构（Mock 也必须严格按此结构返回）

### 6.1 商品诊断 Diagnosis
必须含 5 块：目标客群、价格带分析、核心卖点矩阵（数组：卖点/证据/与竞品差异）、转化卡点（数组）、优化方向（数组）。

### 6.2 主图方案（一次生成 ≥3 组，方向必须不同）
每组含：构图版式、核心文案、主打卖点、视觉呈现建议。

### 6.3 短视频脚本（一次生成 ≥3 套）
每套含：开头 3 秒钩子、分镜列表（画面描述 + 口播台词）、促单转化话术。

### 6.4 复盘报告 ReviewReport
含 5 段（对应 PRD 2.6.8）：单品全景、诊断总结、已采纳的视觉/内容资产、投放实验记录、经营复盘（目标 vs 实际对比表 + 归因 + 下一步行动项数组）。报告页提供「将行动项转入下一轮诊断」按钮：点击后新建一条 Diagnosis 草稿并带入行动项。

### 6.5 通用规则
所有 AI 内容生成后默认 `draft`，前端必须可在线编辑、保存、确认、归档，严禁只读展示。

## 7. Mock 策略（一期，写进代码注释 `MOCK`）

- 诊断/创意/投放/复盘：后端 `ai_service` 模块用模板 + 当前商品/竞品字段拼装结构化假数据，延迟 0.5-1 秒模拟生成。不要接真实大模型，不要要求任何 API Key 才能跑通。
- 生图/生视频：任务创建后由后台线程模拟进度：pending -> running（数秒）-> succeeded，结果为占位图/占位文案；随机或按参数可触发 failed 以便演示重试。超时规则：running 超过配置超时秒数标记 timeout。
- 二期替换点：只替换 `ai_service` 与任务执行器内部，前端与表结构不变。

## 8. 异步任务规则

- 状态机只允许：`pending -> running -> succeeded | failed | timeout | cancelled`；`failed/timeout` 可重试（retry_count+1 回到 pending）；`pending/running` 可人工取消。
- 前端在工作台 B 区轮询任务状态，任务结束停止轮询。
- 后端需有超时检测逻辑（定时检查或查询时惰性判断均可，注明实现方式）。

## 9. 合规红线（任何里程碑都不得违反）

- 严禁存储平台明文密码 / Cookie，只存标识与脱敏状态。
- 投放模块只生成建议 + 人工审批记录，严禁调用任何外部广告接口、严禁出现自动扣费/自动创建广告计划的代码。
- 密钥类配置只从环境变量读，禁止硬编码进仓库。

## 10. 不做什么（一期明确排除）

- 不做真实平台店铺接入/爬虫，竞品靠手工录入与表格导入
- 不做真实生图/生视频、不做真实 LLM 调用
- 不做登录注册、多租户、复杂 RBAC、消息队列中间件
- 不做第二个示例场景的专属逻辑（无线充场景用同一套流程换数据即可）

## 11. 示例数据（脚手架阶段内置 seed）

场景 1（默认演示）：店铺「示例服饰店」+ 商品「夏季防晒衣」（品类：服饰，含至少 3 个 SKU：颜色/尺码）+ 1 个头部竞品（卖点：防晒指数，痛点：透气性差）。诊断 Mock 需体现「凉感透气」方向，便于全链路演示。

## 12. 验收对照（PRD 2.6.10，共 8 条）

1. 店铺创建、单品建档、多规格 SKU 与库存维护 -> M1
2. 竞品录入 + 结构化诊断报告 -> M2
3. ≥3 组主图方案 + ≥3 套视频脚本 + 在线编辑 -> M3
4. 异步图片/视频任务：状态查看、失败重试、取消 -> M4
5. 素材库审核、打标、归档 -> M4
6. 投放策略建议 + 人工确认/驳回记录 -> M5
7. 经营数据录入或导入 + 自动复盘报告 -> M6（导入在 M7 补齐）
8. 至少一个单品端到端全流程演示 -> M7 验收时走防晒衣场景

## 13. 决策记录（已确认，实现时不再重复讨论）

### 13.1 表结构补充

- 新增 `sys_configs`（`id, config_key(UNIQUE), config_value(JSON/TEXT), updated_at`）：存 LLM / 生图 / 生视频接口参数、任务队列参数（并发数、超时秒数、最大重试次数）。
- 新增 `platform_credentials`（`id, shop_id, platform, auth_label, masked_status, created_at`）：只存接入标识与脱敏状态，严禁明文密码 / Cookie。
- `AssetTask.plan_id` 可空（允许不基于创意方案直接发起素材任务）。
- `Asset.tags` 使用 JSON 字符串数组。
- `Asset` 新增布尔字段 `is_archived`；`review_status` 只取 `pending / approved / rejected`，归档通过 `is_archived=true` 表达，不覆盖审核结果。

### 13.2 前端技术

- UI 组件库定死 **Element Plus**，全程统一，禁止与原生 CSS 混用做组件级样式。

### 13.3 范围裁剪（PRD 有、一期不做）

| 项 | 决策 |
|---|---|
| 在售动销率（PRD 2.6.3） | 一期不做，大盘只给商品总数 / 在售数 / 库存预警数 |
| 大盘经营指标走势（PRD 2.6.3） | 延后到 M7 实现 |
| 多平台店铺接入与多平台规格映射（PRD 2.6.1 / 2.6.3） | 一期不做，店铺平台仅为字符串标识，SKU 只有 `spec_name` |
| 库存流水记录（PRD 2.6.6） | 一期不做 |
| Excel 导入与可配置字段映射（PRD 2.6.3） | 一期只做 `.csv`，只做字段校验与错误行明细 |

### 13.4 语义约定

- 同一商品允许多条 `Diagnosis` 并存；工作台 A 区默认展示最新一条，并提供历史切换。
- `MetricRecord` 一条记录 = 一个周期汇总，`period_note` 写如「近7天」。
- `ctr / cvr` 由后端依据 `impressions / clicks / conversions` 计算后落库，前端只读。
- **`ROI` 为回填项**（M6/M7 最终口径）：本系统只做投放建议、不产生真实投放消耗，缺少「消耗」字段无法推导 ROI，故 ROI 不做自动推导，由运营人员回填。
- `AdPlan.material_combo` 结构为 `[{asset_id, url, role}]`，只允许引用 `review_status=approved` 的素材。
- 「行动项转入下一轮诊断」：行动项写入新 `Diagnosis.optimization_directions`，并在 `source_action_items` 留痕。
- 审批 `reviewer` 由前端角色下拉传参，后端信任不鉴权（一期演示可接受）；operator 角色前端隐藏审批按钮。
- 素材任务失败 / 超时触发改为显式参数：`force_fail` / `force_timeout`，不使用标题暗号或随机触发。
- 任务超时检测：轮询 / 查询时惰性判断 + 后台线程兜底。
- 新增只读接口 `GET /api/products`（支持 `shop_id` / `keyword` 过滤），保证 M0 前端可展示示例商品。
