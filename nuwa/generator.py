# =============================================================================
# Nuwa (补天) - Generator Module / 生成器模块
# =============================================================================
"""
The Generator Module (初号机模块)
生成器模块 - 负责构建 Prompt 并监控测试文件生成

This module handles:
本模块处理：
- Reading source files and building prompts / 读取源文件并构建提示
- Monitoring file system for test file creation / 监控文件系统的测试文件创建
- Timeout and debounce logic / 超时和防抖逻辑
"""

import os
import time
import logging
from typing import Optional

from nuwa.config import (
    JAVA_TEST_PROMPT_TEMPLATE,
    GENERATION_TIMEOUT,
    POLL_INTERVAL,
    DEBOUNCE_DELAY,
    VERBOSE
)
from nuwa.scanner import ScanTask
from nuwa.interaction import (
    send_prompt_with_retry, 
    click_accept_button, 
    activate_ide_window,
    is_ai_idle
)
from nuwa.config import AI_ACCEPT_BUTTON_IMAGE
import os as _os

# =============================================================================
# LOGGER SETUP / 日志设置
# =============================================================================

logger = logging.getLogger(__name__)


# =============================================================================
# PROMPT BUILDING / 提示构建
# =============================================================================

def read_source_file(file_path: str) -> Optional[str]:
    """
    Read the content of a Java source file.
    读取 Java 源文件的内容。
    
    Args:
        file_path: Absolute path to the Java file / Java 文件的绝对路径
        
    Returns:
        File content as string, or None if read failed
        文件内容字符串，读取失败则返回 None
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        logger.info(f"Read source file: {file_path} ({len(content)} chars)")
        logger.info(f"读取源文件: {file_path} ({len(content)} 字符)")
        return content
    except FileNotFoundError:
        logger.error(f"Source file not found: {file_path}")
        logger.error(f"源文件未找到: {file_path}")
        return None
    except Exception as e:
        logger.error(f"Error reading source file: {e}")
        logger.error(f"读取源文件时出错: {e}")
        return None


def build_generation_prompt(task: ScanTask) -> Optional[str]:
    """
    Build the full prompt for test generation.
    构建用于测试生成的完整提示。
    
    Args:
        task: ScanTask containing class info / 包含类信息的 ScanTask
        
    Returns:
        Complete prompt string ready to send to AI / 准备发送给 AI 的完整提示字符串
        
    Process / 流程:
        1. Read the source code file / 读取源代码文件
        2. Fill in the prompt template with actual values / 用实际值填充提示模板
        3. Return the complete prompt / 返回完整提示
    """
    # Step 1: Read source code
    # 步骤 1: 读取源代码
    source_code = read_source_file(task.src_path)
    if source_code is None:
        return None
    
    # Step 2: Fill in the template
    # 步骤 2: 填充模板
    try:
        prompt = JAVA_TEST_PROMPT_TEMPLATE.format(
            package_name=task.package_name,
            class_name=task.class_name,
            file_path=task.src_path,
            source_code=source_code,
            test_path=task.test_path
        )
        
        logger.info(f"Built prompt for {task.class_name} ({len(prompt)} chars)")
        logger.info(f"为 {task.class_name} 构建提示 ({len(prompt)} 字符)")
        
        return prompt
        
    except KeyError as e:
        logger.error(f"Missing template placeholder: {e}")
        logger.error(f"缺少模板占位符: {e}")
        return None
    except Exception as e:
        logger.error(f"Error building prompt: {e}")
        logger.error(f"构建提示时出错: {e}")
        return None


# =============================================================================
# FILE WATCHING / 文件监控
# =============================================================================

def wait_for_file_creation(file_path: str, timeout: int = GENERATION_TIMEOUT) -> bool:
    """
    Wait for a file to be created with timeout.
    等待文件创建，带超时。
    
    Args:
        file_path: Path to the expected file / 预期文件的路径
        timeout: Maximum wait time in seconds / 最长等待时间（秒）
        
    Returns:
        True if file was created within timeout / 文件在超时内创建则返回 True
        
    Process / 流程:
        1. Poll every POLL_INTERVAL seconds / 每 POLL_INTERVAL 秒轮询一次
        2. If file appears, wait DEBOUNCE_DELAY for it to be fully written / 如果文件出现，等待 DEBOUNCE_DELAY 以确保完全写入
        3. Return True on success, False on timeout / 成功返回 True，超时返回 False
    """
    logger.info(f"Waiting for file: {file_path}")
    logger.info(f"等待文件: {file_path}")
    logger.info(f"Timeout: {timeout}s, Poll interval: {POLL_INTERVAL}s")
    logger.info(f"超时: {timeout}秒, 轮询间隔: {POLL_INTERVAL}秒")
    
    start_time = time.time()
    elapsed = 0
    
    while elapsed < timeout:
        # Step 1: Ensure window is active and visible
        # 步骤 1: 确保窗口活动且可见
        if int(elapsed) % 15 == 0:
            activate_ide_window()
            
        # Step 2: Check if file exists on disk
        # 步骤 2: 检查磁盘上是否存在文件
        if os.path.exists(file_path):
            file_size = os.path.getsize(file_path)
            if file_size > 0:
                # File exists, now check if AI finished
                # 文件已存在，现在检查 AI 是否完成
                if is_ai_idle():
                    logger.info(f"AI is idle and file {file_path} exists.")
                    logger.info(f"AI 已空闲且文件 {file_path} 已存在。")
                    time.sleep(DEBOUNCE_DELAY)  # Small debounce
                    # Only click Accept if the image exists (IDEA mode)
                    # 只有当图片存在时才点击 Accept（IDEA 模式）
                    if _os.path.exists(AI_ACCEPT_BUTTON_IMAGE):
                        logger.info("Clicking Accept button...")
                        click_accept_button()
                    else:
                        logger.debug("Accept button image not found, skipping (Trae Codex auto-applies).")
                        logger.debug("Accept 按钮图片不存在，跳过（Trae Codex 自动应用）。")
                    return True
                else:
                    if int(elapsed) % 10 == 0:
                        logger.info("File exists but AI is still generating...")
                        logger.info("文件已存在但 AI 仍在生成...")
            else:
                logger.warning("Empty file detected, continuing to wait...")
        
        # Step 3: Handle case where AI is idle but file hasn't appeared yet (e.g. forgot to click Accept)
        # 步骤 3: 处理 AI 已空闲但文件尚未出现的情况（例如忘记点击接受）
        elif is_ai_idle():
            # Only try clicking Accept if image exists (IDEA mode)
            # 只有当图片存在时才尝试点击 Accept（IDEA 模式）
            if _os.path.exists(AI_ACCEPT_BUTTON_IMAGE):
                logger.info("AI is idle but file missing, trying to click Accept button...")
                logger.info("AI 已空闲但文件缺失，尝试点击接受按钮...")
                click_accept_button()
                time.sleep(2)
            # If no Accept button image (Trae mode), just wait for file to appear
            # 如果没有 Accept 按钮图片（Trae 模式），只需等待文件出现
            
        # Wait and update elapsed time
        # 等待并更新经过时间
        time.sleep(POLL_INTERVAL)
        elapsed = time.time() - start_time
        
        if VERBOSE and int(elapsed) % 10 == 0:
            logger.info(f"Still waiting... {elapsed:.0f}s / {timeout}s")
            logger.info(f"仍在等待... {elapsed:.0f}秒 / {timeout}秒")
    
    # Timeout reached
    # 达到超时
    logger.error(f"Timeout: File not created after {timeout}s")
    logger.error(f"超时: 文件在 {timeout}秒 后未创建")
    return False


def verify_file_content(file_path: str) -> bool:
    """
    Verify that a generated test file has valid content.
    验证生成的测试文件是否有有效内容。
    
    Args:
        file_path: Path to the test file / 测试文件路径
        
    Returns:
        True if file appears to be valid Java test / 如果文件是有效的 Java 测试则返回 True
        
    Checks / 检查项:
        - File is not empty / 文件不为空
        - File contains 'class' keyword / 文件包含 'class' 关键字
        - File contains '@Test' annotation / 文件包含 '@Test' 注解
    """
    if not os.path.exists(file_path):
        return False
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check basic Java test structure
        # 检查基本的 Java 测试结构
        has_class = 'class ' in content
        has_test_annotation = '@Test' in content
        has_content = len(content) > 100  # Minimum reasonable size / 最小合理大小
        
        if has_class and has_test_annotation and has_content:
            logger.info("File content verification passed")
            logger.info("文件内容验证通过")
            return True
        else:
            logger.warning(f"File content verification failed: class={has_class}, @Test={has_test_annotation}, length={len(content)}")
            logger.warning(f"文件内容验证失败: class={has_class}, @Test={has_test_annotation}, 长度={len(content)}")
            return False
            
    except Exception as e:
        logger.error(f"Error verifying file content: {e}")
        logger.error(f"验证文件内容时出错: {e}")
        return False


# =============================================================================
# GENERATION ORCHESTRATION / 生成编排
# =============================================================================

class GenerationResult:
    """
    Result of a test generation attempt.
    测试生成尝试的结果。
    """
    
    def __init__(
        self,
        success: bool,
        task: ScanTask,
        message: str,
        duration: float = 0
    ):
        """
        Initialize generation result.
        初始化生成结果。
        
        Args:
            success: Whether generation succeeded / 生成是否成功
            task: The ScanTask that was processed / 处理的 ScanTask
            message: Human-readable status message / 人类可读的状态消息
            duration: Time taken in seconds / 耗时（秒）
        """
        self.success = success
        self.task = task
        self.message = message
        self.duration = duration
    
    def __str__(self) -> str:
        status = "✓" if self.success else "✗"
        return f"{status} {self.task.class_name}: {self.message} ({self.duration:.1f}s)"


def generate_test_for_task(task: ScanTask, dry_run: bool = False) -> GenerationResult:
    """
    Execute the full generation workflow for a single task.
    为单个任务执行完整的生成工作流。
    
    Args:
        task: ScanTask to process / 要处理的 ScanTask
        dry_run: If True, only print prompt without sending / 如果为 True，只打印提示而不发送
        
    Returns:
        GenerationResult with status information / 包含状态信息的 GenerationResult
        
    Workflow / 工作流:
        1. Build the generation prompt / 构建生成提示
        2. Send prompt to AI (if not dry_run) / 发送提示给 AI（如果不是 dry_run）
        3. Wait for test file to be created / 等待测试文件创建
        4. Verify the generated content / 验证生成的内容
    """
    start_time = time.time()
    
    logger.info("=" * 60)
    logger.info(f"Starting generation for: {task.class_name}")
    logger.info(f"开始为 {task.class_name} 生成测试")
    logger.info("=" * 60)
    
    # Step 1: Build prompt
    # 步骤 1: 构建提示
    prompt = build_generation_prompt(task)
    if prompt is None:
        duration = time.time() - start_time
        return GenerationResult(
            success=False,
            task=task,
            message="Failed to build prompt / 构建提示失败",
            duration=duration
        )
    
    # Dry run: just print and return
    # 模拟运行：只打印然后返回
    if dry_run:
        print("\n" + "=" * 70)
        print(f"[DRY RUN] Prompt for {task.class_name}:")
        print(f"[模拟运行] {task.class_name} 的提示:")
        print("=" * 70)
        print(prompt[:2000] + "..." if len(prompt) > 2000 else prompt)
        print("=" * 70 + "\n")
        
        duration = time.time() - start_time
        return GenerationResult(
            success=True,
            task=task,
            message="Dry run completed / 模拟运行完成",
            duration=duration
        )
    
    # Step 2: Send prompt to AI
    # 步骤 2: 发送提示给 AI
    logger.info("Sending prompt to AI...")
    logger.info("正在发送提示给 AI...")
    
    if not send_prompt_with_retry(prompt):
        duration = time.time() - start_time
        return GenerationResult(
            success=False,
            task=task,
            message="Failed to send prompt to AI / 发送提示给 AI 失败",
            duration=duration
        )
    
    # Step 3: Wait for file creation
    # 步骤 3: 等待文件创建
    logger.info("Waiting for test file to be generated...")
    logger.info("等待测试文件生成...")
    
    if not wait_for_file_creation(task.test_path):
        duration = time.time() - start_time
        return GenerationResult(
            success=False,
            task=task,
            message=f"Timeout: Test file not created / 超时: 测试文件未创建",
            duration=duration
        )
    
    # Step 4: Verify content
    # 步骤 4: 验证内容
    if not verify_file_content(task.test_path):
        duration = time.time() - start_time
        return GenerationResult(
            success=False,
            task=task,
            message="Generated file has invalid content / 生成的文件内容无效",
            duration=duration
        )
    
    # Success!
    # 成功！
    duration = time.time() - start_time
    return GenerationResult(
        success=True,
        task=task,
        message="Test generated successfully / 测试生成成功",
        duration=duration
    )


# =============================================================================
# MODULE ENTRY POINT / 模块入口点
# =============================================================================

if __name__ == "__main__":
    # Configure logging for standalone execution
    # 配置独立执行时的日志
    logging.basicConfig(
        level=logging.DEBUG if VERBOSE else logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("\n⚡ Nuwa Generator Module - Test Mode")
    print("⚡ Nuwa 生成器模块 - 测试模式\n")
    
    # Create a mock task for testing
    # 创建模拟任务用于测试
    mock_task = ScanTask(
        class_name="MockService",
        package_name="com.example.service",
        src_path="C:/mock/src/main/java/com/example/service/MockService.java",
        test_path="C:/mock/src/test/java/com/example/service/MockServiceTest.java"
    )
    
    print(f"Mock task: {mock_task}")
    print(f"模拟任务: {mock_task}")
    print("\nThis module is ready to be used by main.py")
    print("此模块已准备好被 main.py 使用")
