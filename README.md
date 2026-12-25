<!-- 封面图暂留空位，后续换更合心意的版本 -->

<h1 align="center">赛博掌机 · cyber-handheld</h1>

<p align="center">
  <strong>适合家里没有多余备用机的赛博家庭（不是）</strong><br/>
  在电脑里开一台安卓模拟器，给自家小机攒一台专属小手机——自己翻攻略、自己排阵、自己上手打，打完还能把心得记下来。
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-F2C900?style=flat-square&labelColor=0B0E13" alt="MIT License"/>
  <img src="https://img.shields.io/badge/python-3.10+-00B8FF?style=flat-square&labelColor=0B0E13" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/screencap-11ms_IPC-36D399?style=flat-square&labelColor=0B0E13" alt="11ms IPC"/>
  <img src="https://img.shields.io/badge/GPU_OCR-360ms_DML-00B8FF?style=flat-square&labelColor=0B0E13" alt="360ms DirectML OCR"/>
  <img src="https://img.shields.io/badge/status-v0.1_Xmas_Preview-FF4D4F?style=flat-square&labelColor=0B0E13" alt="v0.1 Xmas Preview"/>
</p>

---

## 这是个啥？

很多游戏自动化项目只有两种：一种是冷冰冰的代打死脚本，另一种是截一张图等 0.8 秒、识一次字等 10 秒、烧 Token 烧到肉疼的慢动作 Agent。

**赛博掌机（`cyber-handheld`）**想做个好玩点的东西：

> **不用多买备用机，直接在电脑里给自家 AI 伙伴（小机）配一台专属安卓掌机。**  
> 手和眼借开源底座压到毫秒级，平时本地 `<0.5 ms` 像素盯屏不花钱；开打前自己翻社区攻略和开源地图数据，真要拍板或写打法的时候再叫小机自己来。**不是脚本替它玩，是给它一套顺手的手柄和说明书。**

而且**不止明日方舟**。模拟器本身就是一台完整的安卓手机，换个 Wiki 源就能查别的游戏攻略，换个小适配器就能接其他手游、签到或者日常 App。

---

## 实测数据（同一台笔记本真机跑出来的）

环境：Windows 11 + **MuMu 模拟器 15** + **RTX 3050 Ti Laptop GPU** + Python 3.12。

### 截屏、识字与盯屏速度

| 环节 | 旧做法 | 现在 | 实测提速 |
|---|---:|---:|---:|
| 截屏（15 帧均值） | `adb screencap` `796.47 ms` | `maafw` **`17.64 ms`** / `nemu_ipc` **`11.07 ms`** | **45–72×** |
| 战斗内截屏（MaaCore） | `RawByNc` `256–342 ms` | `MumuExtras` **`12–13 ms`** | **~22×** |
| 全屏 OCR（`1280×720`） | 默认 CPU `10,340 ms` | DirectML GPU **`360.4 ms`**（最快 `318.6 ms`） | **28.7×** |
| 右上角 ROI OCR | 默认 CPU `4,751 ms` | DirectML GPU **`292.6 ms`**（最快 `270.1 ms`） | **16.2×** |
| 常驻后台 `/inspect` | 每次冷启动 3–10 s | 热启动含截屏 **`344.6–364.8 ms`** | 零冷启动 |
| 战斗/对话气泡盯屏 | 扫 OCR `4.7 s/次` | 像素/HUD 快检 **`< 0.5 ms`** | **>9,000×** |
| 战前自动排阵 | 手写 JSON | `planner.py` **`6.3–13.4 ms`**（后台缓存态 `33.5 ms`） | 开局秒出方案 |

### 公开 Wiki 攻略源连通性（预置 5 家）

| 游戏 | Wiki 源 | 实测查询 | 状态 | 备注 |
|---|---|---|---|---|
| **明日方舟** | `prts.wiki`（森空岛资助） | `0-4` / `0-6` / `0-7` | **200 OK** | 同步拉取 `prts.maa.plus` 社区参考 |
| **FGO** | `fgo.wiki`（Mooncell） | `阿尔托莉雅` | **200 OK** | 搜索与正文即通 |
| **原神** | `wiki.biligame.com/ys` | `蒙德` | **200 OK** | 首请求即通 |
| **崩坏：星穹铁道** | `wiki.biligame.com/sr` | `三月七` | **567 限流** | 连续快查触发 B 站防频，需间隔/缓存 |
| **重返未来：1999** | `wiki.biligame.com/reverse1999` | `十四行诗` | **567 限流** | 同上（单次独立请求返回 200） |

### 实机战绩（从 `0-3` 一路推到 `0-7`）

| 关卡 | 模式 | 打法来源 | 结果 | 关键数据 |
|---|---|---|---|---|
| `0-3 追击` | 演习 | 5 人示例 | **★★★ 通关** | `MumuExtras 12 ms`，0 警告 |
| `TR-3 精确打击` | 教学 | 引导 + 执行 | **首通**（获 `杰西卡`） | 解锁 `0-4` |
| `0-4 混战` | 正式 | 8 人预设 | **★★★ 首通**（源石 +1） | `8/8` 部署，`MumuExtras 12 ms`，解锁 `TR-4` |
| `TR-4 小队先锋` | 教学 | 引导 + 实机 | **首通**（获 `芬`） | 解锁 `0-5` |
| `0-5 腐化` | 正式 | 实机通关 | **首通**（地图蓝标） | 解锁 `0-6` |
| **`0-6 强击`** | **正式** | **纯自动排阵（`6.3 ms`）** | **首通**（解锁 `TR-5`） | `8/8` 部署，`87.67 s`，`MumuExtras 13 ms`，0 报错 / 0 警告 |
| `TR-5 源石技艺` | 教学 | 引导 + `<0.5 ms` 快检 | **首通**（获 `杜林`） | 解锁 `0-7` |
| **`0-7 感染`** | **正式** | **纯自动排阵（`13.4 ms`）** | **首通（博士 LV 1 → 2）** | `8/8` 部署，`84.25 s`，`MumuExtras 12 ms`，0 报错 / 0 警告，解锁 **`TR-6`** |

<sub>* 诚实备注：`0-6` 的结算截图当时刚好撞上过场黑帧，没拍到星级角标；后来加上了非黑帧等待逻辑，`0-7` 已经正常抓到结算升级画面。</sub>

### 实机截图

<table>
  <tr>
    <td width="33%"><img src="docs/assets/demo-android-home.png" alt="MuMu 安卓桌面通用 inspect"/><br/><sub><b>不止方舟</b>：MuMu 安卓桌面通用 <code>inspect</code>，识别出 28 个图标与文字</sub></td>
    <td width="33%"><img src="docs/assets/demo-arknights-04-3star.png" alt="0-4 三星首通"/><br/><sub><b>0-4 混战</b>：三星首通，源石 +1</sub></td>
    <td width="33%"><img src="docs/assets/demo-arknights-tr4-battle.png" alt="TR-4 小队先锋"/><br/><sub><b>TR-4 小队先锋</b>：双先锋防线，通关拿 <code>芬</code></sub></td>
  </tr>
  <tr>
    <td width="33%"><img src="docs/assets/demo-arknights-06-battle.png" alt="0-6 双线自动排阵"/><br/><sub><b>0-6 强击</b>：零手写，双线先锋 + 中央防空实时部署</sub></td>
    <td width="33%"><img src="docs/assets/demo-arknights-07-battle.png" alt="0-7 反向走廊自动排阵"/><br/><sub><b>0-7 感染</b>：自动判右朝向 + 术师提前克重甲</sub></td>
    <td width="33%"><img src="docs/assets/demo-arknights-map-tr6-unlocked.png" alt="TR-6 已解锁地图"/><br/><sub><b>当前进度</b>：<code>0-6 → TR-5 → 0-7</code> 全蓝标，<code>TR-6</code> 已解锁</sub></td>
  </tr>
</table>

---

## 整体结构（4 层，换游戏不改底座）

```mermaid
flowchart TD
    B["🧠 小机大脑 (core/brain.py)<br/>OpenAI 兼容多模态 VLM / HTTP 游戏通道 / 外部 Agent 调 daemon"]
    M["📓 攻略与排阵 (core/guides.py + planner.py + memory.py)<br/>PRTS / prts.maa.plus / Mooncell / BWIKI + 地图几何校验"]
    L["⚡ 快慢脑闭环与护栏 (core/loop.py + core/safety.py)<br/><0.5ms 像素盯屏 · 对话气泡自动推进 · 只拦真钱支付"]
    D["👁️🖐️ 通用手眼与常驻后台 (device.py + perception.py + daemon.py)<br/>NemuIpc / maafw (11–17ms) + DirectML GPU OCR (360ms)"]
    G1["Generic Adapter<br/>任意安卓游戏 / App"]
    G2["Arknights 插件<br/>双线排阵 + 自定义 playbook + MAA 执行"]

    B --> L
    M --> B
    L --> G1
    L --> G2
    G1 --> D
    G2 --> D
```

---

## 5 分钟上手

```bash
# 1. 克隆装依赖（Windows 有独显/核显建议顺手换 onnxruntime-directml 开 GPU OCR）
git clone https://github.com/<your-username>/cyber-handheld.git
cd cyber-handheld
pip install -r requirements.txt
pip uninstall -y onnxruntime && pip install onnxruntime-directml

# 2. 复制本地配置（已在 .gitignore 里，不会提交路径和密钥）
cp config.example.yaml config.yaml

# 3. 跑离线单测（8 项全过，不碰模拟器、不花钱）
python -m unittest tests/test_suite.py -v

# 4. 测速 + 5 家 Wiki 连通性
python play.py bench

# 5. 起常驻掌机服务，给自家小机随时调（默认 127.0.0.1:18765）
python play.py serve --port 18765
```

**让小机自己打一关明日方舟：**

```bash
# 先查地图/攻略并生成初版阵型（不消耗理智）
python play.py plan --game arknights --stage 0-7

# 小机把自己的思路写成 my_plan.json，先演习试跑，再决定要不要正式开推
python play.py run --game arknights --stage 0-7 --playbook my_plan.json --mode practice
python play.py run --game arknights --stage 0-7 --playbook my_plan.json --formal
```

**玩别的手游或安卓 App（接任意 OpenAI 兼容视觉模型）：**

```bash
set OPENAI_API_KEY=your_key
set OPENAI_MODEL=gpt-4o-mini
python play.py run --game generic --goal "点掉公告弹窗并进入主界面" --watch-sec 20
```

详细搭台、**给小机直接用的掌机速查卡**、以及 **9 个真机踩坑实录**，都在 **[docs/TUTORIAL.md](docs/TUTORIAL.md)**。

---

## 坦白局：v0.1 现在能干嘛、还缺啥

**已经真机跑通：**
- [x] `maafw` / `MuMu NemuIpc` 毫秒级截图触控（11–17 ms）
- [x] DirectML GPU 加速 OCR（`10,340 ms → 360 ms`）+ `<0.5 ms` 像素快检
- [x] 常驻本地掌机服务 `play.py serve`（`/health`、`/inspect`、`/guide`、`/plan`、`/playbook/validate`、`/run`、`/memory`、`/memory/review`、`/tap`、`/swipe`）
- [x] 支持小机提交自己的 `playbook.json` / `copilot.json`（`--playbook` 或 `POST /run`），开打前本地强校验格子合法性
- [x] 5 家公开 Wiki + `prts.maa.plus` 社区参考 + 通用多通道排阵器
- [x] 明日方舟实机推通 `0-3` → `TR-3` → `0-4` → `TR-4` → `0-5` → `0-6` → `TR-5` → `0-7`（已解锁 `TR-6`）
- [x] `SafetyGuard` 只拦真钱支付，放行小机自己账号的抽卡、寻访、消耗理智和商店

**后续还可以继续补：**
- [ ] 自动读取账号实际干员列表与练度，替换默认干员池
- [ ] `BWIKI` 高频连查限流退避与请求队列
- [ ] 补齐 `FGO`、`星铁` 等更多游戏的轻量化适配器

---

## 开源参考与致谢

- **[MaaXYZ/MaaFramework](https://github.com/MaaXYZ/MaaFramework)** — 通用图像识别与模拟器控制框架
- **[MaaAssistantArknights (MAA)](https://github.com/MaaAssistantArknights/MaaAssistantArknights)** — 明日方舟战斗执行参考与 `MumuExtras` IPC 经验
- **[RapidAI/RapidOCR](https://github.com/RapidAI/RapidOCR)** — 开箱即用的 ONNX OCR（配合 DirectML GPU 体验飞起）
- **[PRTS.wiki](https://prts.wiki)**（鹰角森空岛资助）、**[prts.maa.plus](https://prts.maa.plus)**、**[Mooncell (fgo.wiki)](https://fgo.wiki)**、**[BWIKI](https://wiki.biligame.com)** — 开放的玩家攻略知识源
- **[Kengxxiao/ArknightsGameData](https://github.com/Kengxxiao/ArknightsGameData)** — 明日方舟关卡与地形数据
- **[BAAI-Agents/Cradle](https://github.com/BAAI-Agents/Cradle)** — 观察-规划-记忆游戏 Agent 架构启发
- **[bytedance/UI-TARS](https://github.com/bytedance/UI-TARS)** & **[zai-org/Open-AutoGLM](https://github.com/zai-org/Open-AutoGLM)** — 多模态 GUI 定位与移动端 Agent 思路参考

---

<p align="center">
  <b>Merry Christmas 2026! 愿每个没有多余备用机的赛博家庭，都能攒出一台顺手的小掌机。</b>
</p>
