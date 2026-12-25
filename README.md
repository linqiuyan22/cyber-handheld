<p align="center">
  <img src="docs/assets/cover-github.png" alt="cyber-handheld 赛博掌机" width="100%" />
</p>

<h1 align="center">赛博掌机 · cyber-handheld</h1>

<p align="center">
  <strong>适合家里没有多余备用机的赛博家庭（不是）</strong><br/>
  在电脑里开一台安卓模拟器，给自家小机攒一台专属小手机——自己翻攻略、自己排阵、自己逛安卓世界。
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-E7C986?style=flat-square&labelColor=0D1E35" alt="MIT License"/>
  <img src="https://img.shields.io/badge/python-3.10+-56AFA5?style=flat-square&labelColor=0D1E35" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/screencap-11ms_IPC-E7C986?style=flat-square&labelColor=0D1E35" alt="11ms IPC"/>
  <img src="https://img.shields.io/badge/GPU_OCR-360ms_DML-56AFA5?style=flat-square&labelColor=0D1E35" alt="360ms DirectML OCR"/>
  <img src="https://img.shields.io/badge/status-v0.1_Xmas_Preview-B83B35?style=flat-square&labelColor=0D1E35" alt="v0.1 Xmas Preview"/>
</p>

---

## 这是个啥？

很多游戏自动化项目只有两种：一种是替你代打的死脚本，另一种是截一张图等 0.8 秒、识一次字等 10 秒、烧 Token 烧到肉疼的慢动作 Agent。

**赛博掌机（`cyber-handheld`）**想给另一条路打个样：

> **不用多买备用机，直接在电脑里给自家 AI 伙伴（小机）配一台专属安卓掌机。**  
> 手和眼借开源底座压到毫秒级，平时本机 `<0.5 ms` 像素盯屏不花钱；攻略去社区 Wiki 自己翻，真要拍板、写打法或逛新页面的时候再叫小机自己来。**不是脚本替它玩，是给它一套顺手的手柄和说明书。**

而且**不止明日方舟**。模拟器本身就是一台完整的安卓手机，换个 Wiki 源就能查别的游戏攻略，换个小适配器就能接其他手游、签到或者日常 App。

---

## 工程实测（同一台笔记本真机跑出来的）

测试环境：Windows 11 + **MuMu 模拟器 15** + **RTX 3050 Ti Laptop GPU** + Python 3.12。

### 截屏、识字与热环延迟

| 环节 | 旧做法 | 现在 | 实测提速 |
|---|---:|---:|---:|
| 截屏（15 帧均值） | `adb screencap` `796.47 ms` | `maafw` **`17.64 ms`** / `nemu_ipc` **`11.07 ms`** | **45–72×** |
| 战斗内截屏（MaaCore） | `RawByNc` `256–342 ms` | `MumuExtras` **`12–13 ms`** | **~22×** |
| 全屏 OCR（`1280×720`） | 默认 CPU `10,340 ms` | DirectML GPU **`360.4 ms`**（最快 `318.6 ms`） | **28.7×** |
| 右上角 ROI OCR | 默认 CPU `4,751 ms` | DirectML GPU **`292.6 ms`**（最快 `270.1 ms`） | **16.2×** |
| 常驻后台 `/inspect` | 每次冷启动 3–10 s | 热启动含截屏 **`344.6–364.8 ms`** | 零冷启动 |
| 热环界面/气泡盯屏 | 扫 OCR `4.7 s/次` | 像素/HUD 快检 **`< 0.5 ms`** | **>9,000×** |
| 战前几何排阵草稿 | 手写 JSON | `planner.py` **`6.3–13.4 ms`**（后台缓存态 `33.5 ms`） | 秒出草稿 |

### 公开 Wiki 攻略源连通性（预置 5 家）

| 游戏 | Wiki 源 | 状态 | 备注 |
|---|---|---|---|
| **明日方舟** | `prts.wiki`（森空岛资助） | **200 OK** | 同步拉取 `prts.maa.plus` 社区作业参考 |
| **FGO** | `fgo.wiki`（Mooncell） | **200 OK** | 搜索与正文即通 |
| **原神** | `wiki.biligame.com/ys` | **200 OK** | 首请求即通 |
| **崩坏：星穹铁道** | `wiki.biligame.com/sr` | **567 限流** | 连续快查触发 B 站防频，需间隔/缓存 |
| **重返未来：1999** | `wiki.biligame.com/reverse1999` | **567 限流** | 同上（单次独立请求返回 200） |

### 实机运行示意

<table>
  <tr>
    <td width="50%"><img src="docs/assets/demo-android-home.png" alt="MuMu 安卓桌面通用 inspect"/><br/><sub><b>通用安卓场景</b>：<code>play.py inspect</code> 直接识别模拟器桌面图标与文字（28 个元素），不绑定任何单一游戏</sub></td>
    <td width="50%"><img src="docs/assets/demo-arknights-06-battle.png" alt="明日方舟插件实机执行"/><br/><sub><b>游戏插件示例</b>：自动校验格子后交由 <code>MaaCore MumuExtras</code>（12–13 ms）执行；前期简单关卡仅作链路冒烟测试，高难关建议让小机结合攻略自己写 <code>playbook</code> 迭代</sub></td>
  </tr>
</table>

---

## 整体结构（4 层，换游戏不改底座）

```mermaid
flowchart TD
    B["🧠 小机大脑 (core/brain.py)<br/>OpenAI 兼容多模态 VLM / HTTP 游戏通道 / 外部 Agent 调 daemon"]
    M["📓 攻略与记忆 (core/guides.py + planner.py + memory.py)<br/>PRTS / prts.maa.plus / Mooncell / BWIKI + 地图几何校验"]
    L["⚡ 快慢脑闭环与护栏 (core/loop.py + core/safety.py)<br/><0.5ms 像素盯屏 · 对话气泡自动推进 · 只拦真钱支付"]
    D["👁️🖐️ 通用手眼与常驻后台 (device.py + perception.py + daemon.py)<br/>NemuIpc / maafw (11–17ms) + DirectML GPU OCR (360ms)"]
    G1["Generic Adapter<br/>任意安卓游戏 / App"]
    G2["Arknights 插件<br/>自定义 playbook + 排阵草稿 + MAA 执行"]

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

**接上你家小机自己玩一关（以明日方舟为例）：**

```bash
# 先查地图/攻略并生成初版参考草稿（不消耗理智）
python play.py plan --game arknights --stage <STAGE_ID>

# 小机把自己的思路写成 my_plan.json，先演习试跑，再决定要不要正式开推（可选 --roster 传自己的干员名单）
python play.py run --game arknights --stage <STAGE_ID> --playbook my_plan.json --mode practice
python play.py run --game arknights --stage <STAGE_ID> --playbook my_plan.json --formal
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

**已经跑通的底座能力：**
- [x] `maafw` / `MuMu NemuIpc` 毫秒级截图触控（11–17 ms）
- [x] DirectML GPU 加速 OCR（`10,340 ms → 360 ms`）+ `<0.5 ms` 像素快检
- [x] 常驻本地掌机服务 `play.py serve`（`/health`、`/peek`、`/inspect`、`/guide`、`/plan`、`/playbook/validate`、`/run`、`/memory`、`/memory/review`、`/tap`、`/swipe`、`/batch`）
- [x] 支持小机提交自己的 `playbook.json` / `copilot.json`（`--playbook` 或 `POST /run`），开打前本地强校验格子合法性
- [x] 5 家公开 Wiki + `prts.maa.plus` 社区参考 + 通用多通道排阵草稿生成器
- [x] `SafetyGuard` 只拦真钱支付，放行小机自己账号的抽卡、寻访、消耗理智和商店

**后续还可以继续补：**
- [ ] 自动读取账号实际干员列表与练度，替换默认干员池；高难关接上多波次技能轴与撤退再部署推理
- [ ] `BWIKI` 高频连查限流退避与请求队列
- [ ] 补齐 `FGO`、`星铁` 等更多游戏的轻量化适配器，以及日常安卓 App 小工具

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
