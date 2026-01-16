"""
HTML to PPTX 変換エンジン - メインモジュール

HTMLファイルをパースしてPowerPointファイルに変換します。
"""

import sys
from pathlib import Path
from typing import Dict

from pptx import Presentation
from pptx.util import Inches
from bs4 import Tag

from .html_parser import (
    parse_html_file,
    extract_css_variables,
    extract_slides,
    extract_elements,
    get_sf_class,
)
from .elements.text import add_text_element
from .elements.shape import add_shape_element, add_circle_element
from .elements.list import add_list_element
from .elements.chart_native import add_chart_element_native
from .elements.icon import add_icon_element, add_icon_circle_element


# スライドサイズ（16:9、インチ単位）
SLIDE_WIDTH = 13.333  # 1280px / 96dpi
SLIDE_HEIGHT = 7.5    # 720px / 96dpi


def convert_element(
    pptx_slide,
    element: Tag,
    css_vars: Dict[str, str]
) -> None:
    """
    HTML要素をPPTX要素に変換してスライドに追加する

    Args:
        pptx_slide: PPTXスライドオブジェクト
        element: HTML要素
        css_vars: CSS変数の辞書

    Returns:
        None
    """
    sf_class = get_sf_class(element)
    
    if sf_class in ('sf-title', 'sf-subtitle', 'sf-heading', 'sf-text'):
        add_text_element(pptx_slide, element, css_vars)
    
    elif sf_class == 'sf-list':
        add_list_element(pptx_slide, element, css_vars)
    
    elif sf_class == 'sf-shape':
        add_shape_element(pptx_slide, element, css_vars)
    
    elif sf_class == 'sf-circle':
        add_circle_element(pptx_slide, element, css_vars)
    
    elif sf_class == 'sf-chart':
        add_chart_element_native(pptx_slide, element, css_vars)
    
    elif sf_class == 'sf-icon':
        add_icon_element(pptx_slide, element, css_vars)
    
    elif sf_class == 'sf-icon-circle':
        add_icon_circle_element(pptx_slide, element, css_vars)
    
    elif sf_class == 'sf-image':
        # TODO: 画像要素の変換
        print(f"Warning: sf-image not yet implemented")
    
    elif sf_class == 'sf-table':
        # TODO: 表要素の変換
        print(f"Warning: sf-table not yet implemented")
    
    elif sf_class == 'sf-line':
        # TODO: 線要素の変換
        print(f"Warning: sf-line not yet implemented")
    
    else:
        print(f"Warning: Unknown element class: {sf_class}")


def convert_html_to_pptx(html_path: str, output_path: str) -> None:
    """
    HTMLファイルをPPTXに変換する

    Args:
        html_path: 入力HTMLファイルのパス
        output_path: 出力PPTXファイルのパス

    Returns:
        None
    """
    print(f"Converting: {html_path} -> {output_path}")
    
    # HTMLをパース
    soup = parse_html_file(html_path)
    
    # CSS変数を抽出
    css_vars = extract_css_variables(soup)
    print(f"Found {len(css_vars)} CSS variables")
    
    # スライドを抽出
    html_slides = extract_slides(soup)
    print(f"Found {len(html_slides)} slides")
    
    # PPTXを作成
    prs = Presentation()
    
    # スライドサイズを16:9に設定
    prs.slide_width = Inches(SLIDE_WIDTH)
    prs.slide_height = Inches(SLIDE_HEIGHT)
    
    # 空白レイアウトを取得
    blank_layout = prs.slide_layouts[6]  # 通常、6番目が空白レイアウト
    
    # 各スライドを変換
    for i, html_slide in enumerate(html_slides):
        slide_num = html_slide.get('data-slide-number', i + 1)
        print(f"Processing slide {slide_num}...")
        
        # 新しいスライドを追加
        pptx_slide = prs.slides.add_slide(blank_layout)
        
        # 要素を抽出して変換
        elements = extract_elements(html_slide)
        print(f"  Found {len(elements)} elements")
        
        for element in elements:
            try:
                convert_element(pptx_slide, element, css_vars)
            except Exception as e:
                sf_class = get_sf_class(element)
                print(f"  Error converting {sf_class}: {e}")
    
    # 出力ディレクトリを作成
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    
    # PPTXを保存
    prs.save(output_path)
    print(f"Saved: {output_path}")


def main():
    """
    コマンドライン引数からHTML→PPTX変換を実行する
    """
    if len(sys.argv) < 3:
        print("Usage: python -m src.converter.main <input.html> <output.pptx>")
        sys.exit(1)
    
    html_path = sys.argv[1]
    output_path = sys.argv[2]
    
    convert_html_to_pptx(html_path, output_path)


if __name__ == '__main__':
    main()
