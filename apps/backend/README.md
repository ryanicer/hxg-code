# 好习惯后端启动说明（Windows）

本文档是在干净环境里从零把后端跑起来的唯一入口，按顺序执行即可。

## 环境要求

| 组件 | 版本 | 是否必需 | 说明 |
| --- | --- | --- | --- |
| Python | 3.11 | 必需 | `py -3.11 -m venv venv` 创建虚拟环境 |
| PostgreSQL | 14.x | 必需 | 数据库只能使用 PostgreSQL，不能用 SQLite 代替 |
| Redis | 5.x | 必需（Celery/测试） | Celery broker/result backend 与测试缓存，`redis://localhost:6379/0` |

**为什么必须用 PostgreSQL**：`habits/migrations/0002_update_habit_records.py` 直接执行原生 SQL
`TRUNCATE TABLE habit_records CASCADE` 和 `CREATE INDEX`，SQLite 无法执行，迁移会中断。
`test_settings.py` 里基于 SQLite 的测试配置同样无法完成全量迁移，仅用于局部单元测试。

**已创建数据库**：`hxg_db`（与 `.env` 中 `DB_NAME` 一致）。

## 步骤一：创建并激活虚拟环境

在 `apps/backend` 目录下执行：

```powershell
# 创建虚拟环境（Python 3.11）
py -3.11 -m venv venv

# 激活虚拟环境
.\venv\Scripts\Activate.ps1
```

预期：命令行提示符前出现 `(venv)`，`python --version` 输出 `Python 3.11.x`。

## 步骤二：安装依赖

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

预期：最后一行形如 `Successfully installed Django-5.0 ... requests-2.x ...`，退出码 0。

> `requests` 已被 `ai/services.py`、`devices/views.py` 在模块级导入，缺失时**任何** `manage.py` 命令都会
> 以 `ModuleNotFoundError: No module named 'requests'` 失败，因此它是启动必需依赖。

## 步骤三：环境变量配置

1. 复制 `.env.example` 为 `.env`（`.env` 不入库，只保留在本地）。`.env.example` 为 Gate 0 定稿的 42 个生效变量占位清单。
2. 填写 `.env`，至少补齐 `SECRET_KEY` 与数据库五项：

   ```ini
   DEBUG=False
   SECRET_KEY=<本地随机值>
   DB_NAME=hxg_db
   DB_USER=postgres
   DB_PASSWORD=<本地数据库密码>
   DB_HOST=localhost
   DB_PORT=5432
   ```

   - `SECRET_KEY` **没有硬编码默认值**，缺失或仍为占位值时启动直接报错退出；本地调试可把 `DEBUG` 改为 `True`。
   - 其余安全项（`ALLOWED_HOSTS`、`CORS_ALLOWED_ORIGINS`、`CSRF_TRUSTED_ORIGINS`、`SESSION_COOKIE_SECURE`、`CSRF_COOKIE_SECURE`、`SECURE_SSL_REDIRECT`）、`REDIS_URL`、`CELERY_TASK_ALWAYS_EAGER`、EMAIL、`MEDIA_URL`/`MEDIA_ROOT`、`UPLOAD_MAX_BYTES`、`LOG_LEVEL`/`LOG_DIR` 均从环境变量读取，默认值见 `.env.example` 注释。

3. 校验配置：

   ```powershell
   python manage.py check
   ```

   预期输出最后一行：`System check identified no issues (0 silenced).`，退出码 0。

> `SECRET_KEY` 生成方式：`python -c "import secrets; print(secrets.token_urlsafe(50))"`。

**关于日志目录**：`hxg_backend/settings.py` 会在启动时自动创建 `LOG_DIR`（默认 `apps/backend/log/`）并写入
`apps/backend/log/django.log`，仓库中用 `apps/backend/log/.gitkeep` 保留该目录，日志文件本身被 `.gitignore`
忽略。既不需要手工建目录；如果目录被删掉，下次启动会自动重建。

**关于上传上限**：`UPLOAD_MAX_BYTES`（默认 10MB）在头像、反馈图片、设备图片上传入口做应用层校验，超限返回 413 与可读错误。

## 步骤四：创建数据库

用 psql（默认在 `C:\Program Files\PostgreSQL\14\bin\psql.exe`）：

```powershell
psql -U postgres -c "CREATE DATABASE hxg_db;"
```

预期输出：`CREATE DATABASE`。已存在时报 `ERROR: database "hxg_db" already exists`，可忽略。

## 步骤五：数据库迁移

迁移文件已入库，**不要**先执行 `makemigrations`：

```powershell
python manage.py migrate
```

预期：逐条输出 `Applying xxx.0001_initial... OK`，最后无报错；数据库已是最新时输出
`No migrations to apply.`。校验命令：

```powershell
python manage.py migrate --check; echo "exit=$LASTEXITCODE"
```

预期 `exit=0`（表示没有未应用的迁移）。

## 步骤六：种子数据

种子命令按依赖顺序执行，全部在虚拟环境中、`backend` 目录下：

```powershell
# 1) 卡券类型（get_or_create，可重复执行）
python manage.py create_test_coupons
# 预期：创建卡券: ...（多行） + 成功创建测试卡券

# 2) 指定儿童的习惯 + 最近 N 天记录（需要该儿童记录已存在）
python manage.py create_test_data --child-id <儿童ID> --days 1
# 预期：创建习惯: ... + 创建记录: 习惯 - 日期 - 状态 + 测试数据创建完成！

# 3) 可选：为所有启用习惯补齐最近 30 天历史记录
python manage.py create_test_records
# 预期：正在生成 <日期> 的记录...（多行）

# 4) 可选：补跑统计数据与报告
python manage.py backfill_statistics
# 预期：开始补跑统计数据和报告 / 找到 N 个儿童需要处理
```

注意事项：

- `create_test_data` 要求目标儿童已存在。干净库里需要先注册家长账号并创建儿童（走 `POST /api/users/`
  注册接口，或 Django admin），再执行该命令；否则输出 `找不到ID为<id>的儿童`。
- `create_test_records`、`create_test_data` 的记录创建不是幂等的，重复执行会产生重复的
  `habit_records`；本地联调建议每次只跑一天（`--days 1`）或在干净库上执行。
- 核心联调最小数据集：1 个家长账号 + 1 个儿童 + 若干习惯 + 卡券类型。

## 步骤七：启动 Redis

```powershell
redis-cli ping
```

预期输出 `PONG`。Windows 上 Redis 需单独安装（Memurai / WSL / 官方移植版），未启动时 Celery 会
反复打印连接失败并在重试中卡住。

## 步骤八：启动 Celery（两个终端）

```powershell
# 终端 1：Worker
python -m celery -A hxg_backend worker --pool=solo --loglevel=info
# 预期：... celery@<host> ready.

# 终端 2：Beat
python -m celery -A hxg_backend beat --loglevel=info
# 预期：beat: Starting... / Scheduler: django_celery_beat.schedulers:DatabaseScheduler
```

Windows 上 worker 必须带 `--pool=solo`（默认 prefork 不可用）。Beat 依赖数据库中的
`django_celery_beat` 表，必须在步骤五迁移完成后启动。

## 步骤九：启动开发服务器

```powershell
$env:RUNNING_MAIN='true'; python manage.py runserver 0.0.0.0:8000
```

预期：`Starting development server at http://0.0.0.0:8000/`，`http://127.0.0.1:8000/admin/` 返回
登录页（302/200）。

**`RUNNING_MAIN` 的正确用法**：它只用于让 `habits` / `coupons` 的 `AppConfig.ready()` 里的初始化逻辑
只跑一次，必须**只在启动 `runserver` / `celery` 的那个进程内显式设置**，不要落成用户级/系统级永久变量，
也不要写进 `.env`。否则每个 `manage.py` 命令（包括 `check`、`migrate`、`createsuperuser`、种子命令）都会
进入 `AppConfig.ready()` 读写数据库，日志里出现
`RuntimeWarning: Accessing the database during app initialization is discouraged.`，并可能重复创建当天的
习惯记录。

> **本机现状（需要手动清理）**：这台机器上 `RUNNING_MAIN=true` 可能已被设成**用户级永久环境变量**，
> 新开终端里 `$env:RUNNING_MAIN` 直接就是 `true`。请按需手动清除（本仓库脚本不会去改系统环境变量）：
>
> ```powershell
> # 仅当前窗口生效的临时清理
> Remove-Item Env:RUNNING_MAIN
>
> # 清除用户级永久变量（执行后需重开终端）
> [Environment]::SetEnvironmentVariable('RUNNING_MAIN', $null, 'User')
> ```
>
> 也可以用「系统属性 → 环境变量 → 用户变量」图形界面删除 `RUNNING_MAIN`。
>
> **HXG-8 一键启动脚本的口径**：只在启动 `runserver` 的那个进程里显式设置
> （脚本内部等价于 `$env:RUNNING_MAIN='true'; python manage.py runserver`），
> 不写注册表、不写用户/系统环境变量、不改 `.env`。

## 启动顺序总览

1. `py -3.11 -m venv venv` → 2. `pip install -r requirements.txt` → 3. `.env` + `manage.py check`
→ 4. `CREATE DATABASE hxg_db` → 5. `manage.py migrate` → 6. 种子命令 → 7. Redis → 8. Celery worker/beat
→ 9. `runserver`

迁移必须在种子之前（种子依赖表结构），Celery beat 必须在迁移之后（依赖 `django_celery_beat` 表），
Redis 必须在 Celery 之前。

## 测试（本地与 CI）

> **先起 Redis 再跑测试**：`devices.tests.DeviceMonitoringTestCase.test_device_alert` 直接使用 Django
> `CACHES`（`REDIS_URL`，默认 `redis://localhost:6379/0`）写入离线告警计数；Redis 未启动时该用例会以
> `ConnectionRefusedError: [WinError 10061]` 报错。测试还要求 PostgreSQL 14 已启动、配置好 `SECRET_KEY`
> 与 `DB_*`，并建议在进程内清除 `RUNNING_MAIN`。测试库由 Django 自动创建并销毁（`test_hxg_db`）。

本地步骤（在 `apps/backend` 目录下执行）：

```powershell
# 1) 启动 PostgreSQL 14（若服务未启动，可用 pg_ctl，不要求改服务启动类型）
& 'C:\Program Files\PostgreSQL\14\bin\pg_ctl.exe' status -D 'C:\Program Files\PostgreSQL\14\data'

# 2) 启动 Redis 5.x（以 Docker 为例）
docker run --name hxg-redis-test -d -p 6379:6379 redis:5.0
docker exec hxg-redis-test redis-cli ping   # 预期 PONG
# 本机 Docker CLI 不在 PATH 时，可先执行：
# $env:PATH = 'D:\Docker\DockerDesktop\resources\bin;' + $env:PATH

# 3) 在本进程内清理 RUNNING_MAIN，并确保 SECRET_KEY/DB_* 已通过本地 .env 或进程环境提供
Remove-Item Env:RUNNING_MAIN -ErrorAction SilentlyContinue

# 4) 运行测试（--noinput 避免已有 test_hxg_db 时等待交互确认）
.\venv\Scripts\python.exe manage.py test devices --verbosity=2 --noinput
.\venv\Scripts\python.exe manage.py test points.tests.test_transaction --verbosity=2 --noinput

# 5) 按需清理测试容器
docker stop hxg-redis-test; docker rm hxg-redis-test
```

预期：`manage.py test devices` 当前发现 53 个用例（39 个现有设备用例 + 13 个历史 `devices/tests.py` 用例
+ 1 个 `upload_logs` 用例），全部 `OK`；points 2 个事务用例 `OK`。

CI 接入参考（本仓尚未接入 CI，由 HXG-9 负责落地；在 workflow job 中加入以下 Redis service，并设置
`REDIS_URL=redis://localhost:6379/0` 与 PostgreSQL service/DB 环境变量）：

```yaml
services:
  redis:
    image: redis:5.0
    ports:
      - 6379:6379
    options: >-
      --health-cmd "redis-cli ping"
      --health-interval 10s
      --health-timeout 5s
      --health-retries 5
```

## 常见问题

1. 数据库连接问题
   - `psql` 不在 PATH 时用完整路径 `C:\Program Files\PostgreSQL\14\bin\psql.exe`
   - `connection refused`：确认 PostgreSQL 服务已启动（`Get-Service postgresql-x64-14` 应为 `Running`）
   - 确认 `.env` 中 `DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT` 与服务端一致，且库已创建

2. 依赖安装问题
   - 确认虚拟环境内 Python 为 3.11（`python --version`）
   - `No module named 'requests'`：依赖未装全，重新执行步骤二

3. 迁移问题
   - 出现 `syntax error near "TRUNCATE"` 或类似 SQLite 报错：连到了 SQLite，检查 `DB_*` 是否为空
   - 不要用 `makemigrations` 生成新迁移提交，结构变更需先同步评审

4. Celery 启动问题
   - `celery` 命令无法识别时用 `python -m celery`
   - `Error 10061` 表示 Redis 未启动
   - beat 启动报 `relation "django_celery_beat_periodictask" does not exist`：先执行迁移

5. 每个 manage.py 命令都慢、都报 `RuntimeWarning: Accessing the database during app initialization`
   - 症状：连 `manage.py check`、`migrate` 都在读写数据库，`habit_records` 出现重复的当天记录
   - 原因：`RUNNING_MAIN` 被设成了用户级/系统级永久环境变量（本机当前就是这种情况）
   - 处理：`Remove-Item Env:RUNNING_MAIN` 清当前窗口；永久变量用
     `[Environment]::SetEnvironmentVariable('RUNNING_MAIN', $null, 'User')` 清除后重开终端，详见步骤九

## 项目结构

```
apps/backend/
├── ai/             # AI 识别、推荐与 LLM 服务
├── core/           # 基础 ViewSet 等公共能力
├── coupons/        # 卡券管理
├── devices/        # 设备绑定、心跳、图像上传
├── feedback/       # 反馈
├── habits/         # 习惯与执行记录
├── habit_statistics/ # 统计与报告
├── hxg_backend/    # Django 项目配置（settings/celery/urls）
├── log/            # 运行日志目录（仅 .gitkeep 入库，django.log 被忽略）
├── logs/           # 验证码等业务日志目录
├── points/         # 积分
├── users/          # 家长/儿童/验证码
├── .env            # 本地环境变量（不入库）
├── .env.example    # 环境变量模板（仅占位值）
├── manage.py       # Django 管理脚本
└── requirements.txt # 项目依赖
```

## 已知非阻塞项（Gate 0 复核登记，本次不修改）

以下项目经 andy 复核确认为非阻塞项，仅登记留痕，待后续迭代处理：

| 编号 | 项目 | 说明 |
| --- | --- | --- |
| NB-01 | 尾随空格 | 部分源码/模板行尾存在尾随空格，后续统一格式化清理，不影响功能与安全 |
| NB-02 | `apps/backend/habit_advice_test_result.json` 入库 | 测试结果样例文件随源码入库，非密钥/非运行日志，后续评估迁移或移除 |
| NB-03 | 死代码 | 存在未路由/未引用的重复实现与历史遗留代码（如 `devices/device_image_upload.py` 等），后续清理 |
| NB-04 | 上传先整包读入 | 部分上传入口在大小校验前整包读入请求体/文件（如 `image_file.read()`、`request.body`），后续改为流式或先按 `UPLOAD_MAX_BYTES` 预检 |

> 2026-12-28（HXG-13）：已删除废弃的 `apps/backend/users/models.py`——该文件是早期单文件模型实现，
> 已被 `apps/backend/users/models/` 包（`user.py` / `child.py` / `verification.py`）取代；Python 导入时
> 同名包优先于模块文件，该文件实际从未被加载，全仓无引用，删除后模型、迁移与校验均不受影响。