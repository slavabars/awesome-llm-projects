# Awesome LLM Projects

[![网站：awesome-llm.su](https://img.shields.io/badge/网站-awesome--llm.su-67e8f9?style=flat-square)](https://awesome-llm.su)
[![项目：9005](https://img.shields.io/badge/项目-9005-c8ff4d?style=flat-square)](CATALOG.md)
[![分类：20](https://img.shields.io/badge/分类-20-67e8f9?style=flat-square)](#分类)
[![语言：EN · RU · ZH](https://img.shields.io/badge/语言-EN%20·%20RU%20·%20ZH-8a9cff?style=flat-square)](#语言)

**在线目录：** [awesome-llm.su](https://awesome-llm.su) · [English](https://awesome-llm.su/en) · [Русский](https://awesome-llm.su/ru) · [中文](https://awesome-llm.su/zh)

**本页语言：** [English](README.md) · [Русский](README.ru.md) · [中文](README.zh.md)

![Awesome LLM Projects](https://awesome-llm.su/og/default-zh.png?v=2)

Awesome LLM Projects 是一个多语言（EN / RU / ZH）开源大语言模型项目目录，涵盖智能体框架、聊天助手、RAG 与知识库、MCP 工具、模型服务与推理、微调、本地 LLM、评估与可观测性、LLMOps、提示词与编排、工作流自动化、AI 编程、多模态生成、语音与音频、向量搜索、安全与护栏、开放模型、学习与社区、Agent Skills/插件以及决策模型/Jev。

本仓库是目录的公开说明和项目列表，网站源代码不在此发布。

## 关于目录

- **20 个分类、9005 个活跃项目**——从成熟的流行仓库到新发现的优质项目。
- **自动同步 GitHub：** 星标、fork、语言、许可证、主题、描述和最新发布或标签会按计划自动更新。
- **网站上的实时搜索与筛选：** 按名称、描述、主题和许可证搜索；支持按星标和商业友好许可证筛选、排序以及分批加载。
- **专题合集：** [12 个专题页面](https://awesome-llm.su/zh/collections)，覆盖自托管 ChatGPT、本地 LLM、RAG 技术栈、MCP、AI 编程智能体、语音、图像与视频生成、评估、微调、开放模型和安全等常见场景。
- **发布与更新：** [最新发布页面](https://awesome-llm.su/zh/releases)、[RSS](https://awesome-llm.su/releases.xml) 以及“本周更新”模块。
- **收藏与对比：** 无需注册即可使用[收藏](https://awesome-llm.su/zh/favorites)和[最多 4 个项目对比](https://awesome-llm.su/zh/compare)，并支持分享链接。
- **API、MCP 与小组件：** 公开 REST API（`/api/v1`）及[文档](https://awesome-llm.su/zh/api)和 [Swagger UI](https://awesome-llm.su/api/docs)，面向 LLM 智能体的 [MCP 服务器](https://awesome-llm.su/mcp)，以及可嵌入第三方网站的[小组件](https://awesome-llm.su/widget.js)。
- **透明数据：** 公开的 [llms.txt](https://awesome-llm.su/llms.txt)、[llms-full.txt](https://awesome-llm.su/llms-full.txt)、[catalog.json](https://awesome-llm.su/catalog.json) 和 [sitemap.xml](https://awesome-llm.su/sitemap.xml)；归档、不可用或被屏蔽的项目会被隐藏。
- **提交与纠错：** 任何人都可以通过网站表单[提交项目](https://awesome-llm.su/zh/submit)或报告问题。
- **自动更新：** `README.md`、`README.ru.md`、`README.zh.md` 和 `CATALOG.md` 每天由 GitHub Actions 定时根据网站数据重新生成。

## 分类

| 分类 | 项目数 | 简介 |
| --- | ---: | --- |
| [智能体框架](https://awesome-llm.su/zh/categories/agent-frameworks) | 402 | 用于构建自主智能体的框架与运行时：规划、工具调用、记忆与多智能体协作。 |
| [聊天机器人与助手](https://awesome-llm.su/zh/categories/chat-assistants) | 105 | 面向本地与云端大模型的开源聊天界面和个人助手。 |
| [RAG 与知识库](https://awesome-llm.su/zh/categories/rag-knowledge) | 418 | 检索增强生成（RAG）流水线、知识引擎与记忆层，让回答基于你的文档和数据。 |
| [MCP 与工具集成](https://awesome-llm.su/zh/categories/mcp-tools) | 1442 | Model Context Protocol 服务端、客户端与 SDK，将工具和数据连接到 LLM。 |
| [模型服务与推理](https://awesome-llm.su/zh/categories/model-serving) | 87 | 高吞吐模型推理与服务：批处理、量化、API 服务与 GPU 优化。 |
| [训练与微调](https://awesome-llm.su/zh/categories/training-fine-tuning) | 125 | 模型训练、微调与适配的库和工具——从 PEFT、LoRA 到分布式训练流水线。 |
| [本地与边缘大模型](https://awesome-llm.su/zh/categories/local-edge) | 476 | 在笔记本、工作站和边缘设备上运行大模型，无需依赖云端。 |
| [评估与可观测性](https://awesome-llm.su/zh/categories/evaluation-observability) | 230 | 面向生产环境的大模型应用与智能体评估、基准测试、追踪和监控。 |
| [LLMOps、网关与路由](https://awesome-llm.su/zh/categories/llmops-gateways) | 202 | 统一模型网关、请求路由，以及成本、密钥与速率限制管理。 |
| [提示工程与编排](https://awesome-llm.su/zh/categories/prompt-orchestration) | 65 | 提示工程、结构化生成以及模型交互步骤的编排。 |
| [工作流与自动化](https://awesome-llm.su/zh/categories/workflow-automation) | 76 | 用于搭建大模型工作流、聊天机器人和业务流程自动化的低代码与可视化平台。 |
| [编程助手与开发工具](https://awesome-llm.su/zh/categories/coding-dev-tools) | 1426 | 用于代码生成、审查、代码库导航和终端操作的 AI 编程助手与自主智能体。 |
| [多模态与生成媒体](https://awesome-llm.su/zh/categories/multimodal-generation) | 271 | 图像、视频等模态的生成与编辑，以及多模态处理流水线。 |
| [语音、音频与语音交互](https://awesome-llm.su/zh/categories/voice-audio) | 485 | 语音识别、语音合成、声音克隆与神经网络音频处理。 |
| [搜索、嵌入与向量数据](https://awesome-llm.su/zh/categories/search-vector-data) | 134 | 向量数据库、嵌入检索，以及用于存储和检索嵌入的基础设施。 |
| [安全与护栏](https://awesome-llm.su/zh/categories/safety-guardrails) | 87 | 安全护栏、有害内容过滤、提示注入防御与大模型安全审计。 |
| [开源模型与研究](https://awesome-llm.su/zh/categories/open-models-research) | 165 | 开放权重、研究模型与可复现实验，推动大模型技术演进。 |
| [学习、资源与社区](https://awesome-llm.su/zh/categories/learning-community) | 767 | 从基础到生产实践的大模型课程、教材、精选列表与实战指南。 |
| [智能体技能与插件](https://awesome-llm.su/zh/categories/skills-plugins) | 1912 | 面向 Claude Code、Codex、Cursor 等 LLM 智能体的 Agent Skills、插件与扩展库和目录。 |
| [决策模型与 Jev](https://awesome-llm.su/zh/categories/decision-models) | 130 | 紧凑型决策模型、分类、风险评分，以及用于智能体结构化选择的 Jev/TypeSafe 集成。 |

按分类的完整项目列表见 [CATALOG.md](CATALOG.md)（英文）：截至 2027-01-02 共 **9005 个项目**，GitHub 星标总数 **29,402,621**。

## 语言

目录提供三种语言版本，并带有本地化路由和 SEO 元数据：

- [English](https://awesome-llm.su/en)
- [Русский](https://awesome-llm.su/ru)
- [中文](https://awesome-llm.su/zh)

项目名称和描述来自 GitHub 或提交者，不进行翻译；界面、分类、专题合集和 FAQ 已翻译为三种语言。

## 机器可读格式与 LLM 智能体

| 资源 | 用途 |
| --- | --- |
| [`/llms.txt`](https://awesome-llm.su/llms.txt) | 遵循 llmstxt.org 的目录简要索引 |
| [`/llms-full.txt`](https://awesome-llm.su/llms-full.txt) | 所有活跃项目的 Markdown 完整目录 |
| [`/catalog.json`](https://awesome-llm.su/catalog.json) | 结构化 JSON 目录 |
| [`/sitemap.xml`](https://awesome-llm.su/sitemap.xml) | 所有公开的 RU/EN/ZH 页面，含 hreflang |
| [`/feed.xml`](https://awesome-llm.su/feed.xml) | 最新添加项目的 RSS 订阅 |
| [`/releases.xml`](https://awesome-llm.su/releases.xml) | 最新发布的 RSS 订阅 |
| [`/api/v1`](https://awesome-llm.su/api/v1) | 公开目录 REST API、[OpenAPI 3.1](https://awesome-llm.su/api/v1/openapi.json) 和 [Swagger UI](https://awesome-llm.su/api/docs) |
| [`/mcp`](https://awesome-llm.su/mcp) | 面向 LLM 智能体的 MCP 服务器（JSON-RPC） |
| [`/widget.js`](https://awesome-llm.su/widget.js) | 可嵌入第三方网站的“热门分类项目”小组件 |
| [`/robots.txt`](https://awesome-llm.su/robots.txt) | 爬虫策略；明确允许 AI 智能体 |

## 许可证

目录文本与结构采用 [MIT](LICENSE) 许可证。目录中各项目的名称、描述、标识和许可证归其作者所有；本目录是独立的社区精选列表。
