#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUNDLE_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_DIR="${BUNDLE_DIR}/skills"
TARGET_CODEX_HOME="${CODEX_HOME:-${HOME}/.codex}"
TARGET_SKILLS_DIR="${TARGET_CODEX_HOME}/skills"

if [[ ! -d "${SOURCE_DIR}" ]]; then
  echo "Missing skills directory: ${SOURCE_DIR}" >&2
  exit 1
fi

skills=()
if [[ $# -eq 0 ]]; then
  for skill_dir in "${SOURCE_DIR}"/*; do
    [[ -d "$skill_dir" ]] || continue
    skills+=("$(basename "$skill_dir")")
  done
elif [[ $# -eq 1 && ( "$1" == "--qa-v5.1" || "$1" == "--qa-v6" ) ]]; then
  while IFS= read -r name; do
    [[ -n "$name" ]] && skills+=("$name")
  done < "${BUNDLE_DIR}/${1#--}.txt"
else
  echo "Usage: bash codex-skills/scripts/install.sh [--qa-v5.1|--qa-v6]" >&2
  exit 2
fi

# Check all sources before replacing any installation.
for name in "${skills[@]}"; do
  if [[ ! "$name" =~ ^[a-z0-9][a-z0-9-]*$ || ! -f "$SOURCE_DIR/$name/SKILL.md" ]]; then
    echo "Invalid skill directory: $name" >&2
    exit 1
  fi
done
mkdir -p "$TARGET_SKILLS_DIR"
if [[ "$SOURCE_DIR" -ef "$TARGET_SKILLS_DIR" ]]; then
  echo "Choose a CODEX_HOME outside the source bundle." >&2
  exit 1
fi
for name in "${skills[@]}"; do
  rm -rf "${TARGET_SKILLS_DIR:?}/${name}"
  cp -RP "$SOURCE_DIR/$name" "$TARGET_SKILLS_DIR/"
done
echo "Installed ${#skills[@]} Codex skills into ${TARGET_SKILLS_DIR}"
