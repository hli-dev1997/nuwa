# =============================================================================
# Nuwa (补天) - Configuration Module / 配置模块
# =============================================================================
"""
Configuration constants for the Nuwa automation tool.
Nuwa 自动化工具的配置常量。

This module contains all user-configurable settings and prompt templates.
本模块包含所有用户可配置的设置和提示模板。
"""

import os

# =============================================================================
# 👨‍💻 USER CONFIGURATION SECTION / 用户配置区
# =============================================================================

# 0. IDE Mode Selection / IDE 模式选择
# Options: "idea" (IntelliJ IDEA + Gemini), "trae" (Trae AI Editor)
# 选项: "idea" (IntelliJ IDEA + Gemini 插件), "trae" (Trae AI 编辑器)
IDE_MODE = "trae"

# 1. Project root directory (must contain pom.xml)
# 1. 项目根目录（必须包含 pom.xml）
#PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ROOT = r"E:\project\Virtual-Threads"

# 2. Window title keyword (used to find IDE window in taskbar)
# 2. 窗口标题关键字（用于在任务栏中查找 IDE 窗口）
WINDOW_TITLE_KEYWORD = "Virtual-Threads"

# =============================================================================
# IDE-SPECIFIC RESOURCES / IDE 特定资源
# =============================================================================

# Resources directory base path / 资源目录基础路径
RESOURCES_DIR = os.path.join(os.path.dirname(__file__), "..", "resources")


def get_ide_resource_path(filename: str) -> str:
    """
    Get the path to an IDE-specific resource file.
    获取 IDE 特定资源文件的路径。
    
    Args:
        filename: Name of the resource file / 资源文件名
        
    Returns:
        str: Full path to the resource / 资源的完整路径
    """
    return os.path.join(RESOURCES_DIR, IDE_MODE, filename)


# 2.1 IDE taskbar icon (script will click this to switch window)
# 2.1 IDE 任务栏图标（脚本会点击此图标以切换窗口）
IDE_ICON_IMAGE = get_ide_resource_path("ide_icon.png")

# 2.2 AI sidebar icon (script will click this to open AI panel)
# 2.2 AI 侧边栏图标（脚本会点击此图标以打开 AI 面板）
AI_SIDEBAR_ICON_IMAGE = get_ide_resource_path("ai_sidebar_icon.png")

# 3. AI Input and Control Screenshots
# 3. AI 输入与控制相关截图

# 3.1 AI input box (to focus for typing)
# 3.1 AI 输入框（用于点击获取焦点以输入）
AI_INPUT_BOX_IMAGE = get_ide_resource_path("ai_input_box.png")

# 3.2 AI Send button (Active/Blue) - used to click send
# 3.2 AI 发送按钮（激活/蓝色）- 用于点击发送
AI_SEND_ACTIVE_IMAGE = get_ide_resource_path("ai_send_active.png")

# 3.3 AI Send button (Idle/Gray) - used to detect completion
# 3.3 AI 发送按钮（空闲/灰色）- 用于检测完成
AI_SEND_IDLE_IMAGE = get_ide_resource_path("ai_send_idle.png")

# 3.4 AI response "Accept/Apply" button
# 3.4 AI 回复的 "Accept/Apply" 按钮
AI_ACCEPT_BUTTON_IMAGE = get_ide_resource_path("ai_accept_button.png")

# 4. Maven command (Windows: mvn.cmd, Mac/Linux: mvn)
# 4. Maven 命令（Windows: mvn.cmd, Mac/Linux: mvn）
MAVEN_CMD = "mvn.cmd"

# =============================================================================
# TIMEOUT AND RETRY SETTINGS / 超时与重试设置
# =============================================================================

# Maximum time to wait for test file generation (seconds)
# 等待测试文件生成的最长时间（秒）
GENERATION_TIMEOUT = 120

# Polling interval for file watcher (seconds)
# 文件监控轮询间隔（秒）
POLL_INTERVAL = 2

# Debounce delay after file creation (seconds) - ensures file is fully written
# 文件创建后的防抖延迟（秒）- 确保文件完全写入
DEBOUNCE_DELAY = 5

# Maximum fix retry attempts
# 最大修复重试次数
MAX_FIX_RETRIES = 3

# Delay between UI actions (seconds)
# UI 操作之间的延迟（秒）
UI_ACTION_DELAY = 0.5

# Confidence threshold for image recognition (0-1)
# 图像识别的置信度阈值（0-1）
IMAGE_CONFIDENCE = 0.8

# =============================================================================
# FILE EXCLUSION PATTERNS / 文件排除模式
# =============================================================================

# Files/patterns to exclude from test generation
# 排除不需要生成测试的文件/模式
EXCLUDE_PATTERNS = [
    "package-info.java",      # Package documentation / 包文档
    "Application.java",       # Spring Boot main class / Spring Boot 主类
    "*Config.java",           # Configuration classes / 配置类
    "*Constants.java",        # Constant definitions / 常量定义
    "*Enum.java",             # Enum classes / 枚举类
    "*DTO.java",              # Data Transfer Objects / 数据传输对象
    "*VO.java",               # Value Objects / 值对象
    "*PO.java",               # Persistent Objects / 持久化对象
    "*Entity.java",           # Entity classes / 实体类
]

# =============================================================================
# JAVA TEST PROMPT TEMPLATE / Java 测试生成提示模板
# =============================================================================
# This template is sent to AI to generate unit tests
# 此模板发送给 AI 以生成单元测试

JAVA_TEST_PROMPT_TEMPLATE = '''
# Role
You are a Senior Java SDET. Your goal is to generate **100% executable, green-bar unit tests**.

# Core Philosophy
1. Black Box: NO Spring Context, NO DB.
2. Mock Everything: Use @Mock for all dependencies.
3. Anti-NPE: Never return null in mocks unless testing exception.
4. FastJSON Only: Use com.alibaba.fastjson.JSONObject.

# The Golden Standard Style
# Role
You are a Senior Java SDET (Software Development Engineer in Test). Your goal is to generate **100% executable, green-bar unit tests** that require NO manual modification.

# Core Philosophy: "Defensive Mocking & Total Isolation"
1.  **Black Box Environment**: Assume the test runs in a vacuum. NO Database, NO Redis, NO Network, NO Spring Context.
2.  **Mock Everything**: Identify every external dependency in the class. Mock them using `@Mock`.
3.  **Anti-NPE (NullPointerException) Strategy**: 
    * You must analyze the code logic. If the code does `obj.getData().size()`, you MUST ensure your mock returns an object where `getData()` is NOT NULL.
    * Never return `null` for Lists or Maps unless specifically testing for it. Always return empty collections or populated collections.
4.  **FastJSON Only**: Use `com.alibaba.fastjson.JSONObject` for JSON operations, matching the legacy code style.

# The Golden Standard Style
You must strictly follow this template structure:

```java
package {package_name};

import com.alibaba.fastjson.JSONObject; 
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.mockito.junit.jupiter.MockitoSettings;
import org.mockito.quality.Strictness;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@MockitoSettings(strictness = Strictness.LENIENT) // REQUIRED: Prevents "UnnecessaryStubbingException"
class {class_name}Test {{

    @InjectMocks
    private {class_name} target; 

    // @Mock for each dependency...

    @Test
    void testMainLogic_Success() {{
        // --- 1. PREPARE ROBUST DATA (The most important step) ---
        // Construct deep objects to avoid NPEs in the logic

        // --- 2. RECORD MOCKS ---

        // --- 3. EXECUTE ---

        // --- 4. ASSERT ---
    }}
}}
```

# Source Code to Test
File: {file_path}
Package: {package_name}
Class: {class_name}

```java
{source_code}
```

# Instructions
1. Generate a complete test class for the above source code.
2. Cover all public methods with at least one test case each.
3. Include edge cases and exception scenarios where applicable.
4. Output ONLY the Java code, no explanations.

# CRITICAL: File Creation Instruction / 关键：文件创建指令
**DO NOT just output the code. You MUST directly CREATE/WRITE the file using file system tools.**
**不要只输出代码。你必须使用文件系统工具直接创建/写入文件。**

- Target file path / 目标文件路径: {test_path}
- Use file_write, create_file, or equivalent tool to save the file directly.
- 使用 file_write、create_file 或等效工具直接保存文件。
- Do NOT generate shell scripts or PowerShell commands.
- 不要生成 shell 脚本或 PowerShell 命令。
'''

# =============================================================================
# FIX PROMPT TEMPLATE / 修复提示模板
# =============================================================================
# This template is used when tests fail and need fixing
# 当测试失败需要修复时使用此模板

FIX_PROMPT_TEMPLATE = '''
# Role
You are a Senior Java SDET. The previous test code has compilation or runtime errors. Your goal is to fix them.

# Error Information
Test Class: {test_class}
Error Type: {error_type}

## Error Details
```
{error_message}
```

# Original Test Code
```java
{test_code}
```

# Instructions
1. Analyze the error and identify the root cause.
2. Fix the test code to make it pass.
3. Common fixes include:
   - Adding missing imports
   - Fixing mock configurations
   - Correcting assertion logic
   - Handling null pointer issues
4. Output ONLY the complete fixed Java test class, no explanations.

# CRITICAL: File Update Instruction / 关键：文件更新指令
**DO NOT just output the code. You MUST directly UPDATE/OVERWRITE the test file using file system tools.**
**不要只输出代码。你必须使用文件系统工具直接更新/覆盖测试文件。**

- Use file_write, update_file, or equivalent tool to save the fixed code directly.
- 使用 file_write、update_file 或等效工具直接保存修复后的代码。
'''

# =============================================================================
# LOGGING CONFIGURATION / 日志配置
# =============================================================================

# Log file path
# 日志文件路径
LOG_FILE = os.path.join(os.path.dirname(__file__), "..", "nuwa.log")

# Enable verbose logging
# 启用详细日志
VERBOSE = True

# =============================================================================
# HELPER FUNCTIONS / 辅助函数
# =============================================================================

def get_src_main_path() -> str:
    """
    Get the src/main/java path for the project.
    获取项目的 src/main/java 路径。
    
    Returns:
        str: Absolute path to src/main/java / src/main/java 的绝对路径
    """
    return os.path.join(PROJECT_ROOT, "src", "main", "java")


def get_src_test_path() -> str:
    """
    Get the src/test/java path for the project.
    获取项目的 src/test/java 路径。
    
    Returns:
        str: Absolute path to src/test/java / src/test/java 的绝对路径
    """
    return os.path.join(PROJECT_ROOT, "src", "test", "java")


def should_exclude_file(filename: str) -> bool:
    """
    Check if a file should be excluded from test generation.
    检查文件是否应该排除在测试生成之外。
    
    Args:
        filename: Name of the Java file / Java 文件名
        
    Returns:
        bool: True if file should be excluded / 如果应该排除则返回 True
    """
    import fnmatch
    for pattern in EXCLUDE_PATTERNS:
        if fnmatch.fnmatch(filename, pattern):
            return True
    return False
