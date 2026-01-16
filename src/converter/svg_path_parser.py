"""
SVGパスデータのパーサーとPPTXフリーフォーム変換 (svg.path使用版)

cairosvgなどの外部ライブラリを使用せず、SVGのパスデータ（d属性）を解析して
python-pptxのフリーフォーム図形として描画します。
"""

import math
from typing import List, Tuple, Optional
from pptx.shapes.freeform import FreeformBuilder
from pptx.util import Inches

# svg.pathのインポート
try:
    from svg.path import parse_path, Line, CubicBezier, QuadraticBezier, Arc, Move
    SVG_PATH_AVAILABLE = True
except ImportError:
    SVG_PATH_AVAILABLE = False
    print("Warning: svg.path module not found. Please install it with `pip install svg.path`")


def convert_svg_path_to_shapes(
    slide, 
    path_data: str, 
    left: float, 
    top: float, 
    width: float, 
    height: float, 
    viewbox: Tuple[float, float, float, float]
) -> List:
    """
    SVGパスデータをPPTXのスライド上のフリーフォーム図形として追加する

    Args:
        slide: PPTXスライド
        path_data: d属性
        left, top, width, height: 配置位置とサイズ（インチ）
        viewbox: SVGのviewBox (min_x, min_y, vb_w, vb_h)
    
    Returns:
        作成されたShapeオブジェクトのリスト（複数の図形になる場合があるため）
    """
    if not SVG_PATH_AVAILABLE:
        return []

    vb_x, vb_y, vb_w, vb_h = viewbox
    scale_x = width / vb_w
    scale_y = height / vb_h

    # 座標変換ヘルパー
    def to_slide_coords(svg_x, svg_y):
        # SVG座標 -> スライド上のインチ座標 -> add_line_segments等はスライド絶対座標を期待する
        sx = Inches(left) + Inches((svg_x - vb_x) * scale_x)
        sy = Inches(top) + Inches((svg_y - vb_y) * scale_y)
        return sx, sy

    try:
        path = parse_path(path_data)
    except Exception as e:
        print(f"Error parsing path data: {e}")
        return []

    shapes = []
    current_builder = None
    start_point = None

    # パスセグメントを反復処理
    # svg.pathはMoveコマンドもセグメントとして扱うが、通常は属性として持っている
    # 連続性をチェックして途切れがあれば新しい図形を開始する
    
    # 最初のMoveコマンドを探す
    # pathはセグメントのリスト
    
    # サブパスごとに処理するためのロジック
    # Moveコマンドが来たら新しいサブパスの開始
    
    for segment in path:
        if isinstance(segment, Move):
            # 前の図形があれば確定させる
            if current_builder:
                shapes.append(current_builder.convert_to_shape())
                current_builder = None
            
            # 新しい図形を開始
            start = segment.end # Moveの行き先が開始点
            sx, sy = to_slide_coords(start.real, start.imag)
            current_builder = slide.shapes.build_freeform(sx, sy)
            start_point = start
            continue

        if current_builder is None:
            # Moveなしで始まった場合のフェイルセーフ（通常ありえないが）
            start = segment.start
            sx, sy = to_slide_coords(start.real, start.imag)
            current_builder = slide.shapes.build_freeform(sx, sy)
            start_point = start

        end = segment.end
        ex, ey = to_slide_coords(end.real, end.imag)

        if isinstance(segment, Line):
            current_builder.add_line_segments([(ex, ey)], close=False)
        
        elif isinstance(segment, (CubicBezier, QuadraticBezier, Arc)):
            # 曲線（Cubic, Quadratic, Arc）を複数の直線セグメントで近似する
            # python-pptxのFreeformBuilderはadd_curved_segmentsを持っていないため
            # 直線近似で描画する。
            NUM_SEGMENTS = 10 # 近似精度（セグメント数）
            points = []
            
            for i in range(1, NUM_SEGMENTS + 1):
                t = i / NUM_SEGMENTS
                # svg.pathのpoint(t)メソッドで座標を取得（複素数）
                pt = segment.point(t)
                sx, sy = to_slide_coords(pt.real, pt.imag)
                points.append((sx, sy))
            
            current_builder.add_line_segments(points, close=False)
            
        # ClosePathはsvg.pathでは明示的なセグメントとしては現れず、
        # 直前のセグメントの終点がサブパスの始点と一致するかどうか、
        # あるいはpathのclosed属性などで判断されるが、svg.pathの仕様を確認する必要がある。
        # svg.path 6.x系ではCloseセグメントがある場合も。
        
        # セグメントが閉じる操作を含む場合
        try:
             # svg.path 6.0仕様: Closeコマンドがある
            from svg.path import Close
            if isinstance(segment, Close):
                current_builder.add_line_segments([(ex, ey)], close=True) # 終点＝始点に戻る
        except ImportError:
            pass

    # ループ終了後の残りをCommit
    if current_builder:
        shapes.append(current_builder.convert_to_shape())

    return shapes
