# RAGCourse

这个项目展示了一个从基础的RAG系统到集成FAQ、对话历史、流式输出，最终演变为基于FastAPI的完整Web服务的演进过程。

---

### 综合分析与设计思路总结

这是一个从命令行工具演进到完整的Web服务，这是一个非常典型的项目开发路径。目前的实现已经包含了许多核心功能，例如：

- **混合检索策略**：结合了MySQL（FAQ）和RAG，优先处理高置信度的结构化问题，再回退到RAG处理复杂问题，这是高效且实用的设计。
- **流式输出**：通过LLM的流式API和WebSocket，提升了用户体验，尤其是在生成长答案时。
- **会话管理**：通过MySQL存储对话历史，实现了多轮对话的能力，这对于构建一个真正的聊天机器人至关重要。
- **Web服务化**：使用FastAPI将核心逻辑封装为RESTful API和WebSocket接口，方便前端集成和部署。

---

### 行业最佳解决方案：基于分层架构设计

核心设计理念是**解耦、分层与可扩展**。将把系统拆分为清晰的模块，每个模块只负责自己的单一职责。

#### 1\. 架构图
##### 整体架构图
```mermaid
graph TD
    %% 样式配置（无逗号结尾）
    classDef frontend fill:#e6f7ff,stroke:#1890ff,stroke-width:2px,color:#333
    classDef backend fill:#fff7e6,stroke:#fa8c16,stroke-width:2px,color:#333
    classDef dataLayer fill:#f6ffed,stroke:#52c41a,stroke-width:2px,color:#333

    %% 核心组件（移除所有括号和特殊符号）
    User[用户]:::frontend
    Backend[后端服务 FastAPI]:::backend
    QAService[问答服务 QAService]:::backend
    VectorDB[向量数据库 Milvus]:::dataLayer
    SQLDB[关系型数据库 MySQL]:::dataLayer

    %% 架构关系
    User -- 发送请求/对话消息 --> Backend
    Backend -- 转发请求/调度任务 --> QAService
    
    QAService -- 查询相关知识向量 --> VectorDB
    VectorDB -- 返回匹配文档向量 --> QAService
    
    QAService -- 读写对话记录 --> SQLDB
    SQLDB -- 返回历史对话数据 --> QAService
    
    QAService -- 处理结果返回 --> Backend
    Backend -- 响应结果返回 --> User

```

##### 交互流程图：
```mermaid
graph TD
    %% 样式配置
    classDef frontend fill:#e6f7ff,stroke:#1890ff,stroke-width:2px
    classDef backend fill:#fff7e6,stroke:#fa8c16,stroke-width:2px
    classDef dataLayer fill:#f6ffed,stroke:#52c41a,stroke-width:2px
    classDef coreComponent fill:#ffffff,stroke:#666,stroke-width:1px

    %% 前端层
    subgraph 前端
        User[用户浏览器]:::frontend
    end

    %% 后端 FastAPI 层
    subgraph 后端 FastAPI
        subgraph API 层
            router["GET / (首页)"]:::coreComponent
            websocket["WebSocket<br/>/ws/chat?session_id={id}"]:::coreComponent
            api_history["GET /api/history<br/>(历史会话列表)"]:::coreComponent
            api_session_history["GET /api/history/{id}<br/>(单会话历史)"]:::coreComponent
        end

        subgraph 业务逻辑层
            QAService["问答服务<br/>(QAService)"]:::coreComponent
            Retrieval[RAG 检索服务]:::coreComponent
            LLMClient[LLM API 客户端]:::coreComponent
        end

        subgraph 数据访问层
            repo["会话仓库<br/>(Conversation Repository)"]:::coreComponent
        end
    end

    %% 数据存储层
    subgraph 数据层
        VectorDB[向量数据库 Milvus]:::dataLayer
        SQLDB[关系型数据库 MySQL]:::dataLayer
    end

    %% 数据流 - 用户请求链路
    User -- 页面访问 --> router
    User -- 实时对话连接 --> websocket
    User -- 获取历史列表 --> api_history
    User -- 获取单会话详情 --> api_session_history

    %% 数据流 - 响应链路
    router -- 返回首页内容 --> User
    api_history -- 返回历史列表数据 --> User
    api_session_history -- 返回会话详情数据 --> User

    %% 数据流 - 核心业务逻辑
    websocket -- 用户提问消息 --> QAService
    QAService -- 需要检索知识 --> Retrieval
    Retrieval -- 查询相关向量 --> VectorDB
    VectorDB -- 返回匹配文档 --> Retrieval
    Retrieval -- 整理检索结果 --> QAService
    
    QAService -- 调用大模型生成回答 --> LLMClient
    LLMClient -- 流式返回回答内容 --> QAService
    
    QAService -- 保存对话记录 --> repo
    repo -- 持久化存储 --> SQLDB
    
    QAService -- 实时推送回答 --> websocket
    websocket -- 展示流式回答 --> User

    %% 历史数据查询链路
    api_history -- 查询历史会话列表 --> repo
    api_session_history -- 查询单会话详情 --> repo
    repo -- 返回历史数据 --> api_history
    repo -- 返回会话数据 --> api_session_history

```


#### 2\. 代码结构

采用以下分层架构：

##### v1版本的架构
```
project/
├── base/
│   ├── config.py             # 配置管理
│   ├── logger.py             # 日志工具
│   └── ...
├── db/                       # 数据访问层
│   ├── clients.py            # 数据库客户端（MySQLClient, RedisClient）
│   ├── models.py             # 数据库 ORM 模型（如 SQLAlchemy）
│   └── repositories.py       # 数据库操作仓库（ConversationRepository）
├── core/                     # 业务逻辑层
│   ├── llm_client.py         # LLM客户端封装
│   ├── retrieval/            # 检索模块
│   │   ├── retriever.py      # 抽象检索器
│   │   ├── faq_retriever.py  # FAQ检索实现
│   │   ├── rag_retriever.py  # RAG检索实现
│   │   └── hybrid_retriever.py # 混合检索器（整合FAQ和RAG）
│   ├── service/              # 服务层
│   │   └── qa_service.py     # 核心问答服务
│   └── ...
├── static/                   # 静态文件
└── main.py                   # 命令行入口
```

#### 3\. 关键模块优化方案

- **数据访问层 (DB)** ：

  - 使用\*\*`SQLAlchemy`\*\*或类似ORM框架来管理MySQL连接和数据模型，避免原始SQL语句硬编码，提高代码可读性和可维护性。
  - 创建\*\*`ConversationRepository`\*\*来封装所有对话历史的增删改查逻辑，上层服务无需关心底层数据库细节。
- **业务逻辑层 (Core)** ：

  - **检索模块**：将FAQ检索和RAG检索抽象为`Retriever`接口，并实现`FaqRetriever`和`RagRetriever`。然后，创建一个\*\*`HybridRetriever`\*\*来封装“先FAQ再RAG”的混合逻辑，这使得检索策略可以灵活配置。
  - **服务层**：创建一个\*\*`QAService`\*\*类，它依赖于`HybridRetriever`和`LLMClient`。`QAService`只负责编排和协调这些组件，处理核心的业务逻辑（如调用检索器、调用LLM生成答案），而不用关心数据库连接的创建和关闭。
- **接口层 (API)** ：

  - **`endpoints.py`**：FastAPI的路由函数只负责接收请求、调用服务层的方法、处理异常并返回响应。它不应包含任何业务逻辑。
  - **依赖注入 (Dependency Injection)** ：利用FastAPI的\*\*`Depends`\*\*特性，可以将`QAService`、数据库连接等资源注入到路由函数中，实现资源的自动管理和解耦。

---

### 项目版本迭代计划 (Roadmap)

这个迭代计划旨在逐步增加功能强度、复杂度和困难度，确保项目稳健发展。

---

#### V1.0：基础问答系统（已基本实现，但需重构）

**目标**：构建一个稳定、高效、易于维护的混合式问答服务。

- **功能**：

  - **混合检索**：FAQ（MySQL/BM25）+ RAG（向量库）。
  - **Web API**：基于FastAPI的RESTful API和WebSocket流式接口。
  - **会话管理**：基于MySQL的对话历史存储与获取。
  - **基础前端**：一个简单的HTML/CSS/JS页面，用于演示和测试。
- **技术重构**：

  - 采用上述**分层架构**，重构代码，解耦模块。
  - 使用\*\*`SQLAlchemy`**和**数据库连接池\*\*管理MySQL。
  - 将检索逻辑封装在`retrieval`模块中，实现策略模式。

---

#### V2.0：智能问答与个性化增强

**目标**：提升问答系统的智能化水平和用户体验。

- **功能**：

  - **多轮对话增强**：不只是简单地传入历史记录，而是使用大模型对历史进行**摘要或改写**，生成更精简和上下文感知的Prompt。
  - **意图识别与路由**：引入一个**意图分类模型**，在接收用户查询后，先判断其意图（如“闲聊”、“查FAQ”、“查知识库”），然后智能地将请求路由到最合适的引擎，而非硬编码的“回退”模式。
  - **用户反馈机制**：在前端添加“👍”和“👎”按钮，允许用户对答案进行评分，并将反馈数据存储到数据库，用于后续的系统优化和模型微调。
- **技术挑战**：意图分类模型的训练和集成，流式输出中答案的动态调整。

---

#### V3.0：领域知识增强与运营平台

**目标**：将系统扩展到更广泛的领域，并提供一个管理后台。

- **功能**：

  - **多领域RAG**：支持根据查询自动选择不同的向量库（如“Java开发”向量库、”Python基础“向量库），以提供更精确的检索。
  - **知识库自动更新**：开发一个后台服务，定期监控指定目录或URL的文档变化，自动触发文档处理和向量嵌入流程，保持知识库的最新状态。
  - **后台管理系统**：开发一个简单的Web管理后台，用于：

    - 查看和管理FAQ条目。
    - 监控用户查询日志和反馈数据。
    - 上传新文档，管理RAG知识库。
    - 配置系统参数（如LLM模型、检索阈值）。
- **技术挑战**：设计和实现多租户（多领域）的检索架构，构建稳定可靠的后台服务。

---

#### V4.0：高级功能与性能优化

**目标**：引入高级RAG技术，优化系统性能，使其具备商业化潜力。

- **功能**：

  - **多模态RAG**：支持处理图片、表格、代码等非文本内容，使系统能够回答“请解释这张图片中的算法流程”。
  - **混合搜索优化**：集成`Reranker`模型，对RAG检索出的文档块进行二次排序，提高相关性。
  - **个性化推荐**：基于用户的历史对话和反馈，建立用户画像，为未来的查询提供个性化的答案或推荐。
  - **可观测性**：集成Prometheus/Grafana等监控工具，实时监控API的请求量、延迟、错误率等核心指标，确保系统稳定运行。
- **技术挑战**：多模态模型的集成和推理，大规模数据的索引和检索性能优化，监控系统的部署和配置。

这个迭代计划从基础功能开始，逐步引入高级技术和运营支持，为构建一个健壮、可扩展且具备商业价值的RAG系统提供了清晰的蓝图。

---

## edurag_v1 项目启动

edurag_v1 项目准备：

1. 启动项目之前，请确保已安装 Python 和依赖项。
   > #项目根目录下执行：
   > 
   > pip install -r requirements.txt
2. 申请阿里云百炼API-key，并在项目根目录下创建 `.env.dev` 文件（可参考 `.env.example` 文件），将 DASHSCOPE_API_KEY 添加进去。
3. 数据初始化：
   1. mysql数据库初始化：执行 `mysql -u root -p < edurag_v1/scripts/mysql-database.sql`，用于创建数据库和表，或者手动执行该SQL文件。
   2. milvus向量数据库初始化：
      1. 启动 Milvus docker服务：执行`docker-compose -f edurag_v1/scripts/milvus-docker-compose.yml up -d` 。
      2. 创建向量与索引：执行 `python edurag_v1/scripts/init_milvus.py`。

可以通过以下几种方式启动项目：

### 方法一：在命令行中直接设置环境变量

#### Windows CMD:
```cmd
set DOTENV_FILE=.env.dev&& uvicorn edurag_v1.main:app --host 0.0.0.0 --port 8000 --reload
```


#### Windows PowerShell:
```powershell
$env:DOTENV_FILE=".env.dev"; uvicorn edurag_v1.main:app --host 0.0.0.0 --port 8000 --reload
```


#### Linux/macOS:
```bash
DOTENV_FILE=.env.dev uvicorn edurag_v1.main:app --host 0.0.0.0 --port 8000 --reload
```


### 方法二：使用 uvicorn 的 --env-file 参数

```bash
uvicorn edurag_v1.main:app --host 0.0.0.0 --port 8000 --reload --env-file .env.dev
```

注意：这种方法会直接加载指定的环境变量文件，但可能不会覆盖您代码中通过 `DOTENV_FILE` 变量指定的文件逻辑。

### 方法三：创建启动脚本

创建一个批处理文件（Windows）或 shell 脚本（Linux/macOS）：

#### Windows (start.bat):
```batch
@echo off
set DOTENV_FILE=.env.dev
uvicorn edurag_v1.main:app --host 0.0.0.0 --port 8000 --reload
```

#### Linux/macOS (start.sh):
```bash
#!/bin/bash
export DOTENV_FILE=.env.dev
uvicorn edurag_v1.main:app --host 0.0.0.0 --port 8000 --reload
```


### 方法四：在项目根目录创建 .env 文件

如果您不想在命令行中指定环境变量，可以在项目根目录创建一个默认的 `.env` 文件，这样程序会自动加载它。

### 推荐做法

推荐使用**方法一**，因为它简单直接，并且可以轻松更改要加载的环境配置文件。例如：

```bash
# 加载开发环境配置
DOTENV_FILE=.env.dev uvicorn edurag_v1.main:app --host 0.0.0.0 --port 8000 --reload

# 加载生产环境配置
DOTENV_FILE=.env.prod uvicorn edurag_v1.main:app --host 0.0.0.0 --port 8000 --reload
```

这样可以方便地在不同环境之间切换配置。