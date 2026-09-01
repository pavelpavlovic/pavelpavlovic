---
type: Node
title: <název uzlu>
description: <jedna věta, co tenhle uzel má dosáhnout>
id: <ID>
parent: <PARENT_ID>
depth: <DEPTH>
state: todo                    # todo | active | blocked | done
status: draft                  # OKF: draft | stable | deprecated
kind: branch                   # branch | leaf
generated: { by: <AKTÉR>, at: <ISO8601> }
verified: []                   # [{ by: "human:<id>", at: "<kdy>" }]
sources: []                    # z čeho tenhle uzel vznikl
compiled_from: <GIT_SHA>       # stav rodiče, ze kterého je odvozen
budget: { usd: 0, turns: 0, max_child_depth: 0 }
tags: []
---

# <název uzlu>

> Sekce označené **[N]** se do kontextu potomků kopírují **doslova**
> a nikdy se nezkracují. Sekce bez značky se smí shrnout.

## 1. Řetěz cílů [N]

Jeden řádek na každého předka, od kořene. Nikdy nevynechávej.

- KOŘEN: <cíl kořene>
- L1 · <ID> <název> — zvoleno protože <pět slov>
- L2 · <ID> <název> — zvoleno protože <pět slov>
- TENTO UZEL: <jedna věta>

## 2. Cíl [N]

Jedna rozkazovací věta. Když potřebuje dvě, uzel se má rozdělit.

## 3. Akceptační kritéria — stanovil je RODIČ [N]

Ověřitelná. Kontrolor kontroluje proti tomuhle, ne proti tomu, jak si to
vykonavatel převyprávěl.

- [ ] AC-1 …
- [ ] AC-2 …

## 4. Co NENÍ moje práce [N]

U každé položky napiš, kdo ji vlastní. Bez toho si sourozenci práci
zdvojí a mezi nimi zůstane díra.

- <věc> — vlastní <ID sourozence>
- <věc> — vědomě odloženo, viz `decisions/<ADR>.md`

## 5. Zděděná omezení [N]

Tvrdé meze odkudkoli výš. Krátce. Co se dá porušit, patří sem.

## 6. Kontrakty — přečti DOSLOVA, než začneš [N]

Cesty, ne shrnutí. Tyhle soubory se nikdy nekomprimují.

- `contracts/<soubor>.md` — <proč>

## 7. Rozhodnutí, která už padla — nevracej se k nim

- <ID> <co bylo rozhodnuto> — <jednořádkový důvod> → `decisions/<ADR>.md`

## 8. Otevřené předpoklady

Každý předpoklad má **falzifikátor** — bez něj nejde větev nikdy uzavřít.

- A-1 Předpokládám <co>. Vyvráceno, když <test> ukáže <mez>.

## 9. Odkazy — čti až když potřebuješ, NEvkládej sem obsah

- `raw-input.md` — původní zadání, doslova
- `<cesta>` — <jedna věta, proč bys tam šel>

## 10. Co jsem zahodil [N]

**Povinné. Když nic, napiš „nic".** Chybějící patička se nedá odlišit od
patičky, kterou nikdo nenapsal — a právě tím tiše mizí požadavky.

Odkazováno výš, ale sem nezahrnuto: <soubor> (<proč>), <soubor> (<proč>).

## 11. Co odevzdáváš

- Vyrob: <artefakt> do <cesta>
- Vrať nahoru: **max 300 slov** — co se změnilo, která kritéria jsou splněná, kde jsi zaseklý
- Commit: jeden commit, zpráva `<ID>: <co>`

## 12. Kontrola rozpadu — jen pro uzly, které mají děti

- [ ] Děti se sečtou do rodiče: nic nechybí, nic nepřebývá
- [ ] Každé dítě má vlastní ověřitelná akceptační kritéria
- [ ] Zamítnuté varianty rozpadu jsou zapsané v `decisions/`
