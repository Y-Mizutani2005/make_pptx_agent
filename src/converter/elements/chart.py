"""
グラフ要素（SVGベース）の変換

sf-chartをPNG画像としてスライドに配置します。
"""

from typing import Dict
from bs4 import Tag
from pptx.slide import Slide
from pptx.util import Inches

from ..utils import (
    parse_inline_style,
    get_position_and_size,
    px_to_inches,
    parse_px_value,
)
from ..svg_converter import extract_svg_from_element, svg_to_png


def add_chart_element(
    slide: Slide,
    element: Tag,
    css_vars: Dict[str, str]
) -> None:
    """
    sf-chart要素をPNG画像としてスライドに追加する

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
        width = px_to_inches(400)
    if height is None:
        height = px_to_inches(300)
    
    # SVG要素を抽出
    svg_element = extract_svg_from_element(element)
    if svg_element is None:
        print("Warning: No SVG found in sf-chart element")
        return
    
    # ピクセルサイズを計算（96 DPI基準）
    width_px = int(width * 96)
    height_px = int(height * 96)
    
    # SVGをPNGに変換
    png_io = svg_to_png(svg_element, width_px, height_px, css_vars)
    
    if png_io is None:
        print("Warning: Failed to convert chart SVG to PNG")
        return
    
    # 画像をスライドに追加
    slide.shapes.add_picture(
        png_io,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height)
    )
