# PDFNest 交接文档

更新日期：**2026-12-03**。下一位开发者（换账号后的新会话）先读本文件，再读 `.agents/memory.md`（防回归约束，未进 Git）和 `CHANGELOG.md`。

## 1. 项目目标

PDFNest 是一个 Windows + macOS 桌面 PDF 阅读器：阅读时在页面上做高亮、下划线和 Markdown 笔记，笔记存在 PDF 之外；可通过 iCloud/OneDrive/Dropbox 中的数据文件夹在 PC 和 Mac 之间同步，并可与 Obsidian 双向联动。

## 2. 当前进度

- **最新版本：0.3.6**（提交 `741850b`，标签 `v0.3.6`，已推送）。GitHub Release `v0.3.6` 已发布，含 4 个文件：`PDFNest-0.3.6-windows-x64.exe` / `.zip`、`PDFNest-0.3.6-macos-arm64.dmg`、`PDFNest-0.3.6-macos-x86_64.dmg`。仓库：`https://github.com/Karrhe/PDFNest`，分支 `main`。
- **Windows**：PyInstaller 构建，本机可构建，也由 GitHub Actions 构建。数据默认在 exe 旁边的 `.local-data\`。
- **macOS**：只能在 Mac 或 GitHub Actions 上构建（PyInstaller 不能交叉编译）。arm64 + x86_64 两个 dmg；用户的 Mac 是 **Intel**，要用 `x86_64` 版。应用只做了 ad-hoc 签名、未公证，首次打开需右键 → 打开，或 `xattr -dr com.apple.quarantine /Applications/PDFNest.app`。需要 macOS 14+。数据在 `~/Library/Application Support/PDFNest/`。
- **测试**：0.3.6 时 422 个测试全部通过（Windows，Qt offscreen）。0.3.6 的同步与回链修复**尚未在真实 PC + Mac + iCloud 环境下验证**。

### 运行与构建

```powershell
# 环境（Windows，Python 3.14 的 .venv）
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 运行
.\.venv\Scripts\python.exe -m pdf_notes_reader.main

# 测试（约 1 分钟）
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider

# Windows 本地构建，输出在 release\
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\scripts\build_windows_exe.ps1
```

Mac 本地构建：`bash scripts/build_macos_app.sh`（见 README “macOS App Release”）。

### 发布流程（用户希望由 Claude 完成）

1. 改 `pyproject.toml` 和 `src/pdf_notes_reader/__init__.py` 中的版本号，在 `CHANGELOG.md` 顶部加条目。
2. 提交、推送 `main`。
3. 打附注标签并推送：`git tag -a v0.3.7 -m "PDFNest 0.3.7"`，`git push origin v0.3.7`。
4. `.github/workflows/release.yml` 自动构建 Windows + 两种 Mac 版本并上传到该标签的 Release。可在 Actions 页面查看进度（本机没有 `gh` CLI，可用 `curl https://api.github.com/repos/Karrhe/PDFNest/releases` 查询）。

## 3. 关键文件和目录

| 路径 | 作用 |
|---|---|
| `src/pdf_notes_reader/app.py`, `main.py` | 入口；单实例、`pdfnest://` 链接和 macOS `QFileOpenEvent` |
| `src/pdf_notes_reader/ui/main_window.py` | 主窗口（最大的文件），阅读、笔记、库、Obsidian 同步的 UI 逻辑 |
| `src/pdf_notes_reader/ui/` | canvas、笔记/目录/历史面板、设置对话框、样式 |
| `src/pdf_notes_reader/pdf/` | 打开文档、渲染缓存、渲染子进程、文本、搜索、安全写目录（`outline_writer.py`） |
| `src/pdf_notes_reader/notes.py` | 笔记本存储、`pdf_key` 解析（相对路径 / 指纹）、数据目录、`machine_id` |
| `src/pdf_notes_reader/sync_store.py` | 多电脑同步核心：每台电脑只写自己的副本 `X.json.sync/<machine id>.json`，读取时按记录合并，删除用墓碑 |
| `src/pdf_notes_reader/history.py`, `library.py` | 书库列表（每台电脑各自的 PDF 路径）与文件夹/归档 |
| `src/pdf_notes_reader/settings.py` | 共享偏好 `user_config.json` + 本机设置 `.local-data/machine_settings.json` |
| `src/pdf_notes_reader/storage_migration.py` | 数据迁移；迁移状态存本机，不进共享目录 |
| `src/pdf_notes_reader/portable.py` | 跨系统路径、iCloud 占位文件、云盘冲突副本识别与合并 |
| `src/pdf_notes_reader/services/obsidian.py`, `url_scheme.py` | Obsidian vault 同步、`pdfnest://` 链接、Windows 注册表登记 |
| `tests/` | pytest；`test_cloud_sync.py` 用两个文件夹模拟 PC 与 Mac |
| `scripts/` | Windows/macOS 构建脚本、图标、基准测试 |
| `.github/workflows/release.yml` | 推送 `v*` 标签时构建并发布 |
| `docs/KNOWN_ISSUES.md` | 问题登记表（截至 0.3.0，部分条目已过时，见第 6 节） |
| `.agents/memory.md` | 用户反馈过的体验问题与防回归约束（被 `.gitignore` 忽略，只在本机） |
| `对话记录/` | 之前各会话的导出记录（未进 Git） |

## 4. 已做的决定和用户偏好

- 用户用英文提需求；希望 Claude 直接完成提交、推送和发布（“I quit, you do it”）。每次改动都升版本号并写 CHANGELOG。
- 用户要能直接下载安装的文件：每个版本都要在 GitHub Release 上有 Windows exe/zip 和 Mac dmg。
- 同步方式：数据文件夹放在云盘里，由云盘同步。**不能有两台电脑写同一个文件**，否则云盘会产生冲突副本（用户明确不喜欢数据目录里一堆 `xxx 2.json`）。因此：
  - 库、书列表、笔记、书签走 `sync_store` 的每机副本；
  - `user_config.json` 只有共享偏好真的改变时才写；窗口大小、各类文件夹路径存本机；
  - `migration_state.json` 存本机；
  - 每本书在每台电脑可以放在不同路径（`machine_paths`），PDF 本身不必在云盘里。
- `pdf_key` 一旦分配永不改变；按相对路径、内容指纹、文件名依次找回，避免换电脑后笔记“消失”。
- 高亮/下划线默认不建笔记；每个高亮最多一条笔记；笔记面板有 Summary 页按章节/页码汇总。
- 用户认为继续做内置 Markdown 编辑效率低，转而与 Obsidian 联动：每条笔记一个 `.md`，`pdfnest://` 回链；链接带书的 key，可在另一台电脑打开。vault 中笔记不硬删除，Obsidian 侧修改不被静默覆盖。
- 写入 PDF（保存目录）必须完整写临时文件、重新打开校验、保留 `.pdfnest.bak`，签名/受限 PDF 拒绝改写。
- 渲染：只同步渲染可见页，慢页面交给渲染子进程；Fit 不能让内容跳动。详见 `.agents/memory.md`。

## 5. 未完成事项和下一步优先级

1. **在真实环境验证 0.3.6**（最高优先级）：Windows PC + Intel Mac 共用 iCloud 数据文件夹，检查：
   - 两边各启动一次后，数据目录中的 `user_config 2.json`、`(1).json` 等冲突副本被合并或移到 `conflicts/`，之后不再出现新的；
   - 在 Windows 写的 Obsidian 笔记，在 Mac 上点 `pdfnest://` 链接能打开对应 PDF 和页面；
   - Mac 设置 → Obsidian → Links back 显示说明文字而不是灰色复选框。
2. 两台电脑都升级到 0.3.6 后，可删除数据目录里不再更新的旧文件 `library.json`、`recentnotes.json`、`migration_state.json`（旧版本还会读它们，所以要等都升级后）。可以考虑做一个自动清理。
3. 0.3.3 加的 Mac 触控板捏合缩放、左右方向键翻页，当时没有在真实 Mac/触控板上测试过，需要用户确认。
4. 更新 `docs/KNOWN_ISSUES.md`：O-02（移动/改名的 PDF）已由内容指纹解决，O-03（渲染在 UI 线程）已部分由渲染子进程解决，登记表仍写着 0.3.0 的状态。
5. 其余未解决项见下一节，按用户需求再排优先级。

## 6. 已知问题

- O-01：0.3.0 之前在旋转页上创建的高亮/下划线位置错误，只能重新创建。
- O-04：可见窗口移动时页面控件会重建（有像素缓存，开销小）。
- O-05：没有文字层的扫描 PDF 不能搜索/选字（未打包 OCR）。
- O-06：搜索不能跨连字符断行。
- O-07：裸 URL 不自动成链接；笔记中的相对图片路径不解析。
- O-08：行内分数显示为 `a⁄b`（Qt 富文本限制），块级 `$$…$$` 正常。
- Mac 应用未用 Developer ID 签名/公证，每次新下载都会被 Gatekeeper 拦一次。
- 笔记本内的 `notes.json` / `bookmarks` 仍会被写成可读副本（搜索依赖 `notes.json` 的修改时间），两台电脑同时编辑同一本书时仍可能产生冲突副本；这些副本会在下次加载时自动合并并移到 `conflicts/`。
- 旧版 `pdfnest://` 链接（不带 key）在另一台电脑上靠“记录过的路径”或“唯一文件名”找回 PDF；同名 PDF 有多本时会找不到。
