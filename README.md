# Nuwa (补天) - Java Unit Test Generator

> **女娲补天**：代码有"漏洞"（缺少测试），Nuwa 负责炼石（生成代码）来补天。
>
> **Nuwa Mending the Sky**: Your code has "holes" (missing tests), and Nuwa forges stones (generates code) to mend the sky.

## Features / 功能特性

- 🔍 **Scanner (雷达)**: Automatically scan for missing test classes / 自动扫描缺失的测试类
- 🤖 **Interaction (机械臂)**: UI automation to control AI editors / UI 自动化控制 AI 编辑器
- ⚡ **Generator (初号机)**: Send prompts and monitor file generation / 发送提示并监控文件生成
- 🔧 **Fixer (维修工)**: Auto-fix failing tests / 自动修复失败的测试

## Prerequisites / 前置条件

1. Python 3.13+ installed at `D:\python3.13\python.exe`
2. IntelliJ IDEA with Java project open / 已打开 Java 项目的 IntelliJ IDEA
3. AI sidebar (Trae/Gemini) visible and ready / AI 侧边栏可见且就绪
4. Maven configured in PATH / Maven 已配置到 PATH

## Installation / 安装

One-click install dependencies: / 一键安装所有依赖：

```bash
D:\python3.13\python.exe -m pip install -r requirements.txt
```

## Configuration / 配置

1.  **Project Settings**: Edit `nuwa/config.py` to set your project paths. / **项目设置**: 编辑 `nuwa/config.py` 设置项目路径。
2.  **Screenshot**: Capture your AI input box and save it to `resources/gemini_input_box.png`. / **截图**: 截取 AI 输入框并保存到 `resources/gemini_input_box.png`。

## Usage / 使用方法

### Dry Run (Preview) / 预览模式
```bash
D:\python3.13\python.exe -m nuwa.main --dry-run
```

### Full Run / 完整运行
```bash
D:\python3.13\python.exe -m nuwa.main
```

## Project Structure / 项目结构

```
nuwa/
├── __init__.py      # Package init / 包初始化
├── config.py        # Configuration / 配置
├── scanner.py       # Module 1: Scan missing tests / 模块1: 扫描缺失测试
├── interaction.py   # Module 2: UI automation / 模块2: UI 自动化
├── generator.py     # Module 3: Prompt & watch / 模块3: 提示与监控
├── fixer.py         # Module 4: Test & fix / 模块4: 测试与修复
└── main.py          # Main entry / 主入口
```

## License / 许可证

MIT License
