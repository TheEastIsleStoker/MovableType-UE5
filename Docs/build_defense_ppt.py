# -*- coding: utf-8 -*-
"""生成《活字·印》答辩演示文稿。依赖：python -m pip install python-pptx Pillow"""

import os
import re
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt


TEX_DIR = r"C:\ProgramD\UEProject\finalwork\ArtAssets\Textures"
OUTPUT = Path(
    r"C:\ProgramD\UEProject\finalwork\Docs\Deliverables\答辩PPT-唐梅盛-矣润羲-何知怡-黄沛思.pptx"
)
MANUSCRIPT = OUTPUT.with_name("答辩文字稿-唐梅盛-矣润羲-何知怡-黄沛思.md")
REPO = "github.com/TheEastIsleStoker/MovableType-UE5"

W, H = 13.333, 7.5
M = 0.65
CW = W - 2 * M
PAPER, INK, RED = "F6F0E4", "1C1A18", "B83324"
GOLD, JADE, GRAY = "C4933B", "2E7D6B", "59544E"
WHITE, WASH, EDGE = "FFFFFF", "EFE7D8", "D8CCB8"
BRONZE, NIGHT_LINE, PALE = "815E25", "65543E", "DED3BE"
FONT = "Microsoft YaHei"
TEAM = "唐梅盛（组长）· 矣润羲 · 何知怡 · 黄沛思"
SCROLL = "T_VictoryScroll_D.png"
I = Inches


def read_notes():
    """保留原稿中的操作提示、分段和发言；仅去掉不适用于备注区的 Markdown 标记。"""
    source = MANUSCRIPT.read_text(encoding="utf-8-sig")
    result = {}
    for section in re.split(r"(?m)(?=^#{1,3}[ \t]+)", source):
        heading, _, body = section.partition("\n")
        number = re.search(r"^###\s+.*?【PPT\s*第\s*(\d+)\s*页】", heading)
        if not number:
            continue
        page = int(number.group(1))
        if page in result or not body.strip():
            raise ValueError(f"逐字稿第 {page} 页重复或为空：{heading}")
        body = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1（\2）", body.strip())
        result[page] = body.replace("**", "").replace("`", "")
    if sorted(result) != list(range(1, 13)):
        raise ValueError(f"需有第 1–12 页逐字稿；实际读到：{sorted(result)}")
    return result


def rgb(value):
    return RGBColor.from_string(value)


def panel(s, x, y, w, h, fill=WHITE, edge=EDGE, weight=1):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(x), I(y), I(w), I(h))
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(fill)
    if edge is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = rgb(edge)
        sh.line.width = Pt(weight)
    sh.shadow.inherit = False
    return sh


def rule(s, x1, y1, x2, y2, color=GOLD, weight=0.8):
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, I(x1), I(y1), I(x2), I(y2))
    ln.line.color.rgb = rgb(color)
    ln.line.width = Pt(weight)
    ln.shadow.inherit = False


def text(s, x, y, w, h, value, size=16, color=INK, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, leading=1.15, link=None):
    """尺寸以英寸指定；显式声明东亚字形，避免 Office 主题替换中文字体。"""
    box = s.shapes.add_textbox(I(x), I(y), I(w), I(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_top = tf.margin_bottom = tf.margin_left = tf.margin_right = 0
    for idx, line in enumerate(value.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = leading
        p.space_before = p.space_after = Pt(0)
        r = p.add_run()
        r.text = line
        if link:
            r.hyperlink.address = link
        r.font.name = FONT
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = rgb(color)
        props = r._r.get_or_add_rPr()
        props.set("lang", "zh-CN")
        for tag in ("ea", "cs"):
            node = OxmlElement("a:" + tag)
            node.set("typeface", FONT)
            props.insert_element_before(node, "a:hlinkClick", "a:hlinkMouseOver", "a:extLst")
    return box


def art(s, filename, x, y, w, h):
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"缺少答辩所需的游戏原画：{path}")
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(w / iw, h / ih)
    aw, ah = iw * scale, ih * scale
    return s.shapes.add_picture(path, I(x + (w - aw) / 2), I(y + (h - ah) / 2), I(aw), I(ah))


def glyph(s, name, x, y, side):
    art(s, f"T_Glyph_{name}_D.png", x, y, side, side)


def framed_scroll(s, x, y, side, dark=False):
    panel(s, x, y, side, side, INK if dark else WASH, GOLD, 1.2)
    pad = 0.12
    art(s, SCROLL, x + pad, y + pad, side - 2 * pad, side - 2 * pad)
    for cx, cy, dx, dy in ((x, y, 1, 1), (x + side, y, -1, 1),
                            (x, y + side, 1, -1), (x + side, y + side, -1, -1)):
        rule(s, cx, cy, cx + dx * 0.27, cy, GOLD, 2.7)
        rule(s, cx, cy, cx, cy + dy * 0.27, GOLD, 2.7)


def stamp(s, x, y, label, side=0.61):
    panel(s, x, y, side, side, RED, None)
    panel(s, x + 0.045, y + 0.045, side - 0.09, side - 0.09, None, PAPER, 0.6)
    text(s, x + 0.05, y + 0.05, side - 0.1, side - 0.1, label,
         16, WHITE, True, PP_ALIGN.CENTER, leading=1.0)


def badge(s, value):
    panel(s, M, 1.48, CW, 0.47, WASH, EDGE)
    panel(s, M, 1.48, 0.055, 0.47, RED, None)
    text(s, M + 0.19, 1.49, CW - 0.38, 0.44, value, 14, RED, True)


def cue(s, value):
    panel(s, M, 6.16, CW, 0.52, WASH, EDGE)
    panel(s, M, 6.16, 0.055, 0.52, RED, None)
    text(s, M + 0.17, 6.17, CW - 0.34, 0.49, value, 14.5, RED, True)


def columns(n, gap=0.18, x=M, width=CW):
    w = (width - gap * (n - 1)) / n
    return [(x + k * (w + gap), w) for k in range(n)]


class Deck:
    def __init__(self):
        self.notes = read_notes()
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = I(W), I(H)
        meta = self.prs.core_properties
        meta.title = "活字·印｜UE 5.3.2 期末大作业答辩"
        meta.subject = "基于中国古代活字印刷术的第一人称 3D 解谜游戏"
        meta.author = "唐梅盛、矣润羲、何知怡、黄沛思"

    def page(self, chapter="", title=""):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        n = len(self.prs.slides)
        dark = n in (1, 12)
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb(INK if dark else PAPER)
        s.notes_slide.notes_text_frame.text = self.notes[n]
        if dark:
            rule(s, M, 0.43, W - M, 0.43, NIGHT_LINE)
            rule(s, M, 7.04, W - M, 7.04, NIGHT_LINE)
        else:
            panel(s, M, 0.36, 0.08, 0.18, RED, None)
            text(s, M + 0.18, 0.28, 8.9, 0.33, chapter, 10.5, RED, True)
            text(s, W - M - 2.75, 0.28, 2.75, 0.33, "活字书院   /   MOVABLE TYPE",
                 9, GRAY, align=PP_ALIGN.RIGHT)
            text(s, M, 0.64, CW, 0.65, title, 29, INK, True)
            rule(s, M, 1.37, W - M, 1.37, EDGE)
            rule(s, M, 1.37, M + 0.86, 1.37, GOLD, 2.1)
            rule(s, M, 6.92, W - M, 6.92, EDGE)
            text(s, M, 7.00, CW, 0.26,
                 f"《活字·印》UE 5.3.2 期末大作业答辩  |  {n} / 12",
                 9.5, GRAY, align=PP_ALIGN.RIGHT)
        return s

    def cover(self):
        s = self.page()
        stamp(s, M, 0.76, "印")
        text(s, 1.45, 0.82, 6.2, 0.43, "虚幻引擎课程设计   /   期末答辩", 14, PALE)
        text(s, M, 1.96, 7.05, 1.25, "活 字 · 印", 71, PAPER, True)
        rule(s, M + 0.04, 3.53, 1.62, 3.53, GOLD, 2.5)
        text(s, M + 0.04, 3.80, 6.95, 1.05,
             "基于中国古代活字印刷术的\nUE 5.3.2 3D 解谜游戏", 23, PAPER)
        text(s, M + 0.04, 5.69, 6.75, 0.28, "答 辩 小 组", 11, GOLD, True)
        text(s, M + 0.04, 6.09, 6.88, 0.44, TEAM, 16, PALE)
        framed_scroll(s, 7.83, 1.05, 4.85, True)
        text(s, 7.83, 6.08, 4.85, 0.4, "图录  01     /     排版成篇 · 终局卷轴",
             11, PALE, align=PP_ALIGN.CENTER)

    def loop(self):
        s = self.page("壹   /   玩法演示", "核心规则：一字落下，机关成形")
        steps = ("拾取活字", "落印印台", "化成机关", "取字收回")
        icons = (("Bridge", "桥", "架桥过墨池"), ("Lift", "升", "载人登高阁"),
                 ("Heavy", "重", "镇石启宫门"), ("Seal", "印", "归位入总坛"))
        for k, ((x, w), step, (icon, char, caption)) in enumerate(
                zip(columns(4, 0.24), steps, icons)):
            text(s, x, 1.69, 0.42, 0.53, f"{k+1:02}", 14, RED, True)
            text(s, x + 0.47, 1.66, w - 0.67, 0.59, step, 20, INK, True)
            if k < 3:
                text(s, x + w - 0.11, 1.66, 0.38, 0.59, "→", 18, BRONZE, True)
            panel(s, x, 2.52, w, 3.28)
            glyph(s, icon, x + (w - 1.76) / 2, 2.74, 1.76)
            text(s, x, 4.63, w, 0.42, f"「{char}」", 19, INK, True, PP_ALIGN.CENTER)
            text(s, x, 5.14, w, 0.36, caption, 15, GRAY, align=PP_ALIGN.CENTER)
        cue(s, "【实机演示：第一室落印建桥与取字收回】")

    def rooms(self):
        s = self.page("壹   /   玩法演示", "五室递进：从过墨池到连动三机关")
        text(s, M, 1.52, CW, 0.49, "同一张宋代书院地图，先学会用字，再学会把字拆回来。",
             17, GRAY)
        stages = (
            ("第一室", "初印成桥", "落「桥」成形，\n第一次走过墨池。"),
            ("第二室", "登阁飞虹", "乘升降台上二楼，\n再接一座高空飞桥。"),
            ("第三室", "镇石启阁", "镇石落下开宫门，\n入偏厅取「桥」跨池。"),
            ("第四室", "连环拆印", "先过水，再登高，\n从高廊开启下层宫门。"),
            ("第五室", "排版成篇", "集齐「桥、印、重」，\n回拆旧字补全总坛。"),
        )
        cols = columns(5, 0.14)
        rule(s, cols[0][0] + cols[0][1] / 2, 2.26,
             cols[-1][0] + cols[-1][1] / 2, 2.26, GOLD, 1.3)
        for k, ((x, w), (room, name, desc)) in enumerate(zip(cols, stages), 1):
            accent = RED if k in (1, 5) else JADE
            panel(s, x + w / 2 - 0.068, 2.192, 0.136, 0.136, accent, None)
            panel(s, x, 2.53, w, 3.80)
            text(s, x + 0.13, 2.69, w - 0.26, 0.35, room, 13, accent, True)
            art(s, f"T_Plaque_R{k}_D.png", x + 0.105, 3.15, w - 0.21, (w - 0.21) / 2)
            text(s, x + 0.13, 4.38, w - 0.26, 0.51, name, 19, INK, True)
            rule(s, x + 0.14, 5.00, x + w - 0.14, 5.00, EDGE)
            text(s, x + 0.13, 5.14, w - 0.26, 0.95, desc, 13.1, GRAY)

    def finale(self):
        s = self.page("壹   /   玩法演示", "第五室实机：拆字、排版、成篇")
        steps = (
            ("开北阁取【印】", "用「重」压下镇石，开启北阁。"),
            ("登南阁取【桥】", "乘升降台登阁，将「桥」「印」放入总坛。"),
            ("回拆【重】字补齐总坛 3/3", "回到开门的印台取字；最后一格落印，卷轴亮起。"),
        )
        for k, (title, desc) in enumerate(steps):
            y = 1.65 + k * 1.43
            panel(s, M, y, 7.37, 1.28, WHITE if k < 2 else WASH)
            text(s, M + 0.19, y + 0.14, 0.58, 0.48, f"0{k+1}", 22, RED, True)
            text(s, M + 0.99, y + 0.12, 6.15, 0.49, title, 20, INK, True)
            text(s, M + 0.99, y + 0.68, 6.17, 0.42, desc, 14.2, GRAY)
        framed_scroll(s, 8.52, 1.60, 3.92)
        text(s, 8.30, 5.62, 4.36, 0.36, "三字归位   /   金尘散开，古筝入场",
             12.5, BRONZE, align=PP_ALIGN.CENTER)
        cue(s, "【实机演示：第五室回拆「重」字与古筝通关演出】")

    def architecture(self):
        s = self.page("贰   /   个人工作（一）", "唐梅盛：核心架构、输入与交互")
        badge(s, "唐梅盛 ｜ 组长 · UE 核心架构主程 ｜ 工作量占比 35% ｜ ★★★★★")
        text(s, M, 2.13, 4.30, 0.40, "四层架构", 17, RED, True)
        text(s, 5.35, 2.13, 7.30, 0.40, "从状态切换到手持反馈", 17, RED, True)
        layers = (("Core", "进度与契约"), ("Player", "输入与聚焦"),
                  ("Gameplay", "活字与机关"), ("UI", "界面与反馈"))
        highlights = (
            ("AMTGameMode 状态机", "主菜单、游玩、暂停、通关由同一套进度逻辑管理。"),
            ("IMTInteractable 统一接口", "活字和印台共用交互契约，无需逐类编写按键逻辑。"),
            ("零输入资产依赖", "Enhanced Input 在运行时创建输入动作与按键映射。"),
            ("射线高亮与手持呼吸微晃", "准星聚焦时描边；拾取后平滑吸附到手持点。"),
        )
        for k, ((en, zh), (title, desc)) in enumerate(zip(layers, highlights)):
            y = 2.69 + 0.98 * k
            panel(s, M, y, 4.30, 0.82, WASH if k % 2 == 0 else WHITE)
            panel(s, M, y, 0.06, 0.82, (RED, JADE, GOLD, GRAY)[k], None)
            text(s, M + 0.20, y + 0.08, 2.07, 0.65, en, 18, INK, True)
            text(s, M + 2.36, y + 0.08, 1.75, 0.65, zh, 14, GRAY, align=PP_ALIGN.RIGHT)
            text(s, 5.35, y - 0.01, 7.27, 0.39, title, 17, INK, True)
            text(s, 5.35, y + 0.42, 7.27, 0.40, desc, 14, GRAY)
            if k < 3:
                rule(s, 5.35, y + 0.90, W - M, y + 0.90, EDGE)

    def pipeline(self):
        s = self.page("贰   /   个人工作（一续）", "唐梅盛：盖章、总坛、防卡关与打包")
        badge(s, "唐梅盛 ｜ 核心玩法闭环与发布管线（35%）")
        cards = (
            ("01  /  印台交互", "0.16 s", "盖章下压动画", "同一个键：空台落印、空手取字、持字替换。"),
            ("02  /  终局监听", "3 / 3", "总坛槽位匹配", "监听各印台的状态变化，三个字都归位才通关。"),
            ("03  /  房间归位", "防卡关", "记录本室存档点", "误落墨池就送回本室；也可按键重置活字。"),
            ("04  /  构建交付", "325.4 MB", "Windows Shipping", "UBT 编译，再烹饪地图与资源，生成独立发布包。"),
        )
        for k, (label, metric, title, desc) in enumerate(cards):
            x, w = columns(2, 0.20)[k % 2]
            y = 2.19 + (k // 2) * 2.24
            panel(s, x, y, w, 2.06)
            text(s, x + 0.22, y + 0.13, w - 0.44, 0.32, label, 12, RED, True)
            text(s, x + 0.22, y + 0.54, 2.64, 0.65, metric, 28, INK, True)
            text(s, x + 2.94, y + 0.63, w - 3.16, 0.47, title, 14, BRONZE, True)
            rule(s, x + 0.23, y + 1.35, x + w - 0.23, y + 1.35, EDGE)
            text(s, x + 0.22, y + 1.46, w - 0.44, 0.43, desc, 13.4, GRAY)

    def sculpture(self):
        s = self.page("贰   /   个人工作（二）", "矣润羲：三大机关与十件精雕资产")
        badge(s, "矣润羲 ｜ UE 机关组件与 3D 资产管线 ｜ 工作量占比 25% ｜ ★★★★☆")
        text(s, M, 2.10, 5.13, 0.42, "AMTMechanismBase", 21, INK, True)
        text(s, M, 2.58, 5.14, 0.38, "基类统一验字、过渡进度与声画触发。", 14, GRAY)
        for k, (icon, name, desc) in enumerate((
            ("Bridge", "木虹桥", "各材质槽共用溶解进度，显形后开放碰撞。"),
            ("Lift", "青石升降台", "位移缓入缓出，玩家站在台上平稳起停。"),
            ("Heavy", "镇石与宫门", "玉玺显形下落，随后朱漆宫门抬起。"),
        )):
            y = 3.14 + k * 1.12
            panel(s, M, y, 5.10, 1.01)
            glyph(s, icon, M + 0.10, y + 0.09, 0.82)
            text(s, M + 1.06, y + 0.09, 3.87, 0.35, name, 16, INK, True)
            text(s, M + 1.06, y + 0.48, 3.86, 0.42, desc, 12.2, GRAY)
        x, w = 6.00, W - M - 6.00
        panel(s, x, 2.15, w, 4.46)
        glyph(s, "Seal", x + 0.18, 2.29, 0.49)
        text(s, x + 0.81, 2.30, w - 1.0, 0.45, "宋代精雕资产  /  10 件", 18, INK, True)
        rows = (
            ("P0", "印章", "活字块 4,932 面；玉玺镇石 12,704 面"),
            ("P1", "交互台", "宣纸印案 16,328 面；排版总坛 14,996 面"),
            ("P2", "机关", "木虹桥 16,108 面；青石升降台；\n朱漆宫门 16,560 面"),
            ("P3", "建筑", "歇山飞檐 18,792 面；六角宫灯柱；\n检字木架 17,518 面"),
        )
        y = 2.91
        for k, (level, group, desc) in enumerate(rows):
            h = 0.56 if k < 2 else 0.82
            rule(s, x + 0.18, y, x + w - 0.18, y, EDGE)
            text(s, x + 0.18, y, 0.51, h, level, 14, BRONZE if k == 0 else JADE, True)
            text(s, x + 0.80, y, 0.90, h, group, 13.5, INK, True)
            text(s, x + 1.74, y, w - 1.91, h, desc, 13, GRAY)
            y += h
        panel(s, x + 0.17, 5.91, w - 0.34, 0.49, WASH, None)
        text(s, x + 0.28, 5.93, w - 0.56, 0.45,
             "1:1 厘米入库   /   拱桥等采用 ComplexAsSimple 碰撞", 12.6, INK, True)

    def materials(self):
        s = self.page("贰   /   个人工作（三）", "何知怡：五室关卡、材质与光影")
        badge(s, "何知怡 ｜ UE 关卡、材质着色器与特效 ｜ 工作量占比 22% ｜ ★★★★☆")
        data = (
            ("01", "关卡装配", "单图五室", RED,
             (("连续路线", "五间书院连在一张地图里。"),
              ("引用装配", "印台连接机关，总坛绑定三个槽位。"),
              ("跌落恢复", "配置出生点、存档点与墨池跌落区。"))),
            ("02", "材质着色", "Material Graph", JADE,
             (("水墨溶解", "世界空间噪声勾出朱砂与金色边缘。"),
              ("世界对齐砖石", "按世界坐标投影，大墙面不拉伸砖纹。"),
              ("双层 Panner 墨池", "两层波纹交错滚动，让反光持续变化。"))),
            ("03", "粒子光影", "Niagara × Lumen", BRONZE,
             (("落印与通关", "Niagara 驱动落印爆散与终局粒子。"),
              ("书院氛围", "漂浮金尘配合宫灯暖光与黄昏天色。"),
              ("后处理", "调节曝光和辉光，让印台前的字清晰可辨。"))),
        )
        for (x, w), (idx, title, sub, accent, items) in zip(columns(3), data):
            panel(s, x, 2.20, w, 4.45)
            panel(s, x, 2.20, w, 0.055, accent, None)
            text(s, x + 0.19, 2.43, 0.59, 0.46, idx, 20, accent, True)
            text(s, x + 0.91, 2.39, w - 1.12, 0.54, title, 22, INK, True)
            text(s, x + 0.20, 3.06, w - 0.40, 0.36, sub, 14, accent, True)
            rule(s, x + 0.20, 3.55, x + w - 0.20, 3.55, EDGE)
            for k, (key, desc) in enumerate(items):
                y = 3.70 + k * 0.94
                text(s, x + 0.20, y, w - 0.40, 0.33, key, 14.5, INK, True)
                text(s, x + 0.20, y + 0.36, w - 0.40, 0.52, desc, 13, GRAY)

    def interface(self):
        s = self.page("贰   /   个人工作（四）", "黄沛思：中文界面、原创音频与交付测试")
        badge(s, "黄沛思 ｜ UE UMG/Slate 界面、音频与测试 ｜ 工作量占比 18% ｜ ★★★☆☆")
        data = (
            ("01   /   中文界面", "UMG / Slate",
             "纯 C++ 构建 HUD、菜单与铭牌。准星随交互状态变色，同时提示室名和手持活字。"),
            ("02   /   声音与纹理", "6 条原创音频",
             "五声音阶配乐与音效挂接引擎事件。砖墙、水面法线使用法线压缩，关闭 sRGB。"),
            ("03   /   回归与交付", "PIE + Shipping",
             "在编辑器和成品包跑通五室，回归掉水、跨室重置、连按及多分辨率界面，整理提交文档。"),
        )
        for (x, w), (label, title, body) in zip(columns(3), data):
            panel(s, x, 2.18, w, 2.76)
            text(s, x + 0.22, 2.35, w - 0.44, 0.32, label, 12, RED, True)
            text(s, x + 0.22, 2.83, w - 0.44, 0.51, title, 20, INK, True)
            rule(s, x + 0.22, 3.49, x + w - 0.22, 3.49, EDGE)
            text(s, x + 0.22, 3.62, w - 0.44, 1.09, body, 14.1, GRAY)
        text(s, M, 5.16, CW, 0.41, "四人工作量占比", 16, INK, True)
        x = M
        for name, pct, color, fg in (
            ("唐梅盛", 35, GOLD, INK), ("矣润羲", 25, JADE, WHITE),
            ("何知怡", 22, GRAY, WHITE), ("黄沛思", 18, RED, WHITE),
        ):
            w = CW * pct / 100
            panel(s, x, 5.79, w, 0.71, color, None)
            text(s, x, 5.81, w, 0.67, f"{name}   {pct}%", 15, fg, True, PP_ALIGN.CENTER)
            x += w

    def engineering(self, title, part, cases):
        s = self.page(f"叁   /   工程难点与解法（{part}）", title)
        for (x, w), (idx, heading, problem, solution, result) in zip(columns(2, 0.22), cases):
            y = 1.69
            panel(s, x, y, w, 4.98)
            text(s, x + 0.23, y + 0.19, w - 0.46, 0.32, f"工程难点   /   {idx}", 12, RED, True)
            text(s, x + 0.23, y + 0.64, w - 0.46, 0.83, heading, 20, INK, True)
            rule(s, x + 0.23, y + 1.57, x + w - 0.23, y + 1.57, EDGE)
            text(s, x + 0.23, y + 1.72, 0.72, 0.34, "问题", 13.5, RED, True)
            text(s, x + 1.04, y + 1.68, w - 1.29, 0.87, problem, 15, INK,
                 anchor=MSO_ANCHOR.TOP)
            rule(s, x + 0.23, y + 2.67, x + w - 0.23, y + 2.67, EDGE)
            text(s, x + 0.23, y + 2.87, 0.72, 0.34, "解法", 13.5, JADE, True)
            text(s, x + 1.04, y + 2.82, w - 1.29, 1.13, solution, 15, INK,
                 anchor=MSO_ANCHOR.TOP)
            panel(s, x + 0.18, y + 4.15, w - 0.36, 0.61, WASH, None)
            text(s, x + 0.29, y + 4.18, w - 0.58, 0.53, result, 14, INK, True,
                 PP_ALIGN.CENTER)

    def closing(self):
        s = self.page()
        stamp(s, M, 0.70, "印")
        text(s, 1.45, 0.76, 9.00, 0.44, "肆   /   交付说明、后续展望与致谢", 15, PALE)
        text(s, M, 1.55, CW, 0.84, "谢谢各位老师批评指正", 44, PAPER, True)
        rule(s, M + 0.02, 2.69, M + 1.02, 2.69, GOLD, 2.2)
        x2 = 7.96
        text(s, M, 3.03, 6.89, 0.37, "01   /   开源仓库", 13, GOLD, True)
        text(s, M, 3.49, 7.03, 0.48, REPO, 17, PAPER, True, link="https://" + REPO)
        text(s, M, 4.02, 7.02, 0.36, "工程、C++ 源代码、说明文档与四人分工", 14, PALE)
        text(s, M, 4.64, 7.02, 0.37, "02   /   免安装 Windows Shipping 成品包", 13, GOLD, True)
        text(s, M, 5.08, 7.02, 0.49, "finalwork.exe (325.4 MB)", 22, PAPER, True)
        text(s, M, 5.63, 7.02, 0.39, "解压完整目录，双击启动，无需安装虚幻引擎。", 14, PALE)
        rule(s, 7.57, 3.03, 7.57, 6.02, NIGHT_LINE)
        text(s, x2, 3.03, 4.65, 0.37, "03   /   后续展望", 13, GOLD, True)
        text(s, x2, 3.58, 4.66, 0.66, "双字合排", 31, PAPER, True)
        text(s, x2, 4.47, 4.55, 1.39,
             "保留取字、落印的操作，让两个字组合出新的机关：哪个先印，哪个留到最后？",
             18, PALE)
        text(s, M, 6.42, CW, 0.36, TEAM, 14, PALE)

    def save(self):
        self.cover()
        self.loop()
        self.rooms()
        self.finale()
        self.architecture()
        self.pipeline()
        self.sculpture()
        self.materials()
        self.interface()
        self.engineering("暂停输入与水墨桥碰撞", "一", (
            ("01", "零蓝图 Enhanced Input\n与暂停态恢复",
             "暂停后按键不再响应，或焦点留在菜单，玩家便无法回到游戏。",
             "运行时创建动作和映射；让暂停键在暂停态仍可触发，并在菜单与游戏之间移交输入焦点。",
             "同一暂停键既能进入菜单，也能恢复游玩。"),
            ("02", "多槽水墨溶解\n与拱桥 ComplexAsSimple 碰撞",
             "只改一个材质槽，栏杆会落后于桥面；粗略碰撞盒又会挡住拱坡。",
             "每槽建立动态材质实例，共用溶解进度；达阈值再开碰撞，以复杂网格贴合实际坡面。",
             "桥面与栏杆同步显形，玩家沿拱坡顺畅通过。"),
        ))
        self.engineering("全 C++ 中文界面、防软锁与精准烹饪", "二", (
            ("03", "抽象 UUserWidget 陷阱\n与 CJK 中文回退字体",
             "抽象用户控件基类不能直接实例化；缺少中文字形时，菜单与铭牌会显示方框。",
             "由具体 C++ 子类构建控件树，字体采用引擎内置 CJK 回退，不依赖默认字体的中文字形。",
             "HUD、菜单和世界空间铭牌均能显示中文。"),
            ("04", "跨室持字防软锁归位\n与白名单精准烹饪",
             "只重置地面活字会漏掉手持字；无关资源被烹饪，又会增大发布包。",
             "归位时同时处理手持状态；跌落后回到本室存档点。发布时用白名单限定地图与资源。",
             "本室可恢复；Windows 成品包为 325.4 MB。"),
        ))
        self.closing()
        if len(self.prs.slides) != 12:
            raise ValueError("演示文稿必须恰好包含 12 页")
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        self.prs.save(str(OUTPUT))


if __name__ == "__main__":
    Deck().save()
    print(OUTPUT)
