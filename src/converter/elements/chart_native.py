"""
グラフ要素のネイティブPPTX変換

SVGグラフをpython-pptxのChartオブジェクトに変換します。
対応グラフ: 棒グラフ、円グラフ
"""

import re
from typing import Dict, List, Optional, Tuple
from bs4 import Tag
from pptx.slide import Slide
from pptx.util import Inches, Pt
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.dml.color import RGBColor

from ..utils import (
    parse_inline_style,
    get_position_and_size,
    px_to_inches,
    parse_color,
    resolve_css_variable,
)
from ..svg_converter import extract_svg_from_element, svg_to_png


def parse_bar_chart_from_svg(svg_element: Tag, css_vars: Dict[str, str]) -> Optional[Dict]:
    """
    SVGから棒グラフのデータを抽出する

    Args:
        svg_element: SVG要素
        css_vars: CSS変数の辞書

    Returns:
        グラフデータ（categories, values, colors）、解析失敗時はNone
    """
    # rect要素を検索（棒グラフのバー）
    rects = svg_element.find_all('rect')
    texts = svg_element.find_all('text')
    
    if len(rects) < 2:
        return None
    
    bars = []
    labels = []
    values = []
    
    # rectからバーデータを抽出
    for rect in rects:
        # スタイルまたは属性から高さを取得
        height_str = rect.get('height', '0')
        y_str = rect.get('y', '0')
        fill = rect.get('fill', '')
        
        # CSS変数を解決
        if fill.startswith('var('):
            fill = resolve_css_variable(fill, css_vars)
        
        try:
            height = float(height_str)
            y = float(y_str)
            
            # 一定の高さ以上のバーのみ（グリッド線を除外）
            if height > 20:
                bars.append({
                    'height': height,
                    'y': y,
                    'fill': fill
                })
        except ValueError:
            continue
    
    # textからラベルと値を抽出
    for text in texts:
        text_content = text.get_text(strip=True)
        
        # 数値を含むテキストを値として、それ以外をラベルとして分類
        if text_content:
            # 数値パターンを検出
            if re.match(r'^[~約]?[\d,.]+[万億人%]*$', text_content):
                values.append(text_content)
            elif not re.match(r'^[\d.]+$', text_content):
                labels.append(text_content)
    
    if len(bars) < 2:
        return None
    
    return {
        'type': 'bar',
        'bars': bars,
        'labels': labels,
        'values': values
    }


def add_native_bar_chart(
    slide: Slide,
    left: float,
    top: float,
    width: float,
    height: float,
    chart_data: Dict,
    css_vars: Dict[str, str]
) -> bool:
    """
    ネイティブ棒グラフをスライドに追加する

    Args:
        slide: PPTXスライドオブジェクト
        left, top, width, height: 位置とサイズ（インチ）
        chart_data: グラフデータ
        css_vars: CSS変数の辞書

    Returns:
        成功した場合True
    """
    try:
        # カテゴリとシリーズを準備
        labels = chart_data.get('labels', [])
        bars = chart_data.get('bars', [])
        
        # ラベルが不足している場合はデフォルト
        if len(labels) < len(bars):
            labels = [f'項目{i+1}' for i in range(len(bars))]
        
        # 高さから値を計算（相対値）
        max_height = max(bar['height'] for bar in bars) if bars else 100
        values = [bar['height'] / max_height * 100 for bar in bars]
        
        # チャートデータを作成
        chart_data_obj = CategoryChartData()
        chart_data_obj.categories = labels[:len(bars)]
        chart_data_obj.add_series('データ', values[:len(labels)])
        
        # 棒グラフを追加
        chart = slide.shapes.add_chart(
            XL_CHART_TYPE.COLUMN_CLUSTERED,
            Inches(left),
            Inches(top),
            Inches(width),
            Inches(height),
            chart_data_obj
        ).chart
        
        # グラフスタイル調整
        try:
            # タイトルを削除
            chart.chart_title.has_title = False
            
            # 凡例を削除
            chart.has_legend = False
            
            # データラベルを表示
            plot = chart.plots[0]
            plot.has_data_labels = True
            data_labels = plot.data_labels
            data_labels.font.size = Pt(14)
            data_labels.font.bold = True
            data_labels.font.name = "Meiryo"
            # 色を設定するために個別のポイントにアクセスする必要があるかもしれないが、一旦デフォルトで表示
            
            # 軸のスタイル
            category_axis = chart.category_axis
            category_axis.tick_labels.font.size = Pt(14)
            category_axis.tick_labels.font.bold = True
            category_axis.tick_labels.font.name = "Meiryo"
            
            value_axis = chart.value_axis
            value_axis.has_major_gridlines = True
            value_axis.tick_labels.font.size = Pt(12)
            value_axis.tick_labels.font.name = "Arial"
            
        except Exception as e:
            print(f"Warning: Failed to set chart style: {e}")
        
        # バーの色を設定
        if chart.series and bars:
            series = chart.series[0]
            for i, bar in enumerate(bars):
                if i < len(series.points):
                    point = series.points[i]
                    fill_color = bar.get('fill', '')
                    color = parse_color(fill_color, css_vars)
                    if color:
                        point.format.fill.solid()
                        point.format.fill.fore_color.rgb = color
        
        return True
        
    except Exception as e:
        print(f"Warning: Failed to create native bar chart: {e}")
        return False


def add_chart_element_native(
    slide: Slide,
    element: Tag,
    css_vars: Dict[str, str]
) -> None:
    """
    sf-chart要素をネイティブグラフまたは画像としてスライドに追加する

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
    
    # data-chart-type属性をチェック
    chart_type = element.get('data-chart-type', 'auto')
    print(f"Debug: Processing chart type: {chart_type}")
    
    # 円グラフを試行
    if chart_type in ('pie', 'doughnut'):
        # 簡易的な円グラフ解析（値を含むテキストを探す）
        # 本格的なSVGパス解析は困難なため、テキストからデータを抽出してグラフ化
        texts = svg_element.find_all('text')
        values = []
        labels = []
        for text in texts:
            content = text.get_text(strip=True)
            if re.match(r'^\d+%?$', content):
                values.append(float(content.strip('%')))
            else:
                labels.append(content)
        
        if values:
            try:
                chart_data = CategoryChartData()
                chart_data.categories = labels[:len(values)]
                chart_data.add_series('Series 1', values)
                
                x, y, cx, cy = Inches(left), Inches(top), Inches(width), Inches(height)
                chart = slide.shapes.add_chart(
                    XL_CHART_TYPE.PIE if chart_type == 'pie' else XL_CHART_TYPE.DOUGHNUT,
                    x, y, cx, cy, chart_data
                ).chart
                
                chart.has_legend = True
                chart.legend.include_in_layout = False
                return
            except Exception as e:
                print(f"Warning: Failed to create native pie chart: {e}")

    # 棒グラフを試行
    if chart_type in ('bar', 'auto'):
        chart_data = parse_bar_chart_from_svg(svg_element, css_vars)
        if chart_data and chart_data.get('type') == 'bar':
            print("Debug: Bar chart data parsed successfully")
            success = add_native_bar_chart(
                slide, left, top, width, height, chart_data, css_vars
            )
            if success:
                print("Debug: Native bar chart added")
                return
            else:
                print("Warning: Failed to add native bar chart")
        else:
            print("Debug: Failed to parse bar chart data from SVG")
    
    # ネイティブ変換失敗時は画像フォールバック
    print("Info: Falling back to image conversion for chart")
    width_px = int(width * 96)
    height_px = int(height * 96)
    
    png_io = svg_to_png(svg_element, width_px, height_px, css_vars)
    
    if png_io is None:
        print("Warning: Failed to convert chart SVG to PNG")
        # プレースホルダー（赤いバツ印のボックス）を表示
        textbox = slide.shapes.add_textbox(
            Inches(left), Inches(top), Inches(width), Inches(height)
        )
        textbox.text = "Chart Conversion Failed"
        return
    
    # 画像をスライドに追加
    slide.shapes.add_picture(
        png_io,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height)
    )
