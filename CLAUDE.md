# Repozitář

Dva nezávislé celky. Než začneš, zjisti, ve kterém jsi.

## `goaltree/` — strom cílů

Rámec pro řízení projektů agenty. Rozpracované, pokračuje se v něm.

- **Navazuješ-li na dřívější práci, přečti si nejdřív `HANDOFF.md`.**
  Jsou tam hotová rozhodnutí i důvody — nevracej se k nim.
- Pravidla stromu: `goaltree/AGENTS.md`. Vše laditelné: `goaltree/POLICY.md`.
- Uzel zakládej **výhradně** přes `bash goaltree/bin/new-node.sh`.
  Ruční `mkdir` blokuje hook, protože obchází stropy a registr ID.

## `plugin.video.webshare.cz/`, `repository.webshare.cz/` — Kodi addon

Samostatný projekt, se stromem cílů nesouvisí.

## Platí všude

- Strom může ležet na síťovém SMB sdílení. Proto: **jen malá písmena a ASCII**
  v názvech souborů a adresářů, **žádné symlinky**, konce řádků LF.
- Skripty spouštěj přes `bash <cesta>` — bit spustitelnosti se na sdílení
  obvykle nezachová.
