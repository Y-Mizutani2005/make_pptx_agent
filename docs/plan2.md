SlideFlow Agent 開発設計書（改訂版）
元の計画書に対する批評
✅ 良い点
コンセプトの明確性: 「編集可能なPPTX」という差別化ポイントは非常に優れている
技術課題の洗い出し: フォント互換性、テキストはみ出し、装飾制限など現実的な課題を認識している
フェーズ分け: 段階的な開発アプローチは適切
⚠️ 改善が必要な点
初期スコープが広すぎる

Semantic Kernel、React、FastAPI、複数エージェントなど、MVPには過剰な技術スタック
最初から完璧なWebアプリを作ろうとしている
HTML中間言語の複雑性

CSSのposition: absoluteとPPTX座標の変換は思った以上に複雑
フォントサイズ、パディング、マージンなどの変換ルールが曖昧
検証が困難

生成されたPPTXの品質をどう測定するか不明
「正しい変換」の定義がない
依存関係の整理不足

python-pptxの制約（例：テキストのリッチフォーマットの限界）が未調査
BeautifulSoupでのCSS解析は限定的（CSSパーサーが必要な場合あり）
改訂版設計書
1. プロジェクト概要
プロジェクト名: SlideFlow Agent MVP

コンセプト: HTML/CSSを「デザイン指示書」として解釈し、編集可能なネイティブPPTX要素（テキストボックス、図形）として出力するPython変換エンジン。

MVP方針:

HTML生成は人間がGemini/Claudeにプロンプトを渡すワークフローで対応
コア価値である「HTML → PPTX 変換エンジン」の品質に全力を注ぐ
2. MVP機能スコープ
IMPORTANT

MVPではWebアプリ化しない。CLIツールとして完成度を高める。

対応する要素（優先順）
優先度	HTML要素 / データ	PPTX変換先	備考
P0	<div> (テキスト無し、背景色あり)	四角形Shape	単色塗りつぶしのみ
P0	<p>, <h1>~<h6>	TextBox	フォントサイズ・色を継承
P0	<img src="...">	画像オブジェクト	業務利用で重要
P0	チャートデータ (JSON/CSV)	編集可能Chart	業務利用で重要
P1	<span> (インライン装飾)	Run単位のスタイル	太字、色など
P1	<table>	PPTXテーブル	マトリクス表に対応
P2	<ul>, <li>	箇条書きTextFrame	インデント対応
対応チャートタイプ
チャート種別	python-pptx定数	ユースケース
積み上げ縦棒グラフ	XL_CHART_TYPE.COLUMN_STACKED	時系列比較、構成推移
積み上げ横棒グラフ	XL_CHART_TYPE.BAR_STACKED	項目別比較
円グラフ	XL_CHART_TYPE.PIE	構成比
折れ線グラフ	XL_CHART_TYPE.LINE	トレンド分析
対応するCSSプロパティ
カテゴリ	プロパティ	変換可否
配置	position: absolute, top, left, width, height	✅ 対応
色	color, background-color	✅ 対応
フォント	font-size, font-family, font-weight	✅ 対応（制限あり）
テキスト	text-align	✅ 対応
装飾	box-shadow, gradient, border-radius	❌ 非対応（MVP外）
3. 技術スタック（MVP簡素化版）
┌─────────────────────────────────────────────────────────┐
│                    SlideFlow MVP                        │
├─────────────────────────────────────────────────────────┤
│  入力: HTML/CSSファイル または HTMLテキスト             │
│         ↓                                               │
│  [HTML Parser] BeautifulSoup4                           │
│         ↓                                               │
│  [CSS Parser] cssutils または tinycss2                  │
│         ↓                                               │
│  [座標変換] px/% → EMU 変換ロジック                     │
│         ↓                                               │
│  [PPTX Builder] python-pptx                             │
│         ↓                                               │
│  出力: .pptx ファイル                                   │
└─────────────────────────────────────────────────────────┘
必要パッケージ:

python-pptx: PPTX生成
beautifulsoup4: HTML解析
tinycss2 または cssutils: CSS解析（インラインスタイル + styleタグ両対応）
Pillow: 画像処理（サイズ取得等）
4. HTML制約プロトコル（AI向けプロンプト仕様）
AIに渡すプロンプトで以下の制約を明示する。これが「中間言語」としてのHTML品質を担保する。

## スライドHTML生成ルール
1. **キャンバスサイズ**: 1280x720px (16:9)
2. **配置方式**: 全要素 `position: absolute` で絶対配置
3. **単位**: px のみ使用（% は非推奨）
4. **フォント**: "Arial", "Meiryo", "Noto Sans JP" のみ
5. **色指定**: HEX形式 (#RRGGBB)
6. **禁止事項**:
   - `box-shadow`, `gradient`, `transform`
   - `position: relative/fixed`
   - ネストした `<div>` の複雑なレイアウト
### 出力例
```html
<div style="width: 1280px; height: 720px; position: relative; background: #1a1a2e;">
  <h1 style="position: absolute; top: 100px; left: 100px; font-size: 48px; color: #eee;">
    タイトル
  </h1>
  <p style="position: absolute; top: 200px; left: 100px; font-size: 24px; color: #ccc;">
    サブテキスト
  </p>
  <div style="position: absolute; top: 400px; left: 800px; width: 300px; height: 200px; background: #0f3460;">
  </div>
</div>
---
### 5. 開発フェーズ（再構成）
#### Phase 0: 基盤構築（Week 1前半）
- [ ] プロジェクト構造セットアップ
- [ ] python-pptxの動作確認
- [ ] 単純なTextBox/Shapeの手動配置テスト
#### Phase 1: 座標変換エンジン（Week 1後半）
- [ ] px → EMU (English Metric Units) 変換関数
- [ ] CSSパース（インラインスタイル抽出）
- [ ] 単体テスト作成
#### Phase 2: 要素変換実装（Week 2）
- [ ] `<div>` → Rectangle Shape
- [ ] `<p>`, `<h1>`~`<h6>` → TextBox
- [ ] フォントサイズ・色の継承
- [ ] `<img>` → Picture
#### Phase 3: CLIツール化（Week 3前半）
- [ ] argparseでCLI引数処理
- [ ] 入力HTML読み込み
- [ ] 出力先指定
- [ ] エラーハンドリング
#### Phase 4: 品質向上（Week 3後半〜Week 4）
- [ ] 複数スライド対応（HTMLを`---`等で分割）
- [ ] テストケース拡充
- [ ] ドキュメント整備
- [ ] サンプルHTML + 期待出力PPTXのテストスイート
---
### 6. 検証計画
#### 自動テスト
```python
# tests/test_converter.py
def test_px_to_emu():
    """px→EMU変換の精度テスト"""
    assert px_to_emu(100) == 914400  # 1inch = 914400 EMU
def test_parse_color():
    """HEX色コード→RGBColorへの変換"""
    assert parse_color("#ff0000") == RGBColor(255, 0, 0)
def test_simple_textbox():
    """単純なテキストボックスが正しく配置されるか"""
    html = '<p style="position:absolute;top:100px;left:50px;">Hello</p>'
    pptx = convert(html)
    # 生成されたPPTXを検証
実行方法:

cd c:\Users\yuuki\Documents\programming\pptxAIAgent
python -m pytest tests/ -v
手動テスト
サンプルHTMLファイルを用意
python converter.py sample.html -o output.pptx 実行
PowerPointで開き、要素が選択・編集可能であることを確認
テキストの位置・サイズがHTML指定と一致することを目視確認
7. プロジェクト構造（提案）
pptxAIAgent/
├── src/
│   └── slideflow/
│       ├── __init__.py
│       ├── converter.py      # メイン変換ロジック
│       ├── parser.py         # HTML/CSSパーサー
│       ├── builder.py        # python-pptx操作
│       └── units.py          # 単位変換（px→EMU）
├── tests/
│   ├── test_converter.py
│   ├── test_parser.py
│   └── fixtures/             # テスト用HTML/PPTX
├── examples/
│   ├── sample_slide.html     # サンプル入力
│   └── prompts/              # AI向けプロンプトテンプレート
├── docs/
│   ├── 開発計画書.md
│   └── html_protocol.md      # HTML制約仕様
├── requirements.txt
└── README.md
8. 次のステップ
プロジェクト構造を作成
python-pptxの基本操作を実装・検証
座標変換ロジックの単体テストを作成
追加タスク：スライド作成プロンプトの構造化
ユーザー提供のスクリーンショットを基に、AI向けスライド生成プロンプトを構造化する