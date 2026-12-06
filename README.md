# Behavioral Data Pipeline

多源个体行为预测数据集（自传、访谈、问卷）的 Pipeline 设计、变更评审与工程实现仓库。

## 阅读顺序

1. **[docs/01_baseline_pipeline_v1.md](docs/01_baseline_pipeline_v1.md)**：原版方案（Baseline，原样保留）。
2. **[docs/02_proposed_changes_and_additions.md](docs/02_proposed_changes_and_additions.md)**：精简后的 2 项新增、2 项微调与 2 项待确认事项。
3. **[docs/03_paper_2602_17222_reference.md](docs/03_paper_2602_17222_reference.md)**：论文 `arXiv:2602.17222v1` 全文要点、附录 A.2 完整 15 项特质表与 Table 4 维度缩放数据。

## 本地快速开始（零外部依赖，Python 3.10+ 直接运行）

```bash
cd /Users/liudongqi/.gemini/antigravity/scratch/behavioral-data-pipeline

# 1. 运行单元测试
python3 -m unittest discover -s tests -v

# 2. 生成基线文档 B001/P001 完整 Stage 0-8 示例数据
python3 -m src.cli seed-demo

# 3. 扫描本地 ~/datasets/ 书库与访谈库，产出 Stage 0 筛选打分清单
python3 -m src.cli screen

# 4. 启动本地 Stage 0-8 可视化迭代工作台（默认 http://127.0.0.1:8000）
python3 -m src.cli serve --port 8000
```

## 服务器 Docker 部署指南

> 原始数据（`~/datasets/`）与运行产物（`runs/`）**不要上传到 GitHub**，代码走 Git、数据走 `rsync` 同步。

```bash
# 1. 从本地 Mac 将原始数据集同步到服务器（支持断点续传）
rsync -avz --progress ~/datasets/ <user>@<server-ip>:/data/datasets/

# 2. 在服务器上克隆代码并配置 .env（设置目录路径与 Basic Auth 登录密码）
git clone <你的GitHub仓库地址> behavioral-data-pipeline
cd behavioral-data-pipeline
cp .env.example .env
# 编辑 .env，填写 HOST_DATASETS_DIR、HOST_RUNS_DIR、WORKBENCH_USER、WORKBENCH_PASSWORD

# 3. 构建并后台启动容器
docker compose up -d --build

# 4. 在容器内初始化示例数据并扫描服务器上的全量书库与访谈库
docker compose exec workbench python3 -m src.cli seed-demo
docker compose exec workbench python3 -m src.cli screen
```

启动后访问 `http://<server-ip>:8000`（输入 `.env` 中配置的账号密码即可登录工作台；健康检查接口为 `/health`）。

## 目录结构

```text
behavioral-data-pipeline/
├── README.md
├── Dockerfile              # 零依赖 Python 3.13 镜像（含 /health 健康检查）
├── docker-compose.yml      # 数据集只读挂载 + runs 持久化挂载 + Basic Auth 配置
├── .env.example            # 服务器部署环境变量模板
├── docs/                   # 基线方案、变更提案、论文拆解参考
├── src/
│   ├── schemas/            # 00~08 Schema 常量与跨文件引文/防泄漏强校验器
│   ├── screener/           # Stage 0 本地书库与访谈自动筛选打分器
│   ├── stages/             # Stage 0-1 自传/访谈切分器 & Stage 8 Prompt Formatter 导出器
│   ├── web/                # Stage 0-8 可视化迭代工作台（HTTP API + Basic Auth + 前端）
│   ├── demo_seed.py        # B001/P001 基线全流程示例生成器
│   └── cli.py              # 统一命令行入口（支持环境变量覆盖）
├── tests/                  # 单元测试
└── runs/                   # 运行产物与筛选目录（.gitignore 忽略）
```
