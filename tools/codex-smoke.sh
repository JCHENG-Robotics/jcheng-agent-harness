set -eu
bin=$(find "$(dirname "$(readlink -f "$(command -v codex)")")/../node_modules" -type f -name codex |head -1)
test -x "$bin"
for wd in /repo /repo/src; do
  for prompt in '$jah-task' 'JCHENG engineering task'; do
    bwrap --unshare-all --clearenv --tmpfs /safe --setenv HOME /safe --setenv CODEX_HOME /safe --setenv PATH /usr/bin --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 --proc /proc --dev /dev --tmpfs /tmp --ro-bind "$bin" /codex --ro-bind "$PWD" /repo --chdir "$wd" -- /codex debug prompt-input "$prompt" | python3 -c 'import json,sys; a=json.load(sys.stdin); s=json.dumps(a); print(s[s.index("jah-task/SKILL.md")-110:s.index("jah-task/SKILL.md")+55]); print(sys.argv[1:],len(s),"instructions", "New skills require" in s,"description_in_prompt","Route a JCHENG engineering task" in s,"skill path","jah-task/SKILL.md" in s); assert "New skills require" in s and "jah-task/SKILL.md" in s' "$wd" "$prompt"
  done
done
codex --version
