"""
図形系要素の変換

sf-shape（四角形）、sf-circle（楕円）をPPTXオブジェクトに変換します。
"""

from typing import Dict
from bs4 import Tag
from pptx.slide import Slide
from pptx.util import Inches
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor

from ..utils import (
    parse_inline_style,
    resolve_css_variable,
    parse_color,
    get_position_and_size,
    px_to_inches,
    parse_px_value,
)


def add_shape_element(
    slide: Slide,
    element: Tag,
    css_vars: Dict[str, str]
) -> None:
    """
    sf-shape要素を四角形としてスライドに追加する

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
        width = px_to_inches(100)
    if height is None:
        height = px_to_inches(100)
    
    # 四角形を追加
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height)
    )
    
    # 背景色
    background = styles.get('background') or styles.get('background-color')
    if background:
        background = resolve_css_variable(background, css_vars)
        color = parse_color(background, css_vars)
        if color:
            shape.fill.solid()
            shape.fill.fore_color.rgb = color
        else:
            shape.fill.background()  # 透明
    else:
        shape.fill.background()  # デフォルトは透明
    
    # ボーダー
    border_color_str = styles.get('border-color')
    border_width_str = styles.get('border-width') or styles.get('border')
    
    if border_color_str or border_width_str:
        # border ショートハンドから色を抽出
        if not border_color_str and border_width_str:
            # '1px solid #color' 形式をパース
            parts = border_width_str.split()
            for part in parts:
                if part.startswith('#'):
                    border_color_str = part
                    break
        
        if border_color_str:
            border_color_str = resolve_css_variable(border_color_str, css_vars)
            border_color = parse_color(border_color_str, css_vars)
            if border_color:
                shape.line.color.rgb = border_color
    else:
        # ボーダーなし
        shape.line.fill.background()


def add_circle_element(
    slide: Slide,
    element: Tag,
    css_vars: Dict[str, str]
) -> None:
    """
    sf-circle要素を楕円としてスライドに追加する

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
        width = px_to_inches(100)
    if height is None:
        height = width  # 正円
    
    # 楕円を追加
    shape = slide.shapes.add_shape(
        MSO_SHAPE.OVAL,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height)
    )
    
    # 背景色
    background = styles.get('background') or styles.get('background-color')
    if background:
        background = resolve_css_variable(background, css_vars)
        color = parse_color(background, css_vars)
        if color:
            shape.fill.solid()
            shape.fill.fore_color.rgb = color
        else:
            shape.fill.background()
    else:
        shape.fill.background()
    
    # ボーダー
    border = styles.get('border')
    if border:
        # ボーダーから色を抽出
        parts = border.split()
        for part in parts:
            if part.startswith('#'):
                border_color = parse_color(part, css_vars)
                if border_color:
                    shape.line.color.rgb = border_color
                break
    else:
        shape.line.fill.background()
