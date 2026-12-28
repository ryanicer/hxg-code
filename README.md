# HXG（好习惯）

HXG（好习惯）是一套面向家庭场景的儿童好习惯养成系统：家长通过 H5 / 小程序端管理孩子、习惯计划、卡券、积分与统计报表，配合 ESP32-CAM 设备记录与核验习惯执行过程，后端提供账号、设备绑定、AI 识别、积分、卡券、反馈与统计等能力。

项目停摆约 20 个月后重启。重启后的目标形态是本单仓 `hxg-code`（`git@github.com:ryanicer/hxg-code.git`）：旧仓历史不复用、只读归档，新代码在单仓内按端拆分目录并行开发。

## 目标技术栈

| 端 | 目标技术栈 | 当前仓库状态 |
| --- | --- | --- |
| 后端 | Django 5 + DRF + PostgreSQL + Redis/Celery | `apps/backend/` 已迁入 |
| Web H5 | Vue3 H5 | `apps/web/` 规划中，尚未迁入 |
| 移动端 / 小程序 | uni-app v3 | `apps/app/` 规划中，尚未迁入 |
| 固件 | ESP-IDF（C）ESP32-CAM | `firmware/esp32cam/` 规划中，尚未迁入/建立 |

> 历史方案（不作为现行基线）：旧三仓中的 FastAPI + SQLAlchemy + Alembic 后端、MicroPython 固件均只读归档；新固件统一为 ESP-IDF（C）。

## 目录结构

下表按当前 `main` 分支实际文件核对（基线提交 `5c88933`），严格区分「已存在」与「规划中」：

| 路径 | 状态 | 说明 |
| --- | --- | --- |
| `apps/backend/` | 已存在 | Django 5 后端：已注册进 `INSTALLED_APPS` 的应用为 `users`、`habits`、`ai`、`coupons`、`points`、`devices`、`habit_statistics`、`feedback`、`core`；另有 `hxg_backend` 配置、`manage.py`、`requirements.txt`。目录 `reports/`（仅 `services.py`）与 `backend/` 未出现在 `INSTALLED_APPS` 中，不作为已注册应用加载 |
| `apps/web/` | 规划中 | Vue3 H5 前端，尚未迁入（`.gitignore` 已预留忽略规则） |
| `apps/app/` | 规划中 | uni-app v3 客户端，尚未迁入 |
| `firmware/esp32cam/` | 规划中 | ESP-IDF（C）ESP32-CAM 固件，尚未建立 |
| `packages/contracts/` | 规划中 | 跨端契约（API / 设备 / 上传 / 配网 / 配置升级）与校验，尚未建立 |
| `docs/` | 规划中 | 文档归档整理后迁入，当前仓库内没有 `docs/` 目录 |
| `infra/` | 规划中 | 本地开发 / 测试编排与基础设施，尚未在 `main` 落地 |
| `scripts/` | 规划中 | 仓库级辅助脚本，尚未在 `main` 落地 |
| `.github/` | 已存在 | 含 GitHub Actions 工作流 `backend-ci.yml` |
| `.env.example` | 已存在 | 根目录环境变量占位模板（与 `apps/backend/.env.example` 同步） |
| `.gitignore` | 已存在 | 忽略 `.env`、日志、数据库、证书私钥、固件构建产物等 |

补充说明：

- `scripts/` 与 `infra/` 在本地分支 `hxg-8-win-start-script`（提交 `4369c41`）已有 `scripts/start-hxg.ps1`、`scripts/seed-hxg.ps1`、`infra/docker-compose.hxg.yml`，但**尚未合入 `main`**；合入前以本文「本地启动（默认手动路径）」为准。
- 仓库当前**没有** `LICENSE` 文件，详见下文「授权与 LICENSE」。

## 本地启动（Windows 优先）

前置要求（来自现有后端说明与依赖清单，均**未验证**）：

- Windows 10/11 + PowerShell 5.1+
- Python 3.11（建议 `py -3.11`）
- PostgreSQL 14.x（数据库只能使用 PostgreSQL，不能用 SQLite 代替）
- Redis 5.x（Celery 与测试缓存所需）
- Node.js 18+（仅在前端 `apps/web`、`apps/app` 迁入后需要，未验证）

> 约定：`.env` 只保留在本地，已被 `.gitignore` 忽略，严禁提交或写入任何真实密钥；本文只引用占位模板 `.env.example`。运行时以 [apps/backend/.env.example](apps/backend/.env.example) 为基准（42 个生效变量，`DEBUG=False`，全部为占位/本地默认值）。

以下命令均在 `apps/backend` 目录下执行，**本文未实跑验证**（本次只改文档，未安装依赖、未读写 `.env`）；完整步骤与排障见 [apps/backend/README.md](apps/backend/README.md)。

```powershell
# 1) 进入后端目录，创建并激活虚拟环境
cd apps\backend
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1

# 2) 安装依赖（未验证）
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 3) 准备本地 .env（未验证）：复制占位模板后填写本地值，SECRET_KEY 与 DB_* 为必填
Copy-Item .env.example .env
# SECRET_KEY 可用以下命令生成后填入 .env：
python -c "import secrets; print(secrets.token_urlsafe(50))"

# 4) 创建 PostgreSQL 数据库（未验证；psql 不在 PATH 时用完整路径）
psql -U postgres -c "CREATE DATABASE hxg_db;"

# 5) 配置自检与迁移（未验证）
python manage.py check
python manage.py migrate

# 6) 可选：种子数据（未验证；create_test_coupons 可重复，create_test_data 非幂等）
python manage.py create_test_coupons
python manage.py create_test_data --child-id <儿童ID> --days 1

# 7) 启动 Redis 并确认（未验证；需本机已安装并运行 Redis 5.x）
redis-cli ping   # 预期 PONG

# 8) 可选：Celery Worker / Beat（未验证；两个终端分别执行）
python -m celery -A hxg_backend worker --pool=solo --loglevel=info
python -m celery -A hxg_backend beat --loglevel=info

# 9) 启动开发服务（未验证；RUNNING_MAIN 只在启动 runserver 的进程内临时设置，禁止写入 .env 或系统环境变量）
$env:RUNNING_MAIN='true'; python manage.py runserver 0.0.0.0:8000
```

说明：

- `runserver` 预期监听 `http://127.0.0.1:8000/`，`http://127.0.0.1:8000/admin/` 返回登录页（未验证）。
- `RUNNING_MAIN` 只用于 `habits` / `coupons` 的 `AppConfig.ready()` 启动初始化，只在该进程内设置；若本机存在用户级/系统级永久 `RUNNING_MAIN`，请先清理后再执行 `check` / `migrate` 等命令。
- `apps/web`、`apps/app` 与 `firmware/esp32cam` 当前尚未迁入/建立，**没有可用的前端与固件启动命令**，待迁入后补充（未验证）。
- HXG-8 的 Windows 一键脚本（`scripts/start-hxg.ps1`、`scripts/seed-hxg.ps1`）与 `infra/docker-compose.hxg.yml` 尚未合入 `main`，合入前请使用上面的手动步骤；合入后的用法以届时 README 更新为准（未验证）。

## 测试

### 后端（`apps/backend`）

现有测试配置：Django `manage.py test`；`apps/backend/test_settings.py` 使用 SQLite，仅适合局部单元测试，不能替代 PostgreSQL 全量迁移验证。CI 基线见 [.github/workflows/backend-ci.yml](.github/workflows/backend-ci.yml)。

前置条件（未验证）：PostgreSQL 14 已启动、Redis 5.x 已启动、进程环境或本地 `.env` 已提供 `SECRET_KEY` 与 `DB_*`；建议先在当前进程清除 `RUNNING_MAIN`。

```powershell
cd apps\backend
Remove-Item Env:RUNNING_MAIN -ErrorAction SilentlyContinue

# 与 CI 基线一致的两组测试（未验证）
python manage.py test devices
python manage.py test points.tests.test_transaction

# 全量测试入口（未验证；需 PostgreSQL/Redis，用例是否全部可跑通尚未确认）
python manage.py test
```

- CI 期望基线：`devices` 53 个用例、`points.tests.test_transaction` 2 个用例（以工作流注释为准，本次未实跑）。
- 全量入口为 `python manage.py test`（`apps/backend` 目录下执行，**未验证**）：同样需要 PostgreSQL 14 与 Redis 5.x 已启动并提供 `SECRET_KEY`/`DB_*`；由于仓库中还有 `ai`、`users`、`habits`、`habit_statistics`、`core`、`feedback` 等应用的测试文件，**用例是否全部可跑通尚未确认**，运行结果以实际执行为准。上述 CI 基线的两组命令是全量范围中的最小冒烟子集（只跑 `devices` 与 `points.tests.test_transaction`），用于 PR 快速门禁；`python manage.py test` 才覆盖全部已发现用例。

### Web（`apps/web`）与移动端（`apps/app`）

- `apps/web`、`apps/app` 当前尚未迁入本仓，**无现有测试配置与可执行测试命令**，待确认。
- 固件 `firmware/esp32cam` 尚未建立，**无测试命令**，待确认。

## 授权与 LICENSE

- 仓库当前**没有 `LICENSE` 文件**，授权方式**尚未确定**。
- 在项目负责人/权属方明确授权协议并提交对应 `LICENSE` 文件前，请勿假定本项目适用 MIT 或任何其他开源许可；未获书面许可不得复制、分发或用于外部项目。
- 后续确定授权方式后，以仓库根目录新增的 `LICENSE` 文件为准，并同步更新本节。

## 文档入口

当前仓库内**实际存在且可点击**的文档/模板如下：

| 文档 | 说明 |
| --- | --- |
| [README.md](README.md) | 本文件：项目说明、目录状态、Windows 本地启动、测试、LICENSE 与文档入口 |
| [apps/backend/README.md](apps/backend/README.md) | 后端 Windows 启动、迁移、种子、测试与排障唯一入口 |
| [apps/backend/.env.example](apps/backend/.env.example) | 后端环境变量占位模板（42 个生效变量） |
| [.env.example](.env.example) | 根目录环境变量占位模板（与后端模板同步） |
| [.github/workflows/backend-ci.yml](.github/workflows/backend-ci.yml) | 后端 CI 基线（静态检查、迁移漂移检查、基线测试） |

文档归档与链接口径：

- 文档归档清单已定稿，共 **129 份**：保留 **25**、归档 **95**、替换 **8**、删除 **1**。
- 归档清单全文目前未在本仓或 `D:\proj\hxg` 下找到落盘文件，本仓当前也没有 `docs/` 目录；因此本文**不链接任何未落盘、已归档、待替换或已删除的文档**，避免死链。
- 后续 `docs/` 迁入本仓后，仅链接「保留」的 25 份现行文档；95 份归档文档只读、不作为开发入口；8 份替换文档在重写完成前不链接；1 份删除文档不出现任何链接。
- 跨端契约（`packages/contracts`）尚未建立，接口与设备协议以评审通过并落盘的契约文件为准，本文不预置链接。

## 基本约束

- 任何真实密钥、密码、令牌、日志、数据库、上传媒体、证书私钥不入库；只提交占位 `.env.example`。
- 不复制旧仓 `.git` 历史、分支、标签、reflog；旧仓只读归档。
- 跨端字段或协议变更必须先改契约、再实现，并经过评审。
