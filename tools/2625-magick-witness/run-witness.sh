#!/usr/bin/env bash
# Témoin d'image avant/après pour la montée de Magick.NET (15.0.0 -> 15.1.2), sur la chaîne
# RÉELLE de rendu (TargetDensity = 0 : pas de Resample) et sur les six géométries déclarées
# dans WebBasedGeneratorConfig.cs.
#
# Usage : bash tools/2625-magick-witness/run-witness.sh [dossier-de-travail]
#   dossier-de-travail : défaut .tmp/2625-witness (relatif à la racine du dépôt)
#
# Ce que fait le script :
#   1. construit le témoin contre la version de Magick.NET portée par la branche (15.1.2) ;
#   2. rejoue la chaîne de rendu sur 92 entrées réelles (84 PNG du deck imprimé + 8 fonds JPG)
#      pour les six géométries, en écrivant les images à 70x120 ;
#   3. bascule TEMPORAIREMENT la version de Magick.NET du csproj de l'AssetConverter vers
#      15.0.0 (sauvegarde cp, restauration cp — jamais `git checkout --`), reconstruit, rejoue ;
#   4. restaure le csproj, reconstruit, puis compare les deux séries d'images pixel par pixel.
#
# Les images écrites portent un horodatage (`tIME`, `date:timestamp`) : deux exécutions de la
# MÊME version donnent donc des fichiers différents, alors que les pixels sont identiques.
# Seule la comparaison pixel à pixel est une preuve — voir
# docs/quality/2625-magick-net-15-1-2-temoin-2026-12-24.md, §4.
#
# Prérequis : .NET 9 SDK, Windows (le projet cible net9.0-windows).
set -u

HERE="$(dirname "$0")"
REPO="$(dirname "$(dirname "$HERE")")"
REPO_W="$(cygpath -m "$REPO")"
WORK="${1:-$REPO/.tmp/2625-witness}"
PROJ="$(cygpath -m "$HERE/MagickWitness.csproj")"
CSPROJ="$REPO_W/Generation/Converters/Argumentum.AssetConverter/Argumentum.AssetConverter.csproj"
BAK="$CSPROJ.2625-witness.bak"
GEOMS="70x120 63.5x88.9 66x66 69x69 50x50 72x72"

mkdir -p "$WORK"
restore () {
  if [ -f "$BAK" ]; then cp "$BAK" "$CSPROJ"; rm -f "$BAK"; fi
}
trap restore EXIT

# liste des entrees : 84 PNG du deck imprime de reference + 8 fonds JPG
: > "$WORK/inputs.txt"
for f in "$REPO"/Cards/Fallacies/Archive/v1/Deck1/*.png \
         "$REPO"/Cards/Fallacies/Assets/Fallacy-back/*.jpg \
         "$REPO"/Cards/Scenarii/Assets/Scenario-back/*.jpg; do
  cygpath -m "$f" >> "$WORK/inputs.txt"
done
echo "entrees : $(wc -l < "$WORK/inputs.txt")"

mutate () {
  python -X utf8 -I -c "
import io, sys
p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
old = 'Magick.NET-Q16-AnyCPU\" Version=\"' + sys.argv[2] + '\"'
new = 'Magick.NET-Q16-AnyCPU\" Version=\"' + sys.argv[3] + '\"'
assert s.count(old) == 1, ('occurrences de ' + old + ' : ' + str(s.count(old)))
io.open(p, 'w', encoding='utf-8', newline='').write(s.replace(old, new))
print('csproj ' + sys.argv[2] + ' -> ' + sys.argv[3])
" "$1" "$2" "$3"
}

run () { # $1 = etiquette (1512|1500), $2 = geometrie, $3 = dossier de sortie ou "-"
  local out
  if [ "$3" = "-" ]; then out=""; else out="--out $3"; fi
  dotnet run --project "$PROJ" -c Release --no-build -- \
    --manifest "$WORK/real-$1-$2.txt" --inputs "$WORK/inputs.txt" \
    --no-resample --geometry "$2" $out > "$WORK/run-$1-$2.log" 2>&1
  echo "run-$1-$2-exit=$?"
}

echo "=== passe A (version de la branche) ==="
dotnet build "$PROJ" -c Release -v m > "$WORK/build-A.log" 2>&1; echo "build-A-exit=$?"
for g in $GEOMS; do run 1512 "$g" "-"; done
run 1512 70x120 "$WORK/out-1512"

echo "=== passe B (Magick.NET 15.0.0) ==="
cp "$CSPROJ" "$BAK"; echo "backup-exit=$?"
mutate "$CSPROJ" 15.1.2 15.0.0; echo "mutate-exit=$?"
dotnet build "$PROJ" -c Release -v m > "$WORK/build-B.log" 2>&1; echo "build-B-exit=$?"
for g in $GEOMS; do run 1500 "$g" "-"; done
run 1500 70x120 "$WORK/out-1500"
restore; echo "restore-exit=$?"

echo "=== retour a la version de la branche ==="
dotnet build "$PROJ" -c Release -v m > "$WORK/build-A2.log" 2>&1; echo "build-A2-exit=$?"

echo "=== comparaison pixel a pixel ==="
dotnet run --project "$PROJ" -c Release --no-build -- \
  --compare "$WORK/out-1500" "$WORK/out-1512" > "$WORK/compare.log" 2>&1; echo "compare-exit=$?"

echo "=== csproj apres restauration (attendu : vide) ==="
git -C "$REPO" diff --stat -- "Generation/Converters/Argumentum.AssetConverter/Argumentum.AssetConverter.csproj"
echo "git-diff-exit=$?"
cat "$WORK/compare.log"
echo "DONE — rapports dans $WORK"
