# 修复多项功能问题并新增国际化支持

## 修复内容

### 1. 修复远程文件管理拖拽上传大量小文件导致UI崩溃的问题
- **问题**: 当拖拽包含大量小文件的文件夹上传时，`CalcUploadSpeed` 函数会高频触发进度信号发射，导致UI线程来不及处理信号队列而崩溃
- **修复**: 在 `UploadScatteredFilesWorker`、`DownloadWorker`、`UploadFileWorker`、`UploadDirWorker` 中添加信号节流机制，限制信号发送频率为每50ms最多一次
- **文件**: `core/sshOperation.py`

### 2. 实现语言切换功能（国际化支持）
- **问题**: 设置中的语言切换只有UI和配置保存，没有实际的国际化实现
- **修复**: 
  - 创建 `core/i18n.py` 国际化模块
  - 创建翻译文件 `resources/i18n/zh_CN.json` 和 `resources/i18n/en_US.json`
  - 修改 `main.py` 在启动时加载语言设置
  - 修改 `gui/widgets/settings_page.py` 使用i18n翻译
- **文件**: `core/i18n.py`, `resources/i18n/zh_CN.json`, `resources/i18n/en_US.json`, `main.py`, `gui/widgets/settings_page.py`

### 3. 实现界面缩放功能
- **问题**: 设置中的界面缩放只打印日志，没有实际应用
- **修复**: 
  - 修改 `main.py` 在启动时读取缩放设置并调整字体大小
  - 添加状态栏提示
  - 更新翻译文件
- **文件**: `main.py`, `gui/main_window.py`, `gui/widgets/settings_page.py`, `resources/i18n/zh_CN.json`, `resources/i18n/en_US.json`

### 4. 修复预览硬件加速设置不生效的问题
- **问题**: 启动时加载设置，只有当值为 `False` 时才会应用设置
- **修复**: 无论 `True` 或 `False` 都应用设置，并添加状态栏提示
- **文件**: `gui/main_window.py`

## 新增功能

### 1. 烧录取消按钮
- 在烧录对话框中添加取消按钮，允许用户在烧录过程中取消操作
- **文件**: `gui/dialogs/flasher_dialog.py`

### 2. 烧录固件更新代理
- 添加多个GitHub镜像源支持，提高国内用户下载成功率
- **文件**: `gui/dialogs/flasher_dialog.py`

## 测试建议

1. **拖拽上传测试**: 拖拽包含大量小文件（如100+个文件）的文件夹到远程文件管理器，验证不再崩溃
2. **语言切换测试**: 在设置中切换语言，重启应用验证界面语言已切换
3. **界面缩放测试**: 在设置中调整缩放值，重启应用验证字体大小已调整
4. **硬件加速测试**: 在设置中切换硬件加速，验证预览渲染模式已切换

## 相关Issue

- 修复远程文件管理拖拽上传崩溃问题
- 实现语言切换功能
- 实现界面缩放功能
- 修复硬件加速设置不生效
