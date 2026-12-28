# hxg-code

HXG（好习惯）项目新仓（Gate 0 决策 A：新仓干净初始提交、不复用旧仓历史、不做历史清洗、旧仓只读归档）。

## 目录约定

目标结构（按 Gate 0 决策 A 逐步迁入，当前 `main` 仅有脚手架文件）：

| 目录 | 用途 | 状态 |
| --- | --- | --- |
| `apps/backend/` | Django 5 + DRF + PostgreSQL + Redis/Celery 后端 | 在 `gate0-secret-hardening` 分支迁入并整改中 |
| `apps/web/` | Web 管理端 | 待迁入 |
| `apps/app/` | 移动端（uni-app） | 待迁入 |
| `firmware/esp32cam/` | ESP32-CAM 固件 | 待迁入 |
| `packages/contracts/` | 前后端/固件接口契约与校验 | 待建立 |
| `docs/` | 公开仓只保留开发说明；项目文档在私有仓 `hxg-doc` 维护 | 私有 |
| `infra/` | 本地开发/测试编排与基础设施脚本 | 已建立（`infra/docker-compose.hxg.yml`，HXG-8：仅容器化 PostgreSQL 14 + Redis 5） |
| `scripts/` | 仓库级辅助脚本 | 已建立（`scripts/start-hxg.ps1`、`scripts/seed-hxg.ps1`，HXG-8） |

约束：
- 不复制旧仓 `.git` 历史、分支、标签、reflog；旧仓只读归档。
- 任何真实密钥、密码、令牌、日志、数据库、上传媒体、证书私钥不入库；只提交占位 `.env.example`。
- `.gitignore` 覆盖 `.env`、`*.sqlite3`、`*.db`、`*.sql`、`dump.rdb`、`*.log`、`venv/`、`__pycache__/`、`media/`、`*.pem`、`*.key`、`build/`、`sdkconfig*` 等。

## 环境变量

根目录 `.env.example` 与 `apps/backend/.env.example` 内容保持同步，均为 42 个生效变量的占位模板（`DEBUG=False`，无任何真实值）。
运行时以 `apps/backend/.env.example` 为基准：复制为 `apps/backend/.env` 后填入本地值，`.env` 已被忽略，严禁提交。

## 启动入口

### Windows 一键启动（HXG-8，推荐）

前提：Windows 10/11 + PowerShell 5.1+、Python 3.11（`py -3.11`）、已按上文复制并填写 `apps/backend/.env`
（`SECRET_KEY` 与 `DB_*` 为本地真实值；Docker 路径需要已安装并启动 Docker Desktop/WSL2，脚本不自动安装 Docker）。

| 文件 | 作用 |
| --- | --- |
| `scripts/start-hxg.ps1` | 一键启动：Python 3.11 / venv → 依赖 → 校验 `apps\backend\.env` → 基础设施（PostgreSQL + Redis）→ 建库 + `check` + `migrate` → 调用 `scripts\seed-hxg.ps1` → 仅向 runserver 子进程注入 `RUNNING_MAIN=true` 并启动 |
| `scripts/seed-hxg.ps1` | 种子数据独立入口（可重复执行）；`start-hxg.ps1` 未指定 `-SkipSeed` 时自动调用 |
| `infra/docker-compose.hxg.yml` | Docker 路径的 PostgreSQL 14 + Redis 5 编排（Django 后端仍原生 Python 3.11，不进 Docker） |

快速开始（在仓库根执行）：

```powershell
# 1) 准备本地 .env（已被 .gitignore 忽略，严禁提交；模板 42 个生效变量）
Copy-Item apps\backend\.env.example apps\backend\.env
# 编辑 apps\backend\.env：SECRET_KEY 用 python -c "import secrets; print(secrets.token_urlsafe(50))" 生成；DB_* 填本地值

# 2) Docker 路径（默认 -DbMode auto）：起 PostgreSQL 14 + Redis 5（数据卷在 D 盘），然后 check/migrate/seed/runserver
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-hxg.ps1 -RepoRoot D:\proj\hxg-preview

# 只做预检/迁移/种子，不启动 runserver（CI/冒烟）
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-hxg.ps1 -RepoRoot D:\proj\hxg-preview -SkipRunserver

# 强制原生 PowerShell 路径（不使用 Docker；PostgreSQL 服务未启动时用 pg_ctl 备选）
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-hxg.ps1 -RepoRoot D:\proj\hxg-preview -DbMode native -UsePgCtl

# 单独执行种子（可重复执行；默认只写卡券种子）
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\seed-hxg.ps1 -RepoRoot D:\proj\hxg-preview
# 对已有儿童写入习惯 + 最近 1 天记录（已有记录时自动跳过，保证重复执行不产生重复 habit_records）
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\seed-hxg.ps1 -RepoRoot D:\proj\hxg-preview -ChildId 1
```

`scripts/start-hxg.ps1` 参数（默认值与示例）：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `-RepoRoot` | 脚本目录上一级（`scripts\` 的父目录） | 仓库根目录（其下应有 `apps\backend\manage.py`） |
| `-VenvDir` | `<RepoRoot>\apps\backend\venv` | 虚拟环境目录；非 3.11 或不含依赖时脚本会提示/安装 |
| `-DbMode` | `auto` | `auto`（Docker 可用则 Docker，否则回退原生）/ `docker` / `native` |
| `-DataRoot` | `D:\hxg-docker-data` | Docker 容器数据卷宿主根目录，必须位于 D 盘（`postgres`、`redis` 子目录） |
| `-ComposeFile` | `<RepoRoot>\infra\docker-compose.hxg.yml` | 未传时依次查找脚本目录、`<RepoRoot>\infra`、`<RepoRoot>\scripts` |
| `-Port` | `8000` | runserver 端口（被占用时 `[FAIL]` 并提示 `-Port 8001`） |
| `-BindHost` | `0.0.0.0` | runserver 监听地址 |
| `-ChildId` | `0` | 传给 `seed-hxg.ps1`；`0` 只写卡券种子，`>0` 按幂等保护写该儿童习惯种子 |
| `-ForceDeps` | 关 | 忽略 requirements 指纹，强制 `pip install -r apps\backend\requirements.txt` |
| `-SkipSeed` | 关 | 跳过种子步骤（不调用 `seed-hxg.ps1`） |
| `-SkipRunserver` | 关 | 完成预检/迁移/种子后退出（退出码 0） |
| `-RequireRedis` | 关 | Redis 不可达时视为失败（原生路径默认仅告警；Docker 路径由 compose 拉起 Redis） |
| `-UsePgCtl` | 关 | 原生路径下用 `pg_ctl` 备选启动 PostgreSQL（须在非管理员终端） |
| `-SkipImageRootCheck` | 关 | 跳过“Docker 镜像存储位置在 D 盘”检查（仅临时调试） |

`scripts/seed-hxg.ps1` 参数：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `-RepoRoot` | 脚本目录上一级 | 仓库根目录 |
| `-VenvDir` | `<RepoRoot>\apps\backend\venv` | 虚拟环境目录（需已存在，先跑一键脚本） |
| `-ChildId` | `0` | `0` 只执行 `create_test_coupons`（`get_or_create`，可重复）；`>0` 按幂等保护执行 `create_test_data` |
| `-Days` | `1` | 传给 `create_test_data --days` 的天数 |
| `-ForceChildSeed` | 关 | 跳过幂等保护强制 `create_test_data`（会产生重复 `habit_records`，仅调试用） |

Docker 路径说明：

- 只容器化 PostgreSQL 14（`hxg-postgres`，容器内 `PGDATA=/var/lib/postgresql/data/pgdata`）与 Redis 5.0（`hxg-redis`，AOF）；
  数据卷 bind 到 `-DataRoot` 的 `postgres\`、`redis\` 子目录（默认 `D:\hxg-docker-data`）；Django 仍用 `apps\backend\venv` 原生运行。
- `DB_NAME/DB_USER/DB_PASSWORD/DB_PORT` 由脚本通过 `--env-file apps\backend\.env` 传给 compose（不复制、不改 `.env`）。
- 停止容器（保留 D 盘数据）：`docker compose -f infra\docker-compose.hxg.yml -p hxg-infra --env-file apps\backend\.env down`
  （必须带 `--env-file`，不要加 `-v`）。
- 镜像存储位置只读检测（D 盘 `OK` / 非 D 盘 `FAIL` / 读不到 `WARN` 并提示人工确认），脚本不改 Docker Desktop 设置、不改系统 PATH。
- 脚本不自动安装 Docker Desktop/WSL2/Redis，不自动启动 Celery，不改 Windows 服务配置、永久环境变量、`.env`、`.env.example`；不 commit/push。

### 手动启动（等价步骤）

- 配置自检：`apps/backend/manage.py check`
- 迁移：`apps/backend/manage.py migrate`（数据库必须为 PostgreSQL，不能使用 SQLite）
- 种子：`apps/backend/manage.py create_test_coupons`（可重复）；`create_test_data --child-id <ID> --days 1`（非幂等，注意重复记录）
- 开发服务：`apps/backend/manage.py runserver`
- Celery：`python -m celery -A hxg_backend worker --pool=solo` / `beat`

完整 Windows 手动步骤与故障排查见 `apps/backend/README.md`。

## Gate 0 状态

- 新仓 `ryanicer/hxg-preview` 为私有空仓，`main` 从干净初始提交开始（仅 `README.md`、`.gitignore`、`.env.example`）。
- 旧仓 `D:\proj\hxg\HXG` 只读，不迁入历史；旧密钥一律作废/轮换。
- 密钥治理代码整改（C-01 ~ C-04）在本地分支 `gate0-secret-hardening` 进行：`SECRET_KEY` 无硬编码默认值、`DEBUG` 默认 `False`、移除密钥/密码明文打印、敏感日志统一脱敏、接入 EMAIL/MEDIA/上传限制/日志/环境标识配置；`ENVIRONMENT=production` 时对 `DEBUG=True` 与 `ALLOWED_HOSTS` 含 `*` 做启动失败断言。
- 非阻塞复核项登记在 [apps/backend/README.md](apps/backend/README.md) 的「已知非阻塞项（Gate 0 复核登记）」。
- Gate 0 尚未放行：分支保护与旧仓归档等阻塞项以审计报告与基线报告为准；本地提交暂不 push，待评审后推送。
