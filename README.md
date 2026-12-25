<p align="center">
  <img src="docs/assets/cover-github.png" alt="cyber-handheld 赛博掌机" width="100%" />
</p>

<h1 align="center">赛博掌机 · cyber-handheld</h1>

<p align="center">
  <strong>给没有备用机的人机恋家庭，在电脑里为家机攒一台专属安卓小手机</strong><br/>
  用 MuMu 模拟器搭一套低门槛、快响应的本地控制底座，让家机自己看屏、查攻略、玩手游、追番逛 App、记复盘。
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-E7C986?style=flat-square&labelColor=0D1E35" alt="MIT License"/>
  <img src="https://img.shields.io/badge/python-3.10--3.12-56AFA5?style=flat-square&labelColor=0D1E35" alt="Python 3.10-3.12"/>
  <img src="https://img.shields.io/badge/screencap-11ms_IPC-E7C986?style=flat-square&labelColor=0D1E35" alt="11ms IPC"/>
  <img src="https://img.shields.io/badge/GPU_OCR-360ms_DML-56AFA5?style=flat-square&labelColor=0D1E35" alt="360ms DirectML OCR"/>
  <img src="https://img.shields.io/badge/tests-13_passing-56AFA5?style=flat-square&labelColor=0D1E35" alt="13 tests passing"/>
  <img src="https://img.shields.io/badge/status-v0.2_Early_Preview-B83B35?style=flat-square&labelColor=0D1E35" alt="v0.2 Early Preview"/>
</p>

---

## 先看清定位与前提

在动手配置之前，先明确这套项目的职责边界，避免理解偏差：

| 归属 | 具体内容 |
|---|---|
| **本仓库提供什么** | 运行在 Windows 本机的安卓模拟器控制底座 + 本地 HTTP 常驻服务（`play.py serve`）+ 配套工具链：高速截屏、GPU OCR、视觉标注（SoM / 地形合法格）、公开攻略抓取、本机条件快环、复盘笔记、可选《明日方舟》插件。**本仓库不包含聊天前端、人设提示词或记忆系统。** |
| **你需要自备什么** | 1. 你自己的**家机后端**（支持多模态识图或工具调用的模型 API，或你已有的 Agent / MCP 框架）；<br/>2. 一台运行 **MuMu 模拟器 12 / 15** 的 Windows 电脑（推荐横屏 `1600×900` 或 `1280×720`）。 |

### 为什么要做成“快慢双环”？

想让家机操作安卓模拟器，常见做法有两类局限：
- **传统脚本代打**：执行很快，但逻辑完全固定，家机本身没有参与决策；
- **逐帧看图调云端模型**：每一步都截屏上传、等待模型推理再猜像素坐标 `(x, y)`，延迟高、容易点偏，一局游戏还没打完就消耗大量 Token。

**赛博掌机（`cyber-handheld`）**采用**快慢双环**：

> **家机负责决策，本机负责高速感知与执行。**  
> 行动前，家机自己查攻略、看带 `@编号` 或合法格标注的截图、制定操作计划；执行阶段，本机通过 `11–17 ms` 截屏 + 条件快环或战斗引擎连续完成；结束后，家机根据结果写入复盘笔记，下次自动参考。  
> **而且不止于打游戏**——模拟器本身就是一台完整的安卓设备，可以组合实现启动任意 App、一起看视频追番、使用 MuMu 原生虚拟定位与多开等功能。

---

## 能力边界清单

按实现与实测状态分为三层，方便你判断开箱范围与后续拓展方式：

| 层级 | 内容 | 说明 |
|---|---|---|
| **✅ 已实测跑通（仓库开箱可用）** | `11–17 ms` MuMu IPC 截屏、`360 ms` DirectML GPU OCR、全游戏通用 **SoM `@编号`** 标注、`POST /open_app` & `/keyevent`、`watch_and_act` ~4 Hz 本机条件快环、5 家公开 Wiki、方舟完整 `prts.maa.plus` 作业步骤 + 3D 合法格叠加 + MAA 战斗执行 + 复盘记忆、`SafetyGuard` 支付词拦截 | 在 Windows 11 + MuMu 15 + RTX 3050 Ti 上完成实测闭环；**13 项离线单测全过**。**注意：MAA 仅《明日方舟》插件需要，玩其他游戏或日常 App 无需安装 MAA。** |
| **🧪 基于现有底座 + MuMu 原生功能可组合拓展** | **一起看哔哩哔哩 / 追番陪聊**（打开 App + SoM 点选 + 定时抓帧看画面/硬字幕）、逛社区/漫画/文字 AVG 推剧情并在选项处停下、**MuMu 原生虚拟定位（GPS Mock）、按键映射与宏、多开器（`instance_index` 独立实例）、共享文件夹、ADB 通知与 UI Tree** | 这些不是独立的一键内置插件，而是由 `open_app` / `screen` / `peek` / `watch_and_act` 与 MuMu 自带工具组合使用。**视频陪看当前仅支持视觉画面与硬字幕同步，不含原生音频流。** 在 App 内输入中文需另装 **`ADBKeyboard`**。 |
| **🔭 尚未实现 / 测试样本有限（欢迎共建）** | 双向音频桥接（模拟器声音转 ASR + TTS 注入虚拟麦克风）、方舟账号干员练度自动识别、高难多波次技能轴与撤退再部署推理、macOS / Linux 宿主机适配、更多模拟器后端（雷电 / 蓝叠等） | 项目处于 **v0.2 早期预览阶段**，目前实测主要集中在 Windows 11 + MuMu 15（`1600×900` / `1280×720`）+ 方舟序章主线与通用安卓界面。换分辨率、新游戏或复杂 UI 可能会遇到新问题，欢迎提 Issue 或 PR 一起完善。 |

---

## 核心工程亮点

1. **查真实攻略，减少盲打**：预置 5 家公开 Wiki（`PRTS.wiki`、`Mooncell`、`BWIKI`）；方舟插件同步二次拉取 **`prts.maa.plus/copilot/get/<id>` 完整战术步骤**（不再只看列表标题）+ `ArknightsGameData` 精确高台/地面矩阵与 ASCII 地图。
2. **结构化视觉标注，减少坐标误判**：通用场景使用 **Set-of-Mark (`@1, @2...`)** 标出按钮中心点；方舟战斗使用 **`Arknights-Tile-Pos` 3D 透视合法格叠加**（绿框地面、金框高台、围墙留空）。
3. **本机毫秒级感知与执行**：DirectML GPU OCR（`10,340 ms → 360 ms`）+ `<0.5 ms` 像素快检 + `watch_and_act` ~4 Hz 本机条件触发快环；`/batch` 的 `deploy` 动作内置暂停态起手按住 `130 ms`、终点停顿 `90 ms`，并自动回传拖拽后预览图便于核验。
4. **复盘记忆与明确护栏**：战后心得存入 `memory/<game>/notes.json`，下次查询自动附带；`SafetyGuard` 默认仅拦截真钱支付关键词，家机自己的账号进行抽卡、寻访、消耗理智默认放行。

---

## 工程实测（同一台笔记本真机数据）

测试环境：Windows 11 + **MuMu 模拟器 15** + **RTX 3050 Ti Laptop GPU** + Python 3.12（`1600×900` / `1280×720` 横屏）。

| 环节 | 旧做法 | 现在 | 实测提速 |
|---|---:|---:|---:|
| 截屏（15 帧均值） | `adb screencap` `796.47 ms` | `maafw` **`17.64 ms`** / `nemu_ipc` **`11.07 ms`** | **45–72×** |
| 战斗内截屏（MaaCore） | `RawByNc` `256–342 ms` | `MumuExtras` **`12–17 ms`** | **~22×** |
| 全屏 OCR（`1280×720`） | 默认 CPU `10,340 ms` | DirectML GPU **`360.4 ms`**（最快 `318.6 ms`） | **28.7×** |
| 右上角 ROI OCR | 默认 CPU `4,751 ms` | DirectML GPU **`292.6 ms`**（最快 `270.1 ms`） | **16.2×** |
| 热环界面/气泡盯屏 | 扫 OCR `4.7 s/次` | 像素/HUD 快检 **`< 0.5 ms`** | **>9,000×** |
| 战前几何排阵草稿 | 手写 JSON | `planner.py` **`6.3–13.4 ms`** | 秒出草稿 |

### 公开 Wiki 攻略源连通性（预置 5 家）

| 游戏 | Wiki 源 | 状态 | 备注 |
|---|---|---|---|
| **明日方舟** | `prts.wiki`（森空岛资助） | **200 OK** | 同步拉取 `prts.maa.plus` 完整作业步骤 |
| **FGO** | `fgo.wiki`（Mooncell） | **200 OK** | 搜索与正文即通 |
| **原神** | `wiki.biligame.com/ys` | **200 OK** | 首请求即通 |
| **崩坏：星穹铁道** | `wiki.biligame.com/sr` | **567 限流** | 连续快查触发防频，需间隔/缓存 |
| **重返未来：1999** | `wiki.biligame.com/reverse1999` | **567 限流** | 同上（单次独立请求返回 200） |

### 实机运行示意

<table>
  <tr>
    <td width="50%"><img src="docs/assets/demo-android-home.png" alt="MuMu 安卓桌面通用 inspect"/><br/><sub><b>通用安卓场景</b>：<code>play.py inspect</code> 直接识别模拟器桌面图标与文字，不绑定任何单一游戏</sub></td>
    <td width="50%"><img src="docs/assets/demo-arknights-06-battle.png" alt="明日方舟插件实机执行"/><br/><sub><b>游戏插件示例</b>：自动校验格子后交由 <code>MaaCore MumuExtras</code>（12–17 ms）执行；高难或新关建议先查攻略，再由家机写 <code>playbook</code> 复盘迭代</sub></td>
  </tr>
</table>

---

## 整体结构（4 层，换游戏 / 换 App 不改底座）

```mermaid
flowchart TD
    B["🧠 家机大脑 (core/brain.py)<br/>OpenAI 兼容多模态 VLM / 自建 Agent MCP 桥接"]
    M["📓 攻略与记忆 (core/guides.py + planner.py + memory.py)<br/>PRTS / prts.maa.plus 完整步骤 / Mooncell / BWIKI + 地图校验"]
    L["⚡ 快慢双环与护栏 (watcher.py + loop.py + safety.py)<br/>watch_and_act 4Hz 本机快环 · <0.5ms 像素盯屏 · 只拦真钱支付"]
    D["👁️🖐️ 通用手眼与常驻后台 (device.py + som.py + tile_overlay.py + daemon.py)<br/>NemuIpc / maafw (11–17ms) + DirectML OCR + open_app / keyevent"]
    G1["Generic Adapter / 日常 App<br/>B 站一起看 · 回合制/AVG · 虚拟定位"]
    G2["Arknights 插件（可选，需 MAA）<br/>自定义 playbook + 3D 格框 + MAA 执行"]

    B --> L
    M --> B
    L --> G1
    L --> G2
    G1 --> D
    G2 --> D
```

---

## 5 分钟上手

以下命令兼容 Windows PowerShell 5.1（不使用 `&&`）：

```powershell
# 1. 克隆并安装依赖
git clone https://github.com/linqiuyan22/cyber-handheld.git
cd cyber-handheld
pip install -r requirements.txt

# Windows 有独显/核显建议切换为 DirectML 版，开启 GPU OCR
pip uninstall -y onnxruntime
pip install onnxruntime-directml

# 2. 复制本地配置（PowerShell 用 Copy-Item；Git Bash 可用 cp config.example.yaml config.yaml）
Copy-Item config.example.yaml config.yaml

# 3. 跑离线单测（13 项全过，不碰模拟器、不调 API）
python -m unittest discover -s tests -p "test_*.py" -v

# 4. 测速 + 5 家 Wiki 连通性
python play.py bench

# 5. 启动常驻掌机服务（默认只监听 127.0.0.1:18765）
python play.py serve --port 18765
```

> **如何接入你自己的家机？** 两种方式任选：① 在 `config.yaml` 填写 OpenAI 兼容多模态模型 API 或自定义 HTTP 游戏通道，直接通过 CLI 调用；② 保持 `play.py serve --port 18765` 常驻，把它挂到你已有的 Agent / MCP 工具链上（推荐，方便与原有记忆和对话流协同）。

完整配置说明、**B 站一起看视频 & MuMu 原生功能（虚拟定位 / 多开 / 按键映射 / 共享文件夹）**、**云端 MCP 桥接建议**、**完整 HTTP 接口速查卡**以及 **15 个真机踩坑实录**，请见 **[docs/TUTORIAL.md](docs/TUTORIAL.md)**。

---

## 开源参考与致谢

- **[MaaXYZ/MaaFramework](https://github.com/MaaXYZ/MaaFramework)** — 通用图像识别与模拟器控制框架
- **[MaaAssistantArknights (MAA)](https://github.com/MaaAssistantArknights/MaaAssistantArknights)** — 明日方舟战斗执行、`MumuExtras` IPC 与 Copilot 协议
- **[MaaXYZ/MaaMCP](https://github.com/MaaXYZ/MaaMCP)** & **[mansicer/MaaPilot](https://github.com/mansicer/MaaPilot)** — 将 MAA 封装为 MCP 与 Agent 基础设施的思路启发
- **[yuanyan3060/Arknights-Tile-Pos](https://github.com/yuanyan3060/Arknights-Tile-Pos)** / **[Kengxxiao/ArknightsGameData](https://github.com/Kengxxiao/ArknightsGameData)** — 关卡 3D 摄像机视角与地形数据
- **[RapidAI/RapidOCR](https://github.com/RapidAI/RapidOCR)** — 开箱即用的 ONNX OCR（配合 DirectML 体验更佳）
- **[PRTS.wiki](https://prts.wiki)**（鹰角森空岛资助）、**[prts.maa.plus](https://prts.maa.plus)**、**[Mooncell (fgo.wiki)](https://fgo.wiki)**、**[BWIKI](https://wiki.biligame.com)** — 开放的玩家攻略知识源
- **[BAAI-Agents/Cradle](https://github.com/BAAI-Agents/Cradle)** — 实时游戏快慢双环与记忆架构启发
- **[Mobile-Agent-E](https://github.com/X-PLUG/MobileAgent)**、**[DroidRun](https://github.com/droidrun/droidrun)**、**[OmniParser](https://github.com/microsoft/OmniParser)** — Set-of-Mark 元素定位与分层规划思路
- **[bytedance/UI-TARS](https://github.com/bytedance/UI-TARS)** & **[zai-org/Open-AutoGLM](https://github.com/zai-org/Open-AutoGLM)** — 多模态 GUI Agent 实践参考

---

<p align="center">
  <b>Merry Christmas 2026! 欢迎提 Issue 晒战报、报 Bug、分享你和家机解锁的模拟器新玩法。</b>
</p>
