# Webshare.cz pro Kodi

Doplněk pro [Kodi](https://kodi.tv/), který umožní vyhledávat a přehrávat
videosoubory z vlastního účtu na [Webshare.cz](https://webshare.cz/) přímo na
televizi.

Doplněk sám o sobě neposkytuje žádný obsah. Přihlašuje se vaším jménem
k oficiálnímu API Webshare a potřebuje vlastní účet; pro plynulé přehrávání
platí stejné podmínky jako na webu Webshare, tedy aktivní VIP.

```
plugin.video.webshare.cz/   vlastní doplněk
repository.webshare.cz/     repozitář pro automatické aktualizace
docs/                       hotové ZIP balíčky + index repozitáře
tools/                      generování grafiky, sestavení, kontroly
tests/                      testy (běží bez Kodi)
```

## Instalace

### Varianta A — repozitář (doporučeno, aktualizuje se sám)

1. V Kodi zapněte **Nastavení → Systém → Doplňky → Neznámé zdroje**.
2. Stáhněte `repository.webshare.cz-1.0.0.zip` ze složky
   [`docs/repository.webshare.cz/`](docs/repository.webshare.cz/).
3. **Doplňky → Instalovat ze souboru ZIP** → vyberte stažený soubor.
4. **Doplňky → Instalovat z repozitáře → Webshare.cz repository →
   Videodoplňky → Webshare.cz → Instalovat**.

### Varianta B — přímo ZIP doplňku

Stáhněte [`docs/plugin.video.webshare.cz/plugin.video.webshare.cz-1.0.0.zip`](docs/plugin.video.webshare.cz/)
a nainstalujte přes **Instalovat ze souboru ZIP**. Aktualizace pak musíte
dělat ručně.

### Nastavení

Po instalaci otevřete nastavení doplňku a vyplňte **uživatelské jméno / e-mail**
a **heslo** k Webshare. Tlačítkem **Ověřit přihlášení** si hned potvrdíte, že
údaje sedí.

## Co doplněk umí

- Vyhledávání se stránkováním, volitelnou kategorií a řazením.
- Historie hledání a oblíbené soubory (uloženo lokálně).
- Historie přehrávání vedená přímo na účtu Webshare.
- Informace o souboru (rozlišení, formát, délka) přes kontextové menu.
- Soubory chráněné heslem.
- Informace o účtu včetně platnosti VIP.
- Čeština, slovenština, angličtina.

## Proč staré doplňky přestaly fungovat

Nejčastější příčina je v přihlašování. Webshare vyžaduje heslo ve tvaru
`sha1(md5crypt(heslo, salt))`. Starší doplňky si `md5crypt` braly ze
standardního modulu `crypt`, jenže ten byl v Pythonu 3.11 označen za zastaralý
a v **Pythonu 3.13 byl ze standardní knihovny odstraněn** — a na Windows
a Androidu nikdy ani nebyl. Jakmile Kodi přešlo na novější Python, přihlášení
spadlo hned na prvním kroku.

Tenhle doplněk proto nosí vlastní implementaci `md5crypt`
([`resources/lib/md5crypt.py`](plugin.video.webshare.cz/resources/lib/md5crypt.py)),
ověřenou byte po bytu proti `crypt.crypt(heslo, '$1$' + salt)`.

Druhá častá příčina je přehrávací odkaz. Doplněk žádá `file_link` s
`download_type=video_stream` a stabilním `device_uuid`; pokud daný soubor
streamovanou variantu nemá, automaticky sáhne po běžném odkazu ke stažení.
Token se navíc ukládá a při odmítnutí se jednou automaticky obnoví, takže
změna hesla na webu nevyžaduje nic víc než úpravu v nastavení.

## Vývoj

```bash
python3 -m unittest discover -s tests   # 56 testů, běží bez Kodi
python3 tools/validate.py               # metadata, grafika, překlady
python3 tools/make_assets.py            # přegeneruje icon.png a fanart.png
python3 tools/build.py                  # sestaví docs/ (ZIPy + index)
```

Po každé změně verze v `addon.xml` je potřeba znovu spustit `tools/build.py`
a výsledek commitnout — CI to kontroluje.

## Publikování do oficiálního repozitáře Kodi

Tohle je potřeba říct na rovinu: **doplněk za vás do oficiálního repozitáře
neodešlu a s velkou pravděpodobností by tam neprošel.**

Oficiální repozitář se needituje na kodi.tv. Přidání znamená pull request do
[github.com/xbmc/repo-plugins](https://github.com/xbmc/repo-plugins), do větve
pojmenované podle verze Kodi (`omega`, `piers`, …), plus vlákno na fóru Kodi;
schvaluje to tým Kodi ručně a je k tomu potřeba váš GitHub a fórový účet.

Podstatnější je ale obsahové pravidlo: Kodi do oficiálního repozitáře
nepřijímá doplňky, které zprostředkovávají obsah z filehostingů a podobných
služeb třetích stran. Doplněk pro vyhledávání na Webshare pod tohle spadá —
i proto tam žádný takový nikdy nebyl a všechny existující (YAWSP, Webshare
Cinema a další) se šíří přes vlastní repozitáře mimo kodi.tv.

Repozitář v `repository.webshare.cz/` je právě proto součástí projektu: dává
uživateli stejné pohodlí jako oficiální cesta, tedy jednu instalaci
a automatické aktualizace.

Pokud chcete instalaci na jedno kliknutí z internetu, zapněte v nastavení
GitHubu **Pages** nad složkou `/docs` větve `main`. URL v
`repository.webshare.cz/addon.xml` už na
`https://pavelpavlovic.github.io/pavelpavlovic/` míří.

## Licence

GPL-3.0-or-later, viz [LICENSE](LICENSE). Projekt není nijak spojen
s provozovatelem služby Webshare.cz.

---

## English

Kodi video addon for playing files from your own Webshare.cz account. Install
`repository.webshare.cz-1.0.0.zip` from `docs/`, then install the addon from
the repository and enter your Webshare credentials in the addon settings.

The addon hosts no content of its own; it talks to the official Webshare API on
your behalf and requires your own (VIP) account.

It is not, and realistically cannot be, in the official Kodi repository: that
repository is fed by pull requests to `xbmc/repo-plugins` and its rules exclude
addons that provide access to third-party file-hosting services. The bundled
Kodi repository under `repository.webshare.cz/` provides the same one-click
install and auto-update experience instead.
