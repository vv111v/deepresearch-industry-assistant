# 行业信息助手（DeepResearch）

面向银行 To B 行业研究场景的多智能体深度调研系统，用于在较短时间内自动完成行业资料检索、证据组织、数据分析、报告生成与审核，辅助信贷前调研和行业研判。

## 项目亮点

- **6-Agent DAG 协作架构**：将复杂调研任务拆分为规划、搜索、分析、代码、写作、审核等角色，通过共享状态协同推进。
- **Plan-Action-Reflect 闭环**：围绕研究假设进行检索、验证与反思，根据审核结果决定补充搜索或修订报告。
- **双模式检索**：结合网络搜索与本地知识库检索，并保留来源信息，提升结论可追溯性。
- **结构化分析与可视化**：从文本中抽取时间序列、市场规模、市场份额等数据，并生成 ECharts 图表配置。
- **代码沙箱与结构化输出校验**：通过沙箱执行图表代码，结合 Pydantic 校验和错误回传重试，降低格式错误导致的任务中断。

## 技术栈

- Backend：FastAPI、PostgreSQL、Redis、Milvus、SQLAlchemy
- Frontend：React、Vite、Ant Design、ECharts
- LLM/RAG：DashScope/OpenAI-compatible API、Embedding、Reranker、知识库检索
- Infra：Docker Compose

## 项目结构

```text
deepresearch-industry-assistant/
├── backend/              # FastAPI 后端与 Agent 工作流
├── frontend/             # React 前端
├── docker/               # Docker 相关配置
├── docker-compose.yml    # 基础服务编排
├── start-services.sh     # 服务管理脚本
└── README.md
```

## 快速开始

### 1. 启动基础服务

```bash
cd deepresearch-industry-assistant
chmod +x start-services.sh
./start-services.sh start
```

也可以直接使用 Docker Compose：

```bash
docker compose up -d
```

默认会启动 PostgreSQL、Redis、Milvus、Elasticsearch、MinIO、etcd 等服务。

### 2. 配置后端环境变量

```bash
cd backend
cp .env.example .env
```

按需填写以下变量：

```env
DASHSCOPE_API_KEY=your-dashscope-api-key
BOCHA_API_KEY=your-bocha-api-key
JWT_SECRET_KEY=replace-with-a-random-secret
```

更多配置见 `backend/.env.example`。

### 3. 启动后端

```bash
cd backend
conda create -n deepresearch python=3.10
conda activate deepresearch
pip install -r app/requirements.txt
python app/app_main.py
```

后端默认运行在 `http://localhost:8000`。

### 4. 启动前端

```bash
cd frontend
npm install --legacy-peer-deps
npm run dev
```

前端默认运行在 `http://localhost:5173/login`。

## 示例接口

### DeepResearch 流式调研

```bash
curl -N -X POST "http://localhost:8000/research/stream" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "安责险在矿山行业的应用现状、面临的主要挑战以及改进建议有哪些？",
    "max_iterations": 2
  }'
```

### 本地知识库问答

```bash
curl -N -X POST http://localhost:8000/chat/completion \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{
    "session_id": "your-session-id",
    "question": "请总结文档中的核心观点"
  }'
```

## 数据与密钥说明

本仓库不包含生产密钥、数据库持久化数据、向量库数据、第三方 API Key 或私有文档。运行前请复制 `.env.example` 并在本地填写自己的配置。

## License

MIT License
