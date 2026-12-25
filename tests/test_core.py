import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image, ImageDraw

from xhs_card_maker.cli import main
from xhs_card_maker.core import (CARD_H, CARD_W, THEMES, find_font, make_cards,
                                 parse_markdown, render_document, wrap_text)

SAMPLE = """# 小厨房收纳 5 个小技巧
不用买大柜子，也能把台面收干净

## 先分类再买盒子
- 把常用和不常用的分开
- 量好尺寸再下单，避免买回来放不下
- 同类物品放一起，找东西不用翻箱倒柜

## 台面只留三样
每天都用的才配留在台面上，其余全部进柜子。
"""


class ParseTest(unittest.TestCase):
    def test_parse_markdown(self):
        doc = parse_markdown(SAMPLE)
        self.assertEqual(doc.title, "小厨房收纳 5 个小技巧")
        self.assertEqual(doc.subtitle, "不用买大柜子，也能把台面收干净")
        self.assertEqual(len(doc.sections), 2)
        self.assertEqual(doc.sections[0].heading, "先分类再买盒子")
        self.assertTrue(doc.sections[0].blocks[0].startswith("• "))

    def test_parse_plain_text(self):
        doc = parse_markdown("我的标题\n正文第一段，继续写。\n")
        self.assertEqual(doc.title, "我的标题")
        self.assertEqual(len(doc.sections), 1)


class WrapTest(unittest.TestCase):
    def test_wrap_respects_width(self):
        font = find_font(42)
        draw = ImageDraw.Draw(Image.new("RGB", (10, 10)))
        text = "这是一个很长的中文句子用来测试自动换行功能是否正常工作" * 3
        lines = wrap_text(text, font, 936, draw)
        self.assertGreater(len(lines), 1)
        for line in lines:
            self.assertLessEqual(draw.textlength(line, font=font), 936)

    def test_wrap_keeps_latin_words(self):
        font = find_font(42)
        draw = ImageDraw.Draw(Image.new("RGB", (10, 10)))
        lines = wrap_text("hello world this is a wrapping test", font, 300, draw)
        self.assertGreater(len(lines), 1)
        self.assertEqual(" ".join(lines).split(),
                         "hello world this is a wrapping test".split())


class RenderTest(unittest.TestCase):
    def test_render_cards_size_and_count(self):
        cards = render_document(parse_markdown(SAMPLE), theme_name="mint",
                                footer="@test")
        self.assertEqual(len(cards), 3)  # cover + 2 sections
        for card in cards:
            self.assertEqual(card.size, (CARD_W, CARD_H))

    def test_all_themes_render(self):
        doc = parse_markdown(SAMPLE)
        for theme in THEMES:
            cards = render_document(doc, theme_name=theme)
            self.assertEqual(cards[0].size, (1080, 1440))

    def test_long_section_paginates(self):
        long_text = "# 长文\n\n## 一节\n" + "\n".join(
            f"- 第{i}条：把东西放回固定的位置，桌面自然就干净了。" for i in range(30))
        cards = render_document(parse_markdown(long_text))
        self.assertGreater(len(cards), 2)

    def test_unknown_theme_raises(self):
        with self.assertRaises(ValueError):
            render_document(parse_markdown(SAMPLE), theme_name="nope")

    def test_make_cards_and_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            paths = make_cards(SAMPLE, tmp / "out", theme_name="pink")
            self.assertEqual(len(paths), 3)
            with Image.open(paths[0]) as img:
                self.assertEqual(img.size, (1080, 1440))
            src = tmp / "post.md"
            src.write_text(SAMPLE, encoding="utf-8")
            rc = main([str(src), "-o", str(tmp / "cli"), "--theme", "dark",
                       "--footer", "@demo"])
            self.assertEqual(rc, 0)
            self.assertTrue((tmp / "cli" / "card-01.png").exists())
            self.assertEqual(main(["--list-themes"]), 0)


if __name__ == "__main__":
    unittest.main()
