# persona-lightsim (v2)

[English](README.md) | [한국어](README.ko.md) | **日本語** | [中文](README.zh.md)

NVIDIA [Nemotron-Personas](https://huggingface.co/nvidia) データセット上で動作する**意思決定・仮説駆動型の合成ユーザーリサーチ・ハーネス**です。各自でダウンロードした NVIDIA 公式データセット（全26カラム・無トリム）をそのまま接続するか、63MB ライトパックで1分体験を始められ、**割当サーベイ、1:1 隔離デプスインタビュー（IDI）、4〜8人フォーカスグループ（FGI）、6ゲート決定論監査、100%ローカル SQLite ナレッジパック、オフライン対話型リサーチボード**まで一気通貫で実行できます。

Web アプリもシミュレーションサーバーも有料モデル固定も不要です。**Claude Code / Codex / Antigravity** など任意のコーディングエージェント、または **LM Studio / `llama-server` / Ollama** といったローカル LLM で動作します。

## v2 の主な進化

| 項目 | v1 | v2 |
|---|---|---|
| 出発点 | `brief.md` を渡して「買うか？」を判定 | **意思決定＋事前封印仮説（`falsify_if`）＋非誘導ガイドリント**を先に固定 |
| サンプリング | 均等ランダム・15カラム省略版 | **割当層化（`--quota-spec`）＋ `--full` 全26カラム無トリム**＋実物 `uuid` 固定 |
| 定性調査 | サーベイ／スクリーニングのみ | 新規 **`persona-idi`**（1:1 隔離深掘り＋ライブ対話）と **`persona-fgi`**（4〜8人過度同調防止パネル） |
| 集計分析 | 全体平均が中心 | **サブグループクロス集計**（`<35`/`35-54`/`55+`・性別・地域・割当）＋分岐自動アラート |
| 品質保証 | クリティックレビュー中心 | **決定論6ゲート監査**（UUID・引用・分布・収束・定量定性乖離・ファクトチェック）＋ **オフライン HTML ボード** |
| 実行環境・パック | `model: opus` 固定 | **`model: inherit`**（エージェント非依存）＋ **ローカル LLM ランナー** ＋ **100%ローカル SQLite パック**（8種クエリ） |

## クイックスタート：Nemotron データの準備

### 方法 A — NVIDIA 公式フルデータ（26カラム・推奨）を各自で用意する

```bash
git clone https://github.com/Dominic-DK/persona-lightsim && cd persona-lightsim

# 1) 必要な国の NVIDIA Nemotron-Personas データセットを HuggingFace から取得
hf download nvidia/Nemotron-Personas-Japan --repo-type dataset --local-dir data/nemotron-personas-japan

#    すでに別フォルダに保存済みなら親ディレクトリを環境変数で指定するだけ:
#    export NEMOTRON_PERSONAS_BASE=/path/to/your-nemotron-datasets
#    (ルート直下 parquet / HuggingFace の data/ サブフォルダ・大文字小文字を自動認識)

# 2) ライトパックを落とさず pyarrow 仮想環境のみ作成（uv 利用時は省略可）
python3 scripts/setup_data.py --venv-only
```

### 方法 B — 63MB 10か国ライトパックで60秒体験

```bash
git clone https://github.com/Dominic-DK/persona-lightsim && cd persona-lightsim
python3 scripts/setup_data.py        # 63MB ライトパック(10か国×1万人, 15カラム) + pyarrow venv 作成
```

全スクリプトは63MB ライトパックと26カラム公式データの両方で動作します（深い IDI/FGI や世帯・住居条件フィルタには公式26カラム版を推奨）。スキル文書の言語切替: `python3 scripts/set_language.py en` / `ko`。

## 5つのスキルの使い方（Research Ladder）

1. **`persona-research`（統合オーケストレーター）:** 意思決定・仮説（`falsify_if`）・ガイドリントから、サーベイ・IDI・FGI・6ゲート監査・`research_board.html` 生成までを一貫進行。
2. **`persona-lightsim`（割当サーベイ＆2パス軽量シミュレーション）:** 25人単位の並列バッチ判定 → サブグループ分岐アラート付き決定論集計 → mean-field 2パス再注入 → セグメントカード蒸留 → ローカル SQLite パック（8種クエリ）。
3. **`persona-idi`（1:1 隔離デプスインタビュー＆ライブ対話）:** 1人1隔離コンテキストで最近の具体体験から5〜7ターン深掘りし、最後に2〜3案を比較。両側ステークホルダー交差検証や、ターミナル／エージェント上での**ライブ対話（`live-idi`）**にも対応。
4. **`persona-fgi`（4〜8人フォーカスグループ）:** Round 0 ブラインド事前立場固定 → 少数意見保護付き3ラウンド議論 → Round 4 個別デブリーフで「真の論拠による変化」と「同調」を分離計測。
5. **`persona-country-analysis`（国別スクリーニング）:** 現地語キーワード実カウント＋サブグループクロス集計＋誤検出の正直報告＋30人以上の精読で7セクションレポートを作成。

## ローカル LLM でのオフライン実行（API コスト 0）

LM Studio・`llama-server`・Ollama が起動していれば、端末から直接実行できます。

```bash
HARNESS=.claude/skills/persona-lightsim/scripts/interview_harness.py
python3 "$HARNESS" detect-local
python3 "$HARNESS" run-survey --study-dir <dir> --personas <jsonl> --batch-size 5
python3 "$HARNESS" run-idi    --packet <dir>/idi/packets/IDI-01.json --out <dir>/idi/transcripts --turns 5
python3 "$HARNESS" live-idi   --packet <dir>/idi/packets/IDI-01.json --out <dir>/idi/transcripts
python3 "$HARNESS" run-fgi    --session <dir>/fgi/sessions/FGI-01.json --out <dir>/fgi/transcripts
```

## 構成

| コンポーネント | 役割 |
|---|---|
| `.claude/skills/persona-research` | 統合オーケストレーター + `sample_personas.py` v2（均等／条件／割当／`--full` 26カラム） |
| `.claude/skills/persona-lightsim` | 割当サーベイ＆2パス + `interview_harness.py` / `aggregate_judgments.py` / `build_opencrab_pack.py` / `local_llm.py` |
| `.claude/skills/persona-idi` | 1:1 隔離深掘りインタビュー・両側交差検証・ライブ対話 |
| `.claude/skills/persona-fgi` | 4〜8人フォーカスグループ（ブラインド事前立場・少数保護・事後デブリーフ） |
| `.claude/skills/persona-country-analysis` | 国別実カウントスクリーニング・サブグループ集計・7セクションレポート |
| `.claude/agents/persona-*` (8種) | `brief-auditor` / `country-analyst` / `batch-judge` / `distiller` / `idi-interviewer` / `respondent` / `fgi-moderator` / `synthesis-critic`（すべて `model: inherit`） |
| `tests/` | エージェント契約テスト + v2 ハーネス決定論 E2E テスト |

## 実使用サンプル出力

無編集の v2 / v2.1 意思決定・仮説駆動 Research Ladder 実行結果（`decision.json`、事前封印 `hypotheses.json`、2パス判定・サブグループ分岐アラート、6ゲート監査 `6/6 PASS`、`persona_pack.sqlite3`、オフライン `research_board.html` 同梱）および Mode 1A 10か国スキャン：

- [`examples/fandom-rp/`](examples/fandom-rp/) — **韓米 B2C ローンチ＆v2.1 Stage 2 収益化・価格弾力性ラダー**（韓国・米国 `n=100` 割当標本、価格3段階×5収益モデル比較でリワード広告のブランド毀損離脱 `30.3%` を検知 + 1:1 IDI 4件）
- [`examples/en-daily-life/`](examples/en-daily-life/) — **英語圏3か国・3日間行動日記からの課題発掘＆9アプリ候補シュートアウト**（米国・シンガポール・インド `n=200`、事前封印基準で全9案が既存習慣に勝てず `0/9` 棄却）
- [`examples/hso-v3/`](examples/hso-v3/) — **開発者ツールの4モード完全ラダー（サーベイ + 1:1 IDI + 6人 FGI）**（韓米エンジニア・PM `n=50`、`92% no` で全3仮説を棄却し `/doctor` プラグインへピボット）
- [`examples/corp-llm-billing/`](examples/corp-llm-billing/) — **B2B 企業の役職別マルチステークホルダー LLM 導入・課金調査**（韓国4階層 `n=100`、API コスト急増と規約制約の説明後に `52%` が態度変容 + IDI 5件）
- [`examples/quest15/`](examples/quest15/) & [`examples/triproll/`](examples/triproll/) — Mode 1A 10か国×1,000人スクリーニング＋クリティック検証
- [`examples/sample-personas.md`](examples/sample-personas.md) — 全サンプルの割当（`quota.json`）・シード再現ガイド

## 注意事項とライセンス

- **Agreement is not fidelity:** ペルソナは統計ベースの合成人口であり、実際の行動ログではありません。全レポートと HTML ボードに「検証前の仮説」ラベルを固定し、最終判断前の実ユーザー検証チェックリストを必須としています。
- **ライセンス:** コード [MIT](LICENSE)。データセット [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)（NVIDIA [Nemotron-Personas](https://huggingface.co/nvidia) および派生ライトパック [`dominicDK94/nemotron-personas-lite`](https://huggingface.co/datasets/dominicDK94/nemotron-personas-lite)）。
