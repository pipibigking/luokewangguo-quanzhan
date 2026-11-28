# 🎉 洛克王国异色精灵展示平台 (yise_Window)

一个基于 **Vue 3 + TypeScript + FastAPI + SQLite** 的全栈洛克王国异色精灵展示与管理平台，支持前台展示与后台管理功能。

---

## 📸 功能特性

### 🖥️ 前台用户端
- 🎨 美观的精灵卡片网格展示（246 只异色精灵，含首领化形态）
- 🏷️ 按分组、赛季（S1~S5）、类型（普通 / 传说 / 战令 / 奇遇 / 活动）、属性多维筛选，条件可叠加
- 🔍 关键词搜索精灵名称
- 📊 排序：默认顺序 / 种族值（总和、生命、物攻、魔攻、物防、魔防、速度）/ 星光值 / 洛克贝，均由高到低
- 📋 精灵详情弹窗：1024×1024 高清异色立绘、种族值条形图、特性、身高体重、蛋组、异色蛋、星光值与洛克贝收益
- 📌 顶部滚动公告栏
- 🎭 分组颜色自定义展示
- 💬 留言板功能（支持角色头像选择）
- ✨ 动态粒子背景与雪花特效
- 🎱 可拖动的棱镜球交互

### 🔧 后台管理端
- ✨ 精灵增删改查（支持拖拽排序）
- 📤/📥 一键批量上架/下架精灵
- 📝 精灵描述与技能编辑
- 🏷️ 分组颜色管理
- 📢 系统公告管理
- 💬 留言管理（查看、标记已读、删除）
- 👤 管理员账号管理（增删改）
- 🔐 管理员登录验证与路由守卫
- 📷 图片上传功能
- 📈 审计日志记录
- 🎨 各管理页面独立主题背景图
- 🏷️ 精灵可维护图鉴编号、登场赛季、精灵类型（普通 / 传说 / 战令 / 奇遇 / 活动）

---

## 🚀 部署（腾讯云 CloudBase 云托管）

项目已内置容器化部署能力，前后端同一个镜像、同一个域名，登录与后台管理均可正常使用。

```bash
# 1. 环境变量（云托管「服务配置」中填写）
# CloudBase PostgreSQL
DATABASE_URL=postgresql+psycopg2://<用户名>:<密码>@<地址>:5432/<库名>
# 或云 MySQL
# DATABASE_URL=mysql+pymysql://<用户名>:<密码>@<地址>:3306/<库名>?charset=utf8mb4
PORT=80
```

- `Dockerfile`：Node 20 构建前端 → Python 3.12 运行 FastAPI，产物同时包含 `images/` 静态资源
- `backend/bootstrap.py`：容器启动时自动建表、补齐缺失字段，并在表为空时从 `backend/seed/seed.json` 导入 246 只精灵与站点配置（幂等，可重复启动）
- 未设置 `DATABASE_URL` 时自动回退到本地 SQLite，因此本地开发无需任何改动
- 上传的图片写入容器内 `images/uploads`，容器重建会丢失；正式使用建议后续接入对象存储

---

## 🌐 在线预览

公开访问地址：<https://37mjribi0p9pnyiaa46.traesite.cn>
（只读展示版本，数据来自本地 SQLite 快照，登录与后台管理需本地运行）

## 📚 数据来源

精灵异色形态、立绘原图、种族值、特性、异色蛋等资料同步自 **洛克王国 BWIKI**：
- 异色记录本：<https://wiki.biligame.com/nrc/异色记录本>
- 精灵图鉴：<https://wiki.biligame.com/nrc/精灵图鉴>

每个赛季的构成为 8 只普通精灵 + 1 只传说精灵 + 2 只战令精灵 + 8 只奇遇精灵（未推出传说异色的赛季为 8 + 2 + 8），系统按此规则自动归类。

---

## 🛠️ 技术栈

| 层级 | 技术 | 版本 |
|---|---|---|
| **前端框架** | Vue 3 | 3.3.13 |
| **语言** | TypeScript | 5.3.3 |
| **构建工具** | Vite | 5.4.21 |
| **CSS 框架** | Tailwind CSS | 3.4.1 |
| **路由** | Vue Router | 4.6.4 |
| **HTTP 客户端** | Axios | 1.6.2 |
| **动画库** | Anime.js | 3.2.2 |
| **后端框架** | FastAPI | 0.104.1 |
| **数据库** | SQLite + SQLAlchemy | 2.0.31 |
| **JWT** | python-jose | 3.3.0 |

---

## 📂 项目结构

```
yise_Window/
├── backend/                  # 后端目录
│   ├── main.py               # FastAPI 主服务入口
│   ├── database_setup.py     # 数据库迁移脚本
│   ├── requirements.txt      # Python 依赖列表
│   └── system_data.db        # SQLite 数据库文件
├── frontend/                 # 前端目录
│   ├── src/
│   │   ├── api/              # API 请求封装
│   │   ├── components/       # Vue 组件
│   │   ├── pages/            # 页面组件
│   │   ├── router/           # Vue Router 配置
│   │   ├── types/            # TypeScript 类型定义
│   │   └── utils/            # 工具函数
│   ├── index.html            # HTML 入口
│   ├── package.json          # Node 依赖配置
│   ├── vite.config.ts        # Vite 构建配置
│   ├── tailwind.config.js    # Tailwind CSS 配置
│   └── tsconfig.json         # TypeScript 配置
├── images/                   # 静态图片资源
│   ├── attribute/            # 属性图标
│   ├── avatar/               # 留言板角色头像
│   ├── balls/                # 捕捉球图标
│   ├── bg/                   # 背景图片
│   ├── pets/                 # 精灵图片
│   ├── petking/              # 精灵王图片
│   └── uploads/              # 上传图片存放
├── md/                       # 项目文档
├── start.bat                # Windows 一键启动脚本
├── deploy.bat               # Windows 一键部署脚本
├── deploy.sh                # Linux 一键部署脚本
└── README.md                 # 项目说明
```

---

## 🚀 快速开始

### 前置条件
- Python 3.8+
- Node.js 16+ (推荐 LTS 版本)
- npm 或 pnpm

### 方式一：一键启动（推荐）

#### Windows 系统
```bash
# 双击运行 start.bat
```

#### Linux 系统
```bash
# 一键部署
bash deploy.sh
```

### 方式二：手动启动

#### 1. 安装后端依赖

```bash
cd backend
pip install -r requirements.txt
```

#### 2. 启动后端服务

```bash
cd backend
python main.py
```

后端服务将运行在 **`http://localhost:8004`**

#### 3. 安装前端依赖

```bash
cd frontend
npm install --legacy-peer-deps
```

#### 4. 启动前端开发服务器

```bash
cd frontend
npm run dev
```

前端将运行在 **`http://localhost:5173`**

#### 5. 默认管理员账号

| 用户名 | 密码 |
|---|---|
| `admin` | `admin123` |

后台管理入口：**`http://localhost:8004/#/login`**

---

## 📝 接口文档

后端启动后，访问 **`http://localhost:8004/docs`** 查看 Swagger API 文档。

### 主要 API 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/pets` | 获取精灵列表（支持筛选、排序） |
| `GET` | `/api/pets/{id}` | 获取单个精灵详情 |
| `POST` | `/api/pets` | 新增精灵 |
| `PUT` | `/api/pets/{id}` | 更新精灵信息 |
| `DELETE` | `/api/pets/{id}` | 删除精灵 |
| `PATCH` | `/api/pets/{id}/toggle-active` | 单个精灵上下架 |
| `PATCH` | `/api/pets/batch-activate` | 一键上架所有精灵 |
| `PATCH` | `/api/pets/batch-deactivate` | 一键下架所有精灵 |
| `PUT` | `/api/pets/sort-order` | 批量更新精灵排序 |
| `GET` | `/api/groups` | 获取所有分组 |
| `GET` | `/api/group-colors` | 获取分组颜色配置 |
| `PUT` | `/api/group-colors/{group}` | 更新分组颜色 |
| `PUT` | `/api/groups/{group}` | 重命名分组 |
| `GET` | `/api/announcement` | 获取公告内容 |
| `PUT` | `/api/announcement` | 更新公告内容 |
| `GET` | `/api/messages` | 获取留言列表 |
| `POST` | `/api/messages` | 创建留言 |
| `PUT` | `/api/messages/{id}/read` | 标记留言已读 |
| `PUT` | `/api/messages/read-all` | 标记全部已读 |
| `DELETE` | `/api/messages/{id}` | 删除留言 |
| `GET` | `/api/message-avatars` | 获取头像列表 |
| `POST` | `/api/message-avatars/upload` | 上传头像 |
| `DELETE` | `/api/message-avatars/{id}` | 删除头像 |
| `POST` | `/api/admin/login` | 管理员登录 |
| `GET` | `/api/admin/accounts` | 获取管理员列表 |
| `POST` | `/api/admin/accounts` | 创建管理员账号 |
| `PUT` | `/api/admin/accounts/{username}` | 修改密码 |
| `DELETE` | `/api/admin/accounts/{username}` | 删除账号 |
| `POST` | `/api/upload` | 上传精灵图片 |
| `GET` | `/api/audit-logs` | 获取审计日志 |
| `GET` | `/api/price-history/{id}` | 获取价格历史 |
| `GET` | `/api/ip-blocks` | 获取 IP 黑名单 |
| `POST` | `/api/ip-blocks` | 新增 IP 黑名单 |
| `DELETE` | `/api/ip-blocks/{id}` | 删除 IP 黑名单 |
| `GET` | `/api/site-config` | 获取站点配置 |
| `PUT` | `/api/site-config` | 更新站点配置 |

---

## 🎨 开发说明

### 前端代理配置
在 `vite.config.ts` 中配置了以下代理：
- `/api` → `http://localhost:8004`
- `/images` → `http://localhost:8004`
- `/icons` → `http://localhost:8004`

### 后端自动迁移
`main.py` 启动时会自动执行 `auto_migrate()` 函数，检测并创建缺失的表和列，无需手动执行迁移脚本。

### 默认数据初始化
首次启动后端时，会自动创建默认管理员账号（admin / admin123）和初始公告内容。

---

## 🎨 后台主题背景

各管理页面配有独立的洛克王国主题背景图：

| 管理页面 | 背景主题 |
|---|---|
| 精灵管理 | 阿布星星蓝色 |
| 草稿箱 | 菊花梨五角星黄色 |
| 留言管理 | 抹茶布丁绿色爱心 |
| 公告管理 | 独角兽音符粉色 |
| 账号管理 | 小狮鹫蓝色云朵 |

---

## 📦 构建部署

### 一键部署

#### Windows 系统
```bash
# 双击运行 deploy.bat
```

#### Linux 系统
```bash
# 一键部署
bash deploy.sh
```

### 手动部署

#### 1. 前端生产构建

```bash
cd frontend
npm install --legacy-peer-deps
npm run build
```

构建产物位于 `frontend/dist/` 目录。

#### 2. 后端部署

后端启动后会自动托管前端静态文件，访问 `http://your-server:8004` 即可使用完整应用。

### 部署到阿里云 ECS

#### 基本部署
1. 上传项目到服务器
2. 运行 `bash deploy.sh`
3. 开放 8004 端口
4. 访问 `http://your-ip:8004`

#### HTTPS 部署
1. 解析域名到服务器 IP
2. 安装 Nginx 和 certbot
3. 申请免费 SSL 证书
4. 配置 Nginx 反向代理

详细部署教程请查看 [md/更新部署教程.md](md/更新部署教程.md)

### 部署建议
- **前端**：FastAPI 自动托管（推荐）或 Nginx 静态托管
- **后端**：部署到阿里云 ECS、腾讯云等
- **数据库**：使用 SQLite（本项目）或迁移到 MySQL/PostgreSQL

---

## 📚 项目文档

更多详细文档请查看 `md/` 目录：

- [PRD.md](md/PRD.md) - 产品需求文档
- [项目架构文档.md](md/项目架构文档.md) - 系统架构设计
- [数据库指南.md](md/数据库指南.md) - 数据库设计说明
- [更新部署教程.md](md/更新部署教程.md) - 详细部署指南
- [面试回答.md](md/面试回答.md) - 面试技巧与问题解答
- [项目深度面试回答.md](md/项目深度面试回答.md) - 深度面试准备

---

## 📄 License

MIT License

---

## 📮 作者

pipibigking

---

*最后更新：2026-06-05*
