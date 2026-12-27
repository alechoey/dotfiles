# nodenv has already selected the real executable and its Node version.
# Keep its PATH setup and pass that executable to the local policy.
if [[ "$NODENV_COMMAND" == pnpm && "${MAC_DEV_BUDGET:-on}" != off && -x "$HOME/.config/mac-dev-budget/budget.py" ]]; then
  set -- "$1" "$NODENV_COMMAND_PATH" "${@:2}"
  NODENV_COMMAND_PATH="$HOME/.config/mac-dev-budget/budget.py"
fi
