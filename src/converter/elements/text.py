"""
テキスト系要素の変換

sf-title, sf-subtitle, sf-heading, sf-text をテキストボックスに変換します。
"""

from typing import Dict, Optional
from bs4 import Tag
from pptx.slide import Slide
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

from ..utils import (
    parse_inline_style,
    resolve_css_variable,
    parse_color,
    parse_font_size,
    get_position_and_size,
    px_to_inches,
)
from ..html_parser import get_element_text


# テキスト配置のマッピング
TEXT_ALIGN_MAP = {
    'left': PP_ALIGN.LEFT,
    'center': PP_ALIGN.CENTER,
    'right': PP_ALIGN.RIGHT,
    'justify': PP_ALIGN.JUSTIFY,
}


def add_text_element(
    slide: Slide,
    element: Tag,
    css_vars: Dict[str, str]
) -> None:
    """
    テキスト系要素（sf-title, sf-subtitle, sf-heading, sf-text）をスライドに追加する

    Args:
        slide: PPTXスライドオブジェクト
        element: HTML要素（BeautifulSoup Tag）
        css_vars: CSS変数の辞書

    Returns:
        None
    """
    # スタイルを取得
    style_str = element.get('style', '')
    styles = parse_inline_style(style_str)
    
    # 位置とサイズを取得
    left, top, width, height = get_position_and_size(styles, css_vars)
    
    # デフォルト値の設定
    if left is None:
        left = 0
    if top is None:
        top = 0
    if width is None:
        width = px_to_inches(1000)  # デフォルト幅
    if height is None:
        # フォントサイズから概算
        font_size_str = styles.get('font-size', '24px')
        font_size_str = resolve_css_variable(font_size_str, css_vars)
        font_size_pt = parse_font_size(font_size_str) or 24
        height = px_to_inches(font_size_pt * 2)  # 行高さを考慮
    
    # テキストボックスを追加
    textbox = slide.shapes.add_textbox(
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height)
    )
    
    text_frame = textbox.text_frame
    text_frame.word_wrap = True
    text_frame.auto_size = None # 自動調整を無効化（指定サイズを遵守）
    
    # マージンをゼロにしてHTMLの配置に近づける
    text_frame.margin_top = 0
    text_frame.margin_bottom = 0
    text_frame.margin_left = 0
    text_frame.margin_right = 0
    
    # テキストを設定
    text_content = get_element_text(element)
    paragraph = text_frame.paragraphs[0]
    paragraph.text = text_content
    
    # 行間設定（HTMLのline-heightを反映、なければデフォルト最適値）
    line_height_str = styles.get('line-height')
    if line_height_str:
        try:
            # 数値のみ（倍率）の場合と仮定
            line_height = float(line_height_str.replace('px', '').replace('em', ''))
            paragraph.line_spacing = line_height
        except ValueError:
            paragraph.line_spacing = 1.2 # デフォルト
    else:
        # 見出し系は少し詰め、本文は少し空ける
        sf_class = element.get('class', [])
        if 'sf-title' in sf_class or 'sf-heading' in sf_class:
            paragraph.line_spacing = 1.0
        else:
            paragraph.line_spacing = 1.2

    # フォントサイズ
    font_size_str = styles.get('font-size')
    if font_size_str:
        font_size_str = resolve_css_variable(font_size_str, css_vars)
        font_size = parse_font_size(font_size_str)
        if font_size:
            paragraph.font.size = Pt(font_size)
    
    # 色
    color_str = styles.get('color')
    if color_str:
        color = parse_color(color_str, css_vars)
        if color:
            paragraph.font.color.rgb = color
    
    # 太字
    font_weight = styles.get('font-weight', '')
    if font_weight == 'bold' or font_weight == '700':
        paragraph.font.bold = True
    
    # フォントファミリー
    font_family = styles.get('font-family')
    if font_family:
        # 最初のフォントを使用
        fonts = [f.strip().strip('"\'') for f in font_family.split(',')]
        if fonts:
            paragraph.font.name = fonts[0]
    
    # テキスト配置
    text_align = styles.get('text-align', 'left')
    alignment = TEXT_ALIGN_MAP.get(text_align, PP_ALIGN.LEFT)
    paragraph.alignment = alignment
