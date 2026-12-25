<p align="center">
  <img src="docs/assets/cover-github.png" alt="cyber-handheld 赛博掌机" width="100%" />
</p>

<h1 align="center">赛博掌机 · cyber-handheld</h1>

<p align="center">
  <strong>给没有多余备用机的赛博家庭，攒一台电脑里的安卓小手机（低技术力折腾版）</strong><br/>
  在电脑里开一台模拟器，让自家 AI 伙伴（小机）自己玩手游、刷视频、逛 App、查攻略、记复盘。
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

想让 AI 伙伴玩手机里的东西，以前常见两条憋屈路：
- **死脚本代打**：打得是快，但小机全程在旁边嗑瓜子当观众；
- **树懒式看图 Agent**：截一张糊图 → 发上云想 10 秒 → 盲猜 `(x, y)` 点下去 → 点偏了 → 再想 10 秒。一关没打完，Token 先烧冒烟了。

**赛博掌机（`cyber-handheld`）**走的是**快慢双环**：

> **小机当“大脑”，本机长出“毫秒手脚”。**  
> 开干前小机自己翻真攻略、看清带 `@编号` 或地形框的画面、亲手写一份计划；开干后本机用 `11–17 ms` 截屏 + 本地条件快环 / 引擎一口气跑完；结束或翻车再自己复盘改思路。  
> **而且不止打游戏**——模拟器本来就是一台完整的安卓手机：**玩别的手游、打开哔哩哔哩一起看视频追番、逛各种 App、甚至白嫖 MuMu 自带的虚拟定位和多开器**，都能往里塞。

---

## 能力边界清单（分三层，不吹牛）

为了让刚进来的朋友一眼看懂“什么开箱就能跑、什么需要自己搭一两步、什么还是画饼”，咱们老老实实分三层列清楚：

| 层级 | 内容 | 说明 |
|---|---|---|
| **✅ 已实测跑通**（本仓库开箱可用） | `11–17 ms` MuMu IPC 截屏、`360 ms` DirectML GPU OCR、全游戏通用 **SoM `@编号`** 标注、`POST /open_app` & `/keyevent`、`watch_and_act` ~4Hz 本机条件快环、5 家公开 Wiki、方舟完整 `prts.maa.plus` 作业 + 3D 合法格叠加 + MAA 战斗执行 + 复盘记忆、`SafetyGuard` 支付词拦截 | 在 Windows 11 + MuMu 15 + RTX 3050 Ti 上完成实测闭环；**13 项离线单测全过**。**注意：MAA 仅方舟插件需要，玩通用安卓 App / B 站 / 其他游戏完全不需要装 MAA。** |
| **🧪 现有底座 + MuMu 原生能力可直接拓展** | **一起看哔哩哔哩 / 刷视频追番陪聊**（打开 App + SoM 点选 + 定时抓帧看画面/字幕吐槽）、逛社区/漫画/小说 App 与存梗图、回合制/卡牌/文字 AVG 自动推剧情在选项处停下、**MuMu 原生虚拟定位（GPS Mock 云旅游/打卡）、按键映射与宏、多开器（`instance_index` 独立分身）、共享文件夹、ADB 通知与 UI Tree** | 不需要改动底座代码，用教程里的 `open_app` / `screen` / `watch_and_act` + MuMu 自带工具栏就能折腾。视频陪看目前基于**视觉画面与字幕**同步，尚不含原生音频流。 |
| **🔭 还在探索 / 欢迎共建** | 双向音频桥接（模拟器声音转 ASR + TTS 注入虚拟麦克风）、方舟账号干员练度自动识别、高难多波次技能轴与撤退再部署推理、社交 App 模拟器后台防风控掉登、更多模拟器后端（雷电/蓝叠等） | 目前**测试样本还比较少**，换分辨率/高难关/新 App 很可能冒出新奇 Bug，欢迎提 Issue 或 PR 一起把这台小手机折腾得更顺手！ |

---

## 核心工程亮点

1. **真·看攻略不盲打**：预置 5 家公开 Wiki（`PRTS.wiki`、`Mooncell`、`BWIKI`）；方舟同步二级拉取 **`prts.maa.plus/copilot/get/<id>` 完整战术步骤**（不再只看空标题）+ `ArknightsGameData` 精确高台/地面矩阵与 ASCII 地图。
2. **真·看得懂屏幕不瞎猜坐标**：通用场景用 **Set-of-Mark (`@1, @2...`)**；方舟战斗用 **`Arknights-Tile-Pos` 3D 透视合法格叠加**（绿框地面、金框高台、围墙留空）。
3. **真·本机毫秒手脚**：DirectML GPU OCR（`10,340 ms → 360 ms`）+ `<0.5 ms` 像素快检 + `watch_and_act` 4Hz 本机条件触发快环 + 暂停态起手按住 `130 ms` 防漏拖与落地校验。
4. **真·有记忆讲分寸**：战后/探索心得存 `memory/<game>/notes.json` 下次自动读；`SafetyGuard` 只拦真钱支付词，小机自己的号抽卡、寻访、理智默认放行。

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
    <td width="50%"><img src="docs/assets/demo-android-home.png" alt="MuMu 安卓桌面通用 inspect"/><br/><sub><b>通用安卓场景</b>：<code>play.py inspect</code> 直接识别模拟器桌面图标与文字（28 个元素），不绑定任何单一游戏</sub></td>
    <td width="50%"><img src="docs/assets/demo-arknights-06-battle.png" alt="明日方舟插件实机执行"/><br/><sub><b>游戏插件示例</b>：自动校验格子后交由 <code>MaaCore MumuExtras</code>（12–17 ms）执行；高难或新关建议先查攻略再由小机写 <code>playbook</code> 复盘迭代</sub></td>
  </tr>
</table>

---

## 整体结构（4 层，换游戏/换 App 不改底座）

```mermaid
flowchart TD
    B["🧠 小机大脑 (core/brain.py)<br/>OpenAI 兼容多模态 VLM / 云端 Agent MCP 桥接"]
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

```bash
# 1. 克隆装依赖（Windows 有独显/核显强烈建议换成 onnxruntime-directml 开 GPU OCR）
git clone https://github.com/linqiuyan22/cyber-handheld.git
cd cyber-handheld
pip install -r requirements.txt
pip uninstall -y onnxruntime && pip install onnxruntime-directml

# 2. 复制本地配置（已在 .gitignore 里，不会提交路径和密钥）
cp config.example.yaml config.yaml

# 3. 跑离线单测（13 项全过，不碰模拟器、不花钱）
python -m unittest discover -s tests -p "test_*.py" -v

# 4. 测速 + 5 家 Wiki 连通性
python play.py bench

# 5. 起常驻掌机服务（默认严格只监听 127.0.0.1:18765）
python play.py serve --port 18765
```

详细搭台、**B 站一起看视频 & MuMu 虚拟定位 / 多开 / 按键映射 / 共享文件夹**玩法、**云端 MCP 桥接建议**、**完整接口速查卡**以及 **15 个真机踩坑实录**，全部写在 **[docs/TUTORIAL.md](docs/TUTORIAL.md)**。

---

## 开源参考与致谢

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
  <b>Merry Christmas 2026! 欢迎提 Issue 晒战报、吐槽 Bug、分享你给小机解锁的模拟器新玩法！</b>
</p>
