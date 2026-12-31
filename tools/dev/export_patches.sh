#!/bin/sh
# export_patches.sh TIP OUT WORKTREE: every change to ps3recomp since e85647a3 as patches in one line, also when TIP has merges in it:
# a merge becomes one patch that names its parts. Then git am --keep-cr in WORKTREE (made if missing, reset if there) has to give the
# same files as TIP. Run it inside the toolkit; OUT and WORKTREE are absolute paths.
B=e85647a3; TIP=${1:?which commit}; OUT=${2:?folder for the patches}; T=${3:?a worktree that may be reset}
prev=$(git rev-parse $B)
export GIT_AUTHOR_NAME="$(git log -1 --format=%an "$TIP")" GIT_AUTHOR_EMAIL="$(git log -1 --format=%ae "$TIP")"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
for c in $(git rev-list --first-parent --reverse "$B..$TIP"); do
  t=$(git rev-parse "$c^{tree}"); [ "$t" = "$(git rev-parse "$prev^{tree}")" ] && continue
  export GIT_AUTHOR_DATE="$(git log -1 --format=%aI $c)" GIT_COMMITTER_DATE="$(git log -1 --format=%cI $c)"
  m=$(git log -1 --format=%B $c)
  if git rev-parse -q --verify "$c^2" >/dev/null; then
    n=$(git rev-list --no-merges --count "$c^1..$c"); m=$(git log --no-merges -1 --format=%B "$c^1..$c")
    [ "$n" = 1 ] || m="$n changes together, from: $(git log --no-merges --format=%s "$c^1..$c" | tail -1)

$(git log --no-merges --reverse --format='- %s' "$c^1..$c")

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
  fi
  prev=$(printf '%s\n' "$m" | git commit-tree "$t" -p "$prev") || exit 1
done
mkdir -p "$OUT" || exit 1
rm -f "${OUT:?}"/[0-9][0-9][0-9][0-9]-*.patch
git format-patch -q "$B..$prev" -o "$OUT" || exit 1
[ -e "$T" ] || git worktree add -q --detach "$T" $B
cd "$T" && git reset -q --hard $B && git am -q --keep-cr "$OUT"/*.patch 2>&1 | grep -i "failed\|error:"
[ "$(git rev-parse 'HEAD^{tree}')" = "$(git rev-parse "$TIP^{tree}")" ] || { echo "the patches do NOT give the toolkit at $TIP"; exit 1; }
echo "$(ls "$OUT"/*.patch | wc -l) patches, they give the same toolkit as $TIP"
