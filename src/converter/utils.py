"""
座標変換とCSSパースのユーティリティ関数

このモジュールはHTMLのスタイル情報をPPTX用の単位に変換する機能を提供します。
"""

import re
from typing import Dict, Optional, Tuple
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor


# 96 DPI を基準にピクセルをインチに変換
DPI = 96


def px_to_inches(px_value: float) -> float:
    """
    ピクセル値をインチに変換する

    Args:
        px_value: ピクセル値

    Returns:
        インチ値
    """
    return px_value / DPI


def parse_px_value(value_str: str) -> Optional[float]:
    """
    'XXpx' 形式の文字列からピクセル値を抽出する

    Args:
        value_str: 'XXpx' 形式の文字列

    Returns:
        ピクセル値（float）、パースできない場合はNone
    """
    if not value_str:
        return None
    
    value_str = value_str.strip()
    
    # 数値のみの場合
    if value_str.isdigit():
        return float(value_str)
    
    # 'px' 単位を含む場合
    match = re.match(r'^([\d.]+)\s*px$', value_str, re.IGNORECASE)
    if match:
        return float(match.group(1))
    
    return None


def parse_inline_style(style_str: str) -> Dict[str, str]:
    """
    インラインスタイル文字列を辞書に変換する

    Args:
        style_str: 'property: value; property2: value2;' 形式の文字列

    Returns:
        プロパティ名をキー、値を値とする辞書
    """
    if not style_str:
        return {}
    
    result = {}
    # セミコロンで分割
    declarations = style_str.split(';')
    
    for declaration in declarations:
        declaration = declaration.strip()
        if ':' not in declaration:
            continue
        
        # 最初のコロンで分割（値にコロンが含まれる場合を考慮）
        colon_index = declaration.index(':')
        prop = declaration[:colon_index].strip().lower()
        value = declaration[colon_index + 1:].strip()
        
        if prop and value:
            result[prop] = value
    
    return result


def resolve_css_variable(value: str, variables: Dict[str, str]) -> str:
    """
    CSS変数（var(--name)）を実際の値に解決する

    Args:
        value: CSS値（var(--name) を含む可能性がある）
        variables: CSS変数の辞書（--name: value）

    Returns:
        解決後の値
    """
    if not value or 'var(' not in value:
        return value
    
    # var(--variable-name) パターンを検索
    pattern = r'var\(\s*(--[\w-]+)\s*(?:,\s*([^)]+))?\s*\)'
    
    def replace_var(match):
        var_name = match.group(1)  # --variable-name
        fallback = match.group(2)  # フォールバック値（オプション）
        
        if var_name in variables:
            return variables[var_name]
        elif fallback:
            return fallback.strip()
        else:
            return match.group(0)  # 解決できない場合は元のまま
    
    return re.sub(pattern, replace_var, value)


def parse_color(color_str: str, variables: Optional[Dict[str, str]] = None) -> Optional[RGBColor]:
    """
    色文字列をRGBColorオブジェクトに変換する

    Args:
        color_str: '#RRGGBB' 形式の色文字列
        variables: CSS変数の辞書（オプション）

    Returns:
        RGBColorオブジェクト、パースできない場合はNone
    """
    if not color_str:
        return None
    
    # CSS変数を解決
    if variables:
        color_str = resolve_css_variable(color_str, variables)
    
    color_str = color_str.strip()
    
    # #RRGGBB 形式
    if color_str.startswith('#'):
        hex_color = color_str[1:]
        
        # #RGB を #RRGGBB に展開
        if len(hex_color) == 3:
            hex_color = ''.join(c * 2 for c in hex_color)
        
        if len(hex_color) == 6:
            try:
                r = int(hex_color[0:2], 16)
                g = int(hex_color[2:4], 16)
                b = int(hex_color[4:6], 16)
                return RGBColor(r, g, b)
            except ValueError:
                return None
    
    return None


def parse_font_size(value_str: str) -> Optional[int]:
    """
    フォントサイズ文字列をポイント値に変換する

    Args:
        value_str: 'XXpx' 形式のフォントサイズ

    Returns:
        ポイント値（int）、パースできない場合はNone
    """
    px_value = parse_px_value(value_str)
    if px_value is None:
        return None
    
    # px を pt に変換（96dpi基準: 1pt = 96/72 px ≈ 1.333px）
    # つまり pt = px * 72 / 96 = px * 0.75
    return int(px_value * 0.75)


def get_position_and_size(
    styles: Dict[str, str],
    variables: Optional[Dict[str, str]] = None
) -> Tuple[Optional[float], Optional[float], Optional[float], Optional[float]]:
    """
    スタイル辞書から位置とサイズをインチ単位で取得する

    Args:
        styles: スタイル辞書
        variables: CSS変数の辞書（オプション）

    Returns:
        (left, top, width, height) のタプル（インチ単位、未指定はNone）
    """
    def get_value(prop: str) -> Optional[float]:
        value = styles.get(prop)
        if value and variables:
            value = resolve_css_variable(value, variables)
        px = parse_px_value(value) if value else None
        return px_to_inches(px) if px is not None else None
    
    left = get_value('left')
    top = get_value('top')
    width = get_value('width')
    height = get_value('height')
    
    return (left, top, width, height)
