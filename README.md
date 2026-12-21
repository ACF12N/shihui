# 拾回 · 校园失物智能协寻平台

> 一句话定位：以"AI 识别 + 语义匹配 + 信用问答"驱动的校园失物招领协寻平台——让每一件失物更快回到主人手中。

## 技术栈

| 层 | 选型 |
|---|---|
| 前端 | Vue3 + Element Plus + Axios（响应式 H5，Stripe 风设计语言，见「前端设计规范」） |
| 后端 | FastAPI + SQLAlchemy 2.0 + Pydantic + MySQL8（本地调试可用 SQLite，表结构一致） |
| AI | YOLOv8（COCO 预训练）+ OpenCV 颜色直方图；sentence-transformers 语义向量；LLM 问答走平台入口，缺失则降级 |
| 部署 | Docker Compose：fastapi + mysql + nginx（编排文件已备好，见「部署说明」） |

## 快速开始（本地开发）

### 1. 后端

> 环境：Python 3.11+，依赖版本全部钉死（`bcrypt` 必须 ==4.0.1，与 passlib 1.7.4 兼容；OpenCV 为 headless 版）。

```bash
cd backend
python -m pip install -r requirements.txt        # FastAPI 栈
python -m pip install -r ../ai/requirements.txt  # AI 栈（YOLO/语义向量）
python -m uvicorn app.main:app --port 8000        # 默认 SQLite ./shihui.db
```

可选：使用 MySQL（先执行 `deploy/init.sql`）：

```bash
set DATABASE_URL=mysql+pymysql://user:pass@localhost:3306/shihui?charset=utf8mb4
python -m uvicorn app.main:app --port 8000
```

### 2. 种子与演示数据

```bash
cd backend
python ..\deploy\seed_users.py             # 3 个角色账号：stu_a / admin / cp_1
python ..\deploy\seed\generate_items.py     # 72 条虚构失物数据（50–100 区间）
python ..\deploy\seed\generate_items.py --check   # 抽查 10 条，验证无真实个人信息
```

### 3. 前端

```bash
cd frontend
npm install --registry=https://registry.npmmirror.com
npm run dev        # 开发模式 http://localhost:5173（/api 代理到 8000）
npm run build      # 产物 dist/（可由任意静态服务器托管并反代 /api）
```

### 4. 测试

```bash
cd backend
python -m pytest tests/ -v             # 37 项：模型/认证/发布/搜索/状态机/频控/消息已读/统计/AI 四件

cd ..
python -m pytest ai/detect/tests -q    # 28 项：YOLO 检测/颜色/类别映射/兼容层（样张 Top-1 全中）
```

## 前端设计规范（Stripe 风）

- 科技蓝 `#1677ff` 为全站唯一品牌色，仅用于行动与链接（一屏 2–3 处）；正文深海军蓝 `#0a2540`，不用纯黑。
- 白卡 12px 圆角 + 两段叠加阴影（`0 2px 10px 6%` + `0 4px 20px 4%`），hover 上浮 4px；按钮 8px 圆角带内高光与蓝色外阴影，按下 `scale 0.98`，动效 300ms ease-out。
- 40px 蓝网格底纹只铺首屏 hero 并向下渐隐；青 `#00d4ff` 与浅蓝 `#69b1ff` 只做渐变次色。
- 界面字体 Inter（中文回退 PingFang SC / 微软雅黑），等宽 JetBrains Mono 用于置信度等数字细节；页面内容上限 1120px。
- Element Plus 组件全套按上述语言覆写（见 `frontend/src/style.css`）。

## 演示账号（全部虚构）

| 账号 | 角色 | 密码 |
|---|---|---|
| `demo_stu_01` ~ `demo_stu_06` | 学生（同学甲~己） | `Passw0rd!` |
| `admin` | 管理员 | `Passw0rd!` |
| `cp_1` | 代收点 | `Passw0rd!` |
| `stu_a` | 学生 | `Passw0rd!` |

## 接口清单

`POST /auth/register · /auth/login｜GET /auth/me｜POST /items｜GET /items?type=&category=&q=｜GET /items/search?q=｜POST /items/detect（AI 填表）｜POST /claims｜POST /claims/{id}/answer｜POST /claims/{id}/confirm｜GET /matches｜GET /messages｜POST /messages/{id}/read（标记已读）｜GET /admin/stats`

（全部挂载在 `/api/v1` 前缀下，Swagger 文档：`http://localhost:8000/docs`。`POST /items/detect` 契约：成功返回 `{category, color, conf}`；无检出/权重缺失返回 `200 + null`，前端自动回退手动填表，识别失败绝不阻塞发布。）

## 部署说明

- **Docker Compose**：编排文件已备好（fastapi + MySQL8 + nginx；`deploy/nginx.conf` 反代 `/api`，启动自动建表并预热模型，`SHIHUI_NO_WARMUP=1` 可跳过预热）；容器实测暂缓，当前推荐本地直跑（见「快速开始」）。
- **提交打包**：`python deploy/package.py [输出目录]` 生成参赛 ZIP——自动排除 `__pycache__`、`.pytest_cache`、`shihui.db`、`uploads/` 内容、`ai/embed/model_local/`（运行时走 hf-mirror 下载或降级）、`frontend/dist`、`node_modules`，保留 YOLO 权重、测试与样张。
- AI 权重与模型均已本地化：`ai/detect/weights/yolov8s.pt`（YOLOv8）、`ai/embed/model_local/`（语义向量），离线可跑，无外网依赖。

## 目录结构

```
shihui/
├── backend/app/
│   ├── main.py  core/  models/  schemas/  crud/  service/  router/
│   └── api/v1/            # auth items claims matches messages admin
│   └── tests/             # 37 项 pytest（含 AI 四件、频控与消息已读）
├── frontend/src/          # views components api stores router（Vue3 + Element Plus H5）
├── ai/
│   ├── detect/            # YOLO 自动填表 + 颜色直方图（含 weights/ 与 28 项测试）
│   ├── match/scoring.py   # 五维打分（公式与阈值 0.75 固定）
│   ├── embed/             # sentence-transformers 语义向量（含本地模型）
│   └── qa/                # AI 特征问答（LLM 优先 → 预置题库降级）
├── deploy/                # Dockerfile docker-compose.yml nginx.conf package.py init.sql seed/
├── docs/                  # demo.md 五幕演示脚本 · 用户手册.md · 开发过程说明.md
└── README.md
```

## 开源引用声明

本项目基于以下开源框架构建（依据其各自的开源许可证使用）：

- **FastAPI**（MIT License）— 后端 Web 框架
- **Vue 3**（MIT License）— 前端框架
- **Element Plus**（MIT License）— 前端 UI 组件库
- **SQLAlchemy**（MIT License）— Python ORM
- **Pydantic**（MIT License）— 数据校验
- **python-jose / passlib / bcrypt**（MIT/Apache License）— JWT 与密码哈希
- **ultralytics YOLOv8**（AGPL-3.0 License）— 目标检测（COCO 预训练权重 yolov8s）
- **OpenCV**（Apache License 2.0）— 图像处理与颜色直方图
- **sentence-transformers**（Apache License 2.0）+ **paraphrase-multilingual-MiniLM-L12-v2** — 语义向量检索
- **Uvicorn / Nginx / MySQL / Vite** — 应用服务器 / 反向代理 / 数据库 / 前端构建

## 演示数据说明

本项目所有演示数据均为虚构或脱敏数据：不包含任何真实学号、姓名、手机号、身份证号、门牌住址；种子数据中人物一律使用"同学甲/同学乙"等化名，卡片号一律使用虚构号段（如"卡号尾号 8888，虚构号段"）。

## 合规说明

- 不爬取非公开数据；自建账号体系，不接入第三方登录（微信/手机号验证码）。
- 作品为 2026-11-20 之后新创作，未 fork 现成失物系统仓库。

> AI生成
