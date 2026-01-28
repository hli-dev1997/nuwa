from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN

def create_presentation():
    prs = Presentation()

    # Slide 1: Title
    slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(slide_layout)
    title = slide.shapes.title
    subtitle = slide.placeholders[1]
    title.text = "补天 (Nuwa): 开启 Java 单元测试全自动化时代"
    subtitle.text = "基于 Agent Loop 的 Java 单元测试全量生成与修复方案\n汇报人：Nuwa 团队"

    # Slide 2: Traditional Pain Points
    slide_layout = prs.slide_layouts[1]
    slide = prs.slides.add_slide(slide_layout)
    title = slide.shapes.title
    title.text = "现状分析 - 传统模式的瓶颈"
    content = slide.placeholders[1]
    content.text = (
        "• 效率：手动操作每一个类，无法应对大规模工程\n"
        "• 质量：常规 AI 易产生 NPE、Mock 不全等“垃圾代码”\n"
        "• 成本：生成的测试无法直接运行，需要大量人工二次调试\n"
        "• Token：反复沟通、重复生成导致无效 Token 消耗巨大"
    )

    # Slide 3: Nuwa Advantages
    slide = prs.slides.add_slide(slide_layout)
    title = slide.shapes.title
    title.text = "补天 (Nuwa) 的核心价值"
    content = slide.placeholders[1]
    content.text = (
        "• 全自动扫描：一秒识别全量工程测试漏洞 (Scanner)\n"
        "• 黄金标准：内置防御式 Mock 策略，拒绝 NPE (Generator)\n"
        "• 自愈能力：自动执行 mvn test，失败后 AI 自动修复 (Fixer)\n"
        "• 极致效率：Agent Loop 闭环作业，实现 100% Green Bar"
    )

    # Slide 4: Architecture
    slide = prs.slides.add_slide(slide_layout)
    title = slide.shapes.title
    title.text = "四大模块：炼石补天"
    content = slide.placeholders[1]
    content.text = (
        "1. Scanner (雷达)：全量扫描、精准定位\n"
        "2. Interaction (机械臂)：模拟点击、UI 自动化\n"
        "3. Generator (初号机)：精准 Prompt、监控落盘\n"
        "4. Fixer (维修工)：编译验证、闭环自愈"
    )

    # Slide 5: Summary
    slide = prs.slides.add_slide(slide_layout)
    title = slide.shapes.title
    title.text = "结论：代码质量的“自动化长城”"
    content = slide.placeholders[1]
    content.text = (
        "• 从‘人肉干预’向‘Agent 调度’转型\n"
        "• 极大地降低了单元测试的编写门槛与时间成本\n"
        "• 确保每一份生成的代码都是‘100% 可用’的优质资产"
    )

    prs.save('Nuwa_Presentation.pptx')
    print("Presentation created successfully: Nuwa_Presentation.pptx")

if __name__ == "__main__":
    create_presentation()
