# SpireAdvisor Mac 版安装说明（杀戮尖塔 2 AI 辅助）

AI 在游戏里实时给出推荐（HUD + 高亮）。模型是 SpireNet v2.1（6 个角色），推理跑在你本机，不联网上传任何数据。

## 1. 需要什么
- macOS + Steam 版《杀戮尖塔 2》**v0.114.0**（Steam 里选 public-beta 分支；版本不对 mod 不会工作）
- 磁盘约 1.5 GB（Python + PyTorch 约 1 GB，权重约 75 MB/角色）
- 第一次启动要联网（自动装 Python 和 PyTorch，约 5-15 分钟）
- 不用自己装 Python：没有 3.10-3.13 的话会自动下载独立 Python 3.11 到 `~/.spireadvisor/`

## 2. 安装 mod
1. 解压本压缩包，打开「终端」，进入解压出来的文件夹（`cd` 后把文件夹拖进终端窗口，回车）
2. 运行：`sh install_mac.sh`
   - 游戏不在默认 Steam 路径时：`sh install_mac.sh "/你的路径/SlayTheSpire2.app"`
   - mod 会装到 `SlayTheSpire2.app/Contents/MacOS/mods/SpireAdvisor/`
   - 提示「无法写入 app」：系统设置 > 隐私与安全性 > App 管理，打开「终端」，再运行一次

## 3. 放权重
1. 打开 https://github.com/YuuLuo/spirenet/releases/tag/v2.1 ，下载你要玩的角色的 `*-ema.pt`（也可以 6 个全下）
2. 放进：`~/Library/Application Support/SpireAdvisor/models/`（安装脚本已建好；Finder 里按 Cmd+Shift+G 粘贴这个路径）
3. 校验：`sh verify_weights.sh`，每个文件都要显示 `OK`；显示「坏的」就重新下载
4. 同一个角色只放一个文件，游戏里会按当前角色自动切换模型

## 4. 开始玩
1. 从 Steam 启动游戏；第一次会问是否加载 mod，选加载（如提示重启就重启一次）
2. mod 会在后台自动启动推理服务。第一次要装环境，HUD 会显示进度，等它显示已连接
3. 进入一局，HUD 显示 AI 推荐，牌/选项上有高亮

## 5. 快捷键（MacBook 要按住 fn）
| 键 | 作用 |
|---|---|
| F6 | 开/关 高亮 |
| F7 | 简略/详细 HUD |
| F8 | 显示/隐藏 HUD |
| F9 | 帮你点一次 AI 首选（默认关闭，需先在 F11 里打开） |
| F10 | 自动运行 开/关（默认关闭） |
| F11 | 设置菜单（换模型、语言、开 F9 等） |

不按 AI 的推荐自己选也没问题：每一步都按当前局面重新推荐。

## 6. 常见问题
- **HUD 不出现**：确认游戏是 v0.114.0、加载 mod 时选了「加载」、文件夹是 `.../Contents/MacOS/mods/SpireAdvisor/`（里面直接就有 `SpireAdvisor.dll`）
- **一直显示没有模型**：权重放错地方或校验没过，看第 3 步
- **一直卡在安装环境**：看日志 `~/Library/Application Support/SpireAdvisor/server_bootstrap.log`；网络不好可以多启动几次，脚本会换镜像
- **想手动起服务看报错**：终端运行 `sh "<app>/Contents/MacOS/mods/SpireAdvisor/server/start_server.sh" --models-dir "$HOME/Library/Application Support/SpireAdvisor/models"`，看到 `listening on tcp://127.0.0.1:47800` 即正常
- **Intel 芯片 Mac**：如果服务报 numpy 相关错误，在终端运行 `~/.spireadvisor/venv/bin/python -m pip install "numpy<2"` 后重开游戏
- **游戏更新后 mod 消失**：重新运行 `sh install_mac.sh`；权重和设置在 app 外面，不会丢
- **游戏日志里有一些 json 报错**：mod 自带的词表 json 被游戏当成 mod 清单扫描，可以忽略
- **游戏启动后黑屏、不响应**：多半是 Steam 客户端开太久卡住了，和 mod 无关（关掉所有 mod 也一样）。退出 Steam（菜单栏 Steam -> Quit Steam）再重开，然后启动游戏
- **点游戏没反应**：先点一下游戏窗口让它到最前面，被别的窗口挡住时点击不会传给游戏
- **换角色后提示模型加载失败 (torch.int64)**：Apple 显卡 (mps) 加载部分模型会失败；安装脚本默认已设为 CPU (`"server_device": "cpu"`)，CPU 推理速度足够
- **注意存档**：在主菜单打开自动打 (F10) 时，如果有未完成的存档，它会直接"继续"那一局并替你打（甚至可能放弃那一局）。有想自己打完的存档，就先进到对局里再按 F10
- **卸载**：`sh uninstall_mac.sh`；彻底清理再删 `~/Library/Application Support/SpireAdvisor` 和 `~/.spireadvisor`

## 7. 公平说明
- 模型只读取玩家屏幕上能看到的信息（不读牌堆顺序、随机种子、未揭示内容），不改存档、不改随机数
- 默认只给建议；F9 / F10 默认关闭，需要你自己打开
- 多人模式下请遵守房间约定

## 8. 许可
SpireAdvisor 和 SpireNet 都是 MIT 协议（作者 YuuLuo），见 `LICENSE-*.txt` 和 `NOTICE.txt`。本包不含游戏文件和模型权重。
