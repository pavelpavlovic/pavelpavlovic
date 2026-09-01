---
type: Playbook
title: Jak psát akceptační kritéria
description: Aby šlo hotovo ověřit, ne odhadnout.
status: stable
tags: [kritéria, kontrola]
---

# Jak psát akceptační kritéria

Kritéria píše **rodič dítěti**, ne dítě sobě. Kontrolor pak kontroluje proti
nim — ne proti tomu, jak si to vykonavatel převyprávěl.

## Test ověřitelnosti

Kritérium je dobré, když na něj jde odpovědět **splněno / nesplněno**
bez diskuse o vkusu. Když k odpovědi potřebuješ názor, není to kritérium.

| špatně | dobře |
|---|---|
| Text je dobrý | Text obsahuje cenu, termín a jméno kontaktu |
| Rychlé načtení | Odpověď do 300 ms na deseti po sobě jdoucích dotazech |
| Pokrývá trh | Vyjmenováno aspoň 5 konkurentů s cenou a zdrojem |

## Skript má přednost před modelem

Kdykoli jde kritérium ověřit skriptem, **napiš ten skript.** Je spolehlivější
než posouzení modelem a příště poběží zadarmo. Posuzování kvality bez pevného
kritéria je nestabilní — verdikt se překlápí i při drobné změně otázky.

## Tři verdikty, ne dva

Kontrolor smí odpovědět i **`nelze posoudit`** a je to plnohodnotná odpověď.
Neověřitelné kritérium je vada zadání, ne selhání kontrolora — a má se to
dozvědět ten, kdo ho psal. Hádání je horší než přiznaná nejistota.

## Kolik jich

Tolik, aby dohromady znamenala „hotovo", a ani jedno navíc. Kritérium,
které by nikoho nezastavilo, jen zdržuje.
