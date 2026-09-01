#!/usr/bin/env bash
# Zakládá uzel stromu ze šablony. JEDINÝ sankcionovaný způsob, jak uzel vznikne —
# protože je to zároveň místo, kde se vynucují stropy z POLICY.md.
#
#   bin/new-node.sh <rodič> <nazev-uzlu> ["popis jednou větou"]
#
#   <rodič>  cesta k adresáři rodiče, nebo "projects" pro nový kořen projektu
#
# Aktéra vezme z $GOALTREE_ACTOR, jinak z uživatele (viz konvence aktéra v OKF).

set -euo pipefail

MAX_DEPTH=6        # POLICY.md
MAX_CHILDREN=7     # POLICY.md

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"   # goaltree/
registry="$here/_registry.ndjson"
template="$here/_template"

die() { printf 'chyba: %s\n' "$1" >&2; exit 1; }

[ $# -ge 2 ] || die "použití: new-node.sh <rodič> <nazev-uzlu> [\"popis\"]"
parent_arg="$1"; name="$2"; desc="${3:-}"

# --- název: jen malá písmena, číslice a pomlčky (aby strom přežil přenos na
# --- síťové úložiště, které nerozlišuje velikost písmen)
[[ "$name" =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?$ ]] \
  || die "název '$name' není povolený — jen malá písmena, číslice a pomlčky"

case "$parent_arg" in
  projects|projects/) parent="$here/projects" ;;
  *)                  parent="$(cd "$parent_arg" 2>/dev/null && pwd)" \
                        || die "rodič '$parent_arg' neexistuje" ;;
esac

# --- hloubka se počítá od kořene projektu; goaltree/projects/<projekt> je 0
rel="${parent#"$here/projects"}"; rel="${rel#/}"
if [ -z "$rel" ]; then parent_depth=-1; else
  parent_depth=$(printf '%s' "$rel" | awk -F/ '{print NF-1}')
fi
depth=$(( parent_depth + 1 ))
[ "$depth" -le "$MAX_DEPTH" ] \
  || die "hloubka $depth překračuje strop $MAX_DEPTH (POLICY.md).
       Buď je rozpad příliš jemný, nebo strom potřebuje přerovnat.
       Vědomá výjimka = zvednout strop v POLICY.md, ne obejít skript."

# --- počet sourozenců: dítě = podadresář, který není vyhrazený
children=0
if [ -d "$parent" ]; then
  for d in "$parent"/*/; do
    [ -d "$d" ] || continue
    b="$(basename "$d")"
    case "$b" in contracts|decisions|log|wiki|bin|_*|.*) continue ;; esac
    children=$(( children + 1 ))
  done
fi
[ "$children" -lt "$MAX_CHILDREN" ] \
  || die "uzel už má $children dětí, strop je $MAX_CHILDREN (POLICY.md).
       Víc dětí obvykle znamená, že chybí mezivrstva — zgrupuj je."

# --- kolize názvu bez ohledu na velikost písmen
if [ -d "$parent" ]; then
  for d in "$parent"/*/; do
    [ -d "$d" ] || continue
    if [ "$(printf '%s' "$(basename "$d")" | tr 'A-Z' 'a-z')" = "$name" ]; then
      die "v '$parent' už existuje '$(basename "$d")' — lišilo by se jen velikostí písmen"
    fi
  done
fi

# --- stabilní ID, nezávislé na pozici ve stromu: uzel si ho nechá i po přesunu
touch "$registry"
alphabet=23456789abcdefghjkmnpqrstuvwxyz     # bez znaků, co se pletou (0/o, 1/l/i)
for _ in $(seq 1 100); do
  id="n-$(LC_ALL=C head -c 256 /dev/urandom | LC_ALL=C tr -dc "$alphabet" | LC_ALL=C cut -c1-4)"
  grep -q "\"id\":\"$id\"" "$registry" || break
  id=""
done
[ -n "$id" ] || die "nepodařilo se vygenerovat volné ID"

parent_id="null"
if [ -f "$parent/brief.md" ]; then
  parent_id="$(awk -F': *' '/^id: /{print $2; exit}' "$parent/brief.md")"
fi

actor="${GOALTREE_ACTOR:-human:$(id -un)}"
now="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
sha="$(git -C "$here" rev-parse --short HEAD 2>/dev/null || echo unknown)"

dest="$parent/$name"
[ -e "$dest" ] && die "'$dest' už existuje"
cp -r "$template" "$dest"

# --- doplní jen strojová pole; ta, která má vyplnit člověk nebo agent, nechá být
for f in "$dest/brief.md" "$dest/raw-input.md" "$dest/process.md"; do
  [ -f "$f" ] || continue
  sed -i \
    -e "s|<ID>|$id|g" -e "s|<PARENT_ID>|$parent_id|g" -e "s|<DEPTH>|$depth|g" \
    -e "s|<AKTÉR>|$actor|g" -e "s|<ISO8601>|$now|g" -e "s|<GIT_SHA>|$sha|g" "$f"
done
sed -i "s|<název uzlu>|$name|g" "$dest/brief.md" "$dest/AGENTS.md"
[ -n "$desc" ] && sed -i "s|<jedna věta, co tenhle uzel má dosáhnout>|$desc|" "$dest/brief.md"
true

if [ "$parent_id" = "null" ]; then parent_json="null"; else parent_json="\"$parent_id\""; fi
printf '{"id":"%s","path":"%s","parent":%s,"depth":%d,"created":"%s","by":"%s"}\n' \
  "$id" "${dest#"$here/"}" "$parent_json" "$depth" "$now" "$actor" >> "$registry"

cat <<MSG
založeno: $dest
      id: $id   hloubka: $depth   rodič: $parent_id

další krok:
  1) vlož původní zadání doslova do $dest/raw-input.md
  2) vyplň brief.md — hlavně sekce 2 (cíl), 3 (kritéria) a 4 (co není moje práce)
  3) zapiš do decisions/, proč tenhle uzel vznikl a co jsi zamítl
  4) přidej řádek do katalogu v $parent/AGENTS.md
MSG
