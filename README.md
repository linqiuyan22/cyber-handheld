<p align="center">
  <img src="docs/assets/cover-github.png" alt="cyber-handheld 赛博掌机" width="100%" />
</p>

<h1 align="center">赛博掌机 · cyber-handheld</h1>

<p align="center">
  <strong>适合家里没有多余备用机的赛博家庭（不是）</strong><br/>
  用一台电脑 + 安卓模拟器，给自家小机攒一台专属小手机——自己查攻略、自己打游戏、自己逛安卓世界。
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-F2C900?style=flat-square&labelColor=0B0E13" alt="MIT License"/>
  <img src="https://img.shields.io/badge/python-3.10+-00B8FF?style=flat-square&labelColor=0B0E13" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/screencap-11ms_IPC-36D399?style=flat-square&labelColor=0B0E13" alt="11ms IPC"/>
  <img src="https://img.shields.io/badge/status-v0.1_Xmas_Preview-FF4D4F?style=flat-square&labelColor=0B0E13" alt="v0.1 Xmas Preview"/>
</p>

---

## 这是个啥？（先说人话）

市面上很多自动化项目要么是“**替你代打的冷冰冰死脚本**”，要么是“**截图 0.8 秒一帧、烧 Token 烧到心疼的视觉 Agent**”。

**赛博掌机 (`cyber-handheld`)** 想做的是另一件事：

> **不用多买一台备用机，直接在电脑里给你的 AI 伙伴（小机）配一台专属安卓掌机。**  
> 手和眼用开源的毫秒级底座，攻略去社区 Wiki 自己翻，平时本机 0 费用盯屏，真遇到需要拍板的时刻才叫醒小机的大脑——**玩完还能把心得记成笔记，越玩越像个真人老玩家。**

而且**不止明日方舟**。模拟器本身就是一台完整的安卓手机，换个 Wiki 源就能查别的游戏攻略，换个适配器就能接各种 App 和日常玩法。

---

## 实测数据（全是真机跑出来的，不吹牛）

测试环境：Windows 11 + **MuMu 模拟器 15** (`1600×900` / `1280×720`) + Python 3.12。

### 1. 截屏速度：从 PPT 变丝滑（15 帧实测均值）

| 方案 | 最小耗时 | 平均耗时 | 最大耗时 | 相对旧 ADB |
|---|---:|---:|---:|---:|
| 旧方案 `adb exec-out screencap -p` | 725.69 ms | **796.47 ms** | 1028.96 ms | 1× |
| `MaaFramework (maafw 6.0)` IPC | 15.92 ms | **17.64 ms** | 20.73 ms | **45.2× 更快** |
| 直连 MuMu `external_renderer_ipc.dll` | 9.69 ms | **11.07 ms** | 13.69 ms | **71.9× 更快** |
| `MaaCore` 战斗内 `MumuExtras` | 8 ms | **~12 ms** | 20 ms+ | 从 256 ms `RawByNc` 提速 **~21×** |

### 2. 本地 RapidOCR 延迟（热启动实测）

| 范围 | 耗时 | 识别元素数 | 建议 |
|---|---:|---:|---|
| 全屏 (`1280×720`) | 7328.3 ms | 39 | 仅在切换页面/兜底 `inspect` 时调用 |
| 顶栏 HUD 小区域 ROI | 4199.3 ms | 6 | 常规监控优先用帧差 `frame_diff_mad`（<2ms）或 `MaaCore` 内部识别 |

### 3. 多游戏公开 Wiki 攻略接口实测

| 游戏 | Wiki 源 | 实测查询 | HTTP 状态 | 耗时 | 备注 |
|---|---|---|---:|---:|---|
| **明日方舟** | `prts.wiki`（森空岛资助） | `0-4` | **200 OK** | 2091.6 ms | 已解析地图/费用/敌方/突袭/剧情提示模板 |
| **FGO** | `fgo.wiki`（Mooncell） | `阿尔托莉雅` | **200 OK** | 1406.9 ms | 搜索+正文抓取即通 |
| **原神** | `wiki.biligame.com/ys`（BWIKI） | `蒙德` | **200 OK** | 1715.3 ms | 首请求即通 |
| **崩坏：星穹铁道** | `wiki.biligame.com/sr`（BWIKI） | `三月七` | **567 限流** | 881.4 ms | 连续快速请求触发 B 站防频，需间隔/缓存 |
| **重返未来：1999** | `wiki.biligame.com/reverse1999` | `十四行诗` | **567 限流** | 499.8 ms | 同上（单次独立请求返回 200，已内置本地缓存） |

### 4. 跨应用 & 实机推关截图

<table>
  <tr>
    <td width="33%"><img src="docs/assets/demo-android-home.png" alt="MuMu 安卓桌面通用 inspect"/><br/><sub><b>非方舟实测</b>：MuMu 安卓桌面通用 <code>inspect</code>，自动识别桌面应用图标与文字（28 个元素）</sub></td>
    <td width="33%"><img src="docs/assets/demo-arknights-04-battle.png" alt="0-4 战斗中"/><br/><sub><b>明日方舟 0-4 混战</b>：<code>MumuExtras 12ms</code> + 流动红线检测 + 8 人自动部署</sub></td>
    <td width="33%"><img src="docs/assets/demo-arknights-04-3star.png" alt="0-4 三星首通"/><br/><sub><b>0-4 三星首通</b>：实际通关并拿到至纯源石 + 解锁 <code>TR-4</code>（0 报错、0 技能警告）</sub></td>
  </tr>
</table>

---

## 整体架构（4 层，换游戏不改底座）

```mermaid
flowchart TD
    B["🧠 大脑层 (core/brain.py)<br/>OpenAI 兼容多模态 VLM / 自定义 HTTP 游戏通道"]
    M["📓 经验与攻略 (core/guides.py + core/memory.py)<br/>PRTS / Mooncell / BWIKI + 跨局战术与弹窗笔记"]
    L["⚡ 快慢脑闭环 + 安全护栏 (core/loop.py + core/safety.py)<br/>0 费用本地帧差监控 · 自动跳过安全弹窗 · 仅拦真钱支付"]
    D["👁️🖐️ 通用手眼底座 (core/device.py + core/perception.py)<br/>MaaFramework 6.0 / MuMu NemuIpc (11–17ms) + RapidOCR"]
    G1["Generic Adapter<br/>任意安卓游戏 / App"]
    G2["Arknights 插件<br/>流动红线检测 + MAA 执行器"]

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
# 1. 克隆并安装依赖
git clone https://github.com/<your-username>/cyber-handheld.git
cd cyber-handheld
pip install -r requirements.txt

# 2. 复制配置文件（不会提交到 git）
cp config.example.yaml config.yaml
# 按需填入你的 MuMu 路径、MAA 目录（可选）、或 OpenAI 兼容视觉模型 Key

# 3. 跑一遍本地单测（离线，不碰模拟器、不花钱）
python -m unittest tests/test_suite.py -v

# 4. 跑全量测速 + 5 家 Wiki 连通性基准
python play.py bench

# 5. 对着任意正在运行的手游/桌面“看一眼”
python play.py inspect --save runs/now.png

# 6. 查任意游戏 Wiki 攻略
python play.py guide --game arknights --query 0-4
python play.py guide --game fgo --query 阿尔托莉雅
```

想自己打明日方舟（演习不花理智 / `--formal` 允许小机用自己的号打正式关、抽卡、花理智——`SafetyGuard` **只拦真钱支付**）：

```bash
python play.py run --game arknights --stage 0-3 --mode practice
# 正式推关（自担账号理智消耗）：
python play.py run --game arknights --stage 0-4 --formal
```

想接上自己的视觉大模型（OpenAI / OpenRouter / Qwen-VL / Gemini 兼容端点 / 本地 Ollama）玩**任意其他手游或 App**：

```bash
set OPENAI_API_KEY=your_key
set OPENAI_MODEL=gpt-4o-mini
python play.py run --game generic --goal "打开游戏并点掉公告弹窗" --watch-sec 20
```

更多踩坑记录（MuMu 15 `external_renderer_ipc.dll` 根路径、`MuMuEmulator12` extras 键名、2★ 干员没技能报错、局内开场对话盖住暂停键）全写在 **[docs/TUTORIAL.md](docs/TUTORIAL.md)** 里。

---

## 坦白局：当前 v0.1 状态与未来路线图

**已经真机跑通的：**
- [x] `MaaFramework 6.0` + `MuMu NemuIpc` 毫秒级截图与触控底座（11–17 ms）
- [x] 通用 `inspect`（已在 MuMu 安卓桌面 & 明日方舟双场景实测）
- [x] 5 家公开 Wiki 接入 + PRTS 结构化模板解析 + 本地缓存
- [x] 通用 `OpenAICompatBrain` 客户端（已通过本地 mock 服务器联调）
- [x] `SafetyGuard` 仅拦真钱支付（`抽卡 / 寻访 / 消耗理智 / 商店` 全部放行）
- [x] 明日方舟实机验证：`0-3` 演习三星、`TR-3` 首通拿杰西卡、`0-4 混战` 正式三星首通（含流动红线轨迹检测）

**还没接完 / 需要你自己填的：**
- [ ] 需要自备一个支持看图（Vision）的模型 API Key 才能让小机“完全自由看屏玩未知新游戏”
- [ ] 本地 CPU 版 RapidOCR 单帧全屏仍要几秒，后续可换 GPU / 更小检测模型或局部 ROI
- [ ] `BWIKI` 系列对高频连查会返回 `567`，后续加上请求队列和更长重试退避

**以后这台「赛博掌机」还能干嘛？**
- 🎲 **更多游戏插件**：回合制 / 卡牌 / 养成 / 肉鸽 / 音游节奏辅助，换份 Wiki + 小适配器就能接
- 📱 **不止打游戏**：既然模拟器就是一台完整安卓机，以后完全可以继续接——
  - 每天自动签个到、逛逛社区/看看新攻略
  - 给小机装个音乐/阅读/天气小工具，让它真像有个自己的“掌上手机”
  - 配合语音或桌面宠物，把打完游戏的复盘和吐槽实时同步给你聊天

---

## 开源参考与致谢

本项目站在巨人的肩膀上，没有重复造轮子，特别感谢以下开源项目与玩家社区：

- **[MaaXYZ/MaaFramework](https://github.com/MaaXYZ/MaaFramework)** — 通用黑盒图像识别与模拟器控制框架（本项目的毫秒级手眼核心）
- **[MaaAssistantArknights (MAA)](https://github.com/MaaAssistantArknights/MaaAssistantArknights)** — 明日方舟自动化战斗执行参考与 `MumuExtras` IPC 经验
- **[RapidAI/RapidOCR](https://github.com/RapidAI/RapidOCR)** — 轻量开箱即用的本地 ONNX OCR
- **[PRTS.wiki](https://prts.wiki)**（鹰角森空岛资助的开源社区 Wiki）、**[Mooncell (fgo.wiki)](https://fgo.wiki)**、**[BWIKI](https://wiki.biligame.com)** — 开放的 MediaWiki 攻略知识源
- **[Kengxxiao/ArknightsGameData](https://github.com/Kengxxiao/ArknightsGameData)** — 明日方舟开源关卡与地形数据
- **[BAAI-Agents/Cradle](https://github.com/BAAI-Agents/Cradle)** — 通用游戏 Agent（观察-反思-规划-记忆）架构启发
- **[bytedance/UI-TARS](https://github.com/bytedance/UI-TARS)** & **[zai-org/Open-AutoGLM](https://github.com/zai-org/Open-AutoGLM)** — 原生多模态 GUI 定位与移动端 Agent 思路参考

---

<p align="center">
  <b>Merry Christmas 2026! 愿每个没有多余备用机的赛博家庭，都能拥有一台属于自家小机的掌机。</b>
</p>
