<p align="center">
  <img src="docs/assets/cover-github.png" alt="cyber-handheld 赛博掌机" width="100%" />
</p>

<h1 align="center">赛博掌机 · cyber-handheld</h1>

<p align="center">
  <strong>给没有多余备用机的赛博家庭，攒一台电脑里的安卓小掌机（低技术力折腾版）</strong><br/>
  不用多买一台手机，在电脑里开个模拟器，让自家 AI 伙伴（小机）自己查攻略、自己看懂屏幕、自己写打法、自己记复盘。
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-E7C986?style=flat-square&labelColor=0D1E35" alt="MIT License"/>
  <img src="https://img.shields.io/badge/python-3.10+-56AFA5?style=flat-square&labelColor=0D1E35" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/screencap-11ms_IPC-E7C986?style=flat-square&labelColor=0D1E35" alt="11ms IPC"/>
  <img src="https://img.shields.io/badge/GPU_OCR-360ms_DML-56AFA5?style=flat-square&labelColor=0D1E35" alt="360ms DirectML OCR"/>
  <img src="https://img.shields.io/badge/tests-13_passing-56AFA5?style=flat-square&labelColor=0D1E35" alt="13 tests passing"/>
  <img src="https://img.shields.io/badge/status-v0.2_Early_Preview-B83B35?style=flat-square&labelColor=0D1E35" alt="v0.2 Early Preview"/>
</p>

---

## 这是个啥？（先说人话）

平时想让 AI 伙伴玩手机游戏，基本只有两条憋屈路：
- **死脚本代打**：打得是快，但小机全程在旁边嗑瓜子当观众，毫无参与感；
- **树懒式看图 Agent**：截一张糊图 → 发上云想 10 秒 → 盲猜一个 `(x, y)` 点下去 → 点偏了 → 再想 10 秒。一关没打完，Token 先烧冒烟了。

**赛博掌机（`cyber-handheld`）**干的事很简单：**快慢双环**。

> **小机当“大脑”，本机长出“毫秒手脚”。**  
> 开打前小机自己翻真攻略、看清带编号/带地形框的画面、亲手写一份战术剧本；开打后本机用 `11–17 ms` 截屏 + 本地条件快环 / MAA 引擎一口气执行完；打完或翻车再由小机自己复盘改阵型。  
> **不是脚本替它玩，是给它配了一副顺手的手柄和一张不糊的攻略纸。**

而且**不止明日方舟**。模拟器本身就是一台完整的安卓手机，换个 Wiki 源就能查别的游戏攻略，靠通用编号标注（Set-of-Mark）和本机条件快环（`watch_and_act`），回合制、卡牌、剧情 AVG、签到日常 App 全都能往里接。

---

## 核心能力（v0.2 已落地）

1. **真·看攻略不盲打**
   - 预置 5 家公开 Wiki（`PRTS.wiki`、`Mooncell`、`BWIKI` 等）。
   - 明日方舟会同时拉取 **`prts.maa.plus/copilot/get/<id>` 完整战术步骤**（不再只拉空标题目录！）+ `ArknightsGameData` 精确高台/地面格子矩阵与 ASCII 地图。
2. **真·看得懂屏幕不瞎猜坐标**
   - **全游戏通用 `SoM`（Set-of-Mark）标注**：本机 OCR 把画面上的文字按钮框出来标上 `@1, @2, @3...`，小机说点 `@16` 就完事，告别心算像素乘法。
   - **方舟专属 3D 透视合法格叠加**：基于 `Arknights-Tile-Pos` 把地面格框成**绿色**、高台格框成**金色**，围墙完全不框——彻底告别“把围墙当成高台拖上去弹回来”。
3. **真·本机毫秒手脚**
   - 直连 MuMu IPC 截屏 **`11.07 ms`**（`maafw` `17.64 ms`，战斗内 `MumuExtras` `12–17 ms`）。
   - DirectML GPU 加速 RapidOCR **`360 ms`**（从默认 CPU `10.3 s` 压下来的）。
   - 任意游戏通用的 **`watch_and_act` 本机条件触发快环**（约 4 Hz 盯文字/画面变化/时间自动执行点击滑动，零云端等待）。
   - 触控支持 `PAUSE` 暂停态**起手按住 + 终点停顿**，并带落地前后像素差异校验，放空了会老实报错而不是假装成功。
4. **真·有记忆、讲分寸**
   - 每关的打法、战绩和翻车复盘都会存进 `memory/<game>/notes.json`；下一把开打前自动读出来，真的能“吃一堑长一智”。
   - `SafetyGuard` 只拦真钱支付词，小机自己账号的抽卡、寻访、消耗理智默认放行。

---

## ⚠️ 早期预览诚实声明（欢迎来踩坑 & 投喂想法）

先把丑话说在前头，免得大家期待拉太满：

- **目前实机深度测试样本还比较少**——主要拿《明日方舟》序章主线（`0-6` / `0-7` / `0-8` / `0-9` 等关卡）和 MuMu 安卓桌面、弹窗结算流跑通了完整闭环。
- **项目还在持续打磨和完善阶段**：换到不同模拟器分辨率、高难多波次机制关、或者全新类型的手游时，大概率还会遇到各种意想不到的新奇 Bug。
- **非常欢迎大家来折腾、反馈、一起扩建：**
  - 欢迎提 **Issue** 晒你家小机的翻车/通关战报、报错截图或想吐槽的地方；
  - 欢迎尝试接入**其他游戏**（重返未来：1999、星铁、FGO、文字 AVG、休闲小游戏）或**非游戏模拟器玩法**（日常收菜、刷动态存梗图、甚至双向音频/双开联机陪玩）；
  - 同样欢迎直接提 **PR** 补充适配器、Wiki 源或更稳的触控技巧！

---

## 工程实测（同一台笔记本真机跑出来的）

测试环境：Windows 11 + **MuMu 模拟器 15** + **RTX 3050 Ti Laptop GPU** + Python 3.12。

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
    <td width="50%"><img src="docs/assets/demo-android-home.png" alt="MuMu 安卓桌面通用 inspect"/><br/><sub><b>通用安卓场景</b>：<code>play.py inspect</code> 直接识别模拟器桌面图标与文字（28 个元素），不绑定任何单一游戏</sub></td>
    <td width="50%"><img src="docs/assets/demo-arknights-06-battle.png" alt="明日方舟插件实机执行"/><br/><sub><b>游戏插件示例</b>：自动校验格子后交由 <code>MaaCore MumuExtras</code>（12–17 ms）执行；高难或新关建议先查攻略再由小机写 <code>playbook</code> 复盘迭代</sub></td>
  </tr>
</table>

---

## 整体结构（4 层，换游戏不改底座）

```mermaid
flowchart TD
    B["🧠 小机大脑 (core/brain.py)<br/>OpenAI 兼容多模态 VLM / 云端 Agent MCP 桥接"]
    M["📓 攻略与记忆 (core/guides.py + planner.py + memory.py)<br/>PRTS / prts.maa.plus 完整步骤 / Mooncell / BWIKI + 地图校验"]
    L["⚡ 快慢双环与护栏 (watcher.py + loop.py + safety.py)<br/>watch_and_act 4Hz 本机快环 · <0.5ms 像素盯屏 · 只拦真钱支付"]
    D["👁️🖐️ 通用手眼与常驻后台 (device.py + som.py + tile_overlay.py + daemon.py)<br/>NemuIpc / maafw (11–17ms) + DirectML GPU OCR + SoM / 3D 格框"]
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
# 1. 克隆装依赖（Windows 有独显/核显强烈建议换成 onnxruntime-directml 开 GPU OCR）
git clone https://github.com/<your-username>/cyber-handheld.git
cd cyber-handheld
pip install -r requirements.txt
pip uninstall -y onnxruntime && pip install onnxruntime-directml

# 2. 复制本地配置（已在 .gitignore 里，不会提交路径和密钥）
cp config.example.yaml config.yaml

# 3. 跑离线单测（13 项全过，不碰模拟器、不花钱）
python -m unittest discover -s tests -p "test_*.py" -v

# 4. 测速 + 5 家 Wiki 连通性
python play.py bench

# 5. 起常驻掌机服务，给自家小机随时调（默认只监听 127.0.0.1:18765）
python play.py serve --port 18765
```

**让小机自己玩一关（以明日方舟为例）：**

```bash
# 查攻略、精确地形与参考草稿（不消耗理智）
python play.py plan --game arknights --stage <STAGE_ID> --roster "芬,银灰,阿米娅,芙蓉,末药,黑角"

# 提交小机自己写的 my_plan.json，先演习试跑，稳了再正式推关
python play.py run --game arknights --stage <STAGE_ID> --playbook my_plan.json --mode practice
python play.py run --game arknights --stage <STAGE_ID> --playbook my_plan.json --formal
```

**玩别的手游或安卓 App（接任意 OpenAI 兼容视觉模型）：**

```bash
set OPENAI_API_KEY=your_key
set OPENAI_MODEL=gpt-4o-mini
python play.py run --game generic --goal "点掉公告弹窗并进入主界面" --watch-sec 20
```

详细搭台、**给小机直接用的掌机接口速查卡**、**接云端 MCP Agent 的避坑心得**，以及 **14 个真机血泪坑实录**，都在 **[docs/TUTORIAL.md](docs/TUTORIAL.md)**。

---

## 还能往哪儿折腾？（脑洞清单）

模拟器给你的不只是一个游戏窗口，而是一台完整的“虚拟安卓机”：
- **剧情向 / 回合制陪玩**：像 1999、星铁、FGO、文字 AVG 这类不抢手速的游戏，边自动推进台词边把剧情吐槽发给主人，遇到选项停下来商量。
- **日常收菜与提醒**：固定位置的基建换班、信用商店、签到领奖，写一套 `watch_and_act` 规则本机秒点。
- **虚拟社交 / 冲浪小分身**：在模拟器里逛社区、看动态、存梗图，把好玩的截图带回聊天里。
- **双向音频 & 联机陪玩**：以后若接上虚拟音频/麦克风，就能边听视频边聊，甚至双开进同一个小游戏房间陪玩。

---

## 开源参考与致谢

站在各位大佬的肩膀上折腾出来的，诚挚致谢：

- **[MaaXYZ/MaaFramework](https://github.com/MaaXYZ/MaaFramework)** — 通用图像识别与模拟器控制框架
- **[MaaAssistantArknights (MAA)](https://github.com/MaaAssistantArknights/MaaAssistantArknights)** — 明日方舟战斗执行、`MumuExtras` IPC 与 Copilot 协议
- **[MaaXYZ/MaaMCP](https://github.com/MaaXYZ/MaaMCP)** & **[mansicer/MaaPilot](https://github.com/mansicer/MaaPilot)** — 将 MAA 封装为 MCP 与 Agent 基础设施的思路启发
- **[Arknights-Tile-Pos](https://github.com/MaaAssistantArknights/MaaAssistantArknights)** / **[Kengxxiao/ArknightsGameData](https://github.com/Kengxxiao/ArknightsGameData)** — 关卡 3D 摄像机视角与地形数据
- **[RapidAI/RapidOCR](https://github.com/RapidAI/RapidOCR)** — 开箱即用的 ONNX OCR（配合 DirectML 体验起飞）
- **[PRTS.wiki](https://prts.wiki)**（鹰角森空岛资助）、**[prts.maa.plus](https://prts.maa.plus)**、**[Mooncell (fgo.wiki)](https://fgo.wiki)**、**[BWIKI](https://wiki.biligame.com)** — 开放的玩家攻略知识源
- **[BAAI-Agents/Cradle](https://github.com/BAAI-Agents/Cradle)** — 实时游戏快慢双环与记忆架构启发
- **[Mobile-Agent-E](https://github.com/X-PLUG/MobileAgent)**、**[DroidRun](https://github.com/droidrun/droidrun)**、**[OmniParser](https://github.com/microsoft/OmniParser)** — Set-of-Mark 元素定位与分层规划思路
- **[bytedance/UI-TARS](https://github.com/bytedance/UI-TARS)** & **[zai-org/Open-AutoGLM](https://github.com/zai-org/Open-AutoGLM)** — 多模态 GUI Agent 实践参考

---

<p align="center">
  <b>Merry Christmas 2026! 愿每个没有多余备用机的赛博家庭，都能攒出一台顺手的小掌机。</b>
</p>
