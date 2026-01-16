"""
SVG要素を画像に変換するユーティリティ

SVGをPNG画像に変換し、PPTXに埋め込み可能な形式にします。
svglib + reportlab を使用（純Python、DLL不要）
"""

import io
import re
from typing import Dict, Optional
from bs4 import Tag

# svglib + reportlab を使用（cairosvgの代替）
# svglib + reportlab を使用（cairosvgの代替）
try:
    from svglib.svglib import svg2rlg
    from reportlab.graphics import renderPM
    SVGLIB_AVAILABLE = True
except (ImportError, OSError) as e:
    # Windowsでreportlabがcairoを使おうとして失敗する場合がある
    print(f"Warning: svglib/reportlab not available: {e}")
    SVGLIB_AVAILABLE = False
except Exception as e:
    print(f"Warning: Unexpected error importing svglib: {e}")
    SVGLIB_AVAILABLE = False


def resolve_css_variables_in_svg(svg_str: str, css_vars: Dict[str, str]) -> str:
    """
    SVG文字列内のCSS変数を解決する

    Args:
        svg_str: SVG文字列
        css_vars: CSS変数の辞書

    Returns:
        CSS変数を解決したSVG文字列
    """
    # var(--name) パターンを検索して置換
    pattern = r'var\(\s*(--[\w-]+)\s*\)'
    
    def replace_var(match):
        var_name = match.group(1)
        return css_vars.get(var_name, match.group(0))
    
    return re.sub(pattern, replace_var, svg_str)


def extract_svg_from_element(element: Tag) -> Optional[Tag]:
    """
    HTML要素内の <svg> を抽出する

    Args:
        element: HTML要素

    Returns:
        SVG要素、見つからない場合はNone
    """
    svg = element.find('svg')
    return svg


def svg_to_png(
    svg_element: Tag,
    width: int,
    height: int,
    css_vars: Dict[str, str]
) -> Optional[io.BytesIO]:
    """
    SVG要素をPNG画像（BytesIO）に変換する

    Args:
        svg_element: SVG要素（BeautifulSoup Tag）
        width: 出力幅（ピクセル）
        height: 出力高さ（ピクセル）
        css_vars: CSS変数の辞書

    Returns:
        PNG画像のBytesIO、変換失敗時はNone
    """
    if not SVGLIB_AVAILABLE:
        print("Warning: svglib is not available. SVG conversion skipped.")
        return None
    
    # SVGを文字列に変換
    svg_str = str(svg_element)
    
    # CSS変数を解決
    svg_str = resolve_css_variables_in_svg(svg_str, css_vars)
    
    # viewBoxがない場合は追加
    if 'viewBox' not in svg_str:
        svg_str = svg_str.replace('<svg', f'<svg viewBox="0 0 {width} {height}"', 1)
    
    # xmlns属性がない場合は追加
    if 'xmlns=' not in svg_str:
        svg_str = svg_str.replace('<svg', '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    
    try:
        # 一時ファイルとしてSVGを保存
        svg_bytes = io.BytesIO(svg_str.encode('utf-8'))
        
        # svglibでSVGを読み込み
        drawing = svg2rlg(svg_bytes)
        
        if drawing is None:
            print("Warning: Failed to parse SVG with svglib")
            return None
        
        # スケールを調整
        scale_x = width / drawing.width if drawing.width > 0 else 1
        scale_y = height / drawing.height if drawing.height > 0 else 1
        scale = min(scale_x, scale_y)
        
        drawing.width = width
        drawing.height = height
        drawing.scale(scale, scale)
        
        # PNGに変換
        png_io = io.BytesIO()
        renderPM.drawToFile(drawing, png_io, fmt='PNG')
        png_io.seek(0)
        
        return png_io
    
    except Exception as e:
        print(f"Warning: SVG to PNG conversion failed: {e}")
        return None
