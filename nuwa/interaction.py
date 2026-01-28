# =============================================================================
# Nuwa (补天) - Interaction Module / 交互模块
# =============================================================================
"""
The Mechanical Arm Module (机械臂模块)
交互模块 - 负责 UI 自动化控制 AI 编辑器

This module handles all UI automation tasks including:
本模块处理所有 UI 自动化任务，包括：
- Finding and activating the IDE window / 查找和激活 IDE 窗口
- Locating the AI input box via image recognition / 通过图像识别定位 AI 输入框
- Sending prompts via clipboard paste / 通过剪贴板粘贴发送提示
- Keyboard shortcuts and mouse operations / 键盘快捷键和鼠标操作
"""

import os
import time
import logging
from typing import Optional, Tuple

import pyautogui
import pyperclip
import pygetwindow as gw

from nuwa.config import (
    WINDOW_TITLE_KEYWORD,
    IDE_ICON_IMAGE,
    AI_SIDEBAR_ICON_IMAGE,
    AI_INPUT_BOX_IMAGE,
    AI_SEND_ACTIVE_IMAGE,
    AI_SEND_IDLE_IMAGE,
    AI_ACCEPT_BUTTON_IMAGE,
    UI_ACTION_DELAY,
    IMAGE_CONFIDENCE
)

# =============================================================================
# LOGGER SETUP / 日志设置
# =============================================================================

logger = logging.getLogger(__name__)

# Configure PyAutoGUI safety features
# 配置 PyAutoGUI 安全特性
pyautogui.FAILSAFE = True  # Move mouse to corner to abort / 将鼠标移到角落可中止
pyautogui.PAUSE = 0.1      # Small pause between actions / 动作之间的小暂停

# Global state: Track if sidebar has been opened this session
# 全局状态：跟踪 sidebar 在本次会话中是否已打开
_sidebar_opened = False


# =============================================================================
# WINDOW MANAGEMENT / 窗口管理
# =============================================================================

def find_ide_window() -> Optional[gw.Win32Window]:
    """
    Find the IDE window by title keyword.
    通过标题关键字查找 IDE 窗口。
    
    Returns:
        Window object if found, None otherwise
        找到则返回窗口对象，否则返回 None
        
    Note:
        Searches for windows containing WINDOW_TITLE_KEYWORD in their title.
        搜索标题中包含 WINDOW_TITLE_KEYWORD 的窗口。
    """
    try:
        # Get all windows with matching title
        # 获取所有匹配标题的窗口
        windows = gw.getWindowsWithTitle(WINDOW_TITLE_KEYWORD)
        
        if not windows:
            logger.warning(f"No window found with title containing: {WINDOW_TITLE_KEYWORD}")
            logger.warning(f"未找到标题包含 '{WINDOW_TITLE_KEYWORD}' 的窗口")
            return None
        
        # Return the first matching window
        # 返回第一个匹配的窗口
        window = windows[0]
        logger.info(f"Found IDE window: {window.title}")
        logger.info(f"找到 IDE 窗口: {window.title}")
        return window
        
    except Exception as e:
        logger.error(f"Error finding window: {e}")
        logger.error(f"查找窗口时出错: {e}")
        return None


def click_ide_icon() -> bool:
    """
    Click the IDE taskbar icon to bring the window to focus.
    点击 IDE 任务栏图标以将窗口置于焦点。
    """
    if not os.path.exists(IDE_ICON_IMAGE):
        raise FileNotFoundError(f"IDE icon image missing: {IDE_ICON_IMAGE}. Please capture a screenshot of the taskbar icon.")
    
    try:
        logger.info("Searching for IDE taskbar icon...")
        location = pyautogui.locateCenterOnScreen(
            IDE_ICON_IMAGE,
            confidence=IMAGE_CONFIDENCE
        )
        if location:
            logger.info(f"IDE icon found at: ({location.x}, {location.y}). Clicking...")
            pyautogui.click(location.x, location.y)
            time.sleep(UI_ACTION_DELAY)
            return True
        else:
            logger.warning("IDE taskbar icon not found on screen")
            return False
    except Exception as e:
        logger.error(f"Error clicking IDE icon: {e}")
        return False


def click_sidebar_icon() -> bool:
    """
    Click the AI sidebar icon to open the AI panel.
    点击 AI 侧边栏图标以打开 AI 面板。
    """
    if not os.path.exists(AI_SIDEBAR_ICON_IMAGE):
        raise FileNotFoundError(f"Sidebar icon image missing: {AI_SIDEBAR_ICON_IMAGE}. Please capture a screenshot of the sidebar icon.")
    
    try:
        logger.info("Searching for AI sidebar icon to toggle sidebar...")
        location = pyautogui.locateCenterOnScreen(
            AI_SIDEBAR_ICON_IMAGE,
            confidence=IMAGE_CONFIDENCE
        )
        if location:
            logger.info(f"Sidebar icon found at: ({location.x}, {location.y}). Clicking...")
            pyautogui.click(location.x, location.y)
            time.sleep(1.0) # Wait for animation
            return True
        else:
            logger.warning("AI sidebar icon not found on screen")
            return False
    except Exception as e:
        logger.error(f"Error clicking sidebar icon: {e}")
        return False


def ensure_input_visible() -> bool:
    """
    Check if input box is visible. If not, try clicking sidebar icon ONCE per session.
    检查输入框是否可见。如果不可见，每个会话只尝试点击一次侧边栏图标。
    
    Note: Sidebar only needs to be opened once at the start. Once opened, it stays open.
    注意：Sidebar 只需要在开始时打开一次。打开后会保持打开状态。
    """
    global _sidebar_opened
    
    try:
        # Check if input box is ALREADY there
        logger.info("Checking if AI input box is already visible...")
        
        # Handling for newer pyautogui versions which raise ImageNotFoundException
        try:
            box = pyautogui.locateOnScreen(AI_INPUT_BOX_IMAGE, confidence=0.7)
        except Exception:
            box = None
            
        if box:
            logger.info("Input box is already visible.")
            _sidebar_opened = True  # Mark as opened since it's visible
            return True
        
        # If sidebar was already opened this session, don't click again
        # 如果 sidebar 在本次会话中已经打开过，不再重复点击
        if _sidebar_opened:
            logger.debug("Sidebar was already opened this session. Skipping click.")
            logger.debug("Sidebar 在本次会话中已打开过。跳过点击。")
            # Still try to find the input box with a short delay
            time.sleep(0.5)
            try:
                box = pyautogui.locateOnScreen(AI_INPUT_BOX_IMAGE, confidence=0.7)
            except Exception:
                box = None
            if box:
                logger.info("Input box found after short delay.")
                return True
            return True  # Return true anyway since sidebar is open
            
        # First time: try opening sidebar
        # 首次：尝试打开 sidebar
        logger.info("Input box NOT visible. Opening sidebar (first time)...")
        logger.info("输入框不可见。正在打开侧边栏（首次）...")
        if click_sidebar_icon():
            _sidebar_opened = True  # Mark as opened
            # Wait longer for first-time initialization (Trae needs more time)
            # 首次初始化需要更长等待时间（Trae 需要更多时间）
            time.sleep(3.5)
            
            try:
                box = pyautogui.locateOnScreen(AI_INPUT_BOX_IMAGE, confidence=0.7)
            except Exception:
                box = None
                
            if box:
                logger.info("Input box is now visible after opening sidebar.")
                return True
        
        logger.warning("Could not ensure input box visibility.")
        return False
    except Exception as e:
        import traceback
        logger.error(f"Error ensuring input visibility: {e}\n{traceback.format_exc()}")
        return False


def activate_ide_window() -> bool:
    """
    Find and bring the IDE window to foreground safely.
    查找并将 IDE 窗口安全地置于前台。
    """
    # Step 1: Check if window is ALREADY active and visible
    # 步骤 1: 检查窗口是否已经处于活动状态且可见
    window = find_ide_window()
    if window and window.isActive and not window.isMinimized:
        logger.debug("IDE window is already active and visible.")
        # Ensure sidebar is open (this function handles "ensure open" logic)
        ensure_input_visible()
        return True
    
    # Step 2: If not active or minimized, try clicking taskbar icon
    # 步骤 2: 如果不活动或最小化，尝试点击任务栏图标
    if click_ide_icon():
        time.sleep(1.0) # Wait for restore animation
    
    # Refresh window object
    window = find_ide_window()
    if window is None:
        logger.error("Cannot activate: IDE window not found by title.")
        return False
    
    try:
        # Restore if minimized
        if window.isMinimized:
            logger.info("Restoring minimized window...")
            window.restore()
            time.sleep(1.0)
        
        # Bring to foreground
        window.activate()
        time.sleep(0.5)
        
        # Ensure sidebar is visible
        ensure_input_visible()
        
        # Force focus
        pyautogui.press('shift')
        time.sleep(0.2)
        
        if window.isActive:
            return True
        else:
            # Fallback focus click
            pyautogui.click(window.left + 200, window.top + 10)
            return True
            
    except Exception as e:
        logger.error(f"Error activating window: {e}")
        return False
        logger.error(f"Error activating window: {e}")
        logger.error(f"激活窗口时出错: {e}")
        return False


# =============================================================================
# IMAGE RECOGNITION / 图像识别
# =============================================================================

def locate_input_box() -> Optional[Tuple[int, int]]:
    """
    Locate the AI input box on screen using image recognition.
    使用图像识别在屏幕上定位 AI 输入框。
    """
    if not os.path.exists(AI_INPUT_BOX_IMAGE):
        raise FileNotFoundError(f"Input box image missing: {AI_INPUT_BOX_IMAGE}. Please capture a screenshot.")
    
    try:
        # Use PyAutoGUI to locate the image on screen
        # 使用 PyAutoGUI 在屏幕上定位图片
        logger.info("Searching for input box on screen...")
        logger.info("正在屏幕上搜索输入框...")
        
        # Use 0.7 confidence to match ensure_input_visible()
        # 使用 0.7 置信度以匹配 ensure_input_visible()
        location = pyautogui.locateCenterOnScreen(
            AI_INPUT_BOX_IMAGE,
            confidence=0.7
        )
        
        if location:
            logger.info(f"Input box found at: ({location.x}, {location.y})")
            logger.info(f"找到输入框位置: ({location.x}, {location.y})")
            return (location.x, location.y)
        else:
            logger.warning("Input box not found on screen")
            logger.warning("在屏幕上未找到输入框")
            return None
            
    except pyautogui.ImageNotFoundException:
        logger.warning("Input box image not found on screen (ImageNotFoundException)")
        logger.warning("在屏幕上未找到输入框图片 (ImageNotFoundException)")
        return None
    except Exception as e:
        logger.error(f"Error locating input box: {e}")
        logger.error(f"定位输入框时出错: {e}")
        return None


def locate_accept_button() -> Optional[Tuple[int, int]]:
    """
    Locate the AI "Accept All" or "Apply" button on screen.
    在屏幕上定位 AI 的 "Accept All" 或 "Apply" 按钮。
    
    Note: This is optional - returns None if image not found.
    注意: 这是可选的 - 如果图片未找到则返回 None。
    """
    if not os.path.exists(AI_ACCEPT_BUTTON_IMAGE):
        logger.debug(f"Accept button image not configured: {AI_ACCEPT_BUTTON_IMAGE}")
        return None
    
    try:
        location = pyautogui.locateCenterOnScreen(
            AI_ACCEPT_BUTTON_IMAGE,
            confidence=IMAGE_CONFIDENCE
        )
        if location:
            logger.info(f"Accept button found at: ({location.x}, {location.y})")
            return (location.x, location.y)
    except Exception:
        pass
    return None


def click_accept_button() -> bool:
    """
    Click the "Accept All" button if visible.
    如果可见，则点击 "Accept All" 按钮。
    """
    # Note: We don't want to crash if wait_for_file calls this before image exists
    # during the middle of a loop, but the user wants an exception if file missing.
    # However, validate_environment will already have complained.
    coords = locate_accept_button()
    if coords:
        x, y = coords
        logger.info(f"Clicking Accept button at ({x}, {y})...")
        pyautogui.click(x, y)
        time.sleep(UI_ACTION_DELAY)
        return True
    return False


def click_input_box() -> bool:
    """
    Click on the AI input box to focus it.
    点击 AI 输入框使其获得焦点。
    """
    coords = locate_input_box()
    if coords:
        x, y = coords
        logger.info(f"Clicking input box at ({x}, {y})...")
        pyautogui.click(x, y)
        time.sleep(UI_ACTION_DELAY)
        return True
    return False


def click_send_button() -> bool:
    """
    Click the blue 'Send' button to submit the prompt.
    点击蓝色的“发送”按钮以提交提示。
    """
    if not os.path.exists(AI_SEND_ACTIVE_IMAGE):
        raise FileNotFoundError(f"Send button image missing: {AI_SEND_ACTIVE_IMAGE}")
    
    try:
        location = pyautogui.locateCenterOnScreen(
            AI_SEND_ACTIVE_IMAGE,
            confidence=IMAGE_CONFIDENCE
        )
        if location:
            logger.info(f"Clicking Send button at: ({location.x}, {location.y})")
            pyautogui.click(location.x, location.y)
            time.sleep(UI_ACTION_DELAY)
            return True
        else:
            logger.warning("Active Send button not found on screen")
            return False
    except Exception as e:
        logger.error(f"Error clicking send button: {e}")
        return False


def is_ai_idle() -> bool:
    """
    Check if the AI has finished generating (idle gray send button visible).
    检查 AI 是否已完成生成（可见空闲的灰色发送按钮）。
    
    Note: Uses high confidence (0.9) to avoid false positives.
    注意：使用高置信度 (0.9) 以避免误判。
    """
    if not os.path.exists(AI_SEND_IDLE_IMAGE):
        return False
        
    try:
        # Use higher confidence to reduce false positives
        # 使用更高的置信度以减少误判
        location = pyautogui.locateOnScreen(
            AI_SEND_IDLE_IMAGE,
            confidence=0.9  # Higher than default 0.8 to be more strict
        )
        return location is not None
    except Exception:
        return False


# =============================================================================
# TEXT INPUT / 文本输入
# =============================================================================

def send_prompt(prompt: str) -> bool:
    """
    Send a prompt to the AI input box via clipboard paste.
    通过剪贴板粘贴向 AI 输入框发送提示。
    
    Args:
        prompt: The prompt text to send / 要发送的提示文本
        
    Returns:
        True if prompt was sent successfully / 发送成功则返回 True
        
    Process:
        1. Copy prompt to clipboard / 复制提示到剪贴板
        2. Click input box to focus / 点击输入框获取焦点
        3. Paste with Ctrl+V / 使用 Ctrl+V 粘贴
        4. Press Enter to submit / 按 Enter 提交
    """
    if not prompt:
        logger.error("Cannot send empty prompt")
        logger.error("无法发送空提示")
        return False
    
    try:
        # Step 1: Copy prompt to clipboard
        # 步骤 1: 复制提示到剪贴板
        logger.info("Copying prompt to clipboard...")
        logger.info("正在复制提示到剪贴板...")
        pyperclip.copy(prompt)
        time.sleep(0.2)
        
        # Step 2: Click input box to focus (Mandatory)
        # 步骤 2: 点击 input 框获取焦点（强制要求）
        if not ensure_input_visible() or not click_input_box():
            logger.error("STILL cannot find or focus input box. Aborting prompt to prevent accidental pasting into source code.")
            logger.error("仍然找不到或无法聚焦输入框。停止发送以防止代码被错误贴入源代码。")
            return False
        
        time.sleep(UI_ACTION_DELAY)
        
        # Step 3: Select all existing text (Ctrl+A)
        # 步骤 3: 选中所有现有文本 (Ctrl+A)
        logger.info("Selecting existing text...")
        logger.info("正在选中现有文本...")
        pyautogui.hotkey('ctrl', 'a')
        time.sleep(0.2)
        
        # We NO LONGER use 'delete' key for safety. 
        # 我们不再出于安全考虑使用 'delete' 键。
        # Pasting (Ctrl+V) will automatically overwrite the selection.
        # 粘贴 (Ctrl+V) 会自动覆盖选中的内容。
        
        # Step 4: Paste from clipboard
        # 步骤 4: 从剪贴板粘贴
        logger.info("Pasting prompt...")
        logger.info("正在粘贴提示...")
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.5)  # Wait for paste to complete / 等待粘贴完成
        
        # Step 5: Click Send button (Instead of pressing Enter)
        # 步骤 5: 点击发送按钮（而不是按回车）
        logger.info("Clicking send button...")
        if not click_send_button():
            logger.warning("Could not click send button, falling back to Enter key")
            pyautogui.press('enter')
        
        time.sleep(UI_ACTION_DELAY)
        return True
        
    except Exception as e:
        logger.error(f"Error sending prompt: {e}")
        logger.error(f"发送提示时出错: {e}")
        return False


def send_prompt_with_retry(prompt: str, max_retries: int = 3) -> bool:
    """
    Send prompt with retry logic for reliability.
    带重试逻辑发送提示以提高可靠性。
    
    Args:
        prompt: The prompt text to send / 要发送的提示文本
        max_retries: Maximum number of retry attempts / 最大重试次数
        
    Returns:
        True if prompt was eventually sent successfully / 最终发送成功则返回 True
    """
    for attempt in range(max_retries):
        logger.info(f"Send attempt {attempt + 1}/{max_retries}")
        logger.info(f"发送尝试 {attempt + 1}/{max_retries}")
        
        # First ensure window is active
        # 首先确保窗口是活动的
        if not activate_ide_window():
            logger.warning(f"Could not activate window on attempt {attempt + 1}")
            logger.warning(f"第 {attempt + 1} 次尝试无法激活窗口")
            time.sleep(1)
            continue
        
        # Try to send the prompt
        # 尝试发送提示
        if send_prompt(prompt):
            return True
        
        # Wait before retrying
        # 重试前等待
        time.sleep(1)
    
    logger.error(f"Failed to send prompt after {max_retries} attempts")
    logger.error(f"发送提示失败，已尝试 {max_retries} 次")
    return False


# =============================================================================
# KEYBOARD SHORTCUTS / 键盘快捷键
# =============================================================================

def trigger_new_chat() -> bool:
    """
    Attempt to start a new AI chat conversation.
    尝试开始新的 AI 对话。
    """
    try:
        logger.info("Triggering new chat...")
        logger.info("正在触发新对话...")
        
        # NOTE: Ctrl+Shift+N is dangerous in IDEA (Go to File).
        # We will use a safer approach or just clear the box.
        # For now, we rely on the click_sidebar_icon and select-all logic.
        
        # Optional: Some editors use Ctrl+L or Ctrl+K for new chat
        # pyautogui.hotkey('ctrl', 'l') 
        
        logger.info("New chat initiation skipped for safety. Relying on text selection.")
        return True
        
    except Exception as e:
        logger.error(f"Error triggering new chat: {e}")
        return False


def scroll_up_chat() -> None:
    """
    Scroll up in the chat to see more content.
    在对话中向上滚动以查看更多内容。
    """
    try:
        pyautogui.scroll(3)  # Positive = scroll up / 正数 = 向上滚动
        time.sleep(0.2)
    except Exception as e:
        logger.error(f"Error scrolling: {e}")


def scroll_down_chat() -> None:
    """
    Scroll down in the chat to see more content.
    在对话中向下滚动以查看更多内容。
    """
    try:
        pyautogui.scroll(-3)  # Negative = scroll down / 负数 = 向下滚动
        time.sleep(0.2)
    except Exception as e:
        logger.error(f"Error scrolling: {e}")


# =============================================================================
# VALIDATION / 验证
# =============================================================================

def validate_environment() -> bool:
    """
    Validate that the UI automation environment is ready.
    验证 UI 自动化环境是否就绪。
    
    Returns:
        True if environment is valid / 环境有效则返回 True
        
    Checks:
        - IDE window can be found / 可以找到 IDE 窗口
        - All required images exist / 所有需要的图片都存在
    """
    logger.info("Validating UI automation environment...")
    logger.info("正在验证 UI 自动化环境...")
    
    valid = True
    
    # Check IDE window
    # 检查 IDE 窗口
    window = find_ide_window()
    if window is None:
        logger.error("✗ IDE window not found")
        logger.error("✗ 未找到 IDE 窗口")
        valid = False
    else:
        logger.info("✓ IDE window found")
        logger.info("✓ 找到 IDE 窗口")
    
    # List of required images to check
    # 要检查的必需图片列表
    required_images = [
        ("IDE Icon", IDE_ICON_IMAGE),
        ("Sidebar Icon", AI_SIDEBAR_ICON_IMAGE),
        ("Input Box", AI_INPUT_BOX_IMAGE),
        ("Send Active", AI_SEND_ACTIVE_IMAGE),
        ("Send Idle", AI_SEND_IDLE_IMAGE),
    ]
    
    # Optional images (won't fail validation)
    # 可选图片（不会导致验证失败）
    optional_images = [
        ("Accept Button", AI_ACCEPT_BUTTON_IMAGE),
    ]
    
    for name, path in required_images:
        if not os.path.exists(path):
            logger.error(f"✗ {name} image not found: {path}")
            logger.error(f"✗ 未找到 {name} 图片: {path}")
            valid = False
        else:
            logger.info(f"✓ {name} image exists")
            logger.info(f"✓ {name} 图片存在")
    
    for name, path in optional_images:
        if not os.path.exists(path):
            logger.warning(f"○ {name} image not found (optional): {path}")
            logger.warning(f"○ 未找到 {name} 图片 (可选): {path}")
        else:
            logger.info(f"✓ {name} image exists")
            logger.info(f"✓ {name} 图片存在")
    
    return valid


# =============================================================================
# MODULE ENTRY POINT / 模块入口点
# =============================================================================

if __name__ == "__main__":
    # Configure logging for standalone execution
    # 配置独立执行时的日志
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("\n🤖 Nuwa Interaction Module - Test Mode")
    print("🤖 Nuwa 交互模块 - 测试模式\n")
    
    # Run validation
    # 运行验证
    if validate_environment():
        print("\n✅ Environment validation passed!")
        print("✅ 环境验证通过！\n")
        
        # Test window activation
        # 测试窗口激活
        print("Testing window activation...")
        print("测试窗口激活...")
        if activate_ide_window():
            print("Window activated successfully!")
            print("窗口激活成功！")
    else:
        print("\n❌ Environment validation failed!")
        print("❌ 环境验证失败！")
        print("Please ensure IDE is open and input box image is captured.")
        print("请确保 IDE 已打开且已截取输入框图片。")
