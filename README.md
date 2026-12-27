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
| `infra/` | 本地开发/测试编排与基础设施脚本 | 待建立 |
| `scripts/` | 仓库级辅助脚本 | 待建立 |

约束：
- 不复制旧仓 `.git` 历史、分支、标签、reflog；旧仓只读归档。
- 任何真实密钥、密码、令牌、日志、数据库、上传媒体、证书私钥不入库；只提交占位 `.env.example`。
- `.gitignore` 覆盖 `.env`、`*.sqlite3`、`*.db`、`*.sql`、`dump.rdb`、`*.log`、`venv/`、`__pycache__/`、`media/`、`*.pem`、`*.key`、`build/`、`sdkconfig*` 等。

## 环境变量

根目录 `.env.example` 与 `apps/backend/.env.example` 内容保持同步，均为 42 个生效变量的占位模板（`DEBUG=False`，无任何真实值）。
运行时以 `apps/backend/.env.example` 为基准：复制为 `apps/backend/.env` 后填入本地值，`.env` 已被忽略，严禁提交。

## 启动入口

后端在 `gate0-secret-hardening` 分支导入 `apps/backend/` 后，统一入口：

- 配置自检：`apps/backend/manage.py check`
- 迁移：`apps/backend/manage.py migrate`（数据库必须为 PostgreSQL，不能使用 SQLite）
- 开发服务：`apps/backend/manage.py runserver`
- Celery：`python -m celery -A hxg_backend worker --pool=solo` / `beat`

完整 Windows 启动步骤见 `apps/backend/README.md`（随分支迁入）。

## Gate 0 状态

- 新仓 `ryanicer/hxg-preview` 为私有空仓，`main` 从干净初始提交开始（仅 `README.md`、`.gitignore`、`.env.example`）。
- 旧仓 `D:\proj\hxg\HXG` 只读，不迁入历史；旧密钥一律作废/轮换。
- 密钥治理代码整改（C-01 ~ C-04）在本地分支 `gate0-secret-hardening` 进行：`SECRET_KEY` 无硬编码默认值、`DEBUG` 默认 `False`、移除密钥/密码明文打印、敏感日志统一脱敏、接入 EMAIL/MEDIA/上传限制/日志/环境标识配置；`ENVIRONMENT=production` 时对 `DEBUG=True` 与 `ALLOWED_HOSTS` 含 `*` 做启动失败断言。
- 非阻塞复核项登记在 [apps/backend/README.md](apps/backend/README.md) 的「已知非阻塞项（Gate 0 复核登记）」。
- Gate 0 尚未放行：分支保护与旧仓归档等阻塞项以审计报告与基线报告为准；本地提交暂不 push，待评审后推送。

<!-- HXG-9 required-check gate 验证用临时改动（测试 PR，不合并） -->
<!-- 第二次触发：用于观察 required check 从 queued/in_progress 到 success 的过程 -->
