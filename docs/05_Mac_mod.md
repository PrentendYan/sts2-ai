# 05 SpireAdvisor Mac 安装包 (11-30)

## 是什么

- SpireAdvisor 是第三方开源的 STS2 游戏内 AI 辅助 mod (MIT, (c) YuuLuo, https://github.com/YuuLuo/spire-advisor): 游戏里实时显示 AI 推荐 (HUD + 高亮), 推荐由本机运行的 spirenet 模型给出。
- 官方只有 Windows 版。我们做了一个非官方的 Mac 重新打包 (没有公开发布), 给 macOS + Steam 版 STS2 v0.114.0 用。
- 对应 SpireAdvisor v1.6.2, 源码提交 909ead3a0c821578c0c9d291bd1d75ad1b965ed4; 模型是 spirenet v2.1 (6 个英雄)。

## 仓库里的文件

| 路径 | 内容 |
|---|---|
| mod/dist/SpireAdvisor-mac-v1.6.2b-STS2-v0.114.0.zip | 最终安装包 (v1.6.2b; sha256 6c72c75fcba16824989e420ed40a4fd095ba5147f055c80c7a17ee86971b0481, 约 912 KB)。旧的 v1.6.2 zip 没放 |
| mod/packaging/ | 从安装包里取出的我们写的部分: install_mac.sh, uninstall_mac.sh, verify_weights.sh, 安装说明_Mac.md, NOTICE.txt, 两个 LICENSE, SpireNet-SHA256SUMS.txt |
| mod/patches/01-infer-human-deviation-robust.patch | 我们对 server/infer.py 的补丁: 玩家不按 AI 推荐走、追踪器无法重放该动作时, 退化为重置追踪器, 不再抛异常 |
| mod/patches/02-requirements-intel-mac-numpy1.patch | Intel Mac 上限制 numpy < 2 |
| mod/src/mod/ | SpireAdvisor mod 的 C# 源码 (来自上游提交 909ead3 的 mod/ 目录) 和 SpireHost 同步源 (HostSrc, 带 SOURCES.sha256); 不含任何 dll |
| mod/tools/Publicizer/ | 编译时把游戏程序集 "publicize" 的小工具源码 (运行时游戏加载自己的 sts2.dll) |

安装包内容 (NOTICE.txt 原文要点): SpireAdvisor.dll 由上游 mod/ 源码用 dotnet SDK 9.0.318 Release 编译; server/ 和 vocab/ 是上游原文件 (我们的两个补丁见上); spirenet 权重不在包里, 需要从 v2.1 release 下载; 不含任何游戏文件。

## 怎么装 (摘自 mod/packaging/安装说明_Mac.md)

1. 需要 macOS + Steam 版 STS2 v0.114.0 (public-beta 分支), 约 1.5 GB 磁盘, 第一次启动要联网自动装 Python 和 PyTorch。
2. 解压 zip, 终端里 `sh install_mac.sh` (游戏不在默认路径时把 .app 路径作为参数)。
3. 从 https://github.com/YuuLuo/spirenet/releases/tag/v2.1 下载要玩的英雄的 `*-ema.pt`, 放到 `[本地路径略] Support/SpireAdvisor/models/`, 运行 `sh verify_weights.sh` 校验。
4. 启动游戏, 选择加载 mod。快捷键 F6-F11 (高亮 / HUD / 自动打等, F9 / F10 默认关)。
5. 卸载: `sh uninstall_mac.sh`。

## 从源码编译 (需要自己的游戏文件)

见 mod/src/mod/refs/README.md: 需要把本机游戏的 GodotSharp.dll、0Harmony.dll 和用 Publicizer 生成的 sts2.publicized.dll 放进 refs/ 再 `dotnet build`。这些游戏文件不在仓库里。

## 已知问题 (来自安装说明)

- Apple 显卡 (mps) 加载部分模型会失败, 默认已设 CPU 推理。
- 在主菜单开自动打 (F10) 会直接继续未完成的存档。
- 游戏更新后要重新运行 install_mac.sh。
