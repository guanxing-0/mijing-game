\# 🕵️‍♂️ 谜境 (Mijing) - 基于 LLM 的动态剧本推理系统



《谜境》是一个基于大语言模型（DeepSeek）的动态剧本生成与对抗推理 Web 应用。玩家可以扮演侦探，通过自然语言与 NPC 嫌疑人对话，搜集线索，最终指认真凶。本项目为个人参与 AI 辅助软件开发比赛的实践作品。



\## ✨ 核心特性

\- \*\*动态 AI 对抗\*\*：NPC 并非固定问答，而是根据人设提示词动态生成回复，并具有“防剧透”掩盖机制。

\- \*\*多角色权限\*\*：基于 JWT 鉴权的玩家与管理员体系。

\- \*\*严谨的事务处理\*\*：指认凶手时，利用数据库事务保证积分加减与房间状态流转的原子性。

\- \*\*异常流防护\*\*：内置敏感词与乱码拦截，以及 API 超时兜底机制。



\## 🛠️ 技术栈

\- \*\*前端\*\*：Vue3 + Vite + Axios

\- \*\*后端\*\*：Python + FastAPI + SQLAlchemy

\- \*\*数据库\*\*：MySQL 8.0

\- \*\*大模型\*\*：DeepSeek API



\## 🚀 本地运行指南

请先确保电脑已安装 MySQL。打开 MySQL 客户端，新建一个名为 mijing 的数据库，然后运行 src/init.sql 文件，即可自动创建所需的 4 张数据表。

接着打开一个终端窗口，进入后端目录并安装依赖：cd src/backend 执行 pip install -r requirements.txt，然后在 src/backend 目录下找到 .env 文件，填入你的 DEEPSEEK\_API\_KEY，最后执行 python run.py 启动后端。

请勿关闭上一步的终端窗口，另外新开一个终端窗口，进入前端目录 cd src/frontend 并执行 npm install 安装依赖，完成后执行 npm run dev 启动前端。

注意：如果你在 Windows 下使用 PowerShell 运行 npm 遇到红字报错“无法加载文件 npm.ps1，因为在此系统上禁止运行脚本”，请简单绕过：直接输入 npm.cmd run dev 即可，或以管理员身份打开 PowerShell 运行 Set-ExecutionPolicy RemoteSigned -Scope LocalMachine 一劳永逸。

最后打开浏览器访问 http://localhost:5173 即可

默认管理员账号：admin，默认密码：admin123（此账号由 init.sql 初始化生成，仅用于本地测试）。



\## 🤖 AI 协作声明

本项目深度使用了 Trae SOLO 与 DeepSeek 进行辅助开发。AI 主要承担了代码骨架的生成，开发者负责了业务逻辑约束（防作弊、事务）、环境部署排错与最终的业务流转验证。详细开发与排错过程见 AI\_COLLABORATION.md。

