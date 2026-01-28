# =============================================================================
# Nuwa (补天) - Fixer Module / 修复器模块
# =============================================================================
"""
The Fixer Module (维修工模块)
修复器模块 - 负责测试验证和自动修复

This module handles:
本模块处理：
- Running Maven tests for verification / 运行 Maven 测试进行验证
- Parsing error output from test failures / 解析测试失败的错误输出
- Building fix prompts and retrying / 构建修复提示并重试
"""

import os
import re
import subprocess
import logging
from typing import Optional, Tuple
from enum import Enum
from dataclasses import dataclass

from nuwa.config import (
    PROJECT_ROOT,
    MAVEN_CMD,
    FIX_PROMPT_TEMPLATE,
    MAX_FIX_RETRIES,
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

# =============================================================================
# LOGGER SETUP / 日志设置
# =============================================================================

logger = logging.getLogger(__name__)


# =============================================================================
# ERROR TYPES / 错误类型
# =============================================================================

class ErrorType(Enum):
    """
    Classification of test errors.
    测试错误的分类。
    """
    COMPILATION = "compilation"      # Compile-time errors / 编译时错误
    RUNTIME = "runtime"              # Runtime exceptions / 运行时异常
    ASSERTION = "assertion"          # Assertion failures / 断言失败
    MOCK = "mock"                    # Mockito-related errors / Mockito 相关错误
    UNKNOWN = "unknown"              # Unclassified errors / 未分类错误
    

@dataclass
class TestResult:
    """
    Result of running a Maven test.
    运行 Maven 测试的结果。
    """
    success: bool               # Did the test pass? / 测试是否通过？
    error_type: ErrorType       # Type of error if failed / 失败时的错误类型
    error_message: str          # Full error output / 完整错误输出
    test_class: str             # Name of test class / 测试类名
    
    def __str__(self) -> str:
        status = "PASS" if self.success else "FAIL"
        return f"[{status}] {self.test_class} ({self.error_type.value})"


# =============================================================================
# MAVEN TEST EXECUTION / Maven 测试执行
# =============================================================================

def run_maven_test(test_class_name: str) -> TestResult:
    """
    Run Maven test for a specific test class.
    为特定测试类运行 Maven 测试。
    
    Args:
        test_class_name: Simple name of the test class (e.g., "UserServiceTest")
                        测试类的简单名称（如 "UserServiceTest"）
        
    Returns:
        TestResult with pass/fail status and error details
        包含通过/失败状态和错误详情的 TestResult
        
    Command executed / 执行的命令:
        mvn test -Dtest=TestClassName -f PROJECT_ROOT/pom.xml
    """
    logger.info(f"Running Maven test: {test_class_name}")
    logger.info(f"运行 Maven 测试: {test_class_name}")
    
    # Build the Maven command
    # 构建 Maven 命令
    cmd = [
        MAVEN_CMD,
        "test",
        f"-Dtest={test_class_name}",
        "-f", os.path.join(PROJECT_ROOT, "pom.xml"),
        "--batch-mode"  # Disable interactive mode / 禁用交互模式
    ]
    
    logger.debug(f"Command: {' '.join(cmd)}")
    logger.debug(f"命令: {' '.join(cmd)}")
    
    try:
        # Run the command and capture output
        # 运行命令并捕获输出
        result = subprocess.run(
            cmd,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout / 5分钟超时
            encoding='utf-8',
            errors='replace'  # Handle encoding errors / 处理编码错误
        )
        
        # Combine stdout and stderr for analysis
        # 合并 stdout 和 stderr 以便分析
        full_output = result.stdout + "\n" + result.stderr
        
        if result.returncode == 0:
            # Test passed!
            # 测试通过！
            logger.info(f"✓ Test PASSED: {test_class_name}")
            logger.info(f"✓ 测试通过: {test_class_name}")
            return TestResult(
                success=True,
                error_type=ErrorType.UNKNOWN,
                error_message="",
                test_class=test_class_name
            )
        else:
            # Test failed - analyze the error
            # 测试失败 - 分析错误
            logger.warning(f"✗ Test FAILED: {test_class_name}")
            logger.warning(f"✗ 测试失败: {test_class_name}")
            
            error_type = classify_error(full_output)
            error_message = extract_error_message(full_output)
            
            return TestResult(
                success=False,
                error_type=error_type,
                error_message=error_message,
                test_class=test_class_name
            )
            
    except subprocess.TimeoutExpired:
        logger.error(f"Test execution timed out: {test_class_name}")
        logger.error(f"测试执行超时: {test_class_name}")
        return TestResult(
            success=False,
            error_type=ErrorType.RUNTIME,
            error_message="Test execution timed out after 5 minutes / 测试执行在5分钟后超时",
            test_class=test_class_name
        )
    except Exception as e:
        logger.error(f"Error running Maven test: {e}")
        logger.error(f"运行 Maven 测试时出错: {e}")
        return TestResult(
            success=False,
            error_type=ErrorType.UNKNOWN,
            error_message=str(e),
            test_class=test_class_name
        )


# =============================================================================
# ERROR ANALYSIS / 错误分析
# =============================================================================

def classify_error(output: str) -> ErrorType:
    """
    Classify the type of error from Maven output.
    从 Maven 输出中分类错误类型。
    
    Args:
        output: Full Maven output (stdout + stderr) / 完整 Maven 输出
        
    Returns:
        ErrorType classification / 错误类型分类
    """
    output_lower = output.lower()
    
    # Check for compilation errors
    # 检查编译错误
    if "[error] failed to execute goal org.apache.maven.plugins:maven-compiler" in output_lower:
        return ErrorType.COMPILATION
    if "cannot find symbol" in output_lower:
        return ErrorType.COMPILATION
    if "package .* does not exist" in output_lower:
        return ErrorType.COMPILATION
    if "error: " in output_lower and "cannot" in output_lower:
        return ErrorType.COMPILATION
    
    # Check for Mockito errors
    # 检查 Mockito 错误
    if "mockito" in output_lower and ("stubbing" in output_lower or "unnecessary" in output_lower):
        return ErrorType.MOCK
    if "org.mockito" in output_lower and "exception" in output_lower:
        return ErrorType.MOCK
    
    # Check for assertion failures
    # 检查断言失败
    if "assertionerror" in output_lower or "assertion failed" in output_lower:
        return ErrorType.ASSERTION
    if "expected:" in output_lower and "but was:" in output_lower:
        return ErrorType.ASSERTION
    
    # Check for runtime exceptions
    # 检查运行时异常
    if "nullpointerexception" in output_lower:
        return ErrorType.RUNTIME
    if "exception" in output_lower or "error" in output_lower:
        return ErrorType.RUNTIME
    
    return ErrorType.UNKNOWN


def extract_error_message(output: str, max_length: int = 2000) -> str:
    """
    Extract the most relevant error message from Maven output.
    从 Maven 输出中提取最相关的错误消息。
    
    Args:
        output: Full Maven output / 完整 Maven 输出
        max_length: Maximum length of extracted message / 提取消息的最大长度
        
    Returns:
        Relevant error portion of the output / 输出中相关的错误部分
    """
    lines = output.split('\n')
    error_lines = []
    capturing = False
    
    for line in lines:
        # Start capturing at error indicators
        # 在错误指示符处开始捕获
        if '[ERROR]' in line or 'Error:' in line or 'Exception' in line:
            capturing = True
        
        if capturing:
            error_lines.append(line)
            
            # Stop capturing after certain markers
            # 在特定标记后停止捕获
            if 'BUILD FAILURE' in line:
                break
            
            # Limit lines captured
            # 限制捕获的行数
            if len(error_lines) > 50:
                break
    
    # If no specific errors found, return last portion of output
    # 如果未找到特定错误，返回输出的最后部分
    if not error_lines:
        error_lines = lines[-30:]
    
    result = '\n'.join(error_lines)
    
    # Truncate if too long
    # 如果太长则截断
    if len(result) > max_length:
        result = result[:max_length] + "\n... (truncated / 已截断)"
    
    return result


# =============================================================================
# FIX PROMPT BUILDING / 修复提示构建
# =============================================================================

def read_test_file(file_path: str) -> Optional[str]:
    """
    Read the content of a test file for fixing.
    读取测试文件内容以进行修复。
    
    Args:
        file_path: Absolute path to the test file / 测试文件的绝对路径
        
    Returns:
        File content or None if read failed / 文件内容，读取失败则返回 None
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        logger.error(f"Error reading test file: {e}")
        logger.error(f"读取测试文件时出错: {e}")
        return None


def build_fix_prompt(task: ScanTask, test_result: TestResult) -> Optional[str]:
    """
    Build a prompt for fixing a failed test.
    构建用于修复失败测试的提示。
    
    Args:
        task: Original ScanTask / 原始 ScanTask
        test_result: TestResult with error info / 包含错误信息的 TestResult
        
    Returns:
        Fix prompt string or None if building failed / 修复提示字符串，构建失败则返回 None
    """
    # Read current test code
    # 读取当前测试代码
    test_code = read_test_file(task.test_path)
    if test_code is None:
        return None
    
    try:
        prompt = FIX_PROMPT_TEMPLATE.format(
            test_class=test_result.test_class,
            error_type=test_result.error_type.value,
            error_message=test_result.error_message,
            test_code=test_code
        )
        
        logger.info(f"Built fix prompt for {task.class_name} ({len(prompt)} chars)")
        logger.info(f"为 {task.class_name} 构建修复提示 ({len(prompt)} 字符)")
        
        return prompt
        
    except Exception as e:
        logger.error(f"Error building fix prompt: {e}")
        logger.error(f"构建修复提示时出错: {e}")
        return None


# =============================================================================
# FIX LOOP / 修复循环
# =============================================================================

@dataclass
class FixResult:
    """
    Result of the fix attempt cycle.
    修复尝试循环的结果。
    """
    success: bool           # Did the test eventually pass? / 测试最终是否通过？
    attempts: int           # Number of fix attempts made / 修复尝试次数
    final_error: str        # Last error if still failing / 如果仍然失败则为最后的错误
    
    def __str__(self) -> str:
        status = "FIXED" if self.success else "UNFIXED"
        return f"[{status}] after {self.attempts} attempt(s)"


def run_fix_loop(task: ScanTask, dry_run: bool = False) -> FixResult:
    """
    Run the verification and fix loop for a generated test.
    为生成的测试运行验证和修复循环。
    
    Args:
        task: ScanTask with test path / 包含测试路径的 ScanTask
        dry_run: If True, simulate without making changes / 如果为 True，模拟而不做更改
        
    Returns:
        FixResult with final status / 包含最终状态的 FixResult
        
    Loop Process / 循环流程:
        1. Run mvn test for the test class / 为测试类运行 mvn test
        2. If pass, return success / 如果通过，返回成功
        3. If fail, build fix prompt and send to AI / 如果失败，构建修复提示并发送给 AI
        4. Wait for AI to regenerate the file / 等待 AI 重新生成文件
        5. Repeat up to MAX_FIX_RETRIES times / 重复最多 MAX_FIX_RETRIES 次
    """
    logger.info(f"Starting fix loop for: {task.class_name}")
    logger.info(f"开始修复循环: {task.class_name}")
    
    test_class_name = f"{task.class_name}Test"
    attempts = 0
    last_error = ""
    
    while attempts < MAX_FIX_RETRIES:
        attempts += 1
        logger.info(f"Fix attempt {attempts}/{MAX_FIX_RETRIES}")
        logger.info(f"修复尝试 {attempts}/{MAX_FIX_RETRIES}")
        
        # Dry run mode - simulate success
        # 模拟运行模式 - 模拟成功
        if dry_run:
            logger.info("[DRY RUN] Simulating test execution...")
            logger.info("[模拟运行] 模拟测试执行...")
            return FixResult(success=True, attempts=attempts, final_error="")
        
        # Run the test
        # 运行测试
        test_result = run_maven_test(test_class_name)
        
        if test_result.success:
            logger.info(f"✓ Test passed on attempt {attempts}!")
            logger.info(f"✓ 第 {attempts} 次尝试测试通过！")
            return FixResult(success=True, attempts=attempts, final_error="")
        
        last_error = test_result.error_message
        
        # Check if we have attempts remaining
        # 检查是否还有剩余尝试次数
        if attempts >= MAX_FIX_RETRIES:
            logger.warning(f"Max retries ({MAX_FIX_RETRIES}) reached for {task.class_name}")
            logger.warning(f"已达到 {task.class_name} 的最大重试次数 ({MAX_FIX_RETRIES})")
            break
        
        # Build and send fix prompt
        # 构建并发送修复提示
        logger.info("Building fix prompt...")
        logger.info("正在构建修复提示...")
        
        fix_prompt = build_fix_prompt(task, test_result)
        if fix_prompt is None:
            logger.error("Failed to build fix prompt")
            logger.error("构建修复提示失败")
            continue
        
        # Send fix prompt to AI
        # 发送修复提示给 AI
        logger.info("Sending fix prompt to AI...")
        logger.info("正在发送修复提示给 AI...")
        
        if not send_prompt_with_retry(fix_prompt):
            logger.error("Failed to send fix prompt")
            logger.error("发送修复提示失败")
            continue
        
        # Wait for AI to regenerate the file
        # 等待 AI 重新生成文件
        import time
        logger.info("Waiting for AI to complete the fix (idle check)...")
        logger.info("等待 AI 完成修复（空闲检查）...")
        
        wait_start = time.time()
        fix_applied = False
        while time.time() - wait_start < 60: # Max 1 minute wait
            activate_ide_window()
            if is_ai_idle():
                # Only click Accept if image exists (IDEA mode)
                # 只有当图片存在时才点击 Accept（IDEA 模式）
                if os.path.exists(AI_ACCEPT_BUTTON_IMAGE):
                    logger.info("AI is idle. Clicking Accept...")
                    click_accept_button()
                else:
                    logger.debug("AI is idle. Accept button not needed (Trae Codex auto-applies).")
                    logger.debug("AI 已空闲。不需要 Accept 按钮（Trae Codex 自动应用）。")
                fix_applied = True
                break
            time.sleep(2)
            
        if not fix_applied:
            logger.warning("Timed out waiting for AI fix. Proceeding to next attempt.")
            logger.warning("等待 AI 修复超时。继续下一次尝试。")
        else:
            # Short wait for file system to sync
            time.sleep(2)
    
    return FixResult(success=False, attempts=attempts, final_error=last_error)


# =============================================================================
# UTILITY FUNCTIONS / 工具函数
# =============================================================================

def check_maven_available() -> bool:
    """
    Check if Maven is available in PATH.
    检查 Maven 是否在 PATH 中可用。
    
    Returns:
        True if Maven is available / Maven 可用则返回 True
    """
    try:
        result = subprocess.run(
            [MAVEN_CMD, "-version"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            logger.info("Maven is available")
            logger.info("Maven 可用")
            # Log Maven version
            version_line = result.stdout.split('\n')[0]
            logger.info(f"Maven version: {version_line}")
            return True
        else:
            logger.error("Maven command failed")
            logger.error("Maven 命令失败")
            return False
    except FileNotFoundError:
        logger.error(f"Maven not found: {MAVEN_CMD}")
        logger.error(f"未找到 Maven: {MAVEN_CMD}")
        return False
    except Exception as e:
        logger.error(f"Error checking Maven: {e}")
        logger.error(f"检查 Maven 时出错: {e}")
        return False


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
    
    print("\n🔧 Nuwa Fixer Module - Test Mode")
    print("🔧 Nuwa 修复器模块 - 测试模式\n")
    
    # Check Maven availability
    # 检查 Maven 可用性
    print("Checking Maven availability...")
    print("检查 Maven 可用性...")
    
    if check_maven_available():
        print("✓ Maven is available and ready")
        print("✓ Maven 已可用且就绪")
    else:
        print("✗ Maven is not available")
        print("✗ Maven 不可用")
        print(f"Please ensure {MAVEN_CMD} is in your PATH")
        print(f"请确保 {MAVEN_CMD} 在您的 PATH 中")
