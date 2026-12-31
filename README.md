# 视频下载器 · MGX Edition（Video Downloader）

基于 [Majjcom/BiliDownloader](https://github.com/Majjcom/BiliDownloader)（MIT License）二次开发的 **B 站 + YouTube** 视频下载工具，支持 B 站**已购课程**与国内主流长视频平台，沿用原版朴素的顶部标签页 Qt 界面。

- 源码仓库：<https://github.com/MGX2478/VideoDownloader>
- 程序下载：<https://github.com/MGX2478/VideoDownloader/releases/latest>（`VideoDownloader-vX.X.X.zip`）
- **自动更新**：程序启动时自动检查新版本（24 小时一次，可在「关于」页手动「检查更新」）；确认后自动下载、替换、清理旧版并重启，配置与已下载内容保留

> 本工具仅用于下载自己已购买或有权访问的内容，不提供任何绕过付费/会员鉴权的能力。使用已购课程、大会员清晰度等功能前，请在「设置」中扫码登录自己的 B 站账号。

## 核心功能

| 功能 | 说明 |
| --- | --- |
| B 站视频下载 | BV / AV / MD / EP 号或完整链接，分 P 选集、画质/编码/音轨/弹幕/仅音频 |
| YouTube 下载 | 视频 / 播放列表链接（含 shorts、youtu.be），解析可用分辨率后按 1080P / 4K / 8K 等选择下载；需在「设置」填写代理 |
| 国内长视频 | 腾讯视频 / 芒果TV / 优酷 / 爱奇艺 链接识别与下载；优酷带 you-get 兜底通道；会员内容使用自己的会员账号 Cookie 鉴权 |
| 已购课程 | `cheese/play/ss*`、`cheese/play/ep*`，「我的课程」拉取已购列表并批量下载 |
| 批量解析 | 收藏夹、合集/系列、UP 主空间投稿链接，选集后批量入队 |
| 多线程分片 | 单文件 1~8 线程 Range 分片下载，速度更快 |
| 断点续传 | 检查点记录分片进度，网络中断后可继续；失败自动重试 |
| 智能跳过 | 目标成品已存在时自动跳过，可配置命名模板 |
| 登录安全 | 二维码登录，Cookie 使用本机 DPAPI + AES 加密保存 |
| 错误诊断 | 未处理异常写入 `data/error.log` 并弹窗提示，便于排查启动/登录问题 |
| CLI | `--headless` 无头模式，JSON 输出，便于脚本与 Agent 集成；`--proxy` 指定 YouTube 代理 |

## YouTube 使用说明

1. 在「设置」→「YouTube」→「代理地址」填写本机代理（如 `http://127.0.0.1:7890`，端口以你的代理软件为准）；
2. 在「输入」页粘贴 YouTube 视频 / 播放列表链接，解析后选择分辨率（最高可用 / 8K / 4K / 2K / 1080P…），加入下载队列；
3. 仅音频选项同样适用于 YouTube（下载 m4a 音轨）。

## 国内长视频（腾讯视频 / 爱奇艺 / 芒果TV / 优酷）使用说明

1. 直接粘贴视频播放页链接（如 `v.qq.com/x/cover/.../....html`、`v.youku.com/v_show/id_*.html`、`mgtv.com/b/.../*.html`、`iqiyi.com/v_*.html`），解析后选择画质加入队列；
2. 免费视频无需登录即可下载；**会员视频需使用你自己已开通会员的账号**：在「设置」→「会员账号 Cookie」选择「从浏览器读取」（需已登录对应平台的会员账号），或导出 cookies.txt 后填入路径；
3. 画质档位来自各平台返回的可用清晰度（如优酷 1080P / 超清 / 高清 / 标清）；
4. 平台现状说明：
   - 腾讯视频、芒果TV：yt-dlp 通道正常；
   - 优酷：yt-dlp 通道在部分网络环境会被服务端风控（-6004），程序会自动切换 you-get 兜底通道（HLS 经 ffmpeg 合并为 MP4）；
   - 爱奇艺：其站点接口近期变动，当前解析通道（含 iq.com 国际版）暂不可用，程序会给出明确提示，腾讯/优酷/芒果不受影响；
5. 本工具不提供任何绕过付费、DRM 或会员鉴权的能力；受 DRM 保护的内容无法下载。

## 目录结构

```
BiliDownloader/
├── src/
│   ├── main.py            # 入口（GUI / --headless）
│   ├── cli.py             # 无头 CLI
│   ├── config.py          # 配置与登录凭据
│   ├── core/              # 链接解析、API、下载引擎、YouTube(yt-dlp)、文件管理
│   ├── ui/                # 仿原版经典 Qt 界面（顶部标签页）
│   └── vendor/            # 上游 MIT 模块（bili_api / xml2ass）
├── ffmpeg/ffmpeg.upx.exe  # 音视频合并依赖
├── icon/icon.ico          # MGX 定制版图标
├── _runtime/py310/        # 本地 Python 3.10 便携运行时（含依赖）
├── tools/make_assets.py   # 图标生成脚本
└── build.bat              # 打包脚本（产物 dist\VideoDownloader\VideoDownloader.exe）
```

## 开发与运行

```bat
:: 直接使用便携运行时启动
_runtime\py310\python.exe src\main.py

:: 无头模式示例（B 站）
_runtime\py310\python.exe src\main.py --headless --mode download --url "BV1GJ411x7h7" --info --list-episodes --list-formats

:: 无头模式示例（YouTube）
_runtime\py310\python.exe src\main.py --headless --mode download --url "https://www.youtube.com/watch?v=xxxx" --info --list-formats --proxy http://127.0.0.1:7890 --quality 1080 --download

:: 打包为 dist\VideoDownloader\VideoDownloader.exe，随后压缩 dist\VideoDownloader 发布为 GitHub Release 资产 VideoDownloader-vX.X.X.zip
build.bat
```

也可使用 Visual Studio 2022 打开 `BiliDownloader.sln`（Python 项目可通过「Python 环境」加载本目录 `_runtime\py310`）进行源码编辑与调试。

## 许可证

MIT License。保留原作者 `Majjcom` 版权声明，并追加 `MGX` 修改部分版权声明，详见 [LICENSE](LICENSE)。
