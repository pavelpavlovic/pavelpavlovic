---
type: Specification
title: Zadání — tvorba úkolů člověkem a jejich zpracování agenty
description: Kontrakt mezi člověkem, který zadává, a agenty, kteří zadání zpracují.
status: draft
---

# Zadání: tvorba úkolů člověkem a jejich zpracování AI agenty

## 0. Jak číst tenhle dokument

Je to **kontrakt mezi dvěma stranami**: člověkem, který zadává, a agenty, kteří
zadání zpracují. Popisuje, co musí dodat člověk, co si agent smí domyslet, na co
se musí zeptat, a jak se pozná, že je hotovo.

Dokument je samostatný — nepředpokládá znalost žádné předchozí diskuse.

**Pro hodnotitele.** U každého tvrzení o chování existujících nástrojů je uveden
původ. `[ověřeno]` znamená, že jsem četl primární zdroj (dokumentaci nebo issue
tracker). `[z druhé ruky]` znamená souhrn vyhledávání, ne originál — při rešerši
nebyly dostupné akademické práce ani blogy výrobců. `[neměřeno]` znamená, že to
nikdo nezveřejnil a je to otevřené riziko. Sekce 9 shrnuje, co je neověřené.

---

## 1. Účel a rozsah

### Co to řeší

Zadat práci **na libovolné úrovni obecnosti** a dostat ji zpracovanou. Stejným
způsobem má jít zadat „vydělej co nejvíc peněz s co nejmenší námahou" i „přepiš
tenhle odstavec". Mezi tím je spojitá škála a systém nesmí mít mezi nimi šev.

### Co je uvnitř rozsahu

- Kontrakt na vstup od člověka.
- Převod volného vstupu na strukturovaný úkol.
- Rekurzivní rozpad úkolu na podúkoly do libovolné hloubky.
- Vykonání a přejímka.
- Předávání kontextu od obecných úrovní ke konkrétním.
- Záznam rozhodnutí včetně těch zamítnutých.

### Co je mimo rozsah

- Vlastní běhové prostředí agentů. Používají se existující nástroje.
- Mezi-agentní síťový protokol. Výměna probíhá přes soubory a verzovací systém.
- Uživatelské rozhraní. Rozhraním je adresářový strom a textový editor.

### Nefunkční požadavky

| požadavek | proč |
|---|---|
| Vstup od člověka musí být **co nejlevnější** | jinak se systém přestane používat a to je jediný způsob, jak selže úplně |
| Vše musí být **čitelné bez nástroje** — obyčejný text a adresáře | data musí přežít nástroj, kterým vznikla; heterogenní agenti musí umět číst totéž |
| Vše **verzované** | rozhodnutí i zadání se vyvíjejí a musí být vidět, jak |
| **Kdokoli musí umět zjistit, co ještě nikdo nezkontroloval** | při řídkém schvalování je to jediná obrana proti tichému protečení |

---

## 2. Zásady návrhu

Sedm zásad. Každá má důvod; bez důvodu by to byla libovůle.

**Z1 — Zadání a úkol mají týž tvar.** Projekt, podprojekt a úkol se nerozlišují.
Liší se hloubkou a tím, jestli mají potomky.
*Důvod:* rozpad je pak jeden krok opakovaný rekurzivně, ne pět různých formátů.
Agent se učí jednu věc místo pěti a přechod „tohle je vlastně větší, než jsem
myslel" nestojí přepis.

**Z2 — Hierarchii nese cesta, ne metadata.** Umístění v adresářovém stromu
určuje, čeho se úkol týká. Odkazy v metadatech jsou až druhotná vazba.
*Důvod:* cesta je jednoznačná, nedá se rozejít se skutečností a čte ji každý
nástroj včetně obyčejného `ls`. Duplicitní hierarchie v metadatech se vždy
rozejde s tou skutečnou.

**Z3 — Původní vstup je nedotknutelný.** Text, jak ho člověk dodal, se ukládá
doslova a nikdy se nepřepisuje, ani „na uklizení".
*Důvod:* je to jediná věc, která přežije každou chybu ve zpracování. Když se
formalizace pokazí, je z čeho začít znovu.

**Z4 — Co nejde odvodit, se zjišťuje dotazem — jednou, na začátku.** Agent
posbírá vše, co mu chybí, a zeptá se v jedné dávce, než začne pracovat.
*Důvod:* přerušování v půlce práce stojí člověka pozornost a agenta rozdělanou
práci. Otázka položená před investicí je levná; po ní drahá.

**Z5 — Fakta si agent dohledá sám, rozhodnutí patří člověku.** Na nic, co jde
přečíst ze souborů nebo dohledat, se agent neptá.
*Důvod:* člověk je úzké hrdlo. Šetři ho na to, co za něj nikdo neudělá.

**Z6 — Každé rozhodnutí se zapisuje, i to, na které se nikdo neptal.** Zápis
obsahuje zvažované varianty, zvolenou, zamítnuté a důvody.
*Důvod:* tohle je protiváha k řídkému schvalování. Ptát se málo je únosné jen
tehdy, když je záznam úplný a jde ho kdykoli zpětně projít.

**Z7 — Co se musí stát, nesmí být jen napsané.** Pravidlo v textu je kontext,
ne vynucení. Tvrdé meze vynucuje program.
*Důvod:* modely instrukce **nedodržují spolehlivě** — u paměťových souborů to
dokumentace výslovně říká `[ověřeno]`. Co nesmí projít, musí zamítnout kód.

---

## 3. Vstupní kontrakt: co dodá člověk

### Povinné minimum

**Jedna věc: text, který popisuje, co člověk chce.** Nadiktovaný, napsaný,
neučesaný, bez struktury, v libovolné délce. Uloží se doslova (Z3).

To je celé. Nic dalšího není povinné.

### Co z toho musí vzniknout, než se začne pracovat

Pět položek. Agent je z textu vytěží; co nevytěží, na to se zeptá — **jednou,
v jedné dávce** (Z4).

| # | položka | kdo obvykle dodá | proč je nutná |
|---|---|---|---|
| 1 | **Cíl** — jedna rozkazovací věta, výsledek, ne činnost | člověk | bez toho není co dělat |
| 2 | **Podle čeho se pozná hotovo** — ověřitelná kritéria | člověk nebo návrh agenta ke schválení | bez toho nejde přejmout ani zkontrolovat |
| 3 | **Co do toho nepatří** | agent navrhne, člověk potvrdí | bez toho si sourozenci práci zdvojí a mezi nimi zůstane díra |
| 4 | **Co nesmí být porušeno** — peníze, čas, právo, tón, závazky | člověk | agent to nemá odkud vědět |
| 5 | **Proč to vzniká** | člověk, jednou větou | umožňuje agentovi rozhodnout se správně tam, kde zadání mlčí |

Položka 5 je jediná, která není nutná k vykonání, a přesto se vyplácí nejvíc:
je to to, čím agent nahradí chybějící pokyn, když na něco narazí.

### Jak vypadá dobrý cíl

| slabé | silné | proč |
|---|---|---|
| Zlepšit marketing | Získat 20 poptávek do konce čtvrtletí | výsledek, měřitelný, ohraničený |
| Udělej rešerši trhu | Vyjmenuj 5 konkurentů s cenou a zdrojem | jde poznat hotovo |
| Ať to je hezké | Odpovídá stávající vizuální identitě v `contracts/` | odkaz místo vkusu |

Cíl, který potřebuje spojku „a taky", je ve skutečnosti dva cíle a patří
rozdělit.

### Čeho se člověk nemusí účastnit

Nemusí volit formát, strukturu, pojmenování, hloubku rozpadu ani to, kolik
agentů se nasadí. Vše je odvozené nebo v konfiguraci.

---

## 4. Zpracování agenty

Pět kroků. Každý má vstup, výstup a podmínku, kdy se smí přejít dál.

### 4.1 Příjem

| | |
|---|---|
| vstup | volný text od člověka |
| výstup | neměnný záznam vstupu + prázdný uzel |
| podmínka postupu | vstup je uložen doslova |

Vzniká uzel — adresář se šablonou. Nic se zatím neinterpretuje.

### 4.2 Formalizace

| | |
|---|---|
| vstup | neměnný záznam vstupu, znalostní báze, nadřazený kontext |
| výstup | strukturované zadání uzlu |
| podmínka postupu | vyplněny položky 1–4 ze sekce 3 a člověk potvrdil kritéria |

Agent vytěží, co jde. Co nejde, posbírá a **položí v jedné dávce**. Neptá se na
nic, co si může přečíst (Z5).

Formalizace **nikdy nepřepisuje** existující zadání. Když se opakuje, je to
sloučení, ne přepis. *Důvod:* přegenerování z rodiče je ztráta dat; přesně tak
byly hlášeny chyby ve dvou existujících nástrojích `[z druhé ruky]`.

### 4.3 Rozpad

| | |
|---|---|
| vstup | zadání uzlu |
| výstup | potomci, každý s vlastním zadáním a kritérii, plus zápis rozhodnutí |
| podmínka postupu | platí pravidlo 100 % a rozhodnutí je zapsáno |

**Pravidlo 100 %:** sečtou se potomci do rodiče? Nechybí nic a nepřebývá nic?
Když ne, je špatně rozpad, ne rodič.

*Důvod, proč právě tahle otázka:* je ohraničená a zodpověditelná za dvě minuty,
takže ji jde klást pořád dokola. Otevřené „je to dobrý plán?" člověk po třetím
uzlu přestane dělat poctivě.

**Kdy přestat dělit:** uzel je list, když se jeho splnění vejde do jedné agentní
session a jde ověřit proti kritériím bez dalšího dělení.

**Rozpad je rozhodnutí** a zapisuje se jako rozhodnutí — se zamítnutými
variantami a důvody (Z6). Chyba v rozpadu se násobí do všech potomků, takže
stojí řádově víc než chyba na listu.

### 4.4 Vykonání

| | |
|---|---|
| vstup | zadání listu + doslovné kontrakty |
| výstup | artefakt, záznam v logu, jeden commit |
| podmínka postupu | odevzdáno to, co říká výstupní kontrakt |

Pravidla:

- **Jeden zapisovatel na uzel.** Cizí uzel se needituje.
  *Důvod:* je to jediný mechanismus proti kolizím, na kterém se shodují všechny
  prozkoumané zdroje `[ověřeno pro dokumentaci nástrojů]`. Slučovací mechanika
  neexistuje.
- **Čistý kontext na uzel.** Agent dostane zadání, vrátí shrnutí do 300 slov.
- **Logy jsou jen k přidávání**, jeden soubor na agenta. Přidání nikdy nekoliduje
  tak, jako přepis.
- Když se ukáže, že list potřebuje rozpad, vykonavatel ho **nedělá sám** — vrátí
  návrh nahoru.

### 4.5 Přejímka

| | |
|---|---|
| vstup | kritéria stanovená rodičem + výstup |
| výstup | verdikt po jednotlivých kritériích |
| podmínka ukončení | všechna kritéria `splněno`, nebo eskalace na člověka |

Kontrolor:

- dostane **kritéria a výstup**, ale **ne úvahy vykonavatele**;
- **nemá nástroje na zápis**;
- odpovídá **po jednotlivých kritériích**: `splněno` / `nesplněno` / `nelze
  posoudit`;
- **nikdy nedostane otázku „je to dobré?"**.

*Důvod pro každou z těch mezí:* tentýž model se stejným kontextem a pokynem
„zkontroluj si to" **zhoršuje výstup** `[z druhé ruky]`. Hodnocení kvality bez
pevného kritéria je nestabilní — verdikt se překlápí asi ve třetině případů při
drobné změně otázky `[z druhé ruky]`. Kdyby kontrolor mohl editovat, vznikne
druhý zapisovatel a s ním protichůdná rozhodnutí. Nezávislost je jediné, co
kontrole dává cenu; číst úvahy vykonavatele znamená převzít jeho slepá místa.

`nelze posoudit` je plnohodnotná odpověď. Neověřitelné kritérium je vada zadání
a má se to dozvědět ten, kdo ho psal.

**Jedno kolo revize, pak eskalace na člověka.** Pro druhé automatické kolo není
doklad o přínosu a riziko zacyklení je reálné `[neměřeno]`.

Kde jde kritérium ověřit programem, má program přednost před posouzením modelu.

### 4.6 Kolik agentů

| složitost | obsazení |
|---|---|
| triviální, jedno kritérium | jeden agent dělá vše |
| běžný list | vykonavatel + kontrolor |
| rozpad uzlu s potomky | řídící + kontrolor |
| srovnání variant | řídící + 2–4 průzkumníci + kontrolor |

Vícagentní běh stojí řádově **7–15× tokenů** oproti jednomu agentovi
`[z druhé ruky]`. Nasazuje se tam, kde na výsledku záleží, ne plošně.

---

## 5. Kontrakt kontextu

Nejcitlivější část návrhu. Popisuje, co se dědí dolů, jak, a co se nesmí ztratit.

### Čtyři kanály

| kanál | načítá se | strop | obsah |
|---|---|---|---|
| **pravidla** | celý řetěz předků, vždy | **4 KB na úroveň** | jak se v téhle větvi postupuje |
| **zadání** | až když je potřeba | 1 500 tokenů | cíl, kritéria, hranice |
| **kontrakty** | **doslova, vždy, bez zkracování** | — | co si nikdo nesmí domýšlet |
| **znalostní báze** | až když je potřeba | — | opakovaně použitelné postupy |

Strop 4 KB na úroveň není z rozmaru: nástroje, které řetěz předků slučují, mají
celkový limit kolem 32 KiB a **usekávají tiše** `[ověřeno]`. Při 4 KB se vejde
osm úrovní.

### Povinné prvky každého zadání

**Řetěz cílů.** Jeden řádek na každého předka, od kořene, s důvodem volby.
Znovuukotvení cíle je standardní obrana proti tomu, aby se úkol na šesté úrovni
rozešel se smyslem, kvůli kterému vznikl `[z druhé ruky]`.

**Patička „co jsem zahodil".** Seznam toho, co bylo v nadřazeném materiálu, ale
sem se nedostalo, i s cestou. **Když nic, musí tam stát „nic".**
*Důvod:* chybějící patička se nedá odlišit od patičky, kterou nikdo nenapsal.
Bez toho rozdílu je vynechání neviditelné.

**Hranice rozsahu.** U každé vyloučené věci je uvedeno, kdo ji vlastní.

### Proč jsou ty dva prvky povinné

Doložený případ z cizího nástroje `[ověřeno — issue tracker]`: kompilátor
kontextu měl tři pravidla, každé samo o sobě rozumné — *popisuj účelem, ne
odkazem na zdroj*, *nekopíruj celé dokumenty*, *vejdi se do rozpočtu*. Požadavky
napsané odkazem („podoba viz jiný dokument") narazily na první dvě naráz:
obsah se kopírovat nesměl, odkaz uvádět neměl. **Zmizely.** Agent postavil práci,
aniž kdy viděl specifikaci.

Podstatné je tohle: **výstup vypadal kompletně.** Nic nechybělo, nic nehlásilo
chybu, agent se nezeptal. Přišlo se na to až ručním porovnáním.

Závěr, který z toho plyne a je kontraintuitivní: **obranou není lepší
shrnování.** Lepší shrnování problém posune, neodstraní. Obranou je udělat
vynechání viditelným a mít kanál, který se zkracovat nesmí.

### Co nepřežije zkrácení kontextu

Když agentovi dojde kontextové okno, pravidla z podadresářů **zmizí**, dokud
v tom adresáři zase na něco nesáhne; kořen se načte znovu `[ověřeno]`.
Mechanismus, který dělá hluboké stromy dostupnými, je tedy přesně ten, který
nevydrží.

**Důsledek pro návrh:** co musí platit vždy, patří do kořene nebo do programu,
nikdy do vnořeného souboru.

---

## 6. Datový model

### Uzel

Uzel je **adresář**. Potomci jsou **přímé podadresáře**. Vyhrazené názvy
(kontrakty, rozhodnutí, logy, a cokoli od podtržítka nebo tečky) nejsou potomci.

| soubor | role |
|---|---|
| pravidla větve + katalog potomků | dědí se dolů, strop 4 KB |
| zadání | čte se na vyžádání |
| původní vstup | neměnný |
| postup | jak se v téhle větvi postupuje — *jak*, nikdy *co* |
| kontrakty/ | vkládají se doslova |
| rozhodnutí/ | rozhodovací strom včetně zamítnutých variant |
| logy/ | jeden soubor na agenta, jen přidávání |

### Identifikátory

Stabilní a **nezávislé na pozici ve stromu**. Uzel si identifikátor nechá i po
přesunu; vložení sourozence nepřečísluje nic.
*Důvod:* sekvenční číslování podle pozice znamená, že vložení uzlu přečísluje
sourozence, tím zneplatní každý křížový odkaz a vyrobí obrovský nesmyslný diff.
Nejrozšířenější existující nástroj tohle dodělává zpětně pod tlakem `[ověřeno]`.

### Stav a varianty

- **Pracovní stav** (nezačato / probíhá / blokováno / hotovo) je pole.
- **Živé vs. opuštěné** je **umístění v adresáři** — opuštěná větev se přesune do
  archivu, nesmaže se.
  *Důvod:* „co je živé" je pak výpis adresáře. Přesun adresáře je atomická,
  posouditelná a vratná operace ve verzovacím systému, a opuštěná větev si
  ponechá všechny soubory i úvahy pro případ návratu.

### Formát

Každý soubor je text s hlavičkou v metadatech, kde je **jediné povinné pole:
druh**. Ostatní pole jsou volitelná a konzument nesmí soubor odmítnout kvůli
jejich chybění.

Používá se existující otevřený formát pro znalostní balíky, ne vlastní.
Poskytuje navíc tři rodiny polí, které přesně odpovídají požadavkům výše:

| požadavek | pole |
|---|---|
| co prošlo lidskou kontrolou | *ověřeno* — seznam událostí s aktérem a časem; z něj se odvozuje **neověřeno / potvrzeno strojem / zkontrolováno člověkem** |
| jak jsme k tomu došli | *zdroje* — z čeho uzel vznikl |
| živé vs. opuštěné | *stav* |
| kdo to vyrobil | konvence aktéra rozlišující agenta, člověka a automat |

Odvozený stupeň důvěry je to, co dělá řídké schvalování bezpečným: kdykoli jde
vypsat vše, na co se ještě nepodíval člověk.

---

## 7. Meze, rozpočty a vynucení

| mez | hodnota | původ |
|---|---|---|
| maximální hloubka | 6 | obranný odhad, ne měření |
| maximální počet potomků uzlu | 7 | obranný odhad |
| rozpočet na uzel | peníze a tahy | nastavuje se |

*Proč meze vůbec:* platí dvě protichůdná selhání naráz. Rekurzivní rozpad bez
stropu se hroutí do velkého množství mikroúkolů; agent ponechaný sám sobě naopak
dělí na příliš málo částí `[z druhé ruky]`. Potřeba je tedy strop **i** tlak na
jemnější dělení u kořene.

**Vynucení, ne doporučení.** Uzel smí vzniknout jedinou sankcionovanou cestou —
programem, který meze kontroluje, ověří tvar názvu, odmítne kolizi a přidělí
identifikátor. Obejití té cesty blokuje kontrolní bod. *Důvod:* viz Z7.

**Rozpočet na peníze** se počítá napříč zanořenými agenty — útrata podřízeného
se počítá do stropu nadřízeného `[ověřeno]`. Pro rozpočtování rekurze žádné
publikované schéma neexistuje `[neměřeno]`, takže strop je jediná pojistka.

### Vztah hloubky stromu a hloubky agentů

Zanořování agentů je zastropované na **tři úrovně** a týmy agentů se nezanořují
vůbec `[ověřeno]`. Strom má být libovolně hluboký.

**Proto se ty dvě hloubky oddělují: rekurzi nese souborový systém, ne strom
procesů.** Jedna session zpracuje jeden uzel, zapíše výsledek, skončí; další
uzel bere nová session. Mapování „jeden uzel = jeden zanořený agent" by na šesté
úrovni selhalo.

---

## 8. Proti čemu je to postavené

Osm selhání pozorovaných u existujících systémů a opatření proti nim.

| # | selhání | opatření |
|---|---|---|
| 1 | Zkrácený kontext tiše zahodí odkazovaný požadavek; výstup vypadá kompletně `[ověřeno]` | povinná patička „co jsem zahodil" + kanál bez zkracování |
| 2 | Důvody rozhodnutí zůstanou na úrovni, kde padla; níž se přehlasují `[z druhé ruky]` | sekce „rozhodnutí, ke kterým se nevracíš" v každém zadání |
| 3 | Přegenerování z rodiče přepíše ruční úpravy `[z druhé ruky]` | přegenerování je vždy sloučení, nikdy přepis |
| 4 | Sekvenční čísla podle pozice znemožní přesun uzlu `[ověřeno]` | identifikátory nezávislé na pozici |
| 5 | Souběžná editace jednoho souboru dvěma agenty; slučovací mechanika neexistuje `[ověřeno]` | jeden zapisovatel na uzel, logy jen k přidávání |
| 6 | Kontrolor bez nezávislého signálu přikyvuje nebo zhoršuje `[z druhé ruky]` | kontrolor bez práva zápisu, proti cizím kritériím, bez úvah vykonavatele |
| 7 | Ceremoniál se zamění za přísnost; přibývají artefakty, ne myšlení | dva doložené případy autorů, kteří vlastní strukturu **zrušili** `[z druhé ruky]` — proto minimální počet souborů |
| 8 | Udržování textové kopie stavu, který už zná verzovací systém, se rozejde se skutečností `[z druhé ruky]` | neukládá se nic, co jde přečíst ze souborů nebo z historie |

---

## 9. Otevřená rizika

Poctivě: tohle nikdo neověřil.

| riziko | závažnost | jak ověřit |
|---|---|---|
| **Funguje řetěz zděděných pravidel v hloubce 5–6?** Premisa „kontext teče dolů" na tom stojí. `[neměřeno — nula zdrojů]` | **kritická** | spustit sezení přímo v uzlu hloubky 6 a zaznamenat, které soubory se načetly. Hodina práce. Nepřímé důkazy naznačují, že problém není hloubka, ale nasčítané tokeny a počet pravidel |
| Cena rekurzivního větvení agentů. Násobek 7–15× je měřený pro **plochou** orchestraci `[neměřeno pro rekurzi]` | vysoká | zapnout peněžní strop a měřit skutečnou útratu na uzel |
| Stíhá člověk schvalovat, když se strom rozšíří `[neměřeno]` | střední | sledovat, kolik uzlů zůstává ve stavu „neověřeno" |
| Stabilita zvoleného formátu — dva měsíce starý, jedna rozbíjející změna už proběhla, jeden sponzor | nízká | odchod stojí jedno pole; proto ta sázka dává smysl |
| **Rekurzivní rozpad do libovolné hloubky neprovozuje žádný existující nástroj.** Všechny mají pevnou hloubku. `[ověřeno]` | vysoká | není od koho opsat schéma ani se poučit z cizích chyb. Zároveň to není důkaz, že je rekurze špatně — jen že ji nikdo nepostavil |

---

## 10. Kritéria přejímky systému

Podle čeho se pozná, že tenhle návrh funguje.

| # | kritérium | jak se ověří |
|---|---|---|
| P-1 | Člověk zadá volným textem a nemusí volit formát ani strukturu | zadat tři úkoly různé obecnosti, změřit, co musel člověk dodat navíc |
| P-2 | Týž postup zvládne cíl obecný i elementární | zadat „vydělej peníze" i „přepiš odstavec" a projít oba |
| P-3 | Otázky přijdou v jedné dávce před prací, ne průběžně | spočítat přerušení na uzel |
| P-4 | U každého uzlu jde zjistit, proč vznikl a co bylo zamítnuto | namátkou otevřít uzel v hloubce 4 |
| P-5 | Jde vypsat vše, co ještě nezkontroloval člověk | jeden dotaz nad polem *ověřeno* |
| P-6 | Kontrolor odmítne výstup, který nesplňuje kritérium | podstrčit záměrně vadný výstup |
| P-7 | Meze nejdou obejít | pokusit se založit uzel mimo sankcionovanou cestu |
| P-8 | Opuštěná větev je dohledatelná i s důvodem | archivovat větev a najít ji |
| P-9 | List v hloubce 6 zná cíl kořene | otevřít zadání listu a hledat řetěz cílů |
| P-10 | Vynechaný podklad je vidět | zkontrolovat patičku „co jsem zahodil" |

**P-9 je zároveň to kritické riziko ze sekce 9.** Doporučuju ho ověřit jako
první, dřív než na návrhu bude stát velký strom: když propadne, předělá se
rovina *pravidel*, ne celý systém — ale je lepší to vědět po hodině než po
třech měsících.

---

## Příloha A: týž postup na dvou úrovních obecnosti

Ukázka, že mezi obecným a konkrétním není šev.

### A.1 Velmi obecné zadání

**Vstup od člověka**, doslova: *„Chci vydělávat víc a nechci u toho trávit
víkendy."*

**Otázky agenta — jedna dávka:**
1. Kolik víc a do kdy? *(bez toho nejde poznat hotovo)*
2. Co je „nechci trávit víkendy" v hodinách týdně? *(omezení)*
3. Co je vyloučené — druhy podnikání, do kterých nechceš? *(hranice)*
4. Co už jsi zkusil a nefungovalo? *(ušetří slepé větve)*

**Cíl po formalizaci:** Zvýšit měsíční příjem o 40 000 Kč do 12 měsíců při
zátěži do 10 hodin týdně.

**Rozpad — první úroveň:** zvýšit sazbu u stávajících · nový zdroj příjmu ·
snížit časovou náročnost stávajícího.

**Zápis rozhodnutí:** zamítnuto *„získat víc klientů"* — zvyšuje čas, což je
v přímém rozporu s omezením. Vrátit se k tomu, kdyby se podařilo delegovat.

### A.2 Zcela konkrétní zadání

**Vstup od člověka:** *„Ta úvodní věta na webu je slabá, přepiš ji."*

**Otázky agenta — jedna dávka:**
1. Podle čeho poznám, že je nová lepší? *(kritérium)*
2. Je závazný tón nebo terminologie? *(kontrakt)*

**Cíl:** Přepsat úvodní větu tak, aby pojmenovala, komu je služba určena a co
řeší.

**Kritéria:** obsahuje adresáta i řešený problém · do 15 slov · odpovídá tónu
v závazném dokumentu.

**Rozpad:** žádný — vejde se do jedné session a jde ověřit. Je to list.

**Kontrola:** kritérium 2 ověří program (počet slov), kritéria 1 a 3 kontrolor.

### Co je na obou stejné

Týž tvar zadání, týž postup, táž pravidla. Liší se jen hloubka rozpadu a počet
nasazených agentů. **To je ten požadavek na bezešvost.**

---

*Podklady, ze kterých tenhle dokument vychází, jsou v adresáři `research/`
téhož repozitáře — dva průzkumy existujících systémů s odkazy na primární
zdroje a s vyznačením, co bylo ověřeno a co je z druhé ruky.*
