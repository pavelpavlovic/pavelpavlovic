---
type: Handoff
title: Předání — strom cílů
description: Stav rozpracované práce pro pokračování v jiné session.
---

# Předání: strom cílů

Napsáno pro **čerstvou session Claude Code na lokálním stroji**, pracovní
adresář na SMB sdílení, s napojeným Odoo KB MCP.

Historii původní konverzace přenést nejde. Tenhle dokument ji nahrazuje —
říká, co je rozhodnuté a proč, aby se k tomu nikdo nevracel.

## Co se staví

Rámec pro řízení projektů agenty: zadání na libovolné úrovni obecnosti
(od „vydělej co nejvíc peněz s co nejmenší námahou" po „přepiš odstavec")
se rekurzivně rozpadá na uzly, které jde splnit a ověřit. Vše markdown v gitu.

**Obecný rámec je hotový a otestovaný. Konkrétní projekt zatím žádný.**

## Kde co je — nečti to znovu, jen si to otevři, až to budeš potřebovat

| co | kde |
|---|---|
| jak to funguje, pro člověka | `goaltree/README.md` |
| všechno laditelné (stropy, kdy se ptát, kontrola, rozpočty) | `goaltree/POLICY.md` |
| pravidla pro agenty, dědí se dolů | `goaltree/AGENTS.md` |
| šablona uzlu | `goaltree/_template/` |
| postupy (jak rozpadat, jak psát kritéria, jak předávat kontext) | `goaltree/wiki/` |
| tři definice agentů | `.claude/agents/node-{decompose,execute,review}.md` |
| rešerše: jak to dělají existující frameworky a kde selhávají | `research/prior-art-agent-task-systems.md` |
| rešerše: kontext do hloubky a víceagentní koordinace | `research/context-propagation-and-multi-agent.md` |

## Rozhodnutí, ke kterým se nevracej

Padla po dlouhém rozboru; důvody jsou v souborech výše.

| | rozhodnutí |
|---|---|
| forma | stavíme systém rovnou, ne specifikaci systému |
| uzel | adresář; děti = přímé podadresáře; projekt a úkol se nerozlišují |
| hierarchie | nese ji **cesta**, ne frontmatter; YAML odkazy jsou druhotné |
| hloubka | libovolná, strop 6; max 7 dětí na uzel |
| formát | **OKF v0.2** na všechno — jediné povinné pole `type` |
| aktivní/opuštěné | `status` + přesun adresáře do `archive/` |
| ID | stabilní, nezávislé na pozici (`n-xxxx`), registr `goaltree/_registry.ndjson` |
| agenti | řídící / vykonávací / kontrolní, nasazení podle složitosti |
| rekurze | nese ji **filesystem**, ne strom agentů (ten je zastropovaný na 3) |
| schvalování | agent se ptá dávkou na začátku, pak neruší; zapisuje **každé** rozhodnutí i důvod |
| jazyk | názvy adresářů a polí anglicky, obsah česky |

## Vynucení, ne doporučení

`bash goaltree/bin/new-node.sh` je **jediný** způsob, jak uzel vznikne. Vynucuje
stropy, tvar názvu, kolize velikosti písmen a přiděluje ID. Ruční `mkdir`
blokuje PreToolUse hook `.claude/hooks/guard-node-create.sh`.

Ověřeno: hloubka 7 odmítnuta, osmé dítě odmítnuto, název s diakritikou odmítnut,
kolize velikosti písmen odmítnuta, hook blokuje obejití, registr je platný JSON,
všechny soubory mají povinné pole `type`.

## Co zbývá

1. **Experiment s hloubkou.** Nikdo nikdy nezměřil, jestli řetěz zděděných
   pravidel funguje v hloubce 5–6, a celá premisa „kontext teče dolů" na tom
   stojí. Potřebuje **novou session spuštěnou přímo v uzlu hloubky 6** — instrukční
   soubory se načítají při startu, takže v běžící session to změřit nejde.
   Nástroj: hook `InstructionsLoaded`, který zaloguje, co se načetlo a proč.
   Kdyby to propadlo, předělá se rovina *pravidel*, ne celý strom.
2. **První reálný projekt.** Zamýšlený pilot je AI security pod kořenem
   „vydělej co nejjednodušeji co nejvíc peněz".
3. ~~Rozhodnout uspořádání gitu vůči SMB~~ — hotovo, viz níž.

## Co je vědomě odložené

- **Peněžní strop** se zapíná zvlášť přes `--max-budget-usd` (útrata subagentů
  se počítá do stropu rodiče). Není nastavený.
- Stropy 6 a 7 jsou **obranné odhady, ne měřené hodnoty**. Žádné publikované
  schéma pro rozpočet rekurzivního rozpadu neexistuje. Až budou vlastní data,
  přepiš je v `POLICY.md`.

## Uspořádání gitu vůči SMB — rozhodnuto

Strom leží na SMB sdílení, **edituje se přímo tam**, Odoo KB MCP z něj jen čte.

**`.git` na sdílení nepatří.** Git zakládá `.git/index.lock` výhradním otevřením
a pak ho přejmenovává přes `index` — obojí je na SMB nespolehlivé a hlášené
příznaky jsou přesně tyhle: selhání přejmenování a uvízlé zámky.

Zvolené uspořádání: **pracovní strom na sdílení, `.git` na lokálním disku.**

```bash
git clone --separate-git-dir="$HOME/goaltree.git" \
  https://github.com/pavelpavlovic/pavelpavlovic /mnt/samba/goaltree
cd /mnt/samba/goaltree
git checkout claude/grill-me-skill-install-yngom9
git config core.fileMode false
git config core.symlinks false
git config core.ignorecase true
```

Soubor `.git` na sdílení obsahuje absolutní lokální cestu, takže **commitovat
může jen ten jeden stroj**. Ostatní čtou a editují, ale do historie nezapisují —
což je přesně vlastnost „jeden zapisovatel", kterou návrh chce.

Z toho plynou pravidla, která platí všude ve stromu: **jen malá písmena a ASCII
v názvech, žádné symlinky** (místo symlinku `CLAUDE.md` → `AGENTS.md` je řádek
`@AGENTS.md`), konce řádků LF (`.gitattributes`). Skript volej jako
`bash goaltree/bin/new-node.sh` — bit spustitelnosti se na sdílení nezachová.

Provozní poznámky: v konfiguraci Samby nastav `oplocks = no`, míchají-li se
klienti UNIX a Windows nad týmiž soubory (jinak hrozí poškození dat, ne jen
zamykání). Při chybách zamykání přimountuj s `nobrl`.

## Doporučené skilly pro další session

- **`grilling`** — když se bude rozhodovat něco netriviálního. Ptá se po kolech,
  v každém kole položí celou frontu otázek s doporučeními. Tenhle návrh z něj vznikl.
- **`handoff`** — až bude potřeba předat práci dál.

Oba jsou v `.claude/skills/` a načtou se samy.
