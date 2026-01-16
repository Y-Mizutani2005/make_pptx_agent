"""
アイコン要素（SVGベース）の変換

sf-icon、sf-icon-circleをスライドに配置します。
"""

from typing import Dict
from bs4 import Tag
from pptx.slide import Slide
from pptx.util import Inches
from pptx.enum.shapes import MSO_SHAPE

from ..utils import (
    parse_inline_style,
    resolve_css_variable,
    parse_color,
    get_position_and_size,
    px_to_inches,
)
from ..svg_converter import extract_svg_from_element, svg_to_png


def add_icon_element(
    slide: Slide,
    element: Tag,
    css_vars: Dict[str, str]
) -> None:
    """
    sf-icon要素をPNG画像としてスライドに追加する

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
        width = px_to_inches(48)
    if height is None:
        height = width
    
    # SVG要素を抽出
    svg_element = extract_svg_from_element(element)
    if svg_element is None:
        print("Warning: No SVG found in sf-icon element")
        return
    
    # ピクセルサイズを計算
    width_px = int(width * 96)
    height_px = int(height * 96)
    
    # SVGをPNGに変換
    png_io = svg_to_png(svg_element, width_px, height_px, css_vars)
    
    if png_io is None:
        print("Warning: Failed to convert icon SVG to PNG")
        return
    
    # 画像をスライドに追加
    slide.shapes.add_picture(
        png_io,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height)
    )


def add_icon_circle_element(
    slide: Slide,
    element: Tag,
    css_vars: Dict[str, str]
) -> None:
    """
    sf-icon-circle要素（円形背景付きアイコン）をスライドに追加する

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
        width = px_to_inches(80)
    if height is None:
        height = width
    
    # 背景円を追加
    background = styles.get('background') or styles.get('background-color')
    circle = slide.shapes.add_shape(
        MSO_SHAPE.OVAL,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height)
    )
    
    if background:
        background = resolve_css_variable(background, css_vars)
        color = parse_color(background, css_vars)
        if color:
            circle.fill.solid()
            circle.fill.fore_color.rgb = color
    
    circle.line.fill.background()  # ボーダーなし
    
    # SVGアイコンを抽出して重ねる
    svg_element = extract_svg_from_element(element)
    if svg_element is None:
        return
    
    # アイコンサイズ（円の60%程度）
    icon_size = width * 0.6
    icon_left = left + (width - icon_size) / 2
    icon_top = top + (height - icon_size) / 2
    
    # ピクセルサイズを計算
    icon_px = int(icon_size * 96)
    
    # SVGをPNGに変換
    png_io = svg_to_png(svg_element, icon_px, icon_px, css_vars)
    
    if png_io:
        # 画像として追加
        slide.shapes.add_picture(
            png_io,
            Inches(icon_left),
            Inches(icon_top),
            Inches(icon_size),
            Inches(icon_size)
        )
    else:
        # フォールバック: ネイティブ図形として描画
        print("Info: Falling back to native shape rendering for icon")
        try:
            from ..svg_path_parser import convert_svg_path_to_shapes
            
            # viewBoxを取得
            viewbox = (0, 0, 24, 24) # デフォルト
            if svg_element.has_attr('viewBox'):
                parts = svg_element['viewBox'].replace(',', ' ').split()
                if len(parts) == 4:
                    viewbox = tuple(map(float, parts))
            
            # path要素を探す
            # 複数のpathがある場合も考慮すべきだが、まずは最初の有効なpathのみ
            path = svg_element.find('path')
            if path and path.has_attr('d'):
                d = path['d']
                shapes = convert_svg_path_to_shapes(
                    slide, d, icon_left, icon_top, icon_size, icon_size, viewbox
                )
                
                # 色を設定
                if shapes:
                    fill = path.get('fill') or svg_element.get('fill')
                    # fill="none"の場合は塗りつぶさない
                    if fill and fill.lower() != 'none':
                        color = parse_color(fill, css_vars) or parse_color('#ffffff', css_vars) # デフォルト白
                    else:
                        color = None

                    # 枠線 (stroke) の色
                    stroke = path.get('stroke') or svg_element.get('stroke')
                    stroke_color = parse_color(stroke, css_vars) if stroke and stroke.lower() != 'none' else None

                    for shape in shapes:
                        # 塗りつぶし設定
                        if color:
                            shape.fill.solid()
                            shape.fill.fore_color.rgb = color
                        else:
                            shape.fill.background() # 塗りつぶしなし
                        
                        # 枠線設定
                        if stroke_color:
                            shape.line.color.rgb = stroke_color
                        else:
                            shape.line.fill.background() # 枠線なし
        except Exception as e:
            print(f"Warning: Native shape rendering failed: {e}")
            import traceback
            traceback.print_exc()
