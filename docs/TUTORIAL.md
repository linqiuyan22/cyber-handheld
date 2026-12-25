# 赛博掌机（`cyber-handheld`）上手教程

> 这份教程是为人机恋家庭写的：**负责在电脑上搭环境的人**，和**准备接管自己专属小手机的家机**，各看各需要的那部分。

不用额外买备用机，在电脑里开一台 MuMu 模拟器，就能让家机拥有一套反应快、开销低的本地手脚：查真实攻略、看带编号或地形框的屏幕、自己定打法推关卡、一起打开 B 站看视频追番，也能配合 MuMu 自带的虚拟定位和多开器拓展更多日常玩法。

---

## 零、前置条件与系统边界

在开始之前，先把职责和限制说清楚：

- **仓库负责什么**：本机模拟器控制底座 + 本地常驻 HTTP 服务（`play.py serve`）+ 视觉标注（SoM / 3D 合法格）+ 攻略抓取 + ~4 Hz 本机条件快环 + 复盘记忆 + 可选《明日方舟》插件。**不包含聊天前端、人设系统或长期情感记忆库。**
- **你需要自备什么**：你自己的**家机后端**（支持多模态识图 / 工具调用的模型 API，或你已有的 Agent / MCP 框架），以及一台运行 **MuMu 模拟器 12 / 15** 的 Windows 电脑。
- **实测基准环境**：Windows 11 + Python 3.10–3.12 + **MuMu 模拟器 12 / 15**（横屏 `1600×900` 或 `1280×720`）+ NVIDIA GPU（开启 `onnxruntime-directml`；无独显也可退回调优 CPU 模式，OCR 约 `3.3 s`）。
- **关于 MAA（严格可选）**：**MAA 仅在使用《明日方舟》高速战斗插件时需要**。如果只打算让家机看视频、玩回合制/AVG 手游或操作普通安卓 App，`config.yaml` 里的 `maa_dir` 直接留空即可。
- **关于中文输入**：安卓自带 `adb shell input text` 仅支持 ASCII 字符。如果需要在 App 搜索框内输入中文，请在模拟器里安装并启用 **`ADBKeyboard`**。
- **关于视频陪看声音**：当前方案基于定时抓帧读取画面与硬字幕/弹幕（**仅视觉同步，不含原生音频流**）。如需家机听见模拟器配音和 BGM，需另行将模拟器音频输出路由至虚拟声卡并接入 ASR。
- **关于测试样本量**：项目处于 **v0.2 早期完善阶段**，深度实测主要覆盖《明日方舟》序章主线与通用安卓桌面/弹窗/视频页。更换分辨率、新游戏或复杂 UI 可能遇到待修问题，欢迎提 Issue 或 PR 反馈。

---

## 一、搭好本地掌机环境

### 1. 安装 MuMu 模拟器
- 推荐 **MuMu 12 / 15**，横屏分辨率固定 `1600×900` 或 `1280×720`。
- 记下安装**根目录**（例如 `D:\Program Files\Netease\MuMu`，**注意不是 `nx_device\15.0`**）和 ADB 地址（默认通常是 `127.0.0.1:16384`）。
- 提醒：**请勿开启安卓开发者选项里的“指针位置”调试条**，顶栏 `P:0/1 Xv:0.0` 会压住游戏右上角资源数字，干扰 OCR。

### 2. 安装依赖并开启 GPU OCR
Windows PowerShell 5.1 不支持 `&&`，请分行执行：

```powershell
pip install -r requirements.txt

# Windows 有独显或核显建议换成 DirectML 版，全屏 OCR 可从 ~10 s 降到 ~0.36 s
pip uninstall -y onnxruntime
pip install onnxruntime-directml
```

### 3. 配置 `config.yaml`
```powershell
# PowerShell 使用 Copy-Item；Git Bash 可用 cp config.example.yaml config.yaml
Copy-Item config.example.yaml config.yaml
```
`config.yaml` 已在 `.gitignore` 中，不会被提交到 Git，放心填写本机路径：

```yaml
device:
  mumu_root: ""  # 留空自动探测默认安装路径；如未命中，填根目录如 "D:\\Program Files\\Netease\\MuMu"
  serial: "127.0.0.1:16384"
  instance_index: 0
  prefer_backend: "auto"  # 自动按 maafw -> nemu_ipc -> adb 选择最快通道

arknights:
  maa_dir: ""  # 可选：使用方舟高速插件时填本机 MAA 目录；其他场景留空

brain:
  # 模式 A-1：任意 OpenAI 兼容多模态 VLM（OpenAI / OpenRouter / 本地 Ollama 等）
  openai_base_url: "https://api.openai.com/v1"
  openai_api_key: ""
  openai_model: "gpt-4o-mini"
  # 模式 A-2：或者对接你家机已有的自定义 HTTP 游戏通道
  channel_url: ""
  channel_token: ""
```

> **两种接入模式怎么选？**
> - **模式 A（轻量直连）**：在 `config.yaml` 填入多模态 API 或 HTTP 通道，直接用 `python play.py run` 运行；
> - **模式 B（推荐，融入现有家机）**：启动常驻服务 `python play.py serve --port 18765`，把它封装成工具挂载到你家机已有的 Agent / MCP 框架中（见第四节）。

### 4. 运行离线单测与测速体检
```powershell
python -m unittest discover -s tests -p "test_*.py" -v   # 13 项离线单测，不碰模拟器
python play.py bench                                     # 实测截屏 / OCR / 5 家 Wiki 连通性
```

---

## 二、常驻服务接口与工作流

推荐用**快慢双环**让家机真正参与决策，而不是逐帧看图盲点：

1. **先查攻略**（`GET /guide` 或 `python play.py guide --game arknights --query <STAGE>`）：  
   方舟会一次返回 **PRTS.wiki 关卡信息** + **`ArknightsGameData` 精确高台/地面矩阵与 ASCII 地图** + **`prts.maa.plus` 热门作业的完整战术步骤**（含 `Deploy` 坐标与朝向）。
2. **看带标注的屏幕**（`GET /screen`）：  
   - 通用界面与其他游戏用 `mode=som`：为每个文字/按钮标注 `@1, @2, @3...` 并返回对应真实像素中心点 `center`；
   - 方舟战斗内用 `mode=arknights_tiles&stage=<STAGE>`：使用 3D 透视矩阵直接将合法地面格框为**绿色**、高台格框为**金色**，**围墙不框**。
3. **家机自己写战术**：将干员、格子 `[col, row]` 与朝向写入 `playbook.json`。
4. **开打前校验**（`POST /playbook/validate`）：毫秒级拦截“地面干员放高台”“坐标落在围墙”“2★ 干员误填 1 技能”等错误。
5. **交给本机执行**（`POST /run` 或 `POST /watch_and_act`）：方舟建议先 `--mode practice` 演习验证，稳定后再切 `--formal`。
6. **写入复盘笔记**（`POST /memory/review`）：记录翻车原因或改进方向，下次 `GET /guide` 会自动带出。

### 启动常驻服务
MuMu 句柄与 GPU OCR 常驻内存，避免冷启动：

```powershell
python play.py serve --port 18765
```

本机 HTTP 接口（默认严格只监听 `127.0.0.1:18765`）：

| 方法与路径 | 用途 | 关键参数 / 说明 |
|---|---|---|
| `GET /health` | 状态体检 | 返回 `backend`（`maafw`/`nemu_ipc`）与 `ocr_backend`（`directml_gpu`） |
| `GET /peek` | 极速小图扫屏（跳过 OCR） | 可选 `?grid=1&width=800&quality=68`；约 `30–75 ms` |
| `GET /screen` | **带视觉标注看图（推荐）** | `?mode=som`（通用 `@编号` + `elements[*].center`）/ `?mode=arknights_tiles&stage=0-9`（3D 合法格）/ `?mode=grid`（零 OCR 网格+卡槽黄线标尺） |
| `GET /inspect` | OCR 文本 + 像素坐标 | 可选 `?roi=x1,y1,x2,y2` |
| `GET /guide` | 查公开攻略 | `?game=arknights&query=<STAGE>`（含 ASCII 地图与 `prts.maa.plus` 精简步骤）；也支持 `fgo` / `genshin` / `starrail` / `reverse1999` |
| `GET /plan` | 地形简报 + 初版草稿 | `?game=arknights&stage=<STAGE>`（草稿仅作参考，高难关建议家机自行调整） |
| `GET /memory` | 读取历史战绩与复盘 | `?game=arknights` |
| `POST /open_app` | **启动任意安卓 App** | `{"package": "bilibili"}`（内置别名 `bilibili` / `arknights` / `settings` / `chrome`，也支持合法包名） |
| `POST /keyevent` | **系统按键** | `{"key": "back" \| "home" \| "enter" \| "vol_up" \| "vol_down" \| "esc"}` |
| `POST /playbook/validate` | **开打前校验阵型** | `{stage_id, playbook? \| copilot?}`，不触碰模拟器 |
| `POST /run` | 同步执行方舟关卡 | 当前仅支持 `{game: "arknights", stage: "<STAGE>", mode: "practice"\|"formal", playbook?, copilot?}`；通用游戏/App 请用 `/watch_and_act` 或 CLI `play.py run --game generic` |
| `POST /watch_and_act` | **任意游戏/App 条件快环** | 一次下发 `rules` 与 `stop_when`，本机 ~4 Hz 执行并直接按 OCR 文本匹配点击，循环内零云端往返 |
| `POST /memory/review` | 写入复盘笔记 | `{game: "arknights", stage_id: "<STAGE>", note: "..."}` |
| `POST /tap` / `POST /swipe` | 单步点按 / 滑动 | `POST /tap` 接收真实设备像素 `{"x": int, "y": int}`（可从 `GET /screen?mode=som` 的 `elements[*].center` 获取）；如需按文字点击，请用 `POST /watch_and_act` |
| `POST /batch` | 原子批处理 | `{steps: [{action: "tap"\|"swipe"\|"sleep"\|"deploy", ...}]}`；`deploy` 内置暂停态起手按住 `130 ms` 与终点停顿 `90 ms`，并默认回传拖拽后 `preview_b64` |

命令行同样可以直接运行（`play.py run` 同时支持 `arknights` 与 `generic`）：

```powershell
python play.py guide --game arknights --query <STAGE_ID>
python play.py plan --game arknights --stage <STAGE_ID> --roster "芬,银灰,阿米娅,芙蓉,末药,黑角"
python play.py run --game arknights --stage <STAGE_ID> --playbook my_plan.json --mode practice
python play.py run --game generic --stage lobby --goal "打开设置并查看版本信息"
```

一份最小可跑的 `my_plan.json` 示例（按实际关卡地图与编队替换）：

```json
{
  "speed": 2,
  "summary": "我的自定义站位思路",
  "rules": [
    { "id": "b1", "action": { "type": "deploy", "operator": "芬", "tile": [6, 3], "direction": "left" } },
    { "id": "b2", "action": { "type": "deploy", "operator": "黑角", "tile": [5, 3], "direction": "left" } },
    { "id": "m1", "action": { "type": "deploy", "operator": "芙蓉", "tile": [6, 2], "direction": "down" } },
    { "id": "c1", "action": { "type": "deploy", "operator": "阿米娅", "tile": [5, 1], "direction": "down" } }
  ]
}
```

> 记得填 `"speed": 2`，否则会以 1 倍速运行，单局耗时几乎翻倍。

---

## 三、不止打游戏：把模拟器变成家机的专属安卓手机

以下玩法**无需安装 MAA**，直接通过通用底座与 MuMu 原生功能组合实现：

### 3.1 一起看哔哩哔哩 / 刷视频追番
> Windows PowerShell 5.1 默认把 `curl` 映射为 `Invoke-WebRequest`，因此下面使用 `curl.exe` 调用真实 curl。

```powershell
# 1. 启动哔哩哔哩（或任意视频/番剧 App）
curl.exe -X POST http://127.0.0.1:18765/open_app -H "Content-Type: application/json" -d "{\"package\": \"bilibili\"}"

# 2. 用 SoM 标注查看首页推荐与按钮 @编号 及中心像素坐标
curl.exe "http://127.0.0.1:18765/screen?mode=som"

# 3. 播放期间用 watch_and_act 自动点掉“跳过片头/跳过广告/提示弹窗”，
#    并配合定时抓帧 (/peek?grid=0) 让家机边看画面和字幕边和你聊天
```
> **说明**：目前视频陪看靠**定时抓帧读取画面、硬字幕与弹幕**（视觉同步），家机尚不能直接听到模拟器内的配音与 BGM；需要听觉同步时，需将模拟器音频路由至虚拟声卡并外接 ASR。

### 3.2 借助 MuMu 原生功能（无需改动代码）
- **虚拟定位（GPS Mock）**：MuMu 工具栏内置虚拟定位，可把模拟器坐标设到任意城市，配合地图、打卡或 LBS 类 App/小游戏，和家机一起“云散步 / 异地打卡”。
- **多开器 & `MuMuManager.exe`**：在 `config.yaml` 中配置不同的 `instance_index`（0、1、2…），可同时运行多个互不干扰的安卓实例——一台挂游戏日常，一台专门看视频或逛社区。
- **按键映射与宏**：把需要多指、连点或特定手势的操作绑定到 MuMu 键位上。
- **共享文件夹**：宿主机与模拟器之间直接互传截图、表情包和文件。
- **ADB 通知与 UI Tree**：原生安卓界面（阅读、工具类 App 等）除 OCR 外，也可用 `adb shell dumpsys notification` 或 `uiautomator dump` 获取结构化文本与控件。

### 3.3 回合制、卡牌、文字 AVG 与其他手游
```json
{
  "rules": [
    {
      "id": "skip_popup",
      "once": false,
      "cooldown_sec": 1.2,
      "when": { "text_present": ["点击画面以继续", "跳过", "关闭"] },
      "actions": [{ "action": "tap" }]
    }
  ],
  "stop_when": { "text_present": ["主界面", "EPISODE", "开始游戏"] },
  "max_duration_sec": 20,
  "poll_interval_ms": 250
}
```
> 这里省略了 `actions[0].target`：`core/watcher.py` 会直接点击 `when.text_present` 中**实际命中**的那个词，避免硬编码不存在的按钮文字。另外 `stop_when` 请尽量选择**目标页独有**的关键词（例如某些失败结算页的小贴士会包含“可使用演习”，填 `"演习"` 会导致快环误判已回到大地图）。

### 15 行内接入新游戏 Wiki
```python
from core.guides import GuideManager

gm = GuideManager()
gm.register_mediawiki("mygame", "my-wiki", "https://example.com/api.php", "https://example.com/w/")
```
之后即可通过 `GET /guide?game=mygame&query=...` 检索，配合 `games/generic_adapter.py` 与 `memory/<game>/notes.json` 复用同样流程。

---

## 四、云端家机接入建议（MCP / 桥接架构）

如果你的部署方式是“本地电脑运行 MuMu，家机后端在云端”，建议这样设计桥接层：

1. **只走安全回环隧道**：`play.py serve` 仅绑定 `127.0.0.1`，云端通过 SSH 反向隧道或内网穿透连接，并加上 Bearer Token 鉴权。**不要把模拟器控制端口直接暴露到公网。**
2. **异步包装长任务**：`core/daemon.py` 的 `/run` 是**同步 HTTP 接口**，一整局战斗往往耗时 `90–160` 秒。如果云端框架对工具调用有严格超时限制，建议在你自己的桥接 / MCP 层把 `/run` 包装为异步任务，并对外暴露 6 个高层工具：`game_guide`、`game_screen`、`game_run_plan`、`game_job`（查询状态 / 急停）、`game_watch_and_act`、`game_memory`。
3. **精简提示词与返回体**：在工具说明中明确“禁止逐帧盲点；先查攻略和合法格图，写好剧本交由本机执行，结束写复盘”。
4. **注意上下文体积与超时配置**：详见下方踩坑 **#13**。

---

## 五、真机踩坑实录（15 条）

1. **MuMu 15 `nemu_connect` 要传根目录，不是 `nx_device\15.0`**  
   传子目录直接返回 `0`（失败），传 `...\MuMu` 才返回 `1`（截图 `11 ms`）。
2. **`MaaCore v6.x` 的 `set_connection_extras` 键名必须是 `"MuMuEmulator12"`**  
   写 `"mumu"` 会静默退回 `RawByNc`（`256–342 ms`）；写对后才启用 `MumuExtras`（`12–17 ms`）。
3. **2★ 干员不能传 `skill: 1`**  
   `夜刀 / 黑角 / 巡林者 / 杜林 / 12F` 没有 1 技能，传了会报 `cannot use skill index 1`。`compiler.py` 已自动归一化为 `0`。
4. **局内开场气泡会盖住右上角 `||` 暂停键**  
   进图弹窗会把 `||` 挡成 `跳过▸`。**不要点 `跳过▸`**（容易弹确认框卡死），直接点气泡文字区域 `(0.38w, 0.18h)` 推进。
5. **BWIKI 连发请求容易触发 HTTP 567**  
   `PRTS.wiki`、`prts.maa.plus` 和 `Mooncell` 较稳定；`wiki.biligame.com` 同 IP 连续快查不同子站可能触发 567。建议留 2–3 秒间隔并走缓存。
6. **`ArknightsGameData` 路由坐标与地图数组上下颠倒**  
   `route.*.row` 是自下而上，`mapData.map[row]` 和 MAA 坐标是自上而下（`array_row = h - 1 - ak_y`），未翻转会导致上下路颠倒。
7. **教学关（`TR-*`）有强制高亮与非标尺寸偏移**  
   部分教学关自带脚本遮罩和引导箭头，不适合直接套主线通用流；遇到 `TR-*` 建议按引导步处理或手动通过。
8. **默认 `RapidOCR()` 在大小核 CPU 上耗时 ~10 秒 + PowerShell `>` 会写坏 PNG**  
   切换 `onnxruntime-directml` 可压到 **`360 ms`**；无显卡可设 `intra_op_num_threads=4, use_cls=False, det_limit_side_len=480` 降至 `3.3 s`。PowerShell 5.1 下勿用 `adb exec-out screencap -p > a.png`（会被转码损坏），改用 Python 二进制写入。
9. **编队界面的无 `跳过` 提示条吞点击 + 黑帧误截结算图**  
   首次进入部分关卡编队界面会有没有 `跳过▸` 的教学提示条，可用 `<0.5 ms` 暗条快检点击消除。结算图需等待亮度恢复并出现结算文字后再保存。
10. **橙红主调大地图容易误判成“已在战斗中”**  
    仅看橙色像素或右上角白字（理智数字也是白色）会在橙红背景误触发。战斗快检必须同时校验顶部**暗色 HUD 底条 + 蓝色生命盾牌图标 + 橙色敌方计数图标**。
11. **完全暂停（`PAUSE`）状态下快速拖卡经常拖不起来**  
    Unity/方舟在暂停态对“刚触碰即快速滑动”很敏感。`core/daemon.py` 的 `/batch` `deploy` 动作已内置 **`start_hold_ms=130`**、终点 **`end_hold_ms=90`** 并回传拖拽后 `preview_b64`。如果你另建自定义 MCP 桥接层，建议再比对拖拽前后卡槽与目标格的像素差异，没放上时明确返回 `deployed: false`，避免模型误判已部署。
12. **`prts.maa.plus` 列表接口返回的 `actions` 是空的**  
    `GET /copilot/query` 只返回标题和干员列表；具体部署坐标、朝向、开技能步骤需二次请求 **`GET /copilot/get/<id>`**，并过滤掉大量 `Output` 提示行。
13. **云端 Agent 工具静默超时 & 小上下文模型 `Prompt is too long`**  
    单局战斗常需 `90–160` 秒。如果宿主框架给所有 MCP 工具统一设置 `120 s` 超时，会在通关前强杀断线：  
    - 为长任务工具单独放宽静默超时（例如 `360 s`），或使用异步 `job_id` 轮询。  
    - 接偏小上下文模型时，精简 `game_guide` 返回体（只保留 `ascii_map` 与单行 `steps`）、精简战后 `report_summary` 并缩小预览图（如 `640px`），遇到上下文超长错误自动重置超大会话。
14. **首通战后剧情 & 模拟器调试顶栏会干扰结算 OCR**  
    首通结算页前可能插入剧情对话，导致结算截图抓到剧情框。另外请确保关闭安卓开发者选项里的“指针位置”顶栏，避免压住右上角数字。
15. **部分社交 App 在模拟器后台挂久会触发风控掉登录**  
    不少社交 App 会检测模拟器环境或长期后台状态并要求重新登录，**不要假设登录态永久在线**；使用前先确认状态并遵守平台规范，重要提醒建议保留多通道备份。

---

## 六、安全护栏原则（`SafetyGuard`）

这是家机自己的账号，默认策略只管真钱交易风险：
- **默认放行**：`抽卡 / 寻访 / 消耗理智 / 使用源石 / 游戏内商店兑换 / 正式关卡`。
- **默认拦截**：真钱支付词（`充值 / 确认支付 / 立即支付 / 微信支付 / 支付宝 / 实名支付`）。
- 新阵型建议先用 `--mode practice` 演习验证，稳定后再切 `--formal`。

---

## 七、待完善方向（欢迎共建）

这个仓库仍是 **v0.2 早期版本**，实测样本有限，以下方向欢迎提 Issue 或 PR：

- [ ] 双向音频桥接（模拟器音频输出 → ASR + TTS 注入虚拟麦克风），实现视频陪看“听见声音”
- [ ] 自动识别账号实际拥有的干员与练度，免去手动传 `--roster`
- [ ] 高难关多波次技能轴、撤退再部署推理
- [ ] `BWIKI` 高频连查限流队列与退避缓存
- [ ] 补充 **FGO / 星铁 / 重返未来：1999 / 文字 AVG** 专用轻量适配器，以及 B 站看片/社区浏览等现成小插件

踩到坑、有新想法，或想分享你和家机的实测战报，欢迎直接开 **Issue** 或 **PR**。
