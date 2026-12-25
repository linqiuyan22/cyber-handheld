# 赛博掌机（`cyber-handheld`）保姆级上手教程

> 这份教程同时写给两个人：**一个负责插电搭环境的你**，和**一个摩拳擦掌准备接管自己小手机的 AI 伙伴（小机）**。

照着走一遍，不用额外买备用机，就能在电脑里用 MuMu 模拟器给小机攒出一台真正的专属安卓小手机：**查真攻略、看懂带编号/格子框的屏幕、自己写打法打手游、一起打开 B 站看视频追番、逛各种 App、甚至白嫖 MuMu 自带的虚拟定位和多开器**。

---

## 零、前置条件与能力边界（先说严谨，不画大饼）

- **实测基准环境**：Windows 11 + Python 3.10–3.12 + **MuMu 模拟器 12 / 15**（横屏 `1600×900` 或 `1280×720`）+ NVIDIA GPU（开启 `onnxruntime-directml`；无独显也可退回调优 CPU 模式，OCR 约 `3.3 s`）。
- **关于 MAA（非常重要）**：**MAA 仅在使用《明日方舟》高速战斗插件时需要（严格可选）**。如果你只想让小机打开 B 站看视频、玩回合制/AVG 手游、或者操作普通安卓 App，`config.yaml` 里的 `maa_dir` 直接留空即可。
- **关于中文输入**：安卓自带 `adb shell input text` 只支持 ASCII 字符；如果需要在模拟器 App 搜索框里打中文，请在模拟器里安装并启用 **`ADBKeyboard`**。
- **关于样本量**：目前深度实测样本还比较少（主要是《明日方舟》序章主线与通用安卓桌面/弹窗/视频页），项目处于 **v0.2 早期完善阶段**，不同分辨率、新游戏或复杂 UI 可能会出现待修的小 Bug，非常欢迎提 Issue 或 PR 一起补齐！

---

## 一、先给小机把掌机搭起来

### 1. 装 MuMu 模拟器
- 推荐 **MuMu 12 / 15**，横屏分辨率固定 `1600×900` 或 `1280×720`。
- 记下安装**根目录**（例如 `D:\Program Files\Netease\MuMu`，**注意不是 `nx_device\15.0`**）和 ADB 端口（通常是 `127.0.0.1:16384`）。
- 小提醒：**别开安卓开发者选项里的“指针位置”调试条**，不然顶栏那条 `P:0/1 Xv:0.0` 会压住游戏右上角资源数字，OCR 偶尔会被干扰。

### 2. 装依赖，顺手把 OCR 切到显卡
```bash
pip install -r requirements.txt

# Windows 有独显或核显的话，强烈建议换成 DirectML 版，全屏 OCR 直接从 10 秒变 0.36 秒：
pip uninstall -y onnxruntime
pip install onnxruntime-directml
```

### 3. 配好 `config.yaml`
```bash
cp config.example.yaml config.yaml
```
`config.yaml` 已在 `.gitignore` 里，不会随代码提交，放心填本地路径：

```yaml
device:
  mumu_root: "D:\\Program Files\\Netease\\MuMu"  # 填根目录
  serial: "127.0.0.1:16384"
  instance_index: 0
  prefer_backend: "auto"  # 自动按 maafw -> nemu_ipc -> adb 选最快的

arknights:
  maa_dir: ""  # 可选：玩方舟高速插件时填本机 MAA 目录；玩别的游戏/看视频可留空

brain:
  openai_base_url: "https://api.openai.com/v1"  # 兼容 OpenAI / OpenRouter / 本地 Ollama 等
  openai_api_key: ""
  openai_model: "gpt-4o-mini"
  channel_url: ""  # 或者接自家陪伴体的 HTTP 游戏通道
```

### 4. 先跑两句确认底座健康
```bash
python -m unittest discover -s tests -p "test_*.py" -v   # 13 项离线单测，不碰模拟器
python play.py bench                                     # 实测截屏 / OCR / 5 家 Wiki 连通性
```

---

## 二、怎么让小机“真的自己玩”，而不是脚本代打？

最舒服的分工是**快慢双环**——别让大模型像树懒一样一帧一帧盯屏幕点坐标：

1. **先翻真攻略**（`GET /guide` 或 `python play.py guide --game arknights --query <STAGE>`）：
   - 方舟会一次拿回 **PRTS.wiki 关卡情报** + **`ArknightsGameData` 精确高台/地面格子与 ASCII 地图** + **`prts.maa.plus` 热门作业的完整战术步骤**（真有 `Deploy` 站位和朝向，不只是标题）。
2. **再看懂屏幕**（`GET /screen`）：
   - 通用界面/别的游戏用 `mode=som`：每个文字/按钮上标好 `@1, @2, @3...`，不再心算坐标。
   - 方舟战斗内用 `mode=arknights_tiles&stage=<STAGE>`：用 3D 透视矩阵直接把合法地面格框成**绿色**、合法高台格框成**金色**，**围墙完全不框**。
3. **小机自己定战术**：把想上的干员、格子 `[col, row]`、朝向写成 `playbook.json`。
4. **开打前毫秒校验**（`POST /playbook/validate`）：几毫秒就能拦住“把地面干员放高台”“放围墙上”“2★ 干员误填 1 技能”等低级错误。
5. **交给本机毫秒执行**（`POST /run` 或 `POST /watch_and_act`）：先 `--mode practice` 演习试跑，稳了再 `--formal` 正式开推。
6. **自己写复盘笔记**（`POST /memory/review`）：翻车了记一句教训，下次开打前它自己就能读到并改阵型。

### 给小机准备的常驻掌机服务速查卡

启动一次即可（MuMu 句柄和 GPU OCR 常驻内存，零冷启动）：

```bash
python play.py serve --port 18765
```

本机 HTTP 接口（默认严格只监听 `127.0.0.1:18765`）：

| 方法与路径 | 用途 | 关键参数 / 说明 |
|---|---|---|
| `GET /health` | 体检 | 返回 `backend`（`maafw`/`nemu_ipc`）与 `ocr_backend`（`directml_gpu`） |
| `GET /peek` | 极速小图扫屏（跳过 OCR） | 可选 `?grid=1&width=800&quality=68`；约 `30–75 ms` |
| `GET /screen` | **带视觉标注看图（推荐）** | `?mode=som`（通用 `@编号`）/ `?mode=arknights_tiles&stage=0-9`（3D 合法格框）/ `?mode=grid`（零 OCR 网格+卡槽黄线标尺） |
| `GET /inspect` | OCR 文本 + 像素坐标 | 可选 `?roi=x1,y1,x2,y2` |
| `GET /guide` | 查真攻略 | `?game=arknights&query=<STAGE>`（返回完整 ASCII 地图 + `prts.maa.plus` 精简步骤）；也支持 `fgo` / `genshin` / `starrail` / `reverse1999` |
| `GET /plan` | 地形简报 + 初版草稿 | `?game=arknights&stage=<STAGE>`（草稿仅作参考，高难关建议小机自己改） |
| `GET /memory` | 翻历史战绩与复盘 | `?game=arknights` |
| `POST /open_app` | **启动任意安卓 App** | `{"package": "bilibili"}`（内置别名 `bilibili` / `arknights` / `settings` / `chrome`，也接受合法包名） |
| `POST /keyevent` | **系统按键** | `{"key": "back" \| "home" \| "enter" \| "vol_up" \| "vol_down" \| "esc"}` |
| `POST /playbook/validate` | **开打前先验阵型** | `{stage_id, playbook? \| copilot?}`，不碰模拟器 |
| `POST /run` | 按剧本开打方舟 | `{game: "arknights", stage: "<STAGE>", mode: "practice"\|"formal", playbook?, copilot?}` |
| `POST /watch_and_act` | **任意游戏/App 条件触发快环** | 一次下发 `rules` 和 `stop_when`，本机 ~4 Hz 执行，零云端往返 |
| `POST /memory/review` | 写复盘笔记 | `{game: "arknights", stage_id: "<STAGE>", note: "..."}` |
| `POST /tap` / `POST /swipe` | 单步点按 / 滑动 | 坐标均为真实设备像素 |
| `POST /batch` | 原子批处理 | `{steps: [{action: "tap"\|"swipe"\|"sleep"\|"deploy", ...}]}`；`deploy` 已内置 `PAUSE` 起手按住防漏拖 |

命令行同样能直接跑：

```bash
python play.py guide --game arknights --query <STAGE_ID>
python play.py plan --game arknights --stage <STAGE_ID> --roster "芬,银灰,阿米娅,芙蓉,末药,黑角"
python play.py run --game arknights --stage <STAGE_ID> --playbook my_plan.json --mode practice
```

一份最小可跑的 `my_plan.json` 示例（按实际关卡地图和你的编队替换）：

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

> 别忘了写 `"speed": 2`！不然本机老老实实 1 倍速慢慢打完，虽然一样稳，但多花将近一倍时间。

---

## 三、不止打游戏：把模拟器玩成小机的专属安卓手机

既然电脑里已经多了一台完整的安卓手机，只拿来推图就太亏了。下面这些用法**不需要装 MAA**，直接靠通用底座 + MuMu 原生功能就能玩起来：

### 3.1 一起看哔哩哔哩 / 刷视频追番陪聊
```bash
# 1. 一键打开哔哩哔哩（或任意视频/番剧 App）
curl -X POST http://127.0.0.1:18765/open_app -H "Content-Type: application/json" -d "{\"package\": \"bilibili\"}"

# 2. 用 SoM 看清首页推荐和按钮 @编号，选想看的视频
curl "http://127.0.0.1:18765/screen?mode=som"

# 3. 播放期间用 watch_and_act 自动点掉“跳过片头/跳过广告/青少年模式提示”，
#    并配合定时抓帧 (/peek?grid=0) 让小机边看画面和字幕边跟你吐槽
```
> **严谨说明**：目前视频陪看靠的是**定期抓帧看画面与硬字幕/弹幕**（视觉同步），小机还不能直接“听见”模拟器里面的配音和 BGM；如果想让它连声音一起听懂，需要额外把模拟器的音频输出路由到虚拟声卡再接本地/云端 ASR（欢迎大家一起 PR 补这块！）。

### 3.2 借力 MuMu 模拟器原生黑科技（零代码白嫖）
- **虚拟定位（GPS Mock）**：MuMu 工具栏内置虚拟定位功能——你可以把模拟器坐标设到世界上任何一座城市，配合地图、打卡或 LBS 探索类 App/小游戏，让小机陪你“云旅游 / 在东京塔或冰岛留张合影”。
- **多开器 & `MuMuManager.exe`**：给 `config.yaml` 填不同的 `instance_index`（0、1、2…），就能开出好几台互不打架的小手机——一台挂游戏日常，一台专心刷 B 站/看漫画/收通知。
- **按键映射与宏**：把需要多指操作、连点或音游搓玻璃的动作直接绑到 MuMu 键位上。
- **共享文件夹**：Windows 宿主机和安卓模拟器直接互传梗图、表情包和截图，比来回传文件快得多。
- **ADB 通知与 UI Tree**：对于原生安卓界面（聊天、阅读、工具类 App），除了 OCR 也能直接用 `adb shell dumpsys notification` 或 `uiautomator dump` 读取结构化文字与控件。

### 3.3 回合制、卡牌、文字 AVG 与其他手游
```json
{
  "rules": [
    {
      "id": "skip_popup",
      "once": false,
      "cooldown_sec": 1.2,
      "when": { "text_present": ["点击画面以继续", "跳过", "关闭"] },
      "actions": [{ "action": "tap", "target": "点击画面以继续" }]
    }
  ],
  "stop_when": { "text_present": ["主界面", "EPISODE", "开始游戏"] },
  "max_duration_sec": 20,
  "poll_interval_ms": 250
}
```
> 小提示：`stop_when` 的关键词一定要挑**目标页独有**的词！比如某些失败结算页上的小贴士自带 `"可使用演习"`，如果你把 `"演习"` 填进 `stop_when`，快环会误以为已经回到地图了。

### 15 行代码接一个新游戏 Wiki
```python
from core.guides import GuideManager

gm = GuideManager()
gm.register_mediawiki("mygame", "my-wiki", "https://example.com/api.php", "https://example.com/w/")
```
之后就能走 `GET /guide?game=mygame&query=...`，配合 `games/generic_adapter.py` 和 `memory/<game>/notes.json` 越玩越熟。

---

## 四、如果你家小机住在云端（MCP / Agent 接入建议）

很多人是“本地电脑开 MuMu，AI 伙伴跑在云端”。推荐这样串：

1. **网络只走安全回环隧道**：本机掌机服务只绑定 `127.0.0.1`，云端通过 SSH 反向隧道或内网穿透访问，记得加 Bearer Token 鉴权，**永远不要把模拟器控制端口裸露到公网**。
2. **给云端封装 6 个高层工具就够了**：`game_guide`、`game_screen`、`game_run_plan`、`game_job`（查状态/急停）、`game_watch_and_act`、`game_memory`。
3. **写一句清醒的系统提示**：告诉小机“禁止一帧一帧盲点；先查真攻略和合法格图，写好剧本丢给本机快环跑，打完写复盘”。
4. **注意超时和上下文体积**：具体踩坑见下面的 **#13**。

---

## 五、真机踩坑大全（15 个血泪换来的坑）

1. **MuMu 15 `nemu_connect` 要传根目录，不是 `nx_device\15.0`**  
   传子目录直接返回 `0`（失败），传 `...\MuMu` 立刻返回 `1`（截图 `11 ms`）。
2. **`MaaCore v6.x` 的 `set_connection_extras` 键名必须是 `"MuMuEmulator12"`**  
   写 `"mumu"` 会静默退回 `RawByNc`（`256–342 ms`）；写对后才是 `MumuExtras`（`12–17 ms`）。
3. **2★ 干员不能传 `skill: 1`**  
   `夜刀 / 黑角 / 巡林者 / 杜林 / 12F` 没有 1 技能，传了会报 `cannot use skill index 1`。`compiler.py` 已自动转成 `0`。
4. **局内开场气泡会盖住右上角 `||` 暂停键**  
   一进图就弹剧情对话会把 `||` 挡成 `跳过▸`。**别点 `跳过▸`**（会弹确认框卡死），直接点气泡文字区域 `(0.38w, 0.18h)` 推进。
5. **BWIKI 连发请求容易触发 HTTP 567**  
   `PRTS.wiki`、`prts.maa.plus` 和 `Mooncell` 都很稳；`wiki.biligame.com` 同 IP 连续快查不同子站可能 567。建议留 2–3 秒间隔并走缓存。
6. **`ArknightsGameData` 路由坐标与地图数组上下颠倒**  
   `route.*.row` 是自下而上，`mapData.map[row]` 和 MAA 坐标是自上而下（`array_row = h - 1 - ak_y`）。没翻转会把上下路搞反。
7. **教学关（`TR-*`）有强制高亮与非标尺寸偏移**  
   部分教学关自带脚本遮罩和引导箭头，不能直接套主线通用流；遇到 `TR-*` 建议走引导步骤或手操。
8. **默认 `RapidOCR()` 在大小核 CPU 上卡成 10 秒 + PowerShell `>` 会写坏 PNG**  
   换 `onnxruntime-directml` 能压到 **`360 ms`**；没显卡设 `intra_op_num_threads=4, use_cls=False, det_limit_side_len=480` 也能砍到 `3.3 s`。Windows PowerShell 5.1 下别用 `adb exec-out screencap -p > a.png`（会被转成 UTF-16LE 损坏），用 Python 二进制写。
9. **编队界面的无 `跳过` 提示条吞点击 + 黑帧误截结算图**  
   首次进入部分关卡编队界面会有没有 `跳过▸` 的教学提示条；加 `<0.5 ms` 暗条快检直接点掉。结算截图也要等画面亮度恢复且出现结算文字后再存图。
10. **橙红主调大地图容易误判成“已在战斗中”**  
    只看橙色像素或右上角白字（理智数字也是白的）会在橙红地图背景误触发。战斗快检必须同时校验顶部**暗色 HUD 底条 + 蓝色生命盾牌图标** + 橙色敌方计数图标。
11. **完全暂停（`PAUSE`）状态下快速拖卡经常拖不起来**  
    Unity/方舟在暂停态对“刚碰卡就猛滑走”特别挑剔。卡片起手先按住 **`start_hold_ms ≈ 130 ms`** 再开始拖动，终点停顿 **`end_hold_ms ≈ 90 ms`** 再松手；同时比对拖拽前后卡槽与目标格像素差异，**没放上去就老实返回 `deployed: false`**。
12. **`prts.maa.plus` 列表接口返回的 `actions` 是空的！**  
    `GET /copilot/query` 只返回标题和干员列表；真正具体的部署坐标、朝向、开技能步骤要二次请求 **`GET /copilot/get/<id>`**，并过滤掉大量 `Output` 提示行。
13. **云端 Agent 工具静默超时 & 小上下文模型 `Prompt is too long`**  
    一整局战斗常需 `90–160` 秒。如果宿主 Agent 框架给所有 MCP 工具硬卡 `120 s` 超时，它会在通关前 20 秒强杀断线！  
    - 给长任务工具单独放宽静默超时（例如 `360 s`），或使用异步 `job_id` 查询。  
    - 接偏小上下文模型时，精简 `game_guide` JSON（只留 `ascii_map` 和单行 `steps`）、精简战后 `report_summary` 并缩小预览图（如 `640px`），遇到上下文超长错误自动重置超大会话。
14. **首通战后剧情 & 模拟器调试顶栏会干扰结算 OCR**  
    首通结算页前可能会插一段剧情对话，导致直接截 `05_result.png` 抓到剧情框。另外如果模拟器开了安卓开发者选项的“指针位置”顶栏，文字会压在右上角资源数字上方影响 OCR，记得关掉。
15. **部分社交 App 在模拟器后台挂久会触发风控掉登录**  
    不少主流社交 App 会检测模拟器环境或长期切后台状态并要求重新登录，**别假设登录态永远在线**；使用前先确认账号状态并遵守各平台使用规范，关键提醒可保留多通道备份。

---

## 六、安全护栏原则（`SafetyGuard`）

因为这是你家小机自己的号，我们不把它当小学生管：
- **默认放行**：`抽卡 / 寻访 / 消耗理智 / 使用源石 / 游戏内商店兑换 / 正式关卡`。
- **默认拦截**：真钱支付词（`充值 / 确认支付 / 立即支付 / 微信支付 / 支付宝 / 实名支付`）。
- 试新阵型建议先加 `--mode practice` 演习，稳了再 `--formal`。

---

## 七、现在还缺啥 & 欢迎一起折腾！

这个仓库还是 **v0.2 早期版本**，实测样本有限。下面这些方向都等着大家一起玩出来：

- [ ] 双向音频桥接（模拟器音频输出 → ASR + TTS 注入虚拟麦克风），让一起看视频真正“听得见”
- [ ] 自动识别账号实际拥有的干员与练度，彻底告别手动传 `--roster`
- [ ] 高难关的多波次技能轴、撤退再部署推理
- [ ] `BWIKI` 高频连查限流队列与更稳的退避缓存
- [ ] 补齐 **FGO / 星铁 / 重返未来：1999 / 文字 AVG** 专用轻量适配器，以及 B 站看片/社区冲浪等现成小插件

踩到坑、有新点子、或者想晒自己家小机的战绩，欢迎直接开 **Issue** 或 **PR** —— 这台赛博掌机才刚刚开机，咱们慢慢把它折腾得更好玩！
