# Pravidla stromu

Tenhle adresář je strom cílů. Uzel = adresář. Děti = přímé podadresáře.
Cesta k uzlu je jeho kategorie. Projekt a úkol se nerozlišují — je to týž tvar.

## Vyhrazené názvy
`contracts/`, `decisions/`, `log/`, `wiki/`, `bin/`, cokoli od `_` nebo `.`.
Každý **jiný** podadresář je dítě.

## Než začneš pracovat na uzlu
1. Přečti `brief.md` toho uzlu. Nic jiného zatím.
2. Přečti **doslova** vše, co brief uvádí v sekci *Kontrakty*. Ty se nikdy nezkracují.
3. Ostatní podklady čti až když je potřebuješ (sekce *Odkazy*).

## Než něco napíšeš
- **Jeden zapisovatel na uzel.** Cizí uzel neupravuj.
- Vlastní stopa jde do `log/<tvoje-jmeno>.ndjson`, jen přidáváním. Nikdy needituj cizí log.
- Nový uzel zakládej **jen** přes `bin/new-node.sh`. Ruční `mkdir` obchází stropy.

## Když rozpadáš uzel na děti
- Zapiš rozhodnutí do `decisions/` — **včetně variant, které jsi zamítl, a proč.**
- Ověř pravidlo 100 %: sečtou se děti do rodiče? Nic nechybí, nic nepřebývá?
- Každé dítě dostane vlastní ověřitelná akceptační kritéria.

## Co nikdy
- Nepřepisuj `raw-input.md`. Je to původní zadání, doslova.
- Nepřegenerovávej `brief.md` přepsáním — vždy jen slučuj. Přepis je ztráta dat.
- Nezakládej soubory lišící se jen velikostí písmen. Jen malá písmena a ASCII.
- Nepoužívej symlinky.

Stropy, rozpočty a kdy se ptát člověka: `POLICY.md` v kořeni stromu.
