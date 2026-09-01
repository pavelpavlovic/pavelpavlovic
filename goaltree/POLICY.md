# Politika stromu

Tenhle soubor je jediné místo, kde se ladí chování celého stromu.
Změna řádku tady mění pravidla všude. Verzuj ho jako cokoli jiného.

## Stropy rozpadu

| co | hodnota | vynucuje |
|---|---|---|
| maximální hloubka od kořene projektu | **6** | `bin/new-node.sh` |
| maximální počet dětí jednoho uzlu | **7** | `bin/new-node.sh` |
| doporučené rozmezí dětí | 3–7 | člověk při kontrole |

Ta čísla nejsou z důkazu — žádné publikované schéma pro rozpočet rekurzivního
rozpadu neexistuje. Jsou to obranné meze proti dvěma doloženým selháním naráz:
rekurze bez stropu se rozpadne do milionu mikroúkolů, a agent ponechaný sám
sobě naopak dělí na příliš málo částí. Až budeš mít vlastní zkušenost, přepiš je.

## Kdy přestat dělit

Uzel je list, když **jeho splnění se vejde do jedné agentní session**
a jde ověřit proti napsaným kritériím bez dalšího rozpadu.
Když k tomu potřebuješ „a taky", není to list.

## Kdy se ptát člověka

Agent posuzuje sám a snaží se **nerušit**. Otázky sbírá a klade
**dávkou na začátku práce na uzlu**, ne průběžně.

Bez ohledu na vlastní jistotu se ale **vždy** zeptá před:

- čímkoli **nevratným** (odeslaná zpráva, zveřejnění, smazání dat),
- čímkoli, co **utrácí peníze**,
- čímkoli, co **opouští repozitář** (externí služba, API, publikace),
- rozpadem, kde dvě varianty vedou k **neporovnatelně jinému výsledku**
  a nedá se mezi nimi rozhodnout z podkladů.

Důvod, proč tenhle seznam existuje vedle vlastního úsudku agenta: jistota
modelu neodpovídá jeho správnosti. Sebejistě špatné rozhodnutí by jinak prošlo.

**Každé rozhodnutí se zapisuje, i to, na které se agent neptal** —
do `decisions/` uzlu, včetně zamítnutých variant a důvodu. Řídké ptaní
je únosné jen proto, že záznam je úplný.

## Kontrola výstupu

- Kontrolní agent dostane **rodičovská akceptační kritéria a výstup**,
  nikdy ne úvahy vykonavatele.
- Ptá se **na kritéria, nikdy na kvalitu**. Verdikt po jednotlivých
  kritériích: `splněno / nesplněno / nelze posoudit`.
- **Nikdy needituje.** Přispívá zjištěním, ne akcí.
- **Jedno kolo revize**, pak eskalace na člověka. Druhé automatické kolo
  nemá doložený přínos a nese riziko zacyklení.
- Kde jde napsat skript, který kritérium ověří, má přednost před modelem.

## Rozpočet

- Na uzel se stanoví strop v `brief.md` (pole `budget`).
- V Claude Code se vynucuje přepínačem `--max-budget-usd`;
  útrata subagentů se počítá do stropu rodiče.
- Vícagentní běh stojí řádově **7–15×** tokenů oproti jednomu agentovi.
  Nasazuj podle složitosti: triviální uzel = 1 agent, srovnání variant = 2–4.

## Pojmenování

Jen **malá písmena a ASCII**, pomlčky místo mezer. Žádná diakritika v názvech
adresářů a souborů. Žádné symlinky. (Aby strom šel později přenést na síťové
úložiště, které nerozlišuje velikost písmen a symlinky nezvládá spolehlivě.)

## Úložiště

Strom leží na **SMB sdílení** a edituje se přímo tam; externí nástroje z něj
jen čtou. **Repozitář `.git` na sdílení nepatří** — git zakládá zámek výhradním
otevřením a přejmenovává ho, což jsou přesně operace, které jsou na SMB
nespolehlivé. Pracovní strom tedy na sdílení, `.git` na lokálním disku
(`git clone --separate-git-dir`), a commituje **jediný stroj**.

Z toho plynou pravidla pojmenování výše a ještě dvě: konce řádků **LF**
(hlídá `.gitattributes`) a spouštění skriptů přes `bash <cesta>`, protože
bit spustitelnosti se na sdílení nezachová.

## Formát

Každý soubor je koncept podle **OKF v0.2** — markdown s YAML frontmatterem,
jehož jediné povinné pole je `type`. Viz `wiki/index.md`.
