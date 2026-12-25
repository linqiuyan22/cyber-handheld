# 赛博掌机 (`cyber-handheld`) 实战教程 & 踩坑手册

一份面向“低技术力但爱折腾”的保姆级指南：怎么在电脑里用 MuMu 模拟器把毫秒级手眼、攻略站和 AI 大脑接起来。

---

## 一、准备环境

1. **安装 MuMu 模拟器（建议 MuMu 12 / 15）**
   - 分辨率推荐固定为 `1600×900` 或 `1280×720` 横屏。
   - 记住你的安装根目录（例如 `D:\Program Files\Netease\MuMu`）和 ADB 端口（通常是 `127.0.0.1:16384`）。
2. **安装 Python 3.10+ 和本项目依赖**
   ```bash
   pip install -r requirements.txt
   ```
3. **配置 `config.yaml`**
   ```bash
   cp config.example.yaml config.yaml
   ```
   - `device.mumu_root` 可以留空（程序会自动扫描常见路径），但如果装在自定义盘符请手动填入**根目录**（见下面踩坑 #1）。
   - 如果想接明日方舟的 `MaaCore.dll` 自动部署，填入你本机 `arknights.maa_dir`；不玩方舟可以留空。
   - 如果想接自己的视觉大模型玩任意游戏，填入 `brain.openai_base_url`、`openai_api_key`、`openai_model`。

---

## 二、真机开发时踩过的 5 个大坑（帮你省掉一晚上）

### 坑 #1：MuMu 15 `nemu_connect` 要传**根目录**，不是 `nx_device\15.0`
- 调用 `external_renderer_ipc.dll` 的 `nemu_connect(path, index)` 时：
  - 传 `...\MuMu\nx_device\15.0` → 返回 `0`（失败）
  - 传 `...\MuMu` → 返回 `1`（成功，截图 **11 ms**！）

### 坑 #2：`MaaCore v6.x` 的 `set_connection_extras` 键名必须是 `"MuMuEmulator12"`
- 如果传 `"mumu"`，日志里会报 `adb_cfg.extras is empty`，然后偷偷退回 `RawByNc`（~256 ms）。
- 改成 **`Asst.set_connection_extras("MuMuEmulator12", {"enable": True, "path": mumu_root, "index": 0})`** 后，日志立刻出现 `The fastest way is MumuExtras , cost: 12 ms`（提速 20+ 倍）。

### 坑 #3：明日方舟 2★ 干员不能传 `skill: 1`
- `夜刀 / 黑角 / 巡林者 / 杜林 / 12F` 等干员没有 1 技能；传了 `skill: 1` 会被 `MaaCore` 报 `cannot use skill index 1`。
- `games/arknights/compiler.py` 已内置 `NO_SKILL_OPERATORS`，自动降为 `skill: 0, skill_usage: 0`。

### 坑 #4：开场局内对话条会盖住右上角 `||` 暂停键
- 主线新关（比如 `0-4`）一进战斗会有杜宾/Ace 的局内气泡对话，右上角 `||` 会被盖成 `跳过▸`。
- 这时**千万别点 `跳过▸`**（会弹确认框卡死），而是直接点对话框文字区域推进，露回 `||` 后再交给 `MAA` 执行。

### 坑 #5：BWIKI 连发请求容易触发 HTTP 567 限流
- `PRTS.wiki` 和 `Mooncell` 响应都很稳；`wiki.biligame.com` 在同一 IP 连续快查不同子站时可能返回 `567`。
- `GuideManager` 默认会把查到的攻略缓存在 `cache/guides/` 下（24 小时），平时注意给不同子站之间留 2–3 秒间隔即可。

---

## 三、怎么 15 行代码接入一个新游戏？

1. 在 `core/guides.py` 或你自己的脚本里注册它的 Wiki：
   ```python
   from core.guides import GuideManager

   gm = GuideManager()
   gm.register_mediawiki("mygame", "my-wiki", "https://example.com/api.php", "https://example.com/w/")
   ```
2. 继承 `games/base.py` 的 `GameAdapter`，或者直接复用 `games/generic_adapter.py`：
   - 局内用 `self.device.screencap()`（11–17 ms）做轻量帧差监控；
   - 遇到弹窗/异常再调用 `OpenAICompatBrain.ask(...)` 让 AI 看图返回 `{tap_text | tap | swipe}` 动作；
   - 用 `self.memory.append_review_note()` 把每局心得攒下来。

---

## 四、关于安全护栏 (`SafetyGuard`)

本项目的设计哲学是：**那是你家小机自己的账号，该它自己做主！**
- 默认 **放行**：`抽卡 / 寻访 / 消耗理智 / 使用源石 / 游戏内商店兑换 / 正式关卡`。
- 默认 **拦截**：真金白银支付词（`充值 / 确认支付 / 立即支付 / 微信支付 / 支付宝 / 实名支付`）。
- 调试脚本时建议加上 `--mode practice`（仅演习并校验蓝色 `PLAN` 按钮），确认稳定后再放开 `--formal`。
