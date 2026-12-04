# Design Director

A Claude skill for web pages that look designed, not generated.

Without a brand spec, models build the same page every time: cream ground, a serif head with one italic word, a small drawn illustration. Design Director decides what kind of page it is, takes ground, type and corners from data on real sites, builds tools as real products and brand pages around a large image of the subject, and checks the result in a real browser.

Current version: **V4.16.1**. How the skill works is in [SKILL.md](SKILL.md); why each rule exists is in [CHANGELOG.md](CHANGELOG.md). [中文](#中文)

![Same briefs without the skill (top) and with Design Director (bottom)](docs/images/overview.jpg)

## Results

70 benchmark briefs (`evals/`), same model, built with and without the skill, first screens at 1440×900 with real fonts.

| First screens, 70 pages | No skill | V4.16 | V4.16.1 |
|---|---|---|---|
| Cream ground | 42 | 0 | 0 |
| Common "AI" fonts (Fraunces, Inter, Space Grotesk…) | 60 | 10 | 9 |
| Italic-word heads | 26 | 1 | 0 |
| Small tracked caps labels per page | 6.0 | 0.2 | 0.1 |
| Accent edge bars on tool pages | 0 | 5 | 0 |

In a blind vote on all 70 pairs, V4.16 beat the baseline on 81% of pages, tied on 12%, and lost on 7%. It won every brand page and 93% of shops; tool pages were closer (67% wins, 21% ties).

## Install

```bash
git clone https://github.com/yunningtang/DesignDirector ~/.claude/skills/design-director
pip install pillow playwright && playwright install chromium
python3 ~/.claude/skills/design-director/scripts/fetch_photos.py   # optional offline photo library (~40 MB)
```

Or zip the folder and upload it as a skill. Screenshots with real Google Fonts also need Node/npm.

## Use

Ask Claude for a page as usual ("a landing page for a coffee roaster that ships every Tuesday"). The skill triggers on page and redesign requests and runs the steps in SKILL.md. The scripts can also be run by hand:

```bash
python3 scripts/assign.py --mode persuade --category food --seed coffee --candidates candidates.json
python3 scripts/palette.py --brand "#8A4B2A" --scene light --strategy restrained
python3 scripts/check.py index.html --primary ".hero .btn" --premium
```

## Layout

```
SKILL.md       how it works and the steps (start here)
references/    modes, categories (49 kinds of real sites), scenes, direction, craft, review, defaults
scripts/       assign.py (draws), palette.py (colour), check.py (browser checks), photos/refs helpers
config/        real-site profiles, fonts, navigation, structure
evals/         70 benchmark briefs
data/          photo list (metadata) and its licence
```

## Credits

The premium tier (hero scale, postures, photo list, font classes) is adapted from **Hallmark** (MIT, [`data/HALLMARK_LICENSE`](data/HALLMARK_LICENSE)). Photos come from Wikimedia Commons under their own licences.

---

## 中文

**Design Director** 是一个 Claude skill。没有品牌规范时，模型做出来的网页几乎都是同一个模板：米色底、带一个斜体词的衬线标题、一张手绘小插画。这个 skill 的做法：
- 先判断页面类型；
- 用真实网站的数据定底色、字体和圆角；
- 工具页照真实产品做，品牌页围绕题材的大图做；
- 最后用真实浏览器检查。

70 题盲比：V4.16 胜 81%，平 12%，负 7%。工作原理和步骤见 [SKILL.md](SKILL.md)。
