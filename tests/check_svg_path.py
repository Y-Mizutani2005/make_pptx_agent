import svg.path
print(f"svg.path file: {svg.path.__file__}")
print(f"svg.path dir: {dir(svg.path)}")
try:
    from svg.path import parse_path, Line, CubicBezier, QuadraticBezier, Arc, Move
    print("Import successful")
except ImportError as e:
    print(f"Import failed: {e}")
