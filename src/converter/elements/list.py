"""
箇条書き要素の変換

sf-list（ul/ol）をテキストボックスに変換します。
"""

from typing import Dict
from bs4 import Tag
from pptx.slide import Slide
from pptx.util import Inches, Pt

from ..utils import (
    parse_inline_style,
    resolve_css_variable,
    parse_color,
    parse_font_size,
    get_position_and_size,
    px_to_inches,
)
from ..html_parser import get_list_items


def add_list_element(
    slide: Slide,
    element: Tag,
    css_vars: Dict[str, str]
) -> None:
    """
    sf-list要素を箇条書きテキストボックスとしてスライドに追加する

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
    
    # デフォルト値
    if left is None:
        left = 0
    if top is None:
        top = 0
    if width is None:
        width = px_to_inches(1000)
    
    # 箇条書き項目を取得
    items = get_list_items(element)
    
    # 高さを計算（項目数に基づく）
    font_size_str = styles.get('font-size', '24px')
    font_size_str = resolve_css_variable(font_size_str, css_vars)
    font_size_pt = parse_font_size(font_size_str) or 24
    
    line_height_str = styles.get('line-height', '1.8')
    try:
        line_height = float(line_height_str)
    except ValueError:
        line_height = 1.8
    
    if height is None:
        # 項目数 × 行高さ × フォントサイズ
        estimated_height = len(items) * font_size_pt * line_height * 1.5
        height = px_to_inches(estimated_height)
    
    # テキストボックスを追加
    textbox = slide.shapes.add_textbox(
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height)
    )
    
    text_frame = textbox.text_frame
    text_frame.word_wrap = True
    
    # 色を取得
    color_str = styles.get('color')
    color = None
    if color_str:
        color = parse_color(color_str, css_vars)
    
    # 各項目をパラグラフとして追加
    for i, item_text in enumerate(items):
        if i == 0:
            paragraph = text_frame.paragraphs[0]
        else:
            paragraph = text_frame.add_paragraph()
        
        # テキストを設定（手動マーカーではなく、PPTXネイティブの箇条書きを使用）
        paragraph.text = item_text
        paragraph.level = 0
        
        # フォントサイズ
        if font_size_pt:
            paragraph.font.size = Pt(font_size_pt)
        
        # 色
        if color:
            paragraph.font.color.rgb = color
        
        # フォントファミリー
        font_family = styles.get('font-family')
        if font_family:
            fonts = [f.strip().strip('"\'') for f in font_family.split(',')]
            if fonts:
                paragraph.font.name = fonts[0]
