# YouTube Audio Downloader — 使い方マニュアル

**バージョン:** 1.0  
**対応OS:** Windows 10 / 11 / macOS 12 以降（Apple Silicon・Intel）

---

## 目次

1. [概要](#1-概要)
2. [起動方法](#2-起動方法)
   - [コマンドラインリファレンス](#コマンドラインリファレンス)
3. [画面構成](#3-画面構成)
4. [YouTube ダウンロードタブ](#4-youtube-ダウンロードタブ)
   - [URL を追加する](#41-url-を追加する)
   - [出力先フォルダを設定する](#42-出力先フォルダを設定する)
   - [音源分離オプションを設定する](#43-音源分離オプションを設定する)
   - [ダウンロードを開始する](#44-ダウンロードを開始する)
   - [右クリックメニュー](#45-右クリックメニュー)
5. [ローカル MP3 音源分離タブ](#5-ローカル-mp3-音源分離タブ)
6. [状態アイコンの見方](#6-状態アイコンの見方)
7. [出力ファイルの構成](#7-出力ファイルの構成)
8. [よくある質問](#8-よくある質問)
9. [アップデート](#9-アップデート)

---

## 1. 概要

**YouTube Audio Downloader** は、YouTube の動画から音声を MP3 ファイルとして保存し、さらに AI（Demucs）を使って楽器ごとのトラックに音源分離できるツールです。

**主な機能:**

| 機能 | 説明 |
|------|------|
| YouTube MP3 ダウンロード | URL を貼り付けるだけで高品質 MP3 (192kbps) を保存 |
| YouTube検索 | キーワード検索後、最大50件から複数選択して一覧へ追加 |
| YouTube MP4 ダウンロード | 映像付きの MP4 ファイルとしても保存可能 |
| AI 音源分離 | Vocal / Guitar / Bass / Drums / Piano / Other に分離 |
| ローカルファイル対応 | 手持ちの MP3 ファイルに対しても音源分離を実行 |
| 並列処理 | 最大 10 ファイルを同時にダウンロード・処理 |
| リスト自動保存 | ダウンロードリストは `download_list.json` に自動保存 |

---

## 2. 起動方法

### Windows配布版の準備

Windows版は、GitHub ReleaseのZIPを解凍した配布フォルダ一式で動作します。`YoutubeAudioDownloaderCli.exe` 単体では動作しないため、`_internal` を含む全ファイルを残してください。Python依存関係のインストールや追加ビルドは、配布版を使う限り不要です。

リポジトリのルートでGitHub CLI (`gh`) を使って準備できます。

```powershell
gh auth login
.\setup.ps1
```

既定の配置先は `release_runtime\YoutubeAudioDownloader` です。取得元は、GitHub の最新の正式リリースにある次の Windows 配布アセットです。

`https://github.com/yesmenjoker3104/youtube-audio-downloader/releases/latest/download/YoutubeAudioDownloader-Windows.zip`

`dev-latest` は開発用ビルドで、正式版より古い場合があるため配布版の準備には使用しません。

### EXE ファイルで起動する場合

1. `youtube_dl.exe` をダブルクリックします。
2. 初回起動時は Windows Defender のポップアップが表示される場合があります。「詳細情報」→「実行」をクリックしてください。

### Python スクリプトで起動する場合

```powershell
# 仮想環境をアクティベート（任意）
cd youtube_dl
python app.py
```

> **依存ライブラリ:**  `pip install PySide6 "yt-dlp[default]" demucs pydub Pillow`  
> ffmpeg が PATH に含まれているか、EXE 版では `ffmpeg.exe` が同梱されている必要があります。

### コマンドラインで実行する場合（Windows EXE版）

ビルド済みフォルダには、GUI版とは別に `YoutubeAudioDownloaderCli.exe` が含まれます。PowerShell またはコマンドプロンプトから実行してください。

```powershell
# 利用可能なコマンドを表示
.\YoutubeAudioDownloaderCli.exe --help

# URLからMP3をダウンロード
.\YoutubeAudioDownloaderCli.exe download "https://www.youtube.com/watch?v=VIDEO_ID"

# 保存先を指定し、ボーカルとドラムを分離
.\YoutubeAudioDownloaderCli.exe download "https://www.youtube.com/watch?v=VIDEO_ID" --output-dir "D:\Music" --stems vocals drums

# 手元の音声ファイルを全パートに分離
.\YoutubeAudioDownloaderCli.exe separate "D:\Music\song.mp3"
```

`download --mp4` を指定すると、MP4とMP3の両方を保存します。複数のURLまたは音声ファイルを1回のコマンドに並べて指定できます。

#### コマンドラインリファレンス

基本形式:

```powershell
.\YoutubeAudioDownloaderCli.exe <command> [options] <input...>
```

| コマンド / オプション | 引数 | 既定値 | 説明 |
|---|---|---|---|
| `--help`, `-h` | なし | - | 全体の使い方を表示して終了します。`download --help`、`separate --help` では各コマンドの詳細を表示します。 |
| `download` | URLを1個以上 | - | YouTube URLから音声をダウンロードします。URLは半角スペースで区切って複数指定できます。 |
| `download --output-dir <フォルダ>` | フォルダパス | `%USERPROFILE%\Downloads\YoutubeAudioDownloader` | 保存先フォルダを指定します。存在しない場合は自動作成します。短縮形は `-o <フォルダ>` です。 |
| `download --mp4` | なし | MP3のみ | MP4動画とMP3音声の両方を保存します。MP3抽出に失敗した場合はMP4のみが残ることがあります。 |
| `download --flat` | なし | 曲ごとのサブフォルダを作成 | 曲名ごとのサブフォルダを作らず、指定した保存先へ直接ファイルを保存します。`--mp4` 使用時は常に曲ごとのサブフォルダを使用します。 |
| `download --stems <パート...>` | 1個以上のパート名 | 分離しない | ダウンロード後、MP3を指定したパートに音源分離します。複数指定できます。 |
| `separate` | 音声ファイルを1個以上 | - | ローカルの音声ファイルを音源分離します。出力は入力ファイルと同じフォルダです。 |
| `separate --stems <パート...>` | 1個以上のパート名 | 全パート | 抽出するパートを指定します。複数指定できます。 |

`--stems` に指定できるパート名:

| 値 | 出力内容 |
|---|---|
| `vocals` | ボーカル |
| `drums` | ドラム |
| `bass` | ベース |
| `guitar` | ギター |
| `piano` | ピアノ |
| `other` | その他の音 |

利用例:

```powershell
# 複数URLを指定して、既定の保存先へMP3をダウンロード
.\YoutubeAudioDownloaderCli.exe download "https://www.youtube.com/watch?v=ID1" "https://www.youtube.com/watch?v=ID2"

# MP4・MP3をD:\Musicへ保存し、ボーカルとドラムだけ分離
.\YoutubeAudioDownloaderCli.exe download "https://www.youtube.com/watch?v=VIDEO_ID" -o "D:\Music" --mp4 --stems vocals drums

# サブフォルダを作らずにMP3を保存
.\YoutubeAudioDownloaderCli.exe download "https://www.youtube.com/watch?v=VIDEO_ID" --flat

# 複数のローカル音声からギターとピアノを抽出
.\YoutubeAudioDownloaderCli.exe separate "D:\Music\song1.mp3" "D:\Music\song2.wav" --stems guitar piano
```

処理の進捗は標準出力、エラー詳細は標準エラー出力へ表示されます。すべて成功した場合の終了コードは `0`、ダウンロードまたは分離に失敗した場合は `1` です。処理対象を複数指定した場合、最初の失敗時点で終了します。

---

### macOS で起動する場合

GitHub Actions でビルドされた macOS 版（`YoutubeAudioDownloader.app`）は、インターネットからダウンロードしたため **Gatekeeper の隔離属性** が付いています。
そのままダブルクリックすると「開発元を確認できない」「壊れているため開けない」などのエラーが表示されます。

**ターミナルで以下のコマンドを実行してから起動してください。**

```bash
xattr -cr /Applications/YoutubeAudioDownloader.app
```

| オプション | 意味 |
|---|---|
| `-c` | 拡張属性をすべてクリアする |
| `-r` | .app バンドル内のファイルにも再帰的に適用する |

> **コマンドの場所:** `Applications` フォルダ以外に置いた場合は、パスをそのフォルダに合わせてください。  
> 例: デスクトップに置いた場合 → `xattr -cr ~/Desktop/YoutubeAudioDownloader.app`

実行後、.app をダブルクリックすれば起動できます。

---

## 3. 画面構成

![YouTube ダウンロードタブ全体](manual_assets/img_yt_tab.png)

アプリは **2 つのタブ** で構成されています。

| タブ | 用途 |
|------|------|
| 🎬 YouTube ダウンロード | YouTube URL からダウンロード＆音源分離 |
| 🎸 ローカル MP3 音源分離 | 手持ちの音声ファイルを音源分離のみ実行 |

---

## 4. YouTube ダウンロードタブ

### 4.1 URL を追加する

1. 上部の **URL 入力欄**に YouTube の URL を貼り付けます。
2. `Enter` キーを押すか、**「追加」** ボタンをクリックします。
3. 自動的にタイトルとサムネイルが取得され、テーブルに追加されます。

> **ポイント:** プレイリストの URL でも追加できますが、**1 曲ずつ個別の URL** で追加することを推奨します（プレイリスト全体の一括取得は非対応）。

---

### 4.2 出力先フォルダを設定する

- **「出力先変更...」** ボタン → フォルダ選択ダイアログが開きます。
- **「📁 フォルダを開く」** ボタン → 現在の出力先フォルダをエクスプローラーで開きます。

---

### 4.3 音源分離オプションを設定する

![音源分離オプションとスタートボタン](manual_assets/img_yt_tab.png)

テーブル下部の **「音源分離 — 抽出するパートを選択」** グループで設定します。

| チェックボックス | 抽出されるトラック |
|----------|------------|
| Vocal | ボーカル・歌声 |
| Guitar | ギター |
| Bass | ベース |
| Drums | ドラム |
| Piano | ピアノ |
| その他 | 上記以外（弦楽器・シンセ等） |
| **動画をダウンロード (MP4)** | MP3 ではなく映像付き MP4 でダウンロード |

> **何も選択しない場合:** 音源分離は行われず、MP3 のみ保存されます。  
> **チェックを入れた場合:** ダウンロード完了後に自動で音源分離が実行されます。

**並列数** スピンボックス（右端）で、同時に処理するファイル数を `1〜10` の範囲で変更できます。  
PCのスペックが低い場合は `1〜2` に下げることを推奨します。

---

### 4.4 ダウンロードを開始する

1. **「▶ スタート」** ボタンをクリックします。
2. ダウンロード済みでないすべての URL が処理キューに入ります。
3. ボタンが **「ダウンロード中... (完了数 / 合計)」** に変わり、処理状況が確認できます。

---

### 4.5 右クリックメニュー

![右クリックメニュー](manual_assets/img_contextmenu.png)

テーブルの行を **右クリック** するとメニューが表示されます。

| メニュー項目 | 動作 |
|-------------|------|
| 🔄 再ダウンロード | 選択行のダウンロードをやり直す |
| 🗑 選択行を削除 | リストから選択行を削除する |

> **複数行選択:** `Ctrl + クリック` で複数行を選択してから右クリックすると、まとめて操作できます。

---

## 5. ローカル MP3 音源分離タブ

![ローカル MP3 音源分離タブ](manual_assets/img_local_tab.png)

手持ちの音声ファイルを音源分離したい場合に使用します。

### ファイル・フォルダを追加する方法

| 方法 | 操作 |
|------|------|
| ファイル選択ダイアログ | **「📄 ファイルを追加...」** ボタン |
| フォルダ一括追加 | **「📁 フォルダを追加...」** ボタン（サブフォルダも再帰的に検索） |
| ドラッグ＆ドロップ | MP3 ファイルやフォルダを画面にドロップ |

**対応フォーマット:** `.mp3` `.wav` `.flac` `.ogg` `.m4a` `.aac` `.opus` `.wma`

### 分離スタートの手順

1. 抽出したいパートにチェックを入れます（デフォルト：全選択）。
2. 出力先フォルダを確認・変更します。
3. **「▶ 分離スタート」** ボタンをクリックします。

> **初回実行時:** AI モデル（htdemucs_6s、約 400MB）を自動ダウンロードします。  
> 2 回目以降はキャッシュが使用されるため高速に開始されます。

---

## 6. 状態アイコンの見方

![状態アイコン一覧](manual_assets/img_status.png)

テーブルの**「状態」列**に処理の進捗が表示されます。

| アイコン | 意味 |
|---------|------|
| `—` | 未処理（キューに入っていない） |
| ⏳ 待機中 | キューに入り、処理開始を待っている |
| ⬇ XX% | ダウンロード中（プログレスバー付き） |
| 🔄 変換中... | MP3 への変換処理中 |
| ○ 完了 | ダウンロード完了（音源分離なし） |
| 🔬 音源分離中... | Demucs による音源分離を実行中 |
| 🎵 分離完了 | 全処理が完了した最終状態 |
| ✕ エラー | エラー発生。**クリックすると詳細が表示されます** |

---

## 7. 出力ファイルの構成

![出力ファイル構成](manual_assets/img_output.png)

### 音源分離あり（パートにチェック済み）

```
Downloads\
└─ 曲名\                         ← 曲名のサブフォルダが自動作成
   ├─ 曲名.mp3                         ← ダウンロードされた音声
   ├─ 【vocals】曲名.mp3              ← ボーカル
   ├─ 【guitar】曲名.mp3              ← ギター
   ├─ 【bass】曲名.mp3                ← ベース
   ├─ 【drums】曲名.mp3               ← ドラム
   ├─ 【piano】曲名.mp3               ← ピアノ
   └─ 【other】曲名.mp3               ← その他
```

### 音源分離なし（パート未選択）

```
Downloads\
└─ 曲名.mp3                      ← サブフォルダなし、直下に保存
```

### MP4 ダウンロードあり

```
Downloads\
└─ 曲名\
   ├─ 曲名.mp4                   ← 映像付き動画
   └─ 曲名.mp3                   ← 映像から抽出した音声
```

---

## 8. よくある質問

**Q. ダウンロードが「エラー」になる**  
A. YouTube 側のレート制限や動画の地域制限が原因の場合があります。しばらく待ってから「🔄 再ダウンロード」で再試行してください。

`HTTP Error 403: Forbidden` と表示される場合は、同梱の yt-dlp が古くなっている可能性が高いです（YouTube は仕様変更が多く、古い yt-dlp は失敗しやすくなります）。

- **EXE 版:** メニューの **ヘルプ → アップデートを確認...** から最新版に更新してください（アップデート機能を含む版以降）。それより古い版は、リポジトリ直下で `.\setup.ps1` を再実行して入れ替えてください。
- **ソースから実行している場合:** `pip install -U "yt-dlp[default]"` を実行してください。

Node.js（または Deno）がインストールされていると、YouTube の解析がより安定します。

**Q. 音源分離が非常に遅い**  
A. 初回は AI モデルのダウンロード（約 400MB）が必要です。また、GPU がない PC では CPU 処理となるため 1 曲あたり数分〜十数分かかる場合があります。「並列数」を `1` に下げると安定して処理できます。

**Q. リストを閉じたら消えてしまった**  
A. ダウンロードリストは `%APPDATA%\YoutubeAudioDownloader\download_list.json` に自動保存されます（macOSは `~/Library/Application Support/YoutubeAudioDownloader/`）。アプリを再起動すると復元されます。

**Q. どのフォルダにモデルがキャッシュされる？**  
A. WindowsのEXE版は `%APPDATA%\YoutubeAudioDownloader\models\`、macOS版は `~/Library/Application Support/YoutubeAudioDownloader/models/` に保存されます。開発版は `youtube_dl\models\` に保存されます。

**Q. プレイリスト全体をまとめてダウンロードしたい**  
A. 現バージョンではプレイリスト URL を追加した場合、先頭の 1 曲のみ取得されます。プレイリスト内の URL を個別に追加してください。

**Q. macOS で「壊れているため開けません」と表示される**  
A. ダウンロードした .app に Gatekeeper の隔離属性が付いているためです。ターミナルで以下を実行してから再度起動してください。

```bash
xattr -cr /Applications/YoutubeAudioDownloader.app
```

デスクトップなど別の場所に置いた場合はパスを変更してください（例: `~/Desktop/YoutubeAudioDownloader.app`）。

---

## 9. アップデート

EXE 版と macOS 版は、GitHub にある新しいバージョンをアプリから確認し、自動で更新できます。

1. メニューバーの **ヘルプ → アップデートを確認...** を選びます。
2. 新しいバージョンがあれば「ダウンロードして、アプリを再起動しアップデートを適用しますか？」と表示されるので、**はい** を選びます。
3. ダウンロードが終わると、アプリが自動で終了し、新しいバージョンとして再起動します。ダウンロードリストやモデルのデータは引き継がれます。

**注意事項**

- 確認とダウンロードには GitHub CLI (`gh`) が必要です。[公式サイト](https://cli.github.com/) からインストールし、`gh auth login` でログインしてください。
- ダウンロードや音源分離の処理中はアップデートを適用しません。処理が終わってから、もう一度お試しください。
- 現在のバージョンは **ヘルプ → バージョン情報** で確認できます。
- ソースコードから実行している場合、自動アップデートは利用できません。
