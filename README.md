# RicoBrain

[![Tests](https://github.com/fattihinal3-tech/RicoBrain/actions/workflows/tests.yml/badge.svg)](https://github.com/fattihinal3-tech/RicoBrain/actions/workflows/tests.yml) · MIT · Python 3.10+ · English / Türkçe

Save a decision in Markdown, find it later, and give your coding assistant a short brief with links to the original notes. Runs offline using the Python standard library.

![Three commands to save, search and cite a release decision](demo.gif)

## Quick start

Clone the repository and run these commands from its root. On Windows you can replace `python` with `py -3`.

```sh
python ricobrain.py add "Release plan" "Ship Friday after tests."
python ricobrain.py search release
python ricobrain.py brief release --limit 3
```

Open the generated `vault/` folder in Obsidian. To use existing Markdown, run `python ricobrain.py --vault "my notes" brief "release plan"`. By default only the top level is scanned. Add `-r` to include subfolders. Dot-prefixed entries and symbolic links are skipped. Every query word must occur somewhere in the file. Title matches rank first, then filenames sort in descending order.

Review the brief before pasting it into Codex. Ask it to cite the included wiki links and flag missing evidence. RicoBrain sends nothing automatically. Excerpts are limited to 320 characters each. The links resolve inside the corresponding Obsidian vault.

## Türkçe kullanım

Kararlarını düz Markdown dosyalarında sakla. Kurulum için Python 3.10 veya üzeri yeterli. Windows'ta proje klasöründe şu komutları çalıştır.

```powershell
py -3 ricobrain.py add "İzmir toplantısı" "Cuma günü taslağı paylaş."
py -3 ricobrain.py search izmir
py -3 ricobrain.py brief "izmir taslağı" --limit 3
```

Obsidian'da `vault/` klasörünü aç. Mevcut notlar için komuttan önce `--vault "Notlarım"` ekle. Alt klasörleri de taramak için `-r` ekle. Noktayla başlayan dosya ve klasörler ile sembolik bağlantılar atlanır. Tüm sözcükleri içeren notları bulur ve başlık eşleşmelerine öncelik verir. Codex'e yapıştırmadan önce alıntıları kontrol et. Her alıntının altında Obsidian kaynak bağlantısı bulunur.

## Nested notes / Alt klasörler

```sh
python ricobrain.py --vault vault brief "izmir" -r
```

A match in `Travel/Plan.md` appears as `Source: [[Travel/Plan]] (line 4)`. The number refers to the original file, including blank lines. Redirected CLI output uses UTF-8.

Aynı adlı notlar klasör yoluyla ayırt edilir. Satır numarası boş satırlar dahil özgün dosyadaki konumu gösterir. Windows PowerShell 5 kullanıyorsan Türkçe karakterler için terminalde doğrudan çalıştır.

## Privacy / Gizlilik

Notes are plain text. Keep sensitive files out of shared repositories. Only the default vault is ignored here. / Notlar şifrelenmez. Özel notlarını paylaşacağın depolardan ayrı tut. Özel bir klasör seçersen Git ayarlarını kontrol et.

## Contributing

Run `python -m unittest -v` before sending a pull request. Include a small synthetic example for search bugs. Please keep personal notes out of issues and test fixtures.
