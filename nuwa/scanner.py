# =============================================================================
# Nuwa (补天) - Scanner Module / 扫描器模块
# =============================================================================
"""
The Radar Module (雷达模块)
扫描模块 - 负责扫描缺失测试的 Java 类

This module scans the src/main/java directory to find Java classes
that don't have corresponding test files in src/test/java.
本模块扫描 src/main/java 目录，查找在 src/test/java 中没有对应测试文件的 Java 类。
"""

import os
import logging
from typing import List, Dict, Optional
from dataclasses import dataclass

from nuwa.config import (
    PROJECT_ROOT,
    get_src_main_path,
    get_src_test_path,
    should_exclude_file,
    VERBOSE
)

# =============================================================================
# LOGGER SETUP / 日志设置
# =============================================================================

logger = logging.getLogger(__name__)


# =============================================================================
# DATA CLASSES / 数据类
# =============================================================================

@dataclass
class ScanTask:
    """
    Represents a single task for test generation.
    表示一个测试生成任务。
    
    Attributes:
        class_name: Simple class name (e.g., "UserService") / 简单类名
        package_name: Full package name (e.g., "com.example.service") / 完整包名
        src_path: Absolute path to source file / 源文件绝对路径
        test_path: Expected absolute path for test file / 测试文件预期绝对路径
    """
    class_name: str
    package_name: str
    src_path: str
    test_path: str
    
    def __str__(self) -> str:
        return f"ScanTask({self.class_name}, src={self.src_path})"
    
    def to_dict(self) -> Dict[str, str]:
        """
        Convert to dictionary for JSON serialization.
        转换为字典以便 JSON 序列化。
        """
        return {
            "class": self.class_name,
            "package": self.package_name,
            "src_path": self.src_path,
            "test_path": self.test_path
        }


# =============================================================================
# CORE FUNCTIONS / 核心函数
# =============================================================================

def extract_package_name(file_path: str) -> Optional[str]:
    """
    Extract package name from a Java source file.
    从 Java 源文件中提取包名。
    
    Args:
        file_path: Absolute path to the Java file / Java 文件的绝对路径
        
    Returns:
        Package name string or None if not found / 包名字符串，未找到则返回 None
        
    Example:
        extract_package_name("C:/project/src/main/java/com/example/service/UserService.java")
        # Returns: "com.example.service"
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                # Skip empty lines and comments
                # 跳过空行和注释
                if not line or line.startswith("//") or line.startswith("/*"):
                    continue
                # Look for package declaration
                # 查找包声明
                if line.startswith("package "):
                    # Extract package name: "package com.example.service;" -> "com.example.service"
                    # 提取包名
                    package_line = line.replace("package ", "").replace(";", "").strip()
                    return package_line
                # If we hit import or class declaration, package is missing
                # 如果遇到 import 或 class 声明，说明没有包声明
                if line.startswith("import ") or line.startswith("public ") or line.startswith("class "):
                    return None
    except Exception as e:
        logger.error(f"Error reading file {file_path}: {e}")
        logger.error(f"读取文件出错 {file_path}: {e}")
    return None


def calculate_test_path(src_path: str, package_name: str, class_name: str) -> str:
    """
    Calculate the expected test file path based on source file info.
    根据源文件信息计算预期的测试文件路径。
    
    Args:
        src_path: Absolute path to source file / 源文件绝对路径
        package_name: Package name of the class / 类的包名
        class_name: Simple class name without .java / 不带 .java 的简单类名
        
    Returns:
        Absolute path where test file should be located / 测试文件应该位于的绝对路径
        
    Example:
        calculate_test_path(
            "C:/project/src/main/java/com/example/UserService.java",
            "com.example",
            "UserService"
        )
        # Returns: "C:/project/src/test/java/com/example/UserServiceTest.java"
    """
    test_base = get_src_test_path()
    
    # Convert package name to directory path
    # 将包名转换为目录路径
    package_path = package_name.replace(".", os.sep) if package_name else ""
    
    # Build test file name: ClassName -> ClassNameTest.java
    # 构建测试文件名: ClassName -> ClassNameTest.java
    test_file_name = f"{class_name}Test.java"
    
    # Combine to get full test path
    # 组合得到完整的测试路径
    return os.path.join(test_base, package_path, test_file_name)


def scan_for_missing_tests() -> List[ScanTask]:
    """
    Scan the project for Java classes missing unit tests.
    扫描项目中缺失单元测试的 Java 类。
    
    This is the main entry point for the Scanner module.
    这是扫描器模块的主入口点。
    
    Returns:
        List of ScanTask objects representing classes without tests
        返回表示缺失测试的类的 ScanTask 对象列表
        
    Process:
        1. Walk through src/main/java directory / 遍历 src/main/java 目录
        2. For each .java file, check exclusion patterns / 对每个 .java 文件检查排除模式
        3. Extract package name from file content / 从文件内容提取包名
        4. Calculate expected test file path / 计算预期的测试文件路径
        5. If test file doesn't exist, add to task list / 如果测试文件不存在，加入任务列表
    """
    src_main_path = get_src_main_path()
    tasks: List[ScanTask] = []
    
    # Validate project structure
    # 验证项目结构
    if not os.path.exists(src_main_path):
        logger.error(f"Source directory not found: {src_main_path}")
        logger.error(f"源代码目录未找到: {src_main_path}")
        raise FileNotFoundError(f"Source directory not found: {src_main_path}")
    
    logger.info(f"Starting scan of: {src_main_path}")
    logger.info(f"开始扫描: {src_main_path}")
    
    # Statistics for logging
    # 用于日志的统计信息
    total_files = 0
    excluded_files = 0
    files_with_tests = 0
    
    # Walk through all directories under src/main/java
    # 遍历 src/main/java 下的所有目录
    for root, dirs, files in os.walk(src_main_path):
        for filename in files:
            # Only process Java files
            # 只处理 Java 文件
            if not filename.endswith(".java"):
                continue
                
            total_files += 1
            src_path = os.path.join(root, filename)
            
            # Check exclusion patterns
            # 检查排除模式
            if should_exclude_file(filename):
                excluded_files += 1
                if VERBOSE:
                    logger.debug(f"Excluded: {filename}")
                    logger.debug(f"已排除: {filename}")
                continue
            
            # Extract class name (remove .java extension)
            # 提取类名（移除 .java 扩展名）
            class_name = filename[:-5]  # Remove ".java"
            
            # Extract package name from file content
            # 从文件内容中提取包名
            package_name = extract_package_name(src_path)
            if package_name is None:
                logger.warning(f"Could not extract package from: {src_path}")
                logger.warning(f"无法从文件提取包名: {src_path}")
                # Use directory structure as fallback
                # 使用目录结构作为后备方案
                relative_path = os.path.relpath(root, src_main_path)
                package_name = relative_path.replace(os.sep, ".")
            
            # Calculate expected test file path
            # 计算预期的测试文件路径
            test_path = calculate_test_path(src_path, package_name, class_name)
            
            # Check if test file exists
            # 检查测试文件是否存在
            if os.path.exists(test_path):
                files_with_tests += 1
                if VERBOSE:
                    logger.debug(f"Test exists for: {class_name}")
                    logger.debug(f"测试已存在: {class_name}")
                continue
            
            # Create task for missing test
            # 为缺失的测试创建任务
            task = ScanTask(
                class_name=class_name,
                package_name=package_name,
                src_path=src_path,
                test_path=test_path
            )
            tasks.append(task)
            
            if VERBOSE:
                logger.info(f"Missing test: {class_name} -> {test_path}")
                logger.info(f"缺失测试: {class_name} -> {test_path}")
    
    # Log summary
    # 记录汇总信息
    missing_count = len(tasks)
    
    logger.info("=" * 70)
    logger.info("SCAN COMPLETE / 扫描完成")
    logger.info("=" * 70)
    logger.info(f"  Total Java files scanned / 扫描的 Java 文件总数: {total_files}")
    logger.info(f"  Excluded by patterns / 按模式排除: {excluded_files}")
    logger.info(f"  Classes with existing tests / 已有测试的类: {files_with_tests}")
    logger.info(f"  Classes missing tests / 缺失测试的类: {missing_count}")
    logger.info("-" * 70)
    
    # Log classes missing tests
    # 记录缺失测试的类
    if tasks:
        logger.info("CLASSES MISSING TESTS / 缺失测试的类列表:")
        for idx, task in enumerate(tasks, 1):
            logger.info(f"  [{idx:3d}] {task.package_name}.{task.class_name}")
            logger.debug(f"        Source / 源文件: {task.src_path}")
            logger.debug(f"        Expected test / 预期测试: {task.test_path}")
    else:
        logger.info("All classes have unit tests! / 所有类都已有单元测试！")
    
    logger.info("=" * 70)
    
    return tasks


def print_task_summary(tasks: List[ScanTask]) -> None:
    """
    Print a human-readable summary of pending tasks.
    打印待处理任务的可读汇总。
    
    Args:
        tasks: List of ScanTask objects / ScanTask 对象列表
    """
    if not tasks:
        print("\n✅ No missing tests found! All classes have unit tests.")
        print("✅ 未发现缺失测试！所有类都已有单元测试。\n")
        return
    
    print("\n" + "=" * 70)
    print(f"📋 TASK LIST / 任务列表 ({len(tasks)} classes need tests)")
    print(f"📋 任务列表 ({len(tasks)} 个类需要测试)")
    print("=" * 70)
    
    for i, task in enumerate(tasks, 1):
        print(f"\n  [{i:3d}] {task.class_name}")
        print(f"        Package / 包: {task.package_name}")
        print(f"        Source  / 源: {task.src_path}")
        print(f"        Test    / 测: {task.test_path}")
    
    print("\n" + "=" * 70 + "\n")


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
    
    # Run scan and print results
    # 运行扫描并打印结果
    print("\n🔍 Nuwa Scanner - Scanning for missing tests...")
    print("🔍 Nuwa 扫描器 - 正在扫描缺失的测试...\n")
    
    try:
        tasks = scan_for_missing_tests()
        print_task_summary(tasks)
    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        print(f"❌ 错误: {e}")
        print("Please check that PROJECT_ROOT is correctly configured in config.py")
        print("请检查 config.py 中的 PROJECT_ROOT 配置是否正确")
