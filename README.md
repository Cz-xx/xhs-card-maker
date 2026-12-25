# xhs-card-maker

把 Markdown/纯文本做成 1080×1440（3:4）PNG 文字卡片组，适合小红书图文笔记：封面卡 + 内容卡，标题/正文自动换行（中文按字断行），内容太长自动分页，6 种配色主题。只依赖 Pillow。

Turn Markdown or plain text into a set of 1080×1440 (3:4) PNG text cards —
a cover card plus content cards with CJK-aware auto-wrapping, automatic
pagination and 6 colour themes. Built for Xiaohongshu/RedNote image posts.
Pillow only.

## 功能 / Features

- 输入 Markdown：`# 标题` 是封面，紧跟的一行是副标题，`## 小节` 开始一张新卡，`- 列表` 是要点，`---` 强制分页；纯文本也能用（第一行作标题）
- 中文自动换行、英文按词换行；一节内容放不下自动续页（标题加「（续）」）
- 6 种主题：`cream`（奶油）`mint`（薄荷）`pink`（粉）`sky`（蓝）`lemon`（柠檬黄）`dark`（深色）
- 每张卡带页码，可加页脚文字（如账号名）；自动寻找系统中文字体，也可用 `--font` 指定

## 安装 / Install

```bash
git clone <this-repo>
cd xhs-card-maker
pip install -r requirements.txt   # Pillow
```

需要 Python 3.10+，以及一个中文字体（Windows 自带微软雅黑、macOS 自带苹方、Linux 装 `fonts-noto-cjk` 即可）。在仓库根目录直接运行 `python -m xhs_card_maker ...`。

## 用法 / Usage

```bash
# 用示例文案生成一套卡片（封面 + 4 张内容卡）
python -m xhs_card_maker examples/example.md -o cards --theme cream --footer "@my-account"

# 换个主题 / 看所有主题
python -m xhs_card_maker examples/example.md -o cards-mint --theme mint
python -m xhs_card_maker --list-themes

# 不要封面卡
python -m xhs_card_maker post.md -o cards --no-cover
```

输出为 `card-01.png`、`card-02.png` …，按顺序上传即可。完整帮助：`python -m xhs_card_maker --help`。

## 输入格式示例 / Input format

```markdown
# 小厨房收纳 5 个小技巧
不用买大柜子，也能把台面收干净

## 先分类，再买盒子
- 把每天用的和偶尔用的分开
- 量好尺寸再下单

## 台面只留三样
每天都用的才配留在台面上，其余全部进柜子。
```

## 测试 / Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
