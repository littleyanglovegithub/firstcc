# 番茄钟 (Pomodoro Timer)

一个基于 Tkinter 的番茄钟桌面应用，采用三色主题设计。

## 功能

- 专注（25 分钟）、短休息（5 分钟）、长休息（15 分钟）三种模式
- 每完成 4 轮专注自动切换到长休息
- 模式切换、暂停/继续、重置
- 倒计时显示在窗口标题栏
- 轮次完成时播放系统提示音

## 运行

需要 Python 3 及 Tkinter（macOS 通常自带）：

```bash
python pomodoro.py
```

## 自定义

修改文件顶部的常量即可调整时长：

```python
WORK_MIN = 25
SHORT_BREAK_MIN = 5
LONG_BREAK_MIN = 15
LONG_BREAK_INTERVAL = 4
```

颜色主题在 `COLORS` 字典中配置。
