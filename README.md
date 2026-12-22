# RicoBrain

[![Tests](https://github.com/fattihinal3-tech/RicoBrain/actions/workflows/tests.yml/badge.svg)](https://github.com/fattihinal3-tech/RicoBrain/actions/workflows/tests.yml) · MIT · Python 3.10+ · English / Türkçe

Save a decision in Markdown, find it later, and give your coding assistant a short brief with links to the original notes. The CLI runs offline using the Python standard library.

![Three commands to save, search and cite a release decision](https://raw.githubusercontent.com/fattihinal3-tech/RicoBrain/main/demo.gif)

## v0.4.1 release notes / Sürüm notları

**English.** The demo image and documentation links now work outside GitHub. Search and briefs can include nested notes. Optional Turkish ASCII matching can find words such as `ışık` with `isik`; normal matches take precedence. The local MCP server remains read-only and the CLI dependency-free.

**Türkçe.** Demo görseli ve belge bağlantıları artık GitHub dışında da çalışıyor. Arama ve özet alt klasörlerdeki notları da tarayabilir. İsteğe bağlı Türkçe ASCII eşlemesi `isik` ile `ışık` gibi sözcükleri bulur; normal eşleşmeler önceliklidir. Yerel MCP sunucusu salt okunur, komut satırı aracı ek bağımlılıksızdır.

## Quick start

Once v0.4.1 is on PyPI, install it with `python -m pip install ricobrain==0.4.1`. From a cloned repository, use `python -m pip install .` instead. Run `ricobrain demo` from any directory to try a temporary sample note. The demo removes the note when it finishes.

With the package installed, replace `python ricobrain.py` in the examples with `ricobrain`. To try it directly from the repository, run `python ricobrain.py demo`.

Run these commands from the repository root. On Windows you can replace `python` with `py -3`.

```sh
python ricobrain.py add "Release plan" "Ship Friday after tests."
python ricobrain.py search release
python ricobrain.py brief release --limit 3
```

Open the generated `vault/` folder in Obsidian. To use existing Markdown, run `python ricobrain.py --vault "my notes" brief "release plan"`. By default only the top level is scanned. Add `-r` to include subfolders. Dot-prefixed entries and symbolic links are skipped. By default every query term must match a substring in the title, relative path, or body. Results rank by title matches, then path matches, then body matches. Use `--words` for whole words and `--any` to accept any term.

Review the brief before pasting it into Codex. Ask it to cite the included wiki links and flag missing evidence. RicoBrain sends nothing automatically. Each quoted line is capped at 320 characters. Use `brief --context 2` for up to two surrounding lines on each side and an exact source line range. The links resolve inside the corresponding Obsidian vault.

## Türkçe kullanım

v0.4.1 PyPI'de yayımlandığında `py -3 -m pip install ricobrain==0.4.1` ile kurabilirsin. Kaynak koddan kurmak için proje klasöründe `py -3 -m pip install .` çalıştır. Ardından herhangi bir klasörde `ricobrain demo` ile geçici bir örnek not üzerinden dene.

Paketi kurduysan aşağıdaki Windows örneklerinde `py -3 ricobrain.py` yerine `ricobrain` kullan. Kurulum yapmadan denemek için komutları proje klasöründe çalıştır.

```powershell
py -3 ricobrain.py add "İzmir toplantısı" "Cuma günü taslağı paylaş."
py -3 ricobrain.py search izmir
py -3 ricobrain.py brief "izmir taslağı" --limit 3
```

Obsidian'da `vault/` klasörünü aç. Mevcut notlar için komuttan önce `--vault "Notlarım"` ekle. Alt klasörleri de taramak için `-r` ekle. Noktayla başlayan dosya ve klasörler ile sembolik bağlantılar atlanır. Arama başlığa, dosya yoluna ve içeriğe bakar. Tam sözcük için `--words`, sözcüklerden herhangi biri için `--any` kullan. `brief --context 2` kaynak satırının öncesini ve sonrasını gösterir. Codex'e yapıştırmadan önce alıntıları kontrol et. Her alıntının altında Obsidian kaynak bağlantısı bulunur.

Use `--turkish-ascii` with CLI search or brief, or `turkish_ascii=true` with the corresponding MCP tools. If normal matching finds nothing, `isik` can find `ışık`. Distinct words with the same ASCII spelling, such as sık and şık, can both match in this fallback. Excerpts and citations use the original note.

With `--any --turkish-ascii`, the fallback applies to the whole query. If one note says “Budget” and another says “Ödeme”, `budget odeme` finds only “Budget”. Search for `odeme` alone to find “Ödeme”.

CLI arama ve özet için `--turkish-ascii`, ilgili MCP araçları için `turkish_ascii=true` kullan. Normal eşleşme sonuç vermezse `isik` sorgusu `ışık` geçen notları bulabilir. Bu eşlemede sık ve şık gibi aynı ASCII yazımına dönüşen sözcükler birlikte bulunabilir. Alıntılar ve kaynak satırları özgün nottan gelir.

`--any --turkish-ascii` kullanıldığında ikinci arama ancak sorgunun tamamı sonuçsuz kalırsa yapılır. Bir notta “Budget”, diğerinde “Ödeme” yazıyorsa `budget odeme` yalnızca “Budget” notunu bulur. “Ödeme” için tek başına `odeme` ara.

## Nested notes / Alt klasörler

```sh
python ricobrain.py --vault vault brief "izmir" -r
```

A match in `Travel/Plan.md` appears as `Source: [[Travel/Plan]] (line 4)`. The number refers to the original file, including blank lines. Redirected CLI output uses UTF-8.

Aynı adlı notlar klasör yoluyla ayırt edilir. Satır numarası boş satırlar dahil özgün dosyadaki konumu gösterir. Windows PowerShell 5 kullanıyorsan Türkçe karakterler için terminalde doğrudan çalıştır.

## Local MCP / Yerel MCP

For local MCP, use `python -m pip install "ricobrain[mcp]==0.4.1"` after publication or `python -m pip install ".[mcp]"` from the repository. Configure a stdio client to launch `ricobrain --vault /absolute/path/to/notes mcp`. It offers `search` and `brief` against that fixed directory. Review the directory before registration because the client receives excerpts from matching notes. Stop the subprocess and remove its client entry to disconnect it.

Yerel MCP için yayından sonra `py -3 -m pip install "ricobrain[mcp]==0.4.1"` veya proje klasöründe `py -3 -m pip install ".[mcp]"` kullan. İstemcinin stdio komutu `ricobrain --vault "C:/Notlar" mcp` biçimindedir. Arama ve kaynaklı özet seçilen klasörle sınırlıdır. Bağlantıyı kaldırmak için süreci durdur ve istemci kaydını sil.

Python 3.10 uses a compatible MCP SDK such as 2.3.0. MCP SDK 2.4.0 requires Python 3.11 or later. `pip` selects a compatible version when installing the extra.

Python 3.10 ile MCP SDK 2.3.0 gibi uyumlu bir sürüm kullanılır. MCP SDK 2.4.0, Python 3.11 veya üzerini gerektirir. Eklentiyi kurarken `pip` uyumlu sürümü seçer.

## Privacy / Gizlilik

Notes are plain text. Keep sensitive files out of shared repositories. Only the default vault is ignored here. / Notlar şifrelenmez. Özel notlarını paylaşacağın depolardan ayrı tut. Özel bir klasör seçersen Git ayarlarını kontrol et.

Use `ricobrain add "Plan" --stdin` to read the body from a UTF-8 stream. Only the title appears in the command arguments. Review the quoted lines before sharing. Briefs escape square brackets and angle brackets in note text. Filenames with special wiki characters appear as plain paths.

`ricobrain add "Plan" --stdin` komutu not metnini UTF-8 olarak standart girdiden okur. Başlık komut satırında görünür. Paylaşmadan önce alıntıları kontrol et. Özel bağlantı karakterleri içeren dosya adları düz yol olarak gösterilir.

## Contributing

See [CONTRIBUTING.md](https://github.com/fattihinal3-tech/RicoBrain/blob/main/CONTRIBUTING.md) for contribution steps and [ROADMAP.md](https://github.com/fattihinal3-tech/RicoBrain/blob/main/ROADMAP.md) for upcoming work. Ask questions in [GitHub Discussions](https://github.com/fattihinal3-tech/RicoBrain/discussions).
