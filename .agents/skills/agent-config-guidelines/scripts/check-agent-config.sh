#!/usr/bin/env bash
# Mechanical checks for AI agent instruction files. Usage: check-agent-config.sh [repo-root]
# Exit code: 0 = no errors (warnings allowed), 1 = errors found.

set -u
root="${1:-.}"
cd "$root" || { echo "error: cannot cd to $root" >&2; exit 2; }

max_lines=200
errors=0
warnings=0

err() { echo "ERROR: $*"; errors=$((errors + 1)); }
warn() { echo "WARN:  $*"; warnings=$((warnings + 1)); }
ok() { echo "OK:    $*"; }

files=()
while IFS= read -r f; do files+=("$f"); done < <(
  find . \( -name node_modules -o -name .git -o -name vendor -o -name .worktrees \) -prune -o -type f \
    \( -name AGENTS.md -o -name CLAUDE.md -o -name CLAUDE.local.md -o -name GEMINI.md \
       -o -path '*/.claude/rules/*.md' -o -path '*/.cursor/rules/*' -o -name copilot-instructions.md \) \
    -print | sed 's|^\./||' | sort
)

if [ ${#files[@]} -eq 0 ]; then
  echo "No agent instruction files found under $(pwd)"
  exit 0
fi

echo "Checking ${#files[@]} file(s) under $(pwd)"
echo

in_git=false
git rev-parse --is-inside-work-tree >/dev/null 2>&1 && in_git=true

for f in "${files[@]}"; do
  lines=$(wc -l <"$f" | tr -d ' ')
  if [ "$lines" -ge "$max_lines" ]; then
    err "$f has $lines lines (target < $max_lines)"
  else
    ok "$f has $lines lines"
  fi

  hits=$(grep -nE '\b(IMPORTANT|CRITICAL|MUST|NEVER|ALWAYS)\b|!!' "$f" | head -5)
  if [ -n "$hits" ]; then
    warn "$f uses emphasis words; consider shortening or enforcing with permissions/hooks instead:"
    echo "$hits" | sed 's/^/         /'
  fi

  secrets=$(grep -nEi '(api[_-]?key|secret|token|password|passwd)[[:space:]]*[:=][[:space:]]*["'"'"']?[A-Za-z0-9_/+.-]{12,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY' "$f" | head -5)
  if [ -n "$secrets" ]; then
    err "$f may contain secrets:"
    echo "$secrets" | sed 's/^/         /'
  fi

  if grep -qE '^[[:space:]]*[├└│]' "$f"; then
    warn "$f contains a directory tree; the AI can read structure from the code"
  fi

  case "$f" in
    CLAUDE.local.md | */CLAUDE.local.md)
      if $in_git && git ls-files --error-unmatch "$f" >/dev/null 2>&1; then
        err "$f is tracked by Git; personal settings should stay out of the repo"
      fi
      ;;
  esac
done

echo
for agents in $(printf '%s\n' "${files[@]}" | grep -E '(^|/)AGENTS\.md$'); do
  dir=$(dirname "$agents")
  for tool_file in "$dir/CLAUDE.md" "$dir/.claude/CLAUDE.md" "$dir/GEMINI.md"; do
    tool_file="${tool_file#./}"
    [ -f "$tool_file" ] || continue
    [ -L "$tool_file" ] && { ok "$tool_file is a symlink (to $(readlink "$tool_file"))"; continue; }
    if grep -qE '^[[:space:]]*@(\./)?(\.\./)?AGENTS\.md' "$tool_file"; then
      ok "$tool_file imports AGENTS.md"
    else
      case "$tool_file" in
        *GEMINI.md) warn "$tool_file does not import @AGENTS.md (fine if settings.json context.fileName includes AGENTS.md)" ;;
        *) err "$tool_file exists next to $agents but does not import @AGENTS.md" ;;
      esac
    fi
    dups=$(grep -vxE '[[:space:]]*|[[:space:]]*#.*|[[:space:]]*[-*][[:space:]]*|[[:space:]]*```.*' "$tool_file" |
      awk 'length($0) >= 25' | grep -Fxf - "$agents" | head -5)
    if [ -n "$dups" ]; then
      err "$tool_file repeats lines from $agents (keep one source of truth):"
      echo "$dups" | sed 's/^/         /'
    fi
  done
done

for claude in $(printf '%s\n' "${files[@]}" | grep -E '(^|/)CLAUDE\.md$'); do
  dir=$(dirname "$claude")
  case "$dir" in
    .claude) dir=. ;;
    */.claude) dir="${dir%/.claude}" ;;
  esac
  if [ ! -f "$dir/AGENTS.md" ]; then
    warn "$claude has no AGENTS.md beside it; if other agents use this repo, move shared rules to AGENTS.md"
  fi
done

echo
echo "Done: $errors error(s), $warnings warning(s). Commands, concreteness, and enforcement need a manual check."
[ "$errors" -eq 0 ]
