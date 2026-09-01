#!/usr/bin/env bash
# PreToolUse(Bash): brání založení uzlu mimo bin/new-node.sh.
#
# Skript new-node.sh je jediné místo, kde se vynucují stropy z POLICY.md
# (hloubka, počet dětí, tvar názvu, kolize velikosti písmen, přidělení ID).
# Ruční mkdir nebo kopie šablony ty stropy obejde a rozbije registr —
# proto se tady blokuje. Exit 2 = zamítnout a vrátit agentovi tenhle text.

payload="$(cat)"
cmd="$(printf '%s' "$payload" | python3 -c 'import json,sys
try: print(json.load(sys.stdin).get("tool_input",{}).get("command",""))
except Exception: print("")' 2>/dev/null)"

# volání sankcionovaného skriptu je vždy v pořádku
case "$cmd" in *new-node.sh*) exit 0 ;; esac

blocked=""
case "$cmd" in
  *mkdir*goaltree/projects/*)      blocked="ruční mkdir v goaltree/projects/" ;;
  *cp*goaltree/_template*)         blocked="ruční kopie šablony uzlu" ;;
esac

[ -z "$blocked" ] && exit 0

cat >&2 <<MSG
Zablokováno: $blocked

Uzel zakládej výhradně přes:
    bash goaltree/bin/new-node.sh <rodič> <nazev-uzlu> ["popis"]

Skript vynucuje stropy z POLICY.md (hloubka, počet dětí, tvar názvu),
hlídá kolize velikosti písmen a přiděluje stabilní ID do registru.
Ruční založení tohle všechno obejde a uzel zůstane mimo evidenci.

Potřebuješ-li obyčejný adresář, který NENÍ uzel (data, přílohy),
pojmenuj ho s podtržítkem na začátku — vyhrazené názvy se za děti nepovažují.
MSG
exit 2
