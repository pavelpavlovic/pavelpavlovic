---
type: Playbook
title: Jak předávat kontext dolů
description: Jak kontext teče od kořene k listu, aniž by cestou tiše mizel.
status: stable
tags: [kontext, agenti]
---

# Jak předávat kontext dolů

## Tři roviny, tři způsoby načítání

| rovina | soubor | načítá se | strop |
|---|---|---|---|
| pravidla | `AGENTS.md` (+ `CLAUDE.md` s `@AGENTS.md`) | celý řetěz předků, dychtivě | **40 řádků / 4 KB** |
| katalog | tabulka dětí uvnitř `AGENTS.md` | dychtivě | řádek na dítě |
| zadání | `brief.md` | **až když je potřeba** | 1 500 tokenů |
| kontrakty | `contracts/` | **doslova, vždy** | — |
| wiki | `/wiki/` | až když je potřeba | — |

Ten strop 4 KB na úroveň není z rozmaru: nástroje, které řetěz předků sečtou,
mají celkový limit kolem 32 KiB a **usekávají tiše**. Při 4 KB na úroveň se
vejde osm úrovní; při dvou stech řádcích dvě.

## Zadání nepatří do `AGENTS.md`

Soubory předků se načítají **celé**. Kdyby zadání uzlu leželo v `AGENTS.md`,
spuštění v hloubce 6 natáhne šest plných zadání, z toho pět o cizí práci —
přesný opak toho, oč jde. Zadání patří do `brief.md`, který se čte na vyžádání.

## Nejnebezpečnější selhání: tiché zahození

Kdykoli mezi kořen a list vložíš cokoli, co vybírá a zkracuje, hrozí tohle:

Požadavek napsaný **odkazem** („vizuální podoba viz `design.md`") narazí na
dvě rozumná pravidla naráz — *nekopíruj celé dokumenty* a *popisuj účelem, ne
odkazem na zdroj* — a **nemá jak přežít**. Obsah se kopírovat nesmí, odkaz se
uvádět nemá. Zmizí.

A teď to podstatné: **výstup pak vypadá kompletně.** Nic nechybí, nic nehlásí
chybu, agent se nezeptá. Přijde se na to až ručním porovnáním. Tohle se stalo
v praxi jednomu z existujících frameworků a je to zdokumentované.

## Obrana — dvě věci, a ani jedna z nich není „lepší shrnování"

1. **Patička „Co jsem zahodil"** (sekce 10 v `brief.md`). Každý zkrácený
   kontext končí seznamem toho, co se do něj nevešlo, i s cestou. Agent pak
   aspoň ví, že něco existuje. **Když se nezahodilo nic, musí tam stát „nic"** —
   chybějící patička se nedá odlišit od patičky, kterou nikdo nenapsal.
2. **Kanál, který se nikdy nekomprimuje** — `contracts/`. Vkládá se **doslova**,
   mimo jakékoli zkracování, bez ohledu na rozpočet.

## Znovuukotvení cíle

Sekce 1 `brief.md` opakuje **řetěz cílů od kořene**, jeden řádek na předka.
Je to laciné a je to standardní obrana proti tomu, aby se úkol na šesté
úrovni postupně rozešel se smyslem, kvůli kterému vznikl.

## Co kompakce nepřežije

Když agentovi dojde kontextové okno a zkomprimuje se, **pravidla z podadresářů
zmizí**, dokud v tom adresáři zase na něco nesáhne. Kořen se načte znovu.
Proto: co musí platit vždy, patří do kořenového `AGENTS.md` nebo do hooku —
ne do vnořeného souboru. Co se musí *stát*, patří do hooku vždycky; pravidlo
v markdownu je kontext, ne vynucení.
