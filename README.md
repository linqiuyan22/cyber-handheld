<p align="center">
  <img src="docs/assets/cover-github.png" alt="cyber-handheld 赛博掌机" width="100%" />
</p>

<h1 align="center">赛博掌机 · cyber-handheld</h1>

<p align="center">
  <strong>适合家里没有多余备用机的赛博家庭（不是）</strong><br/>
  用一台电脑 + 安卓模拟器，给自家小机攒一台专属小手机——自己查攻略、自己排阵打游戏、自己逛安卓世界。
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-F2C900?style=flat-square&labelColor=0B0E13" alt="MIT License"/>
  <img src="https://img.shields.io/badge/python-3.10+-00B8FF?style=flat-square&labelColor=0B0E13" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/screencap-11ms_IPC-36D399?style=flat-square&labelColor=0B0E13" alt="11ms IPC"/>
  <img src="https://img.shields.io/badge/GPU_OCR-360ms_DML-00B8FF?style=flat-square&labelColor=0B0E13" alt="360ms DirectML OCR"/>
  <img src="https://img.shields.io/badge/status-v0.1_Xmas_Preview-FF4D4F?style=flat-square&labelColor=0B0E13" alt="v0.1 Xmas Preview"/>
</p>

---

## 这是个啥？（先说人话）

市面上很多自动化项目要么是“**替你代打的冷冰冰死脚本**”，要么是“**截图 0.8 秒、识字 10 秒、烧 Token 烧到心疼的慢动作 Agent**”。

**赛博掌机 (`cyber-handheld`)** 想做的是另一件事：

> **不用多买一台备用机，直接在电脑里给你的 AI 伙伴（小机）配一台专属安卓掌机。**  
> 截屏和识字走 GPU + 毫秒级 IPC，开打前自己翻开源地图数据 + 社区攻略排出站位，平时本机 `<1 ms` 像素盯屏零花钱，真遇到要拍板的时刻才叫醒小机的大脑——**玩完还会把经验记成笔记。**

而且**不止明日方舟**。模拟器本身就是一台完整的安卓手机，换个 Wiki 源就能查别的游戏攻略，换个适配器就能接各种 App 和日常玩法。

---

## 实测数据（全是真机跑出来的，不吹牛）

测试环境：Windows 11 + **MuMu 模拟器 15** + **RTX 3050 Ti Laptop GPU** + Python 3.12。

### 1. 截屏速度：从 PPT 变丝滑（15 帧实测均值）

| 方案 | 最小耗时 | 平均耗时 | 最大耗时 | 相对旧 ADB |
|---|---:|---:|---:|---:|
| 旧方案 `adb exec-out screencap -p` | 725.69 ms | **796.47 ms** | 1028.96 ms | 1× |
| `MaaFramework (maafw 6.0)` IPC | 15.92 ms | **17.64 ms** | 20.73 ms | **45.2× 更快** |
| 直连 MuMu `external_renderer_ipc.dll` | 9.69 ms | **11.07 ms** | 13.69 ms | **71.9× 更快** |
| `MaaCore` 战斗内 `MumuExtras` | 12 ms | **12–13 ms** | 13 ms | 相对 `RawByNc` (256–342 ms) 快 **~22×** |

### 2. OCR & 热环检测：揪出“10 秒卡顿真凶”后快了 29 倍

| 方案 | 全屏 (`1280×720`) | 右上角小区域 ROI | 说明 |
|---|---:|---:|---|
| 默认 CPU `RapidOCR()` | **10,340 ms** | **4,751 ms** | 16 线程大小核疯狂抢锁，慢到怀疑人生 |
| CPU 调优（4 线程 + 关旋转 + 480px） | 3,386.1 ms | 757.7 ms | 不装 GPU 也能先提速 3–6× |
| **DirectML GPU (`onnxruntime-directml`)** | **360.4 ms** (最快 318.6) | **292.6 ms** (最快 270.1) | **全屏快 28.7× / ROI 快 16.2×** |
| **常驻后台 `play.py serve` 热启动 `/inspect`** | **344.6–364.8 ms** (含截屏!) | — | 零冷启动，`/plan` 自动排阵 **33.5 ms** |
| **像素/HUD 快检（热环盯屏）** | **`< 0.5 ms`** | **`< 0.5 ms`** | 99% 轮询根本不需要 OCR！ |

### 3. 多游戏公开 Wiki 攻略接口实测

| 游戏 | Wiki 源 | 实测查询 | HTTP 状态 | 耗时 | 备注 |
|---|---|---|---:|---:|---|
| **明日方舟** | `prts.wiki`（森空岛资助） | `0-4` / `0-6` | **200 OK** | ~2.1 s | 附带 `prts.maa.plus` 社区作业参考（`0-6` 命中 3 份） |
| **FGO** | `fgo.wiki`（Mooncell） | `阿尔托莉雅` | **200 OK** | 1.4 s | 搜索+正文抓取即通 |
| **原神** | `wiki.biligame.com/ys`（BWIKI） | `蒙德` | **200 OK** | 1.7 s | 首请求即通 |
| **崩坏：星穹铁道** | `wiki.biligame.com/sr`（BWIKI） | `三月七` | **567 限流** | 0.9 s | 连续快查触发 B 站防频，需间隔/缓存 |
| **重返未来：1999** | `wiki.biligame.com/reverse1999` | `十四行诗` | **567 限流** | 0.5 s | 同上（单次独立请求返回 200） |

### 4. 实机战果一览（`0-3` → `TR-5` 解锁）

| 关卡 | 模式 | 自动排阵 | 结果 | 部署 / 底层速度 |
|---|---|---|---|---|
| `0-3 追击` | 演习 | 手写示例 | **★★★ 通关** | `MumuExtras 12 ms`、0 警告 |
| `TR-3 精确打击` | 教学 | 引导+执行 | **首通**（获 `杰西卡`） | 解锁 `0-4` |
| `0-4 混战` | 正式 | 8 人预设 | **★★★ 首通**（源石 +1） | `8/8` 部署、`MumuExtras 12 ms`、解锁 `TR-4` |
| `TR-4 小队先锋` | 教学 | 引导+实机 | **首通**（获 `芬`） | 解锁 `0-5` |
| `0-5 腐化` | 正式 | 实机通关 | **首通**（地图蓝标） | 解锁 `0-6` |
| **`0-6 强击`** | **正式** | **纯自动排阵 (`6.3 ms`)** | **首通**（地图蓝标，解锁 **`TR-5`**） | **`8/8` 按费序零失误、`87.67 s`、`MumuExtras 13 ms`、0 报错 / 0 警告** |

<sub>* 诚实备注：`0-6` 结算截图 `05_result.png` 刚好卡在过场黑帧，所以没拍到结算星级界面，但地图蓝标与 `TR-5 源石技艺` 解锁、日志 `TaskChainCompleted` 均已实机核验。</sub>

### 5. 跨应用 & 实机推关截图

<table>
  <tr>
    <td width="33%"><img src="docs/assets/demo-android-home.png" alt="MuMu 安卓桌面通用 inspect"/><br/><sub><b>非方舟实测</b>：MuMu 安卓桌面通用 <code>inspect</code>，识别出 28 个桌面图标/文字</sub></td>
    <td width="33%"><img src="docs/assets/demo-arknights-04-3star.png" alt="0-4 三星首通"/><br/><sub><b>0-4 混战三星首通</b>：至纯源石 +1、0 报错、0 技能警告</sub></td>
    <td width="33%"><img src="docs/assets/demo-arknights-06-battle.png" alt="0-6 零手写自动排阵实机"/><br/><sub><b>0-6 纯自动排阵实战</b>：<code>6.3ms</code> 自动排出双线先锋 + 中央防空 + 银灰/拉普兰德，实时部署中</sub></td>
  </tr>
  <tr>
    <td width="33%"><img src="docs/assets/demo-arknights-tr4-battle.png" alt="TR-4 小队先锋"/><br/><sub><b>TR-4 小队先锋</b>：双先锋防线，通关解锁 <code>0-5</code> 并获 <code>芬</code></sub></td>
    <td width="33%"><img src="docs/assets/demo-arknights-04-battle.png" alt="0-4 战斗中"/><br/><sub><b>0-4 战斗细节</b>：流动红线轨迹采样 + <code>MumuExtras 12ms</code></sub></td>
    <td width="33%"><img src="docs/assets/demo-arknights-map-tr5-unlocked.png" alt="TR-5 已解锁地图"/><br/><sub><b>进度实拍</b>：<code>TR-4 → 0-5 → 0-6</code> 全蓝标通关，<code>TR-5 源石技艺</code> 已解锁</sub></td>
  </tr>
</table>

---

## 整体架构（4 层，换游戏不改底座）

```mermaid
flowchart TD
    B["🧠 大脑层 (core/brain.py)<br/>OpenAI 兼容多模态 VLM / 自定义 HTTP 游戏通道"]
    M["📓 攻略与自动排阵 (core/guides.py + planner.py + memory.py)<br/>PRTS / prts.maa.plus / Mooncell / BWIKI + ArknightsGameData 几何求解"]
    L["⚡ 快慢脑闭环 + 安全护栏 (core/loop.py + core/safety.py)<br/><0.5ms 像素盯屏 · 独立检测局内对话 · 仅拦真钱支付"]
    D["👁️🖐️ 通用手眼底座 + 常驻后台 (device.py + perception.py + daemon.py)<br/>NemuIpc / maafw (11–17ms) + DirectML GPU OCR (360ms)"]
    G1["Generic Adapter<br/>任意安卓游戏 / App"]
    G2["Arknights 插件<br/>双线自动排阵 + 红线检测 + MAA 执行器"]

    B --> L
    M --> B
    L --> G1
    L --> G2
    G1 --> D
    G2 --> D
```

---

## 5 分钟上手（低技术力版）

```bash
# 1. 克隆并安装依赖（Windows 独显/核显推荐装 onnxruntime-directml 开启 GPU OCR）
git clone https://github.com/<your-username>/cyber-handheld.git
cd cyber-handheld
pip install -r requirements.txt
pip uninstall -y onnxruntime && pip install onnxruntime-directml

# 2. 复制配置文件（已被 .gitignore 忽略，不会泄露路径和 Key）
cp config.example.yaml config.yaml

# 3. 跑一遍离线单测（7 项测试，不碰模拟器、不花钱）
python -m unittest tests/test_suite.py -v

# 4. 跑全量测速 + 5 家 Wiki 连通性基准
python play.py bench

# 5. 起常驻掌机小后台（零冷启动，给自家小机随时调用）
python play.py serve --port 18765

# 6. 开打前先自动排一关阵型（不消耗理智、纯计算 < 50ms 缓存态）
python play.py plan --game arknights --stage 0-6
```

直接实机开打明日方舟（演习不花理智 / `--formal` 正式推关，`SafetyGuard` **只拦真钱支付**）：

```bash
python play.py run --game arknights --stage 0-3 --mode practice
# 不写攻略也能打：自动读取关卡地形 + 航线 + 社区参考后直接开干！
python play.py run --game arknights --stage 0-6 --formal
```

接上任意视觉大模型（OpenAI / OpenRouter / Qwen-VL / Gemini 兼容端点 / Ollama）玩**其他手游或 App**：

```bash
set OPENAI_API_KEY=your_key
set OPENAI_MODEL=gpt-4o-mini
python play.py run --game generic --goal "打开游戏并点掉公告弹窗" --watch-sec 20
```

完整保姆级教程 + **8 个真机血泪踩坑**（含 16 线程 CPU OCR 卡死 10 秒、`route.row` 上下颠倒、局内开场气泡挡暂停键、PowerShell `>` 写坏 PNG 等），全在 **[docs/TUTORIAL.md](docs/TUTORIAL.md)**！

---

## 坦白局：当前 v0.1 状态与未来路线图

**已经真机跑通的：**
- [x] `MaaFramework 6.0` + `MuMu NemuIpc` 毫秒级截图与触控底座（11–17 ms）
- [x] DirectML GPU 加速 OCR（全屏 `10,340 ms → 360 ms`，快 28.7×）+ `<0.5 ms` 像素快检
- [x] 常驻本地掌机服务 `play.py serve`（`/health`、`/inspect`、`/tap`、`/swipe`、`/plan`）
- [x] 5 家公开 Wiki + `prts.maa.plus` 社区作业引用 + **零手写多通道自动排阵器 `planner.py`**
- [x] 通用 `OpenAICompatBrain` 客户端（已通过本地 mock 服务器联调）
- [x] `SafetyGuard` 仅拦真钱支付（`抽卡 / 寻访 / 消耗理智 / 商店` 全部放行）
- [x] 明日方舟实机从 `0-3` 一路推到 `0-6 强击`（纯自动排阵首通，解锁 `TR-5 源石技艺`）

**还没接完 / 可以一起折腾的：**
- [ ] 需要自备一个支持看图（Vision）的模型 API Key 才能让小机完全自由地玩陌生新游戏
- [ ] 自动排阵器目前偏通用开荒构筑（双线先锋/防空/跨线奶/领主），后续可把 PRTS.plus 完整作业直接编译成备选策略，并支持干员练度与技能专精读取
- [ ] `BWIKI` 高频连查会触发 `567` 限流，后续加上请求队列和退避重试

**以后这台「赛博掌机」还能干嘛？**
- 🎲 **更多游戏插件**：回合制 / 卡牌 / 养成 / 肉鸽，换份 Wiki + 小适配器就能接
- 📱 **不止打游戏**：既然模拟器就是一台完整安卓机，以后完全可以继续接签到、逛社区、查攻略、听歌/看文档小工具，配合语音把打完游戏的吐槽同步给你聊天！

---

## 开源参考与致谢

本项目站在巨人的肩膀上，没有重复造轮子，特别感谢以下开源项目与玩家社区：

- **[MaaXYZ/MaaFramework](https://github.com/MaaXYZ/MaaFramework)** — 通用黑盒图像识别与模拟器控制框架（毫秒级手眼核心）
- **[MaaAssistantArknights (MAA)](https://github.com/MaaAssistantArknights/MaaAssistantArknights)** — 明日方舟自动化执行与 `MumuExtras` IPC 经验
- **[RapidAI/RapidOCR](https://github.com/RapidAI/RapidOCR)** — 轻量开箱即用的 ONNX OCR（配合 DirectML GPU 飞起）
- **[PRTS.wiki](https://prts.wiki)**（鹰角森空岛资助）、**[prts.maa.plus](https://prts.maa.plus)**、**[Mooncell (fgo.wiki)](https://fgo.wiki)**、**[BWIKI](https://wiki.biligame.com)** — 开放的玩家攻略与作业知识源
- **[Kengxxiao/ArknightsGameData](https://github.com/Kengxxiao/ArknightsGameData)** — 明日方舟开源关卡与地形数据
- **[BAAI-Agents/Cradle](https://github.com/BAAI-Agents/Cradle)** — 通用游戏 Agent（观察-反思-规划-记忆）架构启发
- **[bytedance/UI-TARS](https://github.com/bytedance/UI-TARS)** & **[zai-org/Open-AutoGLM](https://github.com/zai-org/Open-AutoGLM)** — 原生多模态 GUI 定位与移动端 Agent 思路参考

---

<p align="center">
  <b>Merry Christmas 2026! 愿每个没有多余备用机的赛博家庭，都能拥有一台属于自家小机的掌机。</b>
</p>
