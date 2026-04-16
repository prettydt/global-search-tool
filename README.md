# 全局搜索工具

Alfred 风格的 macOS 本地全局搜索启动器，用 Python + tkinter 实现。

## 功能

- **Option + Space** 唤出 / 隐藏浮动搜索框
- 实时搜索本地 **App**（底层调用 mdfind + Spotlight 索引）
- 实时搜索 **文件**（按文件名，限用户主目录）
- 键盘 ↑↓ 选择，Enter 打开，Escape 关闭
- 深色主题，无标题栏浮动窗口

## 依赖

```bash
# 安装 pynput（全局快捷键）
pip3 install pynput --only-binary=:all:

# 安装 python-tk（tkinter，Homebrew Python 用）
brew install python-tk@3.14
```

## 运行

```bash
bash launch_alfred.sh
```

或直接：

```bash
DYLD_LIBRARY_PATH="$(brew --prefix expat)/lib" /opt/homebrew/bin/python3.14 alfred_search.py
```

## 首次运行权限

macOS 需要在 **系统设置 → 隐私与安全性 → 辅助功能** 中授权 Terminal。

## 文件说明

| 文件 | 说明 |
|------|------|
| `alfred_search.py` | 主程序 |
| `launch_alfred.sh` | 一键启动脚本 |
