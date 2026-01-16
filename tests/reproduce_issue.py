import sys
import os
from bs4 import BeautifulSoup

# Add src to path
# Assuming we are running from project root
sys.path.append(os.path.abspath("."))

from src.converter.svg_path_parser import convert_svg_path_to_shapes
from src.converter.elements.chart_native import parse_bar_chart_from_svg

# Mock PPTX objects

class MockFont:
    size = 0
    bold = False
    name = ""

class MockDataLabels:
    def __init__(self):
        self.font = MockFont()

class MockPlot:
    def __init__(self):
        self.has_data_labels = False
        self.data_labels = MockDataLabels()

class MockTitle:
    has_title = True

class MockChartInner:
    def __init__(self):
        self.chart_title = MockTitle()
        self.series = []
        self.plots = [MockPlot()]

class MockChart:
    @property
    def chart(self):
        return MockChartInner()

class MockBuilder:
    def add_line_segments(self, points, close=False):
        print(f"  add_line_segments: {points}, close={close}")
    def add_curved_segments(self, points, close=False):
        print(f"  add_curved_segments: {points}, close={close}")
    def convert_to_shape(self):
        return "MockShape"

class MockShapes:
    def build_freeform(self, x, y):
        print(f"build_freeform called at {x}, {y}")
        return MockBuilder()
    
    def add_chart(self, *args):
        print("add_chart called")
        return MockChart()

class MockSlide:
    def __init__(self):
        self.shapes = MockShapes()

def test_icon_parsing():
    print("--- Testing Icon Parsing ---")
    # Gemini Icon Path from sample4.html
    d = "M14 2H6c-1.1 0-1.99.9-1.99 2L4 20c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z"
    
    print(f"Path len: {len(d)}")
    # tokens = tokenize_path_data(d) # Removed
    # print(f"Tokens: {len(tokens)}")
    
    # Check if 'm' (relative move) is handled correctly
    slide = MockSlide()
    try:
        shapes = convert_svg_path_to_shapes(slide, d, 0, 0, 1, 1, (0,0,24,24))
        print(f"Result shapes count: {len(shapes)}")
        for i, shape in enumerate(shapes):
            print(f"Shape {i}: {shape}")
    except Exception as e:
        print(f"Error converting: {e}")

def test_chart_parsing():
    print("\n--- Testing Chart Parsing ---")
    # Partial HTML from sample4.html
    html = """
    <div class="sf-chart" data-chart-type="bar" style="...">
        <svg viewBox="0 0 700 450">
            <line x1="50" y1="50" x2="680" y2="50" stroke="#eee" stroke-width="1" />
            <rect x="100" y="140" width="120" height="270" fill="var(--color-chatgpt)" rx="4" />
            <text x="160" y="130" text-anchor="middle" font-size="20">~2億人</text>
            <rect x="300" y="300" width="120" height="110" fill="var(--color-gemini)" rx="4" />
        </svg>
    </div>
    """
    soup = BeautifulSoup(html, 'html.parser')
    svg = soup.find('svg')
    css_vars = {'--color-chatgpt': '#10a37f', '--color-gemini': '#4285F4'}
    
    data = parse_bar_chart_from_svg(svg, css_vars)
    print(f"Parsed Data: {data}")
    if data:
        print(f"Bars found: {len(data.get('bars', []))}")

if __name__ == "__main__":
    test_icon_parsing()
    test_chart_parsing()
