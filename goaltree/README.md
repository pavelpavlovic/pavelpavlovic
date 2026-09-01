# Strom cílů

Rámec pro řízení projektů agenty. Vezme zadání na **libovolné úrovni
obecnosti** — od „vydělej co nejvíc peněz s co nejmenší námahou" po „přepiš
tenhle odstavec" — a nechá ho agenty postupně rozpadnout na uzly, které už jde
splnit a ověřit. Vše je markdown v gitu, takže každý krok je vidět a vratný.

## Jak to funguje

**Uzel je adresář.** Děti jsou přímé podadresáře. Cesta k uzlu je jeho
kategorie: `projects/mujprojekt/revenue/marketing/klienti`. Projekt a úkol se
nerozlišují — je to týž tvar, liší se jen hloubkou a tím, jestli má děti.

Hloubka je libovolná (do stropu), takže se stejným tvarem popíšeš strategický
záměr i jednotlivou činnost.

## Jak začít

```bash
bash goaltree/bin/new-node.sh projects mujprojekt "K čemu ten projekt je"
```

Pak do `raw-input.md` vlož **doslova**, co chceš — nadiktované, neučesané,
jakkoliv. Zbytek už udělá agent: z toho textu sestaví `brief.md`, doptá se
na to, co z něj nejde vyčíst, a navrhne rozpad.

Rozpad dalších uzlů:

```bash
bash goaltree/bin/new-node.sh goaltree/projects/mujprojekt revenue "Zdroje příjmů"
```

Skript je **jediný sankcionovaný způsob**, jak uzel vznikne — vynucuje stropy,
hlídá kolize názvů a přiděluje stabilní ID. Ruční `mkdir` blokuje hook.

## Co je v uzlu

| soubor | co to je |
|---|---|
| `AGENTS.md` | pravidla pro tuhle větev + katalog dětí. Dědí se dolů, proto max 40 řádků |
| `CLAUDE.md` | jeden řádek `@AGENTS.md`, aby to viděly oba nástroje |
| `brief.md` | zadání: cíl, kritéria, co není moje práce, kontrakty, co jsem zahodil |
| `raw-input.md` | původní zadání doslova. **Nikdy se nepřepisuje** |
| `process.md` | jak se v téhle větvi postupuje (jak, ne co) |
| `contracts/` | co si nikdo nesmí domýšlet. Vkládá se doslova, nikdy se nezkracuje |
| `decisions/` | rozhodovací strom: co ano, co ne a proč — včetně zamítnutých variant |
| `log/` | stopa agentů, jeden soubor na agenta, jen přidávání |

## Agenti

| agent | co dělá | čím je omezený |
|---|---|---|
| `node-decompose` | rozpadá uzel, píše dětem zadání a kritéria | nevyrábí výstupy |
| `node-execute` | plní jeden list | jeden zapisovatel, jeden commit |
| `node-review` | kontroluje proti kritériím rodiče | **nemá nástroje na zápis** |

Kontrolor dostane kritéria a výstup, ale **ne úvahy vykonavatele** — kontrola
má cenu jen tehdy, když je nezávislá. A ptá se výhradně „splňuje to AC-1?",
nikdy „je to dobré?": posuzování bez pevného kritéria je nespolehlivé.

Nasazuj podle složitosti. Triviální uzel zvládne jeden agent; tři role stojí
násobek tokenů a mají smysl tam, kde na výsledku záleží.

## Pravidla

Vše laditelné je v [`POLICY.md`](POLICY.md): stropy rozpadu, kdy se agent ptá
člověka, jak probíhá kontrola, rozpočty, pojmenování.

Postupy jsou ve [`wiki/`](wiki/index.md) a čtou se až když jsou potřeba.

## Formát

Každý soubor je koncept podle **OKF v0.2** — markdown s YAML frontmatterem,
jehož jediné povinné pole je `type`. Hierarchii nese adresářový strom, ne
frontmatter. Pole `verified` říká, co prošlo lidskou kontrolou, takže i při
řídkém schvalování jde kdykoli zjistit, co ještě nikdo neviděl.

## Vědomá omezení

- **Rekurzivní rozpad do libovolné hloubky nikdo jiný neprovozuje.** Všechny
  existující frameworky mají pevnou hloubku. Není od koho opsat schéma ani se
  poučit z cizích chyb — stropy v `POLICY.md` jsou proto obranné, ne měřené.
- **Zda řetěz zděděných pravidel funguje v hloubce 5–6, nikdo neměřil.** Je to
  hodinový experiment a je potřeba ho udělat dřív, než na tom bude stát velký
  strom.
- **Strom agentů je zastropovaný na 3 úrovně vnoření**, strom v adresářích ne.
  Proto rekurzi nese filesystem: jedna session = jeden uzel, výsledek na disk,
  další uzel bere nová session.
