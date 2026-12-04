#!/usr/bin/env python3
"""Render the kk-paper-skills overview poster. Run from anywhere."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "skill-overview.png"

W, H = 3040, 2120
BG = (246, 243, 236)
NAVY = (22, 36, 64)
NAVY2 = (36, 54, 92)
INK = (28, 32, 38)
MUTED = (92, 98, 108)
WHITE = (255, 255, 255)
LINE = (220, 214, 204)
GOLD = (201, 162, 79)

GROUPS = [
    {
        "title": "创新点调研专项（独立分栏）",
        "hint": "默认先用 #1 最强方案 → 完后追问关联技能或 10 套全流程",
        "color": (196, 86, 46),
        "items": [
            ("idea-spark  [默认#1]", "1947篇顶会Oral母模式 + 31子卡 + 防撞车"),
            ("innovation-prompt-architect", "全网8大位点扫描 + 定制提示词 + 10轮连出10套"),
            ("aris-idea-creator / ccf-idea-optimizer", "五维透镜单核极简 / 四缺口五环救活想法"),
            ("light-idea / idea-04~10", "谱系三档 / 错例剥洋葱 / 约束松弛 / TRIZ / 跨域算子"),
            ("ccf-idea-reviewer / scoop-check / gate-*", "纯概念严审、双层查重、反拼接与200字毙稿自辩"),
            ("research-gap / topic-framing", "领域趋势缺口扫描与研究问题收敛"),
        ],
    },
    {
        "title": "审稿（分层渐进，不默认 5 团轰炸）",
        "hint": "默认方式一权威主审 → 完后追问方式二红队或专项维度",
        "color": (154, 58, 58),
        "items": [
            ("reviewforge-openreview  [方式一·会议]", "OpenReview 官方字段权威精审 + P0/P1/P2"),
            ("academic-paper-reviewer  [方式一·期刊]", "国际期刊主编 + 同行视角权威精审"),
            ("aaai-review-simulator  [方式二·追问]", "Fatal / Major / Minor 致命伤交叉复核"),
            ("paper-redteam / aris-kill-argument", "R1/R2/AC 红队拒稿边缘测试与200字毙稿"),
            ("scholar-evaluation / peer-review", "专项加审：定量打分 / 8维雷达与漏引排查"),
        ],
    },
    {
        "title": "改稿与故事线升级（启动前必先征得同意）",
        "hint": "调 kkstoryline 前先报步数与耗时，同意后再跑",
        "color": (92, 68, 140),
        "items": [
            ("kkstoryline  [V1·先问再跑]", "七步故事线升级 + 六路逐句精修（约15-30min）"),
            ("kkstoryline-v2  [V2·点名+先问]", "叠加近邻文献、故事契约、独立审修与ZIP"),
            ("yfnskills", "袁非牛老师风格起草 / 润色 / rebuttal"),
            ("paragraph-compare-polish", "同段落多英文版本顶刊审稿人对比推荐"),
            ("paper-version-compare", "多创新方案 / 多版本排位与主线抉择"),
        ],
    },
    {
        "title": "写作、检索与画图",
        "hint": "定真假 → 写叙事 → 逐句润色 → 出架构/数据图",
        "color": (46, 102, 76),
        "items": [
            ("conf-search / lit-search / nature-reader", "顶会顶刊检索与中英对照全文精读"),
            ("paper-skill / research-paper-writing", "框架防造假占位、CV/ML 叙事与彭思达写作法"),
            ("scipilot-writing-skill / anti-defensive", "逐句五段句卡润色、去 AI 味与反防御写作"),
            ("kkimage25-paper-figure / kkimage-visio-ppt", "4K 科研架构图 + 同版可编辑 PPTX / Visio"),
            ("scientific-visualization / latex-writer", "真实数据实验图与 LaTeX 公式编译排版"),
        ],
    },
    {
        "title": "实验闭环与算力监控",
        "hint": "代码快速自检不阻断，实验数值回流正文",
        "color": (176, 112, 36),
        "items": [
            ("auto-experiment", "THINK → EXECUTE → REFLECT 自动实验循环"),
            ("experiment-status", "实时追踪实验进度与 MEMORY_LOG 归档"),
            ("gpu-monitor", "多卡 GPU 空闲占用与显存状态检测"),
        ],
    },
    {
        "title": "投稿审计与收尾",
        "hint": "引用数值核验、模板迁移、Rebuttal 与汇报",
        "color": (64, 84, 112),
        "items": [
            ("cite-verify / aris-citation-audit", "多库核验参考文献存在性与语义支撑"),
            ("aris-paper-claim-audit", "Camera-ready 全文数值与原始实验表逐项核对"),
            ("nature-response / aris-rebuttal", "审稿回复信撰写与 rebuttal 质量审计"),
            ("journal-match / paper-conference-migration", "精准选刊与官方 LaTeX 会议模板一键迁移"),
            ("nature-paper2ppt / progress-report", "论文转组会中文 PPTX 与阶段进展汇报"),
        ],
    },
]

MODES = [
    "接稿吃透",
    "创新点调研专项",
    "分层权威审稿",
    "故事线先问再跑",
    "写初稿",
    "逐句五段句卡润色",
    "十步终检",
    "实验闭环",
]


def font(path, size, index=0):
    return ImageFont.truetype(path, size, index=index)


def pick_fonts():
    hei = "/System/Library/Fonts/Hiragino Sans GB.ttc"
    st = "/System/Library/Fonts/STHeiti Medium.ttc"
    menlo = "/System/Library/Fonts/Menlo.ttc"
    title = font(hei, 62, 0)
    sub = font(hei, 28, 0)
    group = font(hei, 32, 0)
    hint = font(hei, 21, 0)
    skill = font(menlo, 21, 0)
    desc = font(hei, 21, 0)
    chip = font(hei, 22, 0)
    footer = font(hei, 22, 0)
    badge = font(hei, 24, 0)
    try:
        skill.getmask("kk")
    except Exception:
        skill = font(st, 21, 0)
    return title, sub, group, hint, skill, desc, chip, footer, badge


def rounded(draw, box, r, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def text_w(draw, text, fnt):
    return int(draw.textlength(text, font=fnt))


def main():
    title_f, sub_f, group_f, hint_f, skill_f, desc_f, chip_f, footer_f, badge_f = pick_fonts()
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # header
    rounded(d, (0, 0, W, 210), 0, NAVY)
    d.rectangle((0, 210, W, 218), fill=GOLD)

    d.text((72, 42), "KK Paper Skills", font=title_f, fill=WHITE)
    d.text((72, 122), "全链路深度学习科研与论文 Agent 工作台  ·  支持全局/局部一键安装", font=sub_f, fill=(210, 216, 228))

    # right-side stats
    stats = [("71", "技能总数"), ("1", "总路由"), ("6", "专项分栏")]
    x = W - 72
    for num, lab in reversed(stats):
        box_w = 175
        x -= box_w + 18
        rounded(d, (x, 48, x + box_w, 158), 18, NAVY2)
        tw = text_w(d, num, title_f)
        d.text((x + (box_w - tw) / 2, 50), num, font=title_f, fill=GOLD)
        lw = text_w(d, lab, badge_f)
        d.text((x + (box_w - lw) / 2, 118), lab, font=badge_f, fill=(200, 208, 220))

    # router chip under header
    router = "总路由  kk-paper-router"
    rw = text_w(d, router, badge_f) + 48
    rx = 72
    rounded(d, (rx, 236, rx + rw, 288), 16, NAVY)
    d.text((rx + 24, 246), router, font=badge_f, fill=WHITE)

    # mode chips
    mx = rx + rw + 20
    my = 236
    for mode in MODES:
        mw = text_w(d, mode, chip_f) + 36
        if mx + mw > W - 72:
            break
        rounded(d, (mx, my, mx + mw, 288), 16, WHITE, outline=LINE, width=2)
        d.text((mx + 18, 248), mode, font=chip_f, fill=INK)
        mx += mw + 12

    # group grid 2 x 3
    left, top = 72, 324
    right, bottom = W - 72, H - 88
    gap = 28
    cols, rows = 3, 2
    cw = (right - left - gap * (cols - 1)) / cols
    rh = (bottom - top - gap * (rows - 1)) / rows

    for i, g in enumerate(GROUPS):
        r, c = divmod(i, cols)
        x0 = left + c * (cw + gap)
        y0 = top + r * (rh + gap)
        x1, y1 = x0 + cw, y0 + rh
        rounded(d, (x0, y0, x1, y1), 24, WHITE, outline=LINE, width=2)
        rounded(d, (x0 + 10, y0 + 18, x0 + 22, y1 - 18), 6, g["color"])
        d.text((x0 + 40, y0 + 26), g["title"], font=group_f, fill=INK)
        d.text((x0 + 40, y0 + 72), g["hint"], font=hint_f, fill=MUTED)

        inner_top = y0 + 118
        inner_bot = y1 - 24
        n = len(g["items"])
        row_h = min(110, (inner_bot - inner_top) / max(n, 1))
        for j, (name, desc) in enumerate(g["items"]):
            yy = inner_top + j * row_h
            row_box = (x0 + 34, yy, x1 - 24, yy + row_h - 10)
            rounded(d, row_box, 12, (248, 246, 241))
            cy = yy + (row_h - 10) / 2
            d.ellipse((x0 + 50, cy - 7, x0 + 64, cy + 7), fill=g["color"])
            if "  [" in name:
                en_part, tag_part = name.split("  [", 1)
                tag_text = tag_part.rstrip("]")
                d.text((x0 + 80, yy + 14), en_part, font=skill_f, fill=NAVY)
                tx = x0 + 80 + text_w(d, en_part, skill_f) + 14
                tw_tag = text_w(d, tag_text, desc_f) + 18
                rounded(d, (tx, yy + 10, tx + tw_tag, yy + 40), 8, g["color"])
                d.text((tx + 9, yy + 13), tag_text, font=desc_f, fill=WHITE)
            else:
                d.text((x0 + 80, yy + 14), name, font=skill_f, fill=NAVY)
            d.text((x0 + 80, yy + 50), desc, font=desc_f, fill=MUTED)

    # footer
    foot = "创新点默认最强先行+10套全流程可选 · 审稿默认方式一权威精审+方式二追问 · 故事线升级必先报步数耗时征得同意"
    fw = text_w(d, foot, footer_f)
    d.text(((W - fw) / 2, H - 58), foot, font=footer_f, fill=MUTED)

    img.save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT}  {img.size[0]}x{img.size[1]}")


if __name__ == "__main__":
    main()
