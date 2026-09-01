---
type: Playbook
title: Jak rozpadat uzel
description: Jak dělit uzel na děti, kdy přestat a čemu se vyhnout.
status: stable
tags: [rozpad, strom]
---

# Jak rozpadat uzel

## Pravidlo 100 %

Jediná otázka, kterou při kontrole rozpadu klademe:

> **Sečtou se děti do rodiče? Nechybí nic a nepřebývá nic?**

Tím se z neomezeného „je ten plán dobrý?" stane ohraničená kontrola na dvě
minuty, kterou jde dělat pořád dokola. Když děti rodiče nepokrývají, je špatně
rozpad — ne rodič.

## Kdy přestat

Uzel je **list**, když se jeho splnění vejde do jedné agentní session
a jde ověřit proti napsaným kritériím bez dalšího dělení.

Test: dokážeš cíl napsat **jednou rozkazovací větou** bez „a taky"?
Když ne, ještě to není list.

## Dvě protichůdná selhání naráz

Obojí je doložené a hlídat se musí obojí:

- **Rekurze bez stropu se rozpadne do milionu mikroúkolů.** Proto jsou
  v `POLICY.md` tvrdé meze a vynucuje je `bin/new-node.sh`.
- **Agent ponechaný sám sobě dělí na příliš málo částí.** Proto u kořene
  tlač na jemnější dělení, i když ti první návrh přijde rozumný.

## Co musí u rozpadu vzniknout

1. Každé dítě má **vlastní ověřitelná** akceptační kritéria.
2. Každé dítě má vyplněnou sekci **„Co NENÍ moje práce"** a u každé vyloučené
   věci je napsáno, který sourozenec ji vlastní. Bez toho si dva sourozenci
   práci zdvojí a mezi nimi zůstane díra, kterou nikdo neuvidí.
3. V `decisions/` rodiče je zápis rozhodnutí **včetně zamítnutých variant
   a důvodu.** Povinně, i když se agent na nic neptal.

## Čeho se vyvarovat

- **Nepřepisuj rodičovské zadání při rozpadu.** Přegenerování je ztráta dat —
  vždy slučuj.
- **Nezaváděj mezivrstvu, která nic neznamená** jen proto, aby to vypadalo
  uspořádaně. Každá úroveň stojí kontext u všech potomků.
- **Nedělej rozpad, když jsi vykonavatel.** Vrať návrh nahoru.
