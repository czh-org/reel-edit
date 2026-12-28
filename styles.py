"""Exact version selection. External text can never select a Python module or path."""
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Style:
    profile: str
    title: str
    guide: str
    audio: str
    product: bool
    offer: bool
    fps: tuple
    pacing: tuple = ()


PRODUCT = 'in-feed/product-vo@1'
STYLES = (
    Style(PRODUCT, '信息流 · 产品实拍配音促销', 'docs/styles/product-vo.md',
          'voiceover', True, True, (30,), (45, 90)),
    Style('in-feed/presenter@1', '信息流 · 真人同期声演示', 'docs/styles/presenter.md',
          'sync', True, False, (24, 25, 30, 50, 60)),
    Style('editorial/interview@1', '非信息流 · 访谈精剪', 'docs/styles/interview.md',
          'sync', False, False, (24, 25, 30, 50, 60)),
)


def resolve_style(key):
    matches = [style for style in STYLES if style.profile == key]
    if len(matches) != 1:
        raise ValueError('select one exact type/style@revision from list')
    style = matches[0]
    if not (Path(__file__).parent / style.guide).is_file():
        raise ValueError('missing style guide')
    return style
