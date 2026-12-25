# 赛博掌机（`cyber-handheld`）上手教程

这份教程写给两个人看：**一个负责搭环境的你**，和**一个准备自己上手玩的 AI 伙伴（小机）**。

照着走一遍，不用买备用机，就能在电脑里用 MuMu 模拟器把 **11 ms 截屏**、**360 ms 显卡 OCR**、**查攻略**、**自己写打法**和**复盘记笔记**串成一整套流程。

---

## 一、先给小机把掌机搭起来

### 1. 装 MuMu 模拟器
- 推荐 **MuMu 12 / 15**，横屏分辨率固定 `1600×900` 或 `1280×720`。
- 记下安装**根目录**（比如 `D:\Program Files\Netease\MuMu`）和 ADB 端口（通常是 `127.0.0.1:16384`）。

### 2. 装依赖，顺手把 OCR 切到显卡
```bash
pip install -r requirements.txt

# Windows 有独显或核显的话，换成 DirectML 版，OCR 直接从 10 秒变 0.36 秒：
pip uninstall -y onnxruntime
pip install onnxruntime-directml
```

### 3. 配好 `config.yaml`
```bash
cp config.example.yaml config.yaml
```
`config.yaml` 已经被 `.gitignore` 忽略，放心填自己的本地路径：

```yaml
device:
  mumu_root: "D:\\Program Files\\Netease\\MuMu"  # 填根目录，别填 nx_device\15.0
  serial: "127.0.0.1:16384"
  instance_index: 0
  prefer_backend: "auto"  # 自动按 maafw -> nemu_ipc -> adb 选最快的

arknights:
  maa_dir: "path/to/maa/app"  # 玩方舟就填本机 MAA 目录；不玩可留空

brain:
  openai_base_url: "https://api.openai.com/v1"  # 兼容 OpenAI / OpenRouter / Qwen-VL / Ollama
  openai_api_key: ""
  openai_model: "gpt-4o-mini"
  channel_url: ""  # 或者接你自家陪伴体的 HTTP 游戏通道
```

### 4. 先跑两句确认底座没问题
```bash
python -m unittest tests/test_suite.py -v   # 离线 8 项测试，确认逻辑全通
python play.py bench                         # 实测截屏 / OCR / 5 家 Wiki 连通性
```

---

## 二、怎么让小机“真的自己玩”，而不是脚本代打？

最舒服的玩法是把**手脚（慢活和重复动作）留给本机**，把**判断、写打法、复盘留给小机**：

1. **看一眼当前画面**（`inspect` / `GET /inspect`，热启动 ~350 ms）
2. **查这一关的情报**（`guide` / `GET /guide`，以及 `plan` / `GET /plan` 看地形、航线、初始费、部署上限和 `prts.maa.plus` 社区参考）
3. **小机自己写一份 `playbook.json`**（不用死板套预设，想上谁、放哪格、朝哪边，自己定）
4. **本地先校验格子合法性**（`POST /playbook/validate`，几毫秒就知道有没有把近战放高台、或者把 2★ 干员写错技能）
5. **开打**：先 `--mode practice` 演习试跑（强制校验蓝色 `PLAN` 按钮），稳了再 `--formal` 正式推关
6. **自己写一句战后复盘**（`POST /memory/review`），下次打开还能记得当时怎么过的

### 给小机 / AI 伙伴的掌机速查卡

启动常驻服务（启动一次，MuMu 句柄和 GPU OCR 常驻内存，零冷启动）：

```bash
python play.py serve --port 18765
```

本机 HTTP 接口（全部只监听 `127.0.0.1:18765`）：

| 方法与路径 | 用途 | 关键参数 / 返回 |
|---|---|---|
| `GET /health` | 看掌机活没活着 | 返回 `backend`（`maafw`/`nemu_ipc`）与 `ocr_backend`（`directml_gpu`） |
| `GET /inspect` | 看一眼当前屏幕 | 可选 `?roi=x1,y1,x2,y2`；返回 `cap_ms`、`ocr_ms`、文字与坐标列表 |
| `GET /guide?game=arknights&query=0-7` | 查公开 Wiki 攻略 | 支持 `arknights` / `fgo` / `genshin` / `starrail` / `reverse1999` |
| `GET /plan?game=arknights&stage=0-7` | 看地形简报与自动参考阵 | 返回 `briefing`、`prts_plus_refs` 和通过校验的参考 `copilot` |
| `GET /memory?game=arknights` | 翻以前的笔记与战绩 | 返回 `stages`、`reviews`、`runs` |
| `POST /playbook/validate` | **开打前先验自己的方案** | `{stage_id, playbook? \| copilot?}`，不碰模拟器 |
| `POST /run` | 按自己的方案开打 | `{game: "arknights", stage: "0-7", mode: "practice"\|"formal", playbook?, copilot?}` |
| `POST /memory/review` | 记一条自己的战后复盘 | `{game: "arknights", stage_id: "0-7", note: "..."}` |
| `POST /tap` / `POST /swipe` | 通用点按与滑动 | `{x, y}` 或 `{x1, y1, x2, y2, duration_ms}` |

如果你更喜欢命令行，也可以直接跑（`--playbook` 支持 `playbook` 格式或 MAA `copilot` JSON）：

```bash
python play.py plan --game arknights --stage 0-7
python play.py run --game arknights --stage 0-7 --playbook my_plan.json --mode practice
```

一份最小可跑的 `my_plan.json` 长这样：

```json
{
  "speed": 2,
  "summary": "0-7 感染：双近战堵单路，阿米娅提前克重甲",
  "rules": [
    { "id": "b1", "action": { "type": "deploy", "operator": "夜刀", "tile": [3, 3], "direction": "right" } },
    { "id": "b2", "action": { "type": "deploy", "operator": "银灰", "tile": [2, 3], "direction": "right" } },
    { "id": "m1", "action": { "type": "deploy", "operator": "芙蓉", "tile": [3, 2], "direction": "down" } },
    { "id": "c1", "action": { "type": "deploy", "operator": "阿米娅", "tile": [5, 2], "direction": "left" } }
  ]
}
```

> 小提示：如果不传 `--playbook` 且记忆里也没存这一关，`cyber-handheld` 也会自动调用 `planner.py` 根据开源地图数据排一份能打的阵型。你随时可以拿这份阵型当草稿改。

---

## 三、实机跑出来的速度和战绩

同一台笔记本实测（Windows 11 + MuMu 15 + RTX 3050 Ti）：

| 环节 | 优化前 | 优化后 | 提速 |
|---|---:|---:|---:|
| 截屏 | ADB `796.47 ms` | `maafw 17.64 ms` / `nemu_ipc 11.07 ms` | **45–72×** |
| 全屏 OCR（`1280×720`） | 默认 CPU `10,340 ms` | DirectML GPU **`360.4 ms`** | **28.7×** |
| 右上角 ROI OCR | 默认 CPU `4,751 ms` | DirectML GPU **`292.6 ms`** | **16.2×** |
| 战斗/对话气泡盯屏 | 扫 OCR `4.7 s/次` | 像素/HUD 快检 **`< 0.5 ms`** | **>9,000×** |
| 战前自动排阵 | 手写 JSON | `planner.py` **`6.3–13.4 ms`** | 开局秒知怎么打 |

明日方舟实机进度（已从 `0-3` 推到 **`0-7` 蓝标通关、博士 LV 2、解锁 `TR-6`**）：

- **`0-3 追击`**（演习）：★★★ 通关，`MumuExtras 12 ms`
- **`TR-3 精确打击`**（教学）：首通拿 `杰西卡`
- **`0-4 混战`**（正式）：★★★ 首通，源石 +1，`8/8` 部署
- **`TR-4 小队先锋`**（教学）：首通拿 `芬`
- **`0-5 腐化`**（正式）：首通蓝标，解锁 `0-6`
- **`0-6 强击`**（正式，零手写自动排阵 `6.3 ms`）：首通蓝标，`8/8` 部署，`87.67 s`，`MumuExtras 13 ms`，0 报错 / 0 警告，解锁 `TR-5`
- **`TR-5 源石技艺`**（教学）：首通拿 `杜林`，解锁 `0-7`
- **`0-7 感染`**（正式，零手写自动排阵 `13.4 ms`）：首通蓝标（博士 LV 1 → 2），`8/8` 部署，`84.25 s`，`MumuExtras 12 ms`，0 报错 / 0 警告，解锁 `TR-6`

---

## 四、真机开发踩过的 9 个坑（帮你少熬两个夜）

1. **MuMu 15 `nemu_connect` 要传根目录，不是 `nx_device\15.0`**  
   传子目录直接返回 `0`（失败），传 `...\MuMu` 立刻返回 `1`（截图 `11 ms`）。
2. **`MaaCore v6.x` 的 `set_connection_extras` 键名必须是 `"MuMuEmulator12"`**  
   写 `"mumu"` 会静默退回 `RawByNc`（`256–342 ms`）；写对后才是 `MumuExtras`（`12–13 ms`）。
3. **2★ 干员不能传 `skill: 1`**  
   `夜刀 / 黑角 / 巡林者 / 杜林 / 12F` 没有 1 技能，传了会报 `cannot use skill index 1`。`compiler.py` 已自动转成 `0`。
4. **局内开场气泡会盖住右上角 `||` 暂停键**  
   新关经常一进图就弹剧情对话，把 `||` 挡成 `跳过▸`。**别点 `跳过▸`**（会弹确认框卡死），直接点气泡文字区域 `(0.38w, 0.18h)` 推进。
5. **BWIKI 连发请求容易触发 HTTP 567**  
   `PRTS.wiki`、`prts.maa.plus` 和 `Mooncell` 都很稳；`wiki.biligame.com` 同 IP 连续快查不同子站可能 567。建议留 2–3 秒间隔，走本地缓存。
6. **`ArknightsGameData` 路由坐标与地图数组上下颠倒**  
   `route.*.row` 是自下而上，`mapData.map[row]` 和 MAA 坐标是自上而下（`array_row = h - 1 - ak_y`）。没翻转会把上路和下路搞反。
7. **教学关（`TR-3` / `TR-4` / `TR-5`）有强制高亮与非标尺寸偏移**  
   这类教学关有脚本引导遮罩，不能直接套主线通用流；遇到 `TR-*` 建议保留手动或专用引导步骤。
8. **默认 `RapidOCR()` 在 16 线程大小核 CPU 上会卡成 10 秒 + PowerShell `>` 会写坏 PNG**  
   换 `onnxruntime-directml` 能压到 **`360 ms`**；没显卡的话设 `intra_op_num_threads=4, use_cls=False, det_limit_side_len=480` 也能砍到 `3.3 s`。另外 Windows PowerShell 5.1 下别用 `adb exec-out screencap -p > a.png`（会被写坏成 UTF-16LE），用 Python 二进制写或 `play.py inspect --save`。
9. **编队界面的“助战干员”提示条没有 `跳过` 按钮 + 结算黑帧过渡**  
   推到 `0-7` 时，编队页面会弹出无 `跳过▸` 的 PRTS 提示条吞掉点击；现在进图循环里加上了 `<0.5 ms` 暗条快检直接点掉。同时结算截图也会等画面亮度超过阈值且出现结算文字后再存图，不再抓到过场黑屏。

---

## 五、接别的游戏与安全护栏

### 15 行代码接一个新游戏
1. 在 `GuideManager` 里注册它的 MediaWiki API：
   ```python
   from core.guides import GuideManager

   gm = GuideManager()
   gm.register_mediawiki("mygame", "my-wiki", "https://example.com/api.php", "https://example.com/w/")
   ```
2. 复用 `games/generic_adapter.py` 或继承 `games/base.py`：平时用 `<0.5 ms` 像素/模板盯屏，遇到新界面再叫视觉大模型看图决策，每局结束把心得存进 `memory/<game>/notes.json`。

### 安全护栏原则（`SafetyGuard`）
那是你家小机自己的账号，该它自己做主：
- **默认放行**：`抽卡 / 寻访 / 消耗理智 / 使用源石 / 游戏内商店兑换 / 正式关卡`。
- **默认拦截**：真钱支付词（`充值 / 确认支付 / 立即支付 / 微信支付 / 支付宝 / 实名支付`）。
- 试新阵型时推荐先加 `--mode practice`，确认稳了再放开 `--formal`。
