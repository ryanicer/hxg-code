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

下表按当前 `main` 分支实际文件核对（基线提交 `bbff5eb`），严格区分「已存在」与「规划中」：

| 路径 | 状态 | 说明 |
| --- | --- | --- |
| `apps/backend/` | 已存在 | Django 5 后端：已注册进 `INSTALLED_APPS` 的应用为 `users`、`habits`、`ai`、`coupons`、`points`、`devices`、`habit_statistics`、`feedback`、`core`；另有 `hxg_backend` 配置、`manage.py`、`requirements.txt`。目录 `reports/`（仅 `services.py`）与 `backend/` 未出现在 `INSTALLED_APPS` 中，不作为已注册应用加载 |
| `apps/web/` | 规划中 | Vue3 H5 前端，尚未迁入（`.gitignore` 已预留忽略规则） |
| `apps/app/` | 规划中 | uni-app v3 客户端，尚未迁入 |
| `firmware/esp32cam/` | 规划中 | ESP-IDF（C）ESP32-CAM 固件，尚未建立 |
| `packages/contracts/` | 规划中 | 跨端契约（API / 设备 / 上传 / 配网 / 配置升级）与校验，尚未建立 |
| `docs/` | 规划中 | 文档归档整理后迁入，当前仓库内没有 `docs/` 目录 |
| `infra/` | 已存在 | 本地开发/测试基础设施编排：`infra/docker-compose.hxg.yml`（仅容器化 PostgreSQL 14 + Redis 5.0，Django 后端仍原生 Python 3.11，不进 Docker） |
| `scripts/` | 已存在 | 仓库级辅助脚本：`scripts/start-hxg.ps1`（Windows 一键启动）、`scripts/seed-hxg.ps1`（种子数据独立入口） |
| `.github/` | 已存在 | 含 GitHub Actions 工作流 `backend-ci.yml` |
| `.env.example` | 已存在 | 根目录环境变量占位模板（与 `apps/backend/.env.example` 同步） |
| `.gitignore` | 已存在 | 忽略 `.env`、日志、数据库、证书私钥、固件构建产物等 |

补充说明：

- 仓库当前**没有** `LICENSE` 文件，详见下文「授权与 LICENSE」。

## 本地启动（Windows 优先）

前置要求（来自现有后端说明、脚本与依赖清单，脚本路径本身**未实测**）：

- Windows 10/11 + PowerShell 5.1+
- Python 3.11（建议 `py -3.11`）
- PostgreSQL 14.x（数据库只能使用 PostgreSQL，不能用 SQLite 代替）
- Redis 5.x（Celery 与测试缓存所需）
- 使用 Docker 路径时需已安装并启动 Docker Desktop / WSL2（脚本不自动安装 Docker）
- Node.js 18+（仅在前端 `apps/web`、`apps/app` 迁入后需要，未实测）

> 约定：`.env` 只保留在本地，已被 `.gitignore` 忽略，严禁提交或写入任何真实密钥；本文只引用占位模板 `.env.example`。运行时以 [apps/backend/.env.example](apps/backend/.env.example) 为基准（42 个生效变量，`DEBUG=False`，全部为占位/本地默认值）。

### 方式一：Windows 一键启动（HXG-8 脚本，推荐；未实测）

| 文件 | 作用 |
| --- | --- |
| `scripts/start-hxg.ps1` | 一键启动：Python 3.11 / venv → 依赖 → 校验 `apps\backend\.env` → 基础设施（PostgreSQL + Redis）→ 建库 + `check` + `migrate` → 调用 `scripts\seed-hxg.ps1` → 仅向 runserver 子进程注入 `RUNNING_MAIN=true` 并启动 |
| `scripts/seed-hxg.ps1` | 种子数据独立入口（可重复执行）；`start-hxg.ps1` 未指定 `-SkipSeed` 时自动调用 |
| `infra/docker-compose.hxg.yml` | Docker 路径的 PostgreSQL 14（`hxg-postgres`）+ Redis 5.0（`hxg-redis`，AOF）编排 |

快速开始（在仓库根执行；**以下命令均未实测**）：

```powershell
# 1) 准备本地 .env（已被 .gitignore 忽略，严禁提交；模板 42 个生效变量；未实测）
Copy-Item apps\backend\.env.example apps\backend\.env
# 编辑 apps\backend\.env：SECRET_KEY 用 python -c "import secrets; print(secrets.token_urlsafe(50))" 生成；DB_* 填本地值

# 2) 默认 -DbMode auto：Docker 可用则起 PostgreSQL 14 + Redis 5（数据卷在 D 盘），然后 check/migrate/seed/runserver（未实测）
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-hxg.ps1 -RepoRoot D:\proj\hxg-preview

# 只做预检/迁移/种子，不启动 runserver（用于预检/冒烟；退出码 0；未实测）
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-hxg.ps1 -RepoRoot D:\proj\hxg-preview -SkipRunserver

# 强制 Docker 路径（不使用原生回退；未实测）
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-hxg.ps1 -RepoRoot D:\proj\hxg-preview -DbMode docker

# 强制原生 PowerShell 路径（不使用 Docker；PostgreSQL 服务未启动时用 pg_ctl 备选，需非管理员终端；未实测）
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-hxg.ps1 -RepoRoot D:\proj\hxg-preview -DbMode native -UsePgCtl

# 单独执行种子（可重复执行；默认只写卡券种子；未实测）
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\seed-hxg.ps1 -RepoRoot D:\proj\hxg-preview
# 对已有儿童写入习惯 + 最近 1 天记录（已有记录时自动跳过，保证重复执行不产生重复 habit_records；未实测）
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\seed-hxg.ps1 -RepoRoot D:\proj\hxg-preview -ChildId 1
```

`scripts/start-hxg.ps1` 参数（以脚本源码为准）：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `-RepoRoot` | 脚本目录上一级（`scripts\` 的父目录） | 仓库根目录（其下应有 `apps\backend\manage.py`） |
| `-VenvDir` | `<RepoRoot>\apps\backend\venv` | 虚拟环境目录；非 3.11 或不含依赖时脚本会提示/安装 |
| `-DbMode` | `auto` | `auto`（Docker 可用则 Docker，否则回退原生）/ `docker` / `native` |
| `-DataRoot` | `D:\hxg-docker-data` | Docker 容器数据卷宿主根目录，必须位于 D 盘（`postgres`、`redis` 子目录） |
| `-ComposeFile` | 依次查找脚本目录、`<RepoRoot>\infra`、`<RepoRoot>\scripts` 下的 `docker-compose.hxg.yml` | compose 文件路径 |
| `-Port` | `8000` | runserver 端口（被占用时 `[FAIL]` 并提示 `-Port 8001`） |
| `-BindHost` | `0.0.0.0` | runserver 监听地址 |
| `-ChildId` | `0` | 传给 `seed-hxg.ps1`；`0` 只写卡券种子，`>0` 按幂等保护写该儿童习惯种子（`--days 1`） |
| `-ForceDeps` | 关 | 忽略 requirements 指纹，强制 `pip install -r apps\backend\requirements.txt` |
| `-SkipSeed` | 关 | 跳过种子步骤（不调用 `seed-hxg.ps1`） |
| `-SkipRunserver` | 关 | 完成预检/迁移/种子后退出（退出码 0） |
| `-RequireRedis` | 关 | Redis 不可达时视为失败（原生路径默认仅告警；Docker 路径由 compose 拉起 Redis） |
| `-UsePgCtl` | 关 | 原生路径下用 `pg_ctl` 备选启动 PostgreSQL（须在非管理员终端） |
| `-SkipImageRootCheck` | 关 | 跳过“Docker 镜像存储位置在 D 盘”的检查（仅临时调试） |

`scripts/seed-hxg.ps1` 参数（以脚本源码为准）：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `-RepoRoot` | 脚本目录上一级 | 仓库根目录 |
| `-VenvDir` | `<RepoRoot>\apps\backend\venv` | 虚拟环境目录（需已存在，先跑一键脚本） |
| `-ChildId` | `0` | `0` 只执行 `create_test_coupons`（`get_or_create`，可重复）；`>0` 按幂等保护执行 `create_test_data` |
| `-Days` | `1` | 传给 `create_test_data --days` 的天数 |
| `-ForceChildSeed` | 关 | 跳过幂等保护强制 `create_test_data`（会产生重复 `habit_records`，仅调试用） |

说明（来自脚本源码与 `infra/docker-compose.hxg.yml`，均未实测）：

- 脚本不自动安装 Docker Desktop / WSL2 / Redis，不自动启动 Celery，不改 Docker Desktop 设置、Windows 服务配置、注册表、永久环境变量、`.env`、`.env.example`，不执行 `makemigrations`，不 commit/push。
- Docker 路径：`DB_NAME/DB_USER/DB_PASSWORD/DB_PORT` 由脚本通过 `--env-file apps\backend\.env` 传给 compose（不复制、不改 `.env`）；数据卷 bind 到 `-DataRoot` 的 `postgres\`、`redis\` 子目录（默认 `D:\hxg-docker-data`）；脚本只读检测 Docker 镜像存储位置是否在 D 盘（`OK` / `FAIL` / 读不到 `WARN` 并提示人工确认）。
- 手动停止容器（保留 D 盘数据）：`docker compose -f infra\docker-compose.hxg.yml -p hxg-infra --env-file apps\backend\.env down`（必须带 `--env-file`，不要加 `-v`）。
- 原生路径：PostgreSQL 服务由管理员终端 `Start-Service` 或 `-UsePgCtl` 备选启动；Redis 只检测并说明可选/必选。`-UsePgCtl` 须在非管理员终端运行。

### 方式二：手动启动（等价步骤；未实测）

以下命令均在 `apps/backend` 目录下执行，**均未实测**（本次只改文档，未安装依赖、未读写 `.env`）；完整步骤与排障见 [apps/backend/README.md](apps/backend/README.md)。

```powershell
# 1) 进入后端目录，创建并激活虚拟环境（未实测）
cd apps\backend
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1

# 2) 安装依赖（未实测）
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 3) 准备本地 .env（未实测）：复制占位模板后填写本地值，SECRET_KEY 与 DB_* 为必填
Copy-Item .env.example .env
# SECRET_KEY 可用以下命令生成后填入 .env：
python -c "import secrets; print(secrets.token_urlsafe(50))"

# 4) 创建 PostgreSQL 数据库（未实测；psql 不在 PATH 时用完整路径）
psql -U postgres -c "CREATE DATABASE hxg_db;"

# 5) 配置自检与迁移（未实测）
python manage.py check
python manage.py migrate

# 6) 可选：种子数据（未实测；create_test_coupons 可重复，create_test_data 非幂等）
python manage.py create_test_coupons
python manage.py create_test_data --child-id <儿童ID> --days 1

# 7) 启动 Redis 并确认（未实测；需本机已安装并运行 Redis 5.x）
redis-cli ping   # 预期 PONG

# 8) 可选：Celery Worker / Beat（未实测；两个终端分别执行）
python -m celery -A hxg_backend worker --pool=solo --loglevel=info
python -m celery -A hxg_backend beat --loglevel=info

# 9) 启动开发服务（未实测；RUNNING_MAIN 只在启动 runserver 的进程内临时设置，禁止写入 .env 或系统环境变量）
$env:RUNNING_MAIN='true'; python manage.py runserver 0.0.0.0:8000
```

补充说明：

- `runserver` 预期监听 `http://127.0.0.1:8000/`，`http://127.0.0.1:8000/admin/` 返回登录页（未实测）。
- `RUNNING_MAIN` 只用于 `habits` / `coupons` 的 `AppConfig.ready()` 启动初始化，只在启动 `runserver` / `celery` 的那个进程内设置；若本机存在用户级/系统级永久 `RUNNING_MAIN`，请先清理后再执行 `check` / `migrate` 等命令（一键脚本已只在 runserver 子进程内注入）。
- `apps/web`、`apps/app` 与 `firmware/esp32cam` 当前尚未迁入/建立，**没有可用的前端与固件启动命令**，待迁入后补充（未实测）。

## 测试

### 后端（`apps/backend`）

现有测试配置：Django `manage.py test`；测试统一走默认 settings + PostgreSQL 14。`apps/backend/test_settings.py` 虽然把 `DATABASES` 改为 SQLite（`django.db.backends.sqlite3`），但该配置**当前不可用**：迁移中含 PostgreSQL 专有 `TRUNCATE` 语句，通过 `--settings=test_settings` 运行会在建测试库阶段失败（`sqlite3.OperationalError: near "TRUNCATE": syntax error`，退出码 1），纯单元测试也会因先建库而失败；CI 也未使用该文件（workflow 直接以环境变量提供 PostgreSQL/Redis 连接并运行默认 settings）。CI 基线见 [.github/workflows/backend-ci.yml](.github/workflows/backend-ci.yml)。

前置条件（未实测）：PostgreSQL 14 已启动、Redis 5.x 已启动、进程环境或本地 `.env` 已提供 `SECRET_KEY` 与 `DB_*`；建议先在当前进程清除 `RUNNING_MAIN`。

```powershell
cd apps\backend
Remove-Item Env:RUNNING_MAIN -ErrorAction SilentlyContinue

# 与 CI 基线一致的两组测试（未实测）
python manage.py test devices
python manage.py test points.tests.test_transaction

# 全量测试入口（未实测；需 PostgreSQL/Redis，用例是否全部可跑通尚未确认）
python manage.py test
```

- CI 期望基线：`devices` 53 个用例、`points.tests.test_transaction` 2 个用例（以工作流注释为准，本次未实测）。
- 全量入口 `python manage.py test` 同样需要 PostgreSQL 14 与 Redis 5.x 已启动并提供 `SECRET_KEY`/`DB_*`；由于仓库中还有 `ai`、`users`、`habits`、`habit_statistics`、`core`、`feedback` 等应用的测试文件，**用例是否全部可跑通尚未确认**，运行结果以实际执行为准。上述 CI 基线的两组命令是全量范围中的最小冒烟子集（只跑 `devices` 与 `points.tests.test_transaction`），用于 PR 快速门禁；`python manage.py test` 才覆盖全部已发现用例。
- 测试不要传 `--settings=test_settings`：如「现有测试配置」所述，该 SQLite 配置会因迁移中的 PostgreSQL 专有语句在建测试库阶段失败。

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
