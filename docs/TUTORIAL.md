# 赛博掌机 (`cyber-handheld`) 实战教程 & 踩坑手册

一份面向“低技术力但爱折腾”的保姆级指南：怎么在电脑里用 MuMu 模拟器把 **11 ms 截屏**、**360 ms 显卡 OCR**、**开打前自动排阵**、**攻略站**和 **AI 大脑** 串成一台给自家小机玩的专属掌机。

---

## 一、从零搭台（Windows + MuMu 15）

### 1. 准备模拟器
- 建议安装 **MuMu 模拟器 12 / 15**，固定横屏 **`1600×900`** 或 **`1280×720`**。
- 记下安装**根目录**（例如 `D:\Program Files\Netease\MuMu`）和 ADB 端口（通常是 `127.0.0.1:16384`）。

### 2. 安装 Python 依赖 & 开启 GPU OCR 加速（强烈推荐！）
```bash
pip install -r requirements.txt
# 如果电脑有独显或支持 DirectML 的核显，把纯 CPU 版 onnxruntime 换成 DirectML 版：
pip uninstall -y onnxruntime
pip install onnxruntime-directml
```
> 实测（RTX 3050 Ti）：全屏 `1280×720` RapidOCR 直接从 **`10,340 ms` 降到 `360.4 ms`**（提速 **28.7 倍**）！

### 3. 配置 `config.yaml`（已被 `.gitignore` 忽略）
```yaml
device:
  mumu_root: "D:\\Program Files\\Netease\\MuMu"  # 填根目录！不要填 nx_device\15.0
  serial: "127.0.0.1:16384"
  instance_index: 0
  prefer_backend: "auto"  # 自动按 maafw -> nemu_ipc -> adb 降级

arknights:
  maa_dir: "path/to/maa/app"  # 可选：玩方舟接 MaaCore 自动部署

brain:
  openai_base_url: "https://api.openai.com/v1"  # 兼容 OpenAI/OpenRouter/Qwen-VL/Ollama
  openai_api_key: ""
  openai_model: "gpt-4o-mini"
  channel_url: ""  # 或者接你自家陪伴体的 HTTP 游戏通道
```

### 4. 核心 CLI 命令一览
```bash
python play.py bench                                  # 全量测速 + 5 家 Wiki 连通性基准
python play.py inspect --save runs/now.png            # 看一眼当前画面（任何游戏或桌面）
python play.py guide --game fgo --query 阿尔托莉雅      # 查任意游戏 Wiki 攻略
python play.py plan --game arknights --stage 0-6      # 开打前自动读图 + 查作业 + 排阵
python play.py serve --port 18765                     # 启动常驻掌机服务（零冷启动）
python play.py run --game arknights --stage 0-6 --formal  # 没写攻略也直接开打
```

---

## 二、把你家小机接进来（两种接法）

### 接法 A：直接接任意视觉大模型（最省事）
设置环境变量或填入 `config.yaml` 的 `brain.openai_*`，支持 OpenAI、OpenRouter、通义千问 VL、Gemini OpenAI 兼容端点、以及本地 Ollama 多模态模型：
```powershell
$env:OPENAI_API_KEY="your_key"
$env:OPENAI_MODEL="gpt-4o-mini"
python play.py run --game generic --goal "点掉公告弹窗并进入主界面" --watch-sec 20
```

### 接法 B：接你自家陪伴体的 HTTP 游戏通道 + 常驻掌机服务
1. 先起常驻掌机后台：`python play.py serve --port 18765`
   - `GET /health` → `{ok, backend, ocr_backend, uptime_sec}`
   - `GET /inspect` → 热启动截屏 + GPU OCR（实测总耗时 **`344–364 ms`**！）
   - `GET /plan?game=arknights&stage=0-6` → 返回战前简报 + 合法校验后的部署方案（实测缓存态 **`33.5 ms`**）
   - `POST /tap` `{x, y}`、`POST /swipe` `{x1, y1, x2, y2, duration_ms}`
2. 或者在 `config.yaml` 填入 `brain.channel_url`，`core/brain.py` 会把战况、截图 base64 和攻略摘要 POST 过去，约定返回：
   ```json
   {
     "summary": "发现双通道 + 无人机，先双先锋堵门再上中央防空",
     "immediate_actions": [{ "type": "tap", "x": 640, "y": 360 }],
     "review_notes": "本局 0 漏怪，下局可优先上领主"
   }
   ```

---

## 三、实机跑出来的成绩单（`0-3` → `TR-5` 解锁）

| 关卡 | 模式 | 方案来源 | 结果 | 关键指标 / 收获 |
|---|---|---|---|---|
| `0-3 追击` | 演习 | 5 人示例 | **★★★ 通关** | `MumuExtras 12 ms`、0 警告 |
| `TR-3 精确打击` | 教学 | 引导+执行 | **首通** | 获 4★ `杰西卡`，解锁 `0-4` |
| `0-4 混战` | 正式 | 8 人预设 | **★★★ 首通** | 源石 +1、`8/8` 部署、`MumuExtras 12 ms`，解锁 `TR-4` |
| `TR-4 小队先锋` | 教学 | 引导+实机 | **首通** | 获 3★ `芬`，解锁 `0-5` |
| `0-5 腐化` | 正式 | 实机通关 | **首通** | 地图蓝标点亮，解锁 `0-6` |
| **`0-6 强击`** | **正式** | **纯自动排阵（`planner.py`）** | **首通** | **`6.3 ms` 生成双线 8 人阵、`8/8` 零失误、`87.67 s`、`MumuExtras 13 ms`、0 报错 / 0 警告，解锁 `TR-5 源石技艺`** |

### 速度优化前后对比（同一台笔记本实测）
| 环节 | 优化前 | 优化后 | 提速 |
|---|---:|---:|---:|
| 截屏 | ADB `796.47 ms` | `maafw 17.64 ms` / `nemu_ipc 11.07 ms` | **45–72×** |
| 全屏 OCR (`1280×720`) | 默认 CPU `10,340 ms` | DirectML GPU **`360.4 ms`** | **28.7×** |
| 右上角 ROI OCR | 默认 CPU `4,751 ms` | DirectML GPU **`292.6 ms`** | **16.2×** |
| 战斗/气泡热环盯屏 | 调 OCR `4.7 s/次` | 像素/HUD 快检 **`< 0.5 ms`** | **>9,000×** |
| 战前排阵 | 手写 JSON | `planner.py` **`6.3 ms`** | 开局秒知怎么打 |

---

## 四、真机开发踩过的 8 个血泪大坑（帮你省掉两整晚）

### 坑 #1：MuMu 15 `nemu_connect` 要传**根目录**，不是 `nx_device\15.0`
- 传 `...\MuMu\nx_device\15.0` → 返回 `0`（失败）
- 传 `...\MuMu` → 返回 `1`（成功，截图 **11 ms**！）

### 坑 #2：`MaaCore v6.x` 的 `set_connection_extras` 键名必须是 `"MuMuEmulator12"`
- 传 `"mumu"` 会偷偷退回 `RawByNc`（`256–342 ms`）。
- 改成 `Asst.set_connection_extras("MuMuEmulator12", {"enable": True, "path": mumu_root, "index": 0})` 后，立刻命中 **`MumuExtras , cost: 12–13 ms`**。

### 坑 #3：明日方舟 2★ 干员不能传 `skill: 1`
- `夜刀 / 黑角 / 巡林者 / 杜林 / 12F` 等没有 1 技能；传了会报 `cannot use skill index 1`。
- `games/arknights/compiler.py` 已自动降为 `skill: 0, skill_usage: 0`。

### 坑 #4：开场/局中对话气泡会盖住右上角 `||` 暂停键
- 新关开局经常有 `跳过▸` 对话条，**千万别点 `跳过▸`**（会弹确认框卡死 `MAA`），而是直接点气泡文字区域 `(0.38w, 0.18h)` 推进。

### 坑 #5：BWIKI 连发请求容易触发 HTTP 567 限流
- `PRTS.wiki`、`prts.maa.plus` 和 `Mooncell` 都很稳；`wiki.biligame.com` 同 IP 连续快查不同子站可能返回 `567`。
- `GuideManager` 默认缓存 24 小时，建议多站查询间留 2–3 秒间隔。

### 坑 #6：`ArknightsGameData` 路由坐标与地图数组上下颠倒！
- `route.startPosition.row` / `endPosition.row` 是**自下而上 (`ak_y`)**；
- `mapData.map[row]` 和 `MAA` 部署坐标是**自上而下 (`array_row = h - 1 - ak_y`)**。
- 不做翻转，排阵器会把上路当成下路、狙击朝外打空气！`games/arknights/planner.py` 已统一转换并在开打前做 `validate_copilot_tiles()` 校验。

### 坑 #7：教学关（`TR-3` / `TR-4`）有强制高亮蒙层与非标尺寸偏移
- 部分教学关的 `MAA` TilePack 与原图有列偏移，且存在必须按高亮框拖拽的交互步骤，不能无脑套用主线通用流。遇到 `TR-*` 建议保留 `skip_tile_validate` 或走专用引导点击。

### 坑 #8：默认 `RapidOCR()` 在 16 线程大小核 CPU 上会卡成 10 秒 + PowerShell `>` 会写坏 PNG！
- **OCR 卡顿**：`RapidOCR` 默认 `intra_op_num_threads=-1`，在 Intel 大小核笔记本上疯狂抢锁 → 全屏 `10.34 s`！换 `onnxruntime-directml` 后直接变 **`360 ms`**；就算没显卡，设 `intra_op_num_threads=4, use_cls=False, det_limit_side_len=480` 也能砍到 `3.3 s`。
- **PowerShell `>` 陷阱**：在 Windows PowerShell 5.1 里千万别用 `adb exec-out screencap -p > a.png`——它会把二进制 PNG 按 UTF-16LE 重定向写坏！请用 Python `Path.write_bytes()` 或 `python play.py inspect --save a.png`。

---

## 五、下一关怎么交给你家小机自己打？（以 `TR-5` / `0-7` 为例）

1. **先让小机看地形和社区参考（不花理智）**：
   ```bash
   python play.py plan --game arknights --stage 0-7
   ```
   输出会给出：地图尺寸、初始费、部署上限、几条地面通道、有没有无人机、`prts.maa.plus` 热门参考阵容，以及一份 **100% 通过格子校验** 的初版方案。
2. **让小机根据自己的性格/练度微调，先演习后正式**：
   ```bash
   python play.py run --game arknights --stage 0-7 --mode practice
   # 确认稳了再正式开推（或者直接放手让它用自己账号推）：
   python play.py run --game arknights --stage 0-7 --formal
   ```
3. **打完自动记进 `memory/arknights/notes.json`**：下次再打同一关，直接走记忆经验 + 秒级执行。

---

## 六、怎么 15 行代码接入一个新游戏？

1. 注册该游戏的公开 Wiki（只要支持 MediaWiki API 都能直接接）：
   ```python
   from core.guides import GuideManager

   gm = GuideManager()
   gm.register_mediawiki("mygame", "my-wiki", "https://example.com/api.php", "https://example.com/w/")
   ```
2. 复用 `games/generic_adapter.py` 或继承 `games/base.py` 的 `GameAdapter`：
   - 盯屏优先走 `<1 ms` 像素/模板检测；
   - 遇到新弹窗或需要策略判断再调 `OpenAICompatBrain.ask(...)` 看图决策；
   - 用 `self.memory.append_review_note()` 把每局心得攒下来。

---

## 七、关于安全护栏 (`SafetyGuard`)

本项目的设计哲学是：**那是你家小机自己的账号，该它自己做主！**
- 默认 **放行**：`抽卡 / 寻访 / 消耗理智 / 使用源石 / 游戏内商店兑换 / 正式关卡`。
- 默认 **拦截**：真金白银支付词（`充值 / 确认支付 / 立即支付 / 微信支付 / 支付宝 / 实名支付`）。
- 调试新策略时建议加 `--mode practice`（强校验蓝色 `PLAN` 演习按钮），稳定后再放开 `--formal`。
