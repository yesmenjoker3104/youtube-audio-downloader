# YouTube Audio Downloader

YouTube動画の音声ダウンロードと、Demucsによる音源分離を行うWindows/macOSアプリです。

キーワードでYouTubeを検索し、最大50件の候補から複数動画をダウンロード一覧へ追加できます。

## Windows配布版の準備

Windows版はPython環境からビルドする必要はありません。GitHub CLI (`gh`) でGitHub ReleaseのZIPを取得し、解凍したフォルダ一式をそのまま使用します。

```powershell
gh auth login
.\setup.ps1
```

`setup.ps1` は、GitHub の最新の正式リリースから次のアセットを取得します。

`https://github.com/yesmenjoker3104/youtube-audio-downloader/releases/latest/download/YoutubeAudioDownloader-Windows.zip`

`dev-latest` は開発用ビルドで、正式版より古い場合があります。

既定の展開先は `release_runtime\YoutubeAudioDownloader` です。ここには少なくとも次が含まれます。

- `YoutubeAudioDownloader.exe`
- `YoutubeAudioDownloaderCli.exe`
- `_internal\` 配下のPythonランタイム、ライブラリ、その他の同梱ファイル

### 注意

- `YoutubeAudioDownloaderCli.exe` だけをコピーして実行してはいけません。
- `_internal` を含む配布フォルダ内の全ファイルが必要です。
- 配布版を使う場合、PySide6やDemucsなどを別途インストールする必要はありません。
- ソースから実行・再ビルドする場合だけ、`youtube_dl\requirements.txt` と `youtube_dl\build.ps1` を使用します。

## 起動

GUI版:

```powershell
.\release_runtime\YoutubeAudioDownloader\YoutubeAudioDownloader.exe
```

CLI版:

```powershell
.\release_runtime\YoutubeAudioDownloader\YoutubeAudioDownloaderCli.exe --help
```

詳しい操作方法は [youtube_dl/MANUAL.md](youtube_dl/MANUAL.md) を参照してください。

## アップデート

配布版（EXE / .app）は、起動時に最新の正式リリースを静かに確認します。メニューの **ヘルプ → アップデートを確認...** から手動確認もできます。新しいバージョンがあればリリースノートを表示し、ZIPとSHA-256チェックサムをダウンロードして、再起動後に自動的に差し替えます。

- 確認とダウンロードには GitHub CLI (`gh`) とログイン（`gh auth login`）が必要です（リポジトリが非公開のため）。
- Windowsでは設定・履歴とモデルを `%APPDATA%\YoutubeAudioDownloader\` に保存します。
- 音声の既定出力先は `Downloads\YoutubeAudioDownloader\` です。
- 旧版でEXE隣に保存されていた `download_list.json` と `models\` は初回起動時に自動移行します。
- 差し替え時もユーザーデータは残ります。
- 処理（ダウンロード・音源分離）中はアップデートを適用しません。
- ソースから実行した場合は自動アップデートを行いません。
- 版番号は `youtube_dl\version.py` で一元管理され、リリースタグは `vX.Y.Z` と一致させます。
- SHA-256の検証に失敗した更新ファイルは適用されません。
- 自動アップデートは本機能を含むバージョンから有効です。それ以前の配布版は、新しい ZIP を手動で入れ替えてください。

リリース手順（開発者向け）は [AGENTS.md](AGENTS.md) を参照してください。