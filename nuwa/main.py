# =============================================================================
# Nuwa (补天) - Main Entry Point / 主入口
# =============================================================================
"""
Nuwa (补天) - Java Unit Test Generator
女娲补天 - Java 单元测试生成器

This is the main orchestration module that implements the "Agent Loop".
这是实现“智能体循环”的核心编排模块。

Execution Flow / 执行流程:
1. Initialize environment and validate configuration / 初始化环境并验证配置
2. Scan for missing tests (Scanner) / 扫描缺失的测试 (雷达)
3. For each missing class (Agent Loop): / 对于每个缺失的类 (循环):
   a. Build and send prompt to AI (Generator/Interaction) / 构建并发送提示 (初号机/机械臂)
   b. Wait for test file generation / 等待测试文件生成
   c. Run verification and fix loop (Fixer) / 运行验证和修复循环 (维修工)
4. Generate final report / 生成最终报告
"""

import os
import sys
import argparse
import logging
import time
from typing import List

from nuwa.config import (
    PROJECT_ROOT,
    LOG_FILE,
    VERBOSE,
    get_src_main_path
)
from nuwa.scanner import scan_for_missing_tests, print_task_summary, ScanTask
from nuwa.interaction import validate_environment, activate_ide_window, trigger_new_chat
from nuwa.generator import generate_test_for_task, GenerationResult
from nuwa.fixer import run_fix_loop, check_maven_available, FixResult

# =============================================================================
# LOGGING SETUP / 日志设置
# =============================================================================

def setup_logging():
    """Configure logging for the entire application."""
    level = logging.DEBUG if VERBOSE else logging.INFO
    
    # Create logger
    logger = logging.getLogger()
    logger.setLevel(level)
    
    # Formatter
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File Handler
    file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

setup_logging()
logger = logging.getLogger(__name__)


# =============================================================================
# AGENT LOOP / 智能体循环
# =============================================================================

def run_agent_loop(tasks: List[ScanTask], dry_run: bool = False):
    """
    Execute the main automation loop for all detected tasks.
    为所有检测到的任务执行主自动化循环。
    
    Args:
        tasks: List of classes missing tests / 缺失测试的类列表
        dry_run: If True, simulate without actual UI actions / 如果为 True，则在没有实际 UI 操作的情况下进行模拟
    """
    total = len(tasks)
    results = []
    start_time = time.time()
    
    # =========================================================================
    # PHASE START LOG / 阶段开始日志
    # =========================================================================
    print("\n" + "🚀" * 30)
    print(f"🚀 STARTING NUWA AGENT LOOP / 开始补天循环")
    print(f"🚀 Total classes to process / 待处理类总数: {total}")
    print("🚀" * 30 + "\n")
    
    logger.info("=" * 70)
    logger.info("AGENT LOOP STARTED / 智能体循环开始")
    logger.info(f"  Total tasks / 任务总数: {total}")
    logger.info(f"  Dry run mode / 模拟运行模式: {dry_run}")
    logger.info("=" * 70)
    
    # List all classes to be processed
    # 列出所有待处理的类
    logger.info("Classes to process / 待处理类列表:")
    for idx, task in enumerate(tasks, 1):
        logger.info(f"  [{idx:3d}] {task.package_name}.{task.class_name}")
    logger.info("-" * 70)
    
    for i, task in enumerate(tasks, 1):
        remaining = total - i
        elapsed = time.time() - start_time
        
        # =====================================================================
        # TASK START LOG / 任务开始日志
        # =====================================================================
        print("\n" + "=" * 70)
        print(f"📦 [{i}/{total}] PROCESSING / 正在处理: {task.class_name}")
        print(f"    Package / 包名: {task.package_name}")
        print(f"    Remaining / 剩余: {remaining} classes")
        print(f"    Elapsed time / 已耗时: {elapsed:.1f}s")
        print("=" * 70)
        
        logger.info("=" * 70)
        logger.info(f"[{i}/{total}] TASK START / 任务开始: {task.class_name}")
        logger.info(f"  Full class name / 完整类名: {task.package_name}.{task.class_name}")
        logger.info(f"  Source file / 源文件: {task.src_path}")
        logger.info(f"  Target test file / 目标测试文件: {task.test_path}")
        logger.info(f"  Remaining tasks / 剩余任务数: {remaining}")
        logger.info(f"  Elapsed time / 已耗时: {elapsed:.1f}s")
        logger.info("-" * 70)
        
        # --- Step 1: Generation ---
        # --- 步骤 1: 生成 ---
        logger.info(f"[{i}/{total}] Step 1: Generating test for {task.class_name}...")
        logger.info(f"[{i}/{total}] 步骤 1: 为 {task.class_name} 生成测试...")
        
        gen_result = generate_test_for_task(task, dry_run=dry_run)
        
        if not gen_result.success:
            print(f"❌ Generation failed / 生成失败: {gen_result.message}")
            logger.error(f"[{i}/{total}] GENERATION FAILED / 生成失败: {task.class_name}")
            logger.error(f"  Reason / 原因: {gen_result.message}")
            results.append((task, gen_result, None))
            continue
        
        logger.info(f"[{i}/{total}] Generation completed / 生成完成: {task.class_name}")
            
        if dry_run:
            logger.info(f"[{i}/{total}] Dry run - skipping verification / 模拟运行 - 跳过验证")
            results.append((task, gen_result, None))
            continue
            
        # --- Step 2: Verification & Fixing ---
        # --- 步骤 2: 验证与修复 ---
        print(f"🔧 Starting verification for {task.class_name}...")
        print(f"🔧 开始验证 {task.class_name}...")
        
        logger.info(f"[{i}/{total}] Step 2: Verifying test for {task.class_name}...")
        logger.info(f"[{i}/{total}] 步骤 2: 验证 {task.class_name} 的测试...")
        
        fix_result = run_fix_loop(task, dry_run=dry_run)
        
        if fix_result.success:
            print(f"✅ SUCCESS: {task.class_name} test is green!")
            print(f"✅ 成功: {task.class_name} 测试已通过！")
            logger.info(f"[{i}/{total}] TASK SUCCESS / 任务成功: {task.class_name}")
            logger.info(f"  Fix attempts / 修复尝试次数: {fix_result.attempts}")
        else:
            print(f"⚠️ FAILED: Could not fix {task.class_name} after {fix_result.attempts} attempts.")
            print(f"⚠️ 失败: 在 {fix_result.attempts} 次尝试后无法修复 {task.class_name}。")
            logger.warning(f"[{i}/{total}] TASK FAILED / 任务失败: {task.class_name}")
            logger.warning(f"  Attempts made / 已尝试次数: {fix_result.attempts}")
            
        results.append((task, gen_result, fix_result))
        
        # =====================================================================
        # PROGRESS SUMMARY LOG / 进度汇总日志
        # =====================================================================
        success_so_far = sum(1 for _, g, f in results if g.success and (f is None or f.success))
        fail_so_far = len(results) - success_so_far
        
        logger.info("-" * 50)
        logger.info(f"PROGRESS UPDATE / 进度更新: [{i}/{total}] completed")
        logger.info(f"  Processed so far / 已处理: {i}")
        logger.info(f"  Success / 成功: {success_so_far}")
        logger.info(f"  Failed / 失败: {fail_so_far}")
        logger.info(f"  Remaining / 剩余: {remaining}")
        logger.info("-" * 50)
        
        # Optional: Start a new chat for the next task to keep context clean
        # 可选：为下一个任务开启新对话以保持上下文清洁
        if i < total and not dry_run:
            print("🧹 Preparing for next task (triggering new chat)...")
            logger.info(f"[{i}/{total}] Preparing for next task / 准备下一个任务...")
            activate_ide_window()
            trigger_new_chat()
            time.sleep(2)
    
    # =========================================================================
    # PHASE END LOG / 阶段结束日志
    # =========================================================================
    total_elapsed = time.time() - start_time
    logger.info("=" * 70)
    logger.info("AGENT LOOP COMPLETED / 智能体循环完成")
    logger.info(f"  Total processed / 已处理总数: {total}")
    logger.info(f"  Total time / 总耗时: {total_elapsed:.1f}s")
    logger.info(f"  Average per task / 平均每任务: {total_elapsed/total:.1f}s" if total > 0 else "N/A")
    logger.info("=" * 70)
            
    return results


# =============================================================================
# REPORTING / 报告
# =============================================================================

def print_final_report(results):
    """
    Print a summary of the entire run.
    打印整个运行的汇总报告。
    """
    print("\n" + "=" * 70)
    print("📊 FINAL EXECUTION REPORT / 最终执行报告")
    print("=" * 70)
    
    total = len(results)
    success_count = sum(1 for _, g, f in results if g.success and (f is None or f.success))
    
    print(f"\nSummary:")
    print(f"  Total Classes Processed / 处理的总类数: {total}")
    print(f"  Successfully Generated & Verified / 成功生成并通过验证: {success_count}")
    print(f"  Failed / 失败: {total - success_count}")
    
    print("\nDetails:")
    for task, gen, fix in results:
        status = "✅ PASS" if gen.success and (fix is None or fix.success) else "❌ FAIL"
        fix_info = f" (Fixed in {fix.attempts} att)" if fix and fix.success and fix.attempts > 1 else ""
        print(f"  {status} | {task.class_name:25} | {gen.message}{fix_info}")
        
    print("\n" + "=" * 70 + "\n")


# =============================================================================
# MAIN / 主函数
# =============================================================================

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Nuwa - Java Unit Test Generator Automation")
    parser.add_argument("--dry-run", action="store_true", help="Simulate without actual UI actions")
    parser.add_argument("--limit", type=int, help="Limit number of classes to process")
    args = parser.parse_args()

    # 1. Welcome Message
    # 1. 欢迎信息
    print("\n" + "*" * 60)
    print("  补天 (Nuwa) - Java Unit Test Automation Agent")
    print("  女娲补天 - Java 单元测试自动化智能体")
    print("*" * 60 + "\n")

    # 2. Pre-flight Checks
    # 2. 预检
    print("🔍 Step 0: Pre-flight Checks / 步骤 0: 环境检查")
    
    # Check project path
    if not os.path.exists(PROJECT_ROOT):
        print(f"❌ Error: PROJECT_ROOT not found at {PROJECT_ROOT}")
        print("Please fix the path in nuwa/config.py")
        return
        
    # Check Maven
    if not args.dry_run and not check_maven_available():
        print("❌ Error: Maven command not found. Please ensure it is in your PATH.")
        return
        
    # Check UI Environment
    if not args.dry_run and not validate_environment():
        print("❌ UI Environment check failed. Some components are missing.")
        print("Please ensure IDE is open and required screenshots exist in resources/ folder.")
        return
    
    print("✅ Pre-flight checks completed.\n")

    # 3. Scanning phase
    # 3. 扫描阶段
    print("📡 Step 1: Scanning for missing tests / 步骤 1: 扫描缺失的测试")
    try:
        tasks = scan_for_missing_tests()
    except Exception as e:
        print(f"❌ Scanning failed: {e}")
        return
        
    if not tasks:
        print("✅ No work to do. All classes have tests!")
        return
        
    if args.limit:
        print(f"⚠️ Limiting execution to first {args.limit} tasks.")
        tasks = tasks[:args.limit]
        
    print_task_summary(tasks)

    # 4. User confirmation
    # 4. 用户确认
    if not args.dry_run:
        try:
            print(f"Ready to process {len(tasks)} classes. Please ENSURE IDEA/Trae is visible.")
            input("Press ENTER to start the automation... (Ctrl+C to abort)")
        except KeyboardInterrupt:
            print("\nAborted by user.")
            return

    # 5. Execute Agent Loop
    # 5. 执行智能体循环
    results = run_agent_loop(tasks, dry_run=args.dry_run)

    # 6. Final Report
    # 6. 最终报告
    print_final_report(results)
    print("Nuwa mission completed. 'Mending the Sky' finished.")
    print("补天任务完成。")

if __name__ == "__main__":
    main()
