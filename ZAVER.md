---
type: Report
title: Závěr — strom cílů
description: Co vzniklo, co rešerše ukázala, co doporučuju a co zatím nikdo neví.
status: stable
---

# Závěr

Shrnutí celé práce: zadání, výstupy, zjištění, doporučení a otevřená rizika.
Určeno ke čtení před tím, než se v tom bude pokračovat.

---

## 1. Co bylo zadáním

Vytvořit způsob, jak zadat úkol nebo projekt **na libovolné úrovni obecnosti** —
od „vydělej peníze s co nejmenší námahou" po jednotlivý elementární úkol — a nechat
ho agenty postupně rozpadnout, pod kontrolou a s doptáváním, až na úroveň, kde jde
práci skutečně udělat a ověřit. Vše verzované, s víc agenty, se sdílením kontextu
od obecného ke konkrétnímu.

Postup byl řízený skillem `grill-me`: čtyři kola otázek, v každém kole celá fronta
rozhodnutí, ke kterým už bylo možné se vyjádřit, každé s doporučením. Návrh je tím
prošlapaný, ne vymyšlený od stolu.

---

## 2. Co vzniklo

| výstup | co to je |
|---|---|
| `goaltree/` | funkční rámec: šablona uzlu, pravidla, politika, wiki, zakládací skript |
| `.claude/agents/` | tři definice agentů — rozpad, vykonání, kontrola |
| `.claude/hooks/` | vynucení, že uzel nevznikne mimo sankcionovanou cestu |
| `.claude/skills/` | `grill-me`, `grilling`, `handoff` (zdroj: mattpocock/skills, MIT) |
| `research/prior-art-agent-task-systems.md` | 464 řádků: jak to dělá 15 existujících systémů a kde selhávají |
| `research/context-propagation-and-multi-agent.md` | 1071 řádků: kontext do hloubky, limity agentů, koordinace, náklady |
| `HANDOFF.md` | předání pro pokračování v jiné session |

**Ověřeno spuštěním, ne jen napsáno:** hloubka 7 odmítnuta, osmé dítě odmítnuto,
název s diakritikou odmítnut, kolize velikosti písmen odmítnuta, hook blokuje
obejití skriptu, registr ID je platný JSON bez duplicit, všechny soubory mají
povinné pole `type`.

---

## 3. Co rešerše ukázala

### Rekurzivní rozpad do libovolné hloubky nikdo neprovozuje

Všechny existující frameworky mají **pevnou hloubku pipeline**, ne hloubku stromu.
Spec Kit: šest kroků, plochý adresář na featuru — přesně tenhle požadavek tam byl
vznesen (issue #3423) a **zavřen dokumentací, ne implementací**. BMAD: brief → PRD →
architektura → epic → story. claude-task-master: natvrdo dvě úrovně, podúkol nesmí
mít podúkol. Arbitrární hloubka existuje jen v akademických plánovačích.

**Důsledek:** není od koho opsat schéma ani se poučit z cizích chyb. Zároveň to
není důkaz, že je rekurze špatně — jen že ji nikdo nepostavil.

### Ceremoniál není přísnost

Autor frameworku Agent OS ve verzi 3 **smazal vlastní vrstvu na psaní specifikací**,
protože nativní plánování agenta to dělalo líp. Roo Code zrušil svůj Memory Bank ve
prospěch `AGENTS.md`. Dva nezávislé případy, kdy autoři vlastní strukturu zrušili.
Proto je tenhle rámec malý: každý soubor musí něco vydělat.

### Nejnebezpečnější selhání je tiché

Doložený případ (BMAD #2767): tři rozumná pravidla pro zkracování kontextu se sečetla
tak, že z něj **zmizely všechny odkazované požadavky**. Agent postavil práci, aniž
kdy viděl specifikaci. **Výstup přitom vypadal kompletně** — nic nechybělo, nic
nehlásilo chybu. Přišlo se na to až ručním porovnáním.

Řešení není lepší shrnování. Je to **povinná patička „co jsem zahodil"** a **kanál,
který se nikdy nekomprimuje**. Obojí je v šabloně uzlu.

### Kontrolní agent pomáhá jen za jedné podmínky

Důkazy se dělí na jediné proměnné: **má kontrolor nezávislý signál?**
Stejný model se stejným kontextem a pokynem „zkontroluj si to" **měřitelně zhoršuje
výstup**. Hodnocení „kvality" je nestabilní — verdikt se překlopí asi ve třetině
případů při drobné změně otázky. Co obstojí: **oddělený agent s čistým kontextem,
kontrolující proti kritériím, která sám nepsal.**

### Strom agentů je zastropovaný, strom v adresářích ne

Vnořování subagentů má strop **3 úrovně**, agentní týmy se nevnořují vůbec.
Tvůj strom má být libovolně hluboký. Proto **rekurzi nese filesystem**: jedna
session = jeden uzel, výsledek na disk, další uzel bere nová session.

### Kontext dolů neteče zadarmo

Pravidla z podadresářů se načítají líně — a **kompakci kontextu nepřežijí**,
dokud agent v tom adresáři zase na něco nesáhne. Kořen se načte znovu, hloubka ne.
Mechanismus, který dělá hluboké stromy dostupnými, je přesně ten, který nevydrží.
Proto: co musí platit vždy, patří do kořene nebo do hooku, ne do vnořeného souboru.

---

## 4. Doporučení

1. **Drž rámec malý.** Dva doložené případy autorů, kteří vlastní strukturu zrušili,
   jsou varování. Přidej soubor, až o něj něco požádá bolestí.
2. **Rozpad kontroluj jedinou otázkou:** sečtou se děti do rodiče, nechybí nic
   a nepřebývá nic? Z neomezeného „je to dobrý plán?" se tím stane kontrola na dvě
   minuty, kterou zvládneš dělat pořád dokola.
3. **Kontrolora se nikdy neptej na kvalitu.** Jen „splňuje to AC-1, AC-2, AC-3?".
   Kde jde kritérium ověřit skriptem, napiš skript — je spolehlivější a příště
   poběží zadarmo.
4. **Nasazuj agenty podle složitosti.** Vícagentní běh stojí řádově 7–15× tokenů.
   Triviální uzel zvládne jeden agent; tři role mají smysl tam, kde na výsledku záleží.
5. **Peněžní strop zapni dřív, než strom povyroste** (`--max-budget-usd`; útrata
   subagentů se počítá do stropu rodiče). Pro rozpočet rekurze žádné publikované
   schéma neexistuje, takže strop je jediná pojistka.
6. **Změř experiment s hloubkou dřív, než na tom bude stát velký strom.** Viz níž.
7. **Stropy 6 a 7 přepiš, až budeš mít vlastní data.** Jsou to obranné odhady.

---

## 5. Otevřená rizika — co zatím nikdo neví

| riziko | stav |
|---|---|
| **Funguje řetěz zděděných pravidel v hloubce 5–6?** Celá premisa „kontext teče dolů" na tom stojí | **nikdo nikdy neměřil, nula zdrojů.** Nepřímé důkazy říkají, že problém není hloubka, ale nasčítané tokeny a počet pravidel |
| Kolik stojí rekurzivní větvení agentů | násobek 7–15× je měřený pro **plochou** orchestraci; pro rekurzi nepublikováno |
| Stíhá člověk schvalovat, když se strom rozšíří | nezměřeno; všechny frameworky to předpokládají, nikdo to neověřil |
| Jak stabilní je OKF | v0.1 v červnu 2026, v srpnu už v0.2 s jednou rozbíjející změnou. Jeden sponzor. Odchod stojí jedno pole — proto ta sázka dává smysl |

**Poctivá poznámka k důvěryhodnosti:** při druhé rešerši proxy pustila jen GitHub
a dokumentaci Claude Code. Akademické práce a blogposty výrobců jsou tedy **ze
souhrnů vyhledávání, ne z originálu**. V reportu je to označené u každého tvrzení.

---

## 6. Další kroky

1. **Experiment s hloubkou.** Nová session spuštěná přímo v uzlu hloubky 6, s hookem
   `InstructionsLoaded`, který zaloguje, co se načetlo a proč. Hodina práce.
   Kdyby to propadlo, předělá se rovina *pravidel*, ne celý strom.
2. **První reálný projekt** — zamýšlený pilot je AI security pod kořenem
   „vydělej co nejjednodušeji co nejvíc peněz".
3. **Napojit Odoo KB MCP** přes `.mcp.json` (tajemství přes `${PROMĚNNÁ}`, ne natvrdo).

Odkazy na podklady jsou v `HANDOFF.md`; ten čti jako první při navazování.
