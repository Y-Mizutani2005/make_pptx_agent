"""
HTMLファイルのパース処理

このモジュールはHTMLファイルを読み込み、スライドと要素を抽出する機能を提供します。
"""

import re
from pathlib import Path
from typing import Dict, List, Optional
from bs4 import BeautifulSoup, Tag


def parse_html_file(file_path: str) -> BeautifulSoup:
    """
    HTMLファイルを読み込み、BeautifulSoupオブジェクトを返す

    Args:
        file_path: HTMLファイルのパス

    Returns:
        BeautifulSoupオブジェクト
    """
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(f"HTMLファイルが見つかりません: {file_path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    return BeautifulSoup(html_content, 'lxml')


def extract_css_variables(soup: BeautifulSoup) -> Dict[str, str]:
    """
    :root からCSS変数を抽出する

    Args:
        soup: BeautifulSoupオブジェクト

    Returns:
        CSS変数の辞書（--name: value）
    """
    variables = {}
    
    # <style> タグを検索
    style_tags = soup.find_all('style')
    
    for style_tag in style_tags:
        css_content = style_tag.string
        if not css_content:
            continue
        
        # :root ブロックを検索
        root_match = re.search(r':root\s*\{([^}]+)\}', css_content, re.DOTALL)
        if not root_match:
            continue
        
        root_content = root_match.group(1)
        
        # CSS変数を抽出（--name: value;）
        var_pattern = r'(--[\w-]+)\s*:\s*([^;]+);'
        for match in re.finditer(var_pattern, root_content):
            var_name = match.group(1).strip()
            var_value = match.group(2).strip()
            variables[var_name] = var_value
    
    return variables


def extract_slides(soup: BeautifulSoup) -> List[Tag]:
    """
    .slide 要素をリストとして抽出する

    Args:
        soup: BeautifulSoupオブジェクト

    Returns:
        .slide 要素のリスト（data-slide-number順）
    """
    slides = soup.find_all('div', class_='slide')
    
    # data-slide-number でソート
    def get_slide_number(slide: Tag) -> int:
        num = slide.get('data-slide-number')
        if num:
            try:
                return int(num)
            except ValueError:
                pass
        return 0
    
    return sorted(slides, key=get_slide_number)


# 対応するクラス名のリスト
SF_CLASSES = [
    'sf-title',
    'sf-subtitle', 
    'sf-heading',
    'sf-text',
    'sf-list',
    'sf-shape',
    'sf-circle',
    'sf-chart',
    'sf-icon',
    'sf-icon-circle',
    'sf-image',
    'sf-table',
    'sf-line',
]


def get_sf_class(element: Tag) -> Optional[str]:
    """
    要素からsf-*クラスを取得する

    Args:
        element: HTML要素

    Returns:
        sf-*クラス名、見つからない場合はNone
    """
    classes = element.get('class', [])
    if isinstance(classes, str):
        classes = classes.split()
    
    for cls in classes:
        if cls in SF_CLASSES:
            return cls
    
    return None


def extract_elements(slide: Tag) -> List[Tag]:
    """
    スライド内の sf-* クラスを持つ要素を抽出する

    Args:
        slide: スライド要素

    Returns:
        sf-*クラスを持つ要素のリスト
    """
    elements = []
    
    # .slideの直接の子要素のみを検索（入れ子構造は禁止されているため）
    for child in slide.children:
        if not isinstance(child, Tag):
            continue
        
        sf_class = get_sf_class(child)
        if sf_class:
            elements.append(child)
    
    return elements


def get_element_text(element: Tag) -> str:
    """
    要素からテキストを取得する（HTMLタグを除去）

    Args:
        element: HTML要素

    Returns:
        テキスト内容
    """
    # get_text() で全テキストを取得
    text = element.get_text(separator='\n', strip=True)
    return text


def get_list_items(element: Tag) -> List[str]:
    """
    ul/ol要素から箇条書き項目を取得する

    Args:
        element: ul/ol要素

    Returns:
        各li要素のテキストリスト
    """
    items = []
    
    for li in element.find_all('li', recursive=False):
        text = li.get_text(strip=True)
        if text:
            items.append(text)
    
    return items
