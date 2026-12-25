# Verification / 验证记录

Date: 2026-12-25 · Python 3.12.3 · Pillow 10.2.0 · font: Noto Sans CJK

## Tests

```
$ python -m unittest discover -s tests -v
Ran 9 tests in 0.827s
OK
```

Covered: Markdown + plain-text parsing, CJK wrapping respects pixel width,
Latin words stay whole, all 6 themes render 1080x1440, long sections
paginate, unknown theme raises, CLI end to end + `--list-themes`.

## Example run

```
$ python -m xhs_card_maker examples/example.md -o examples/cards --theme cream --footer "@my-account"
examples/cards/card-01.png
examples/cards/card-02.png
examples/cards/card-03.png
examples/cards/card-04.png
examples/cards/card-05.png
Done: 5 card(s) in examples/cards/ (theme: cream)

$ python -m xhs_card_maker examples/example.md -o examples/cards-dark --theme dark --footer "@my-account"
Done: 5 card(s) in examples/cards-dark/ (theme: dark)
```

All five cream cards are 1080x1440 PNG (44–67 KB each) and committed under
`examples/cards/`; cover and first content card were visually checked
(title, subtitle, bullets, footer and page numbers render correctly).
