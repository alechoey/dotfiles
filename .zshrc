# If you come from bash you might have to change your $PATH.
export PATH=/opt/homebrew/bin:$PATH

# Add MacVim (mvim)
export PATH=/Applications/MacVim.app/Contents/bin:$PATH
# Add Visual Studio Code (code)
export PATH="$PATH:/Applications/Visual Studio Code.app/Contents/Resources/app/bin"
# Add Docker Desktop for Mac (docker)
export PATH=$PATH:/Applications/Docker.app/Contents/Resources/bin

# Add go binaries to path
export GOPATH=$HOME/golang
export PATH=$PATH:$GOPATH/bin

export CARGOPATH=$HOME/.cargo
export PATH=$PATH:$CARGOPATH/bin

# Path to your oh-my-zsh installation.
export ZSH=/Users/alechoey/.oh-my-zsh

# Set name of the theme to load. Optionally, if you set this to "random"
# it'll load a random theme each time that oh-my-zsh is loaded.
# See https://github.com/robbyrussell/oh-my-zsh/wiki/Themes
ZSH_THEME="powerlevel9k/powerlevel9k"

POWERLEVEL9K_PROMPT_ON_NEWLINE=true
POWERLEVEL9K_MODE='awesome-fontconfig'

POWERLEVEL9K_LEFT_SEGMENT_SEPARATOR=$'\ue0b0'
POWERLEVEL9K_RIGHT_SEGMENT_SEPARATOR=$'\ue0b6'

POWERLEVEL9K_MULTILINE_FIRST_PROMPT_PREFIX=''
POWERLEVEL9K_MULTILINE_SECOND_PROMPT_PREFIX=' ↳ '

POWERLEVEL9K_VCS_GIT_ICON='\ue709'
POWERLEVEL9K_VCS_STAGED_ICON='\u00b1'
POWERLEVEL9K_VCS_UNTRACKED_ICON='\u25CF'
POWERLEVEL9K_VCS_UNSTAGED_ICON='\u00b1'
POWERLEVEL9K_VCS_INCOMING_CHANGES_ICON='\u2193'
POWERLEVEL9K_VCS_OUTGOING_CHANGES_ICON='\u2191'
POWERLEVEL9K_VCS_SHOW_SUBMODULE_DIRTY=false

POWERLEVEL9K_LEFT_PROMPT_ELEMENTS=(os_icon vi_mode dir vcs)
POWERLEVEL9K_RIGHT_PROMPT_ELEMENTS=(status rbenv battery time)

POWERLEVEL9K_TIME_FORMAT="%D{\uf017 %r}"
POWERLEVEL9K_SHORTEN_DIR_LENGTH=1
POWERLEVEL9K_SHORTEN_DELIMITER=""
POWERLEVEL9K_SHORTEN_STRATEGY="truncate_to_unique"
POWERLEVEL9K_DIR_SHOW_WRITABLE=true

POWERLEVEL9K_BATTERY_ICON='\uf1e6 '
POWERLEVEL9K_BATTERY_LOW_FOREGROUND='red'
POWERLEVEL9K_BATTERY_CHARGING_FOREGROUND='yellow'
POWERLEVEL9K_BATTERY_CHARGED_FOREGROUND='green'
POWERLEVEL9K_BATTERY_DISCONNECTED_COLOR='white'

prompt_zsh_show_spotify() {
    state=`osascript -e 'tell application "Spotify" to player state as string'`;
    if [ $state = "playing" ]; then
        artist=`osascript -e 'tell application "Spotify" to artist of current track as string'`;
        track=`osascript -e 'tell application "Spotify" to name of current track as string'`;

        echo -n "$artist - $track \uf04b ";
    fi
}

POWERLEVEL9K_CUSTOM_SHOW_SPOTIFY="prompt_zsh_show_spotify"
POWERLEVEL9K_CUSTOM_SHOW_SPOTIFY_FOREGROUND='black'
POWERLEVEL9K_CUSTOM_SHOW_SPOTIFY_BACKGROUND='magenta'

# Uncomment the following line to use case-sensitive completion.
# CASE_SENSITIVE="true"

# Uncomment the following line to use hyphen-insensitive completion. Case
# sensitive completion must be off. _ and - will be interchangeable.
# HYPHEN_INSENSITIVE="true"

# Uncomment the following line to disable bi-weekly auto-update checks.
# DISABLE_AUTO_UPDATE="true"

# Uncomment the following line to change how often to auto-update (in days).
# export UPDATE_ZSH_DAYS=13

# Uncomment the following line to disable colors in ls.
# DISABLE_LS_COLORS="true"

# Uncomment the following line to disable auto-setting terminal title.
# DISABLE_AUTO_TITLE="true"

# Uncomment the following line to enable command auto-correction.
# ENABLE_CORRECTION="true"

# Uncomment the following line to display red dots whilst waiting for completion.
# COMPLETION_WAITING_DOTS="true"

# Uncomment the following line if you want to disable marking untracked files
# under VCS as dirty. This makes repository status check for large repositories
# much, much faster.
# DISABLE_UNTRACKED_FILES_DIRTY="true"

# Uncomment the following line if you want to change the command execution time
# stamp shown in the history command output.
# The optional three formats: "mm/dd/yyyy"|"dd.mm.yyyy"|"yyyy-mm-dd"
# HIST_STAMPS="mm/dd/yyyy"

# Would you like to use another custom folder than $ZSH/custom?
# ZSH_CUSTOM=/path/to/new-custom-folder

# Minimize key delay for entering vi-mode
export KEYTIMEOUT=1

# Which plugins would you like to load? (plugins can be found in ~/.oh-my-zsh/plugins/*)
# Custom plugins may be added to ~/.oh-my-zsh/custom/plugins/
# Example format: plugins=(rails git textmate ruby lighthouse)
# Add wisely, as too many plugins slow down shell startup.
plugins=(
    common-aliases
    git
    git-extras
    npm
    osx
    rails
    rbenv
    ssh-agent
    tmux
    vi-mode
)

source $ZSH/oh-my-zsh.sh

# User configuration

# export MANPATH="/usr/local/man:$MANPATH"

# You may need to manually set your language environment
# export LANG=en_US.UTF-8

# Preferred editor for local and remote sessions
export EDITOR='vim'

# Compilation flags
# export ARCHFLAGS="-arch x86_64"

# ssh
# export SSH_KEY_PATH="~/.ssh/rsa_id"

# Set personal aliases, overriding those provided by oh-my-zsh libs,
# plugins, and themes. Aliases can be placed here, though oh-my-zsh
# users are encouraged to define aliases within the ZSH_CUSTOM folder.
# For a full list of active aliases, run `alias`.
#
# Example aliases
# alias zshconfig="mate ~/.zshrc"
# alias ohmyzsh="mate ~/.oh-my-zsh"

export PATH="$HOME/.jenv/bin:$PATH"
eval "$(jenv init -)"

alias gco='git checkout'
alias gs='git status'
alias gca='git commit --amend --no-edit'
alias gcap='git commit -a --amend --no-edit  && gpf'
alias grc='git rebase --continue'
alias gp='git push'
alias gpf='git push --force-with-lease'
alias gprunebranch='git fetch -p ; git branch -r | awk '{print $1}' | egrep -v -f /dev/fd/0 <(git branch -vv | grep origin) | awk '{print $1}' | xargs git branch -d'
# git branch --merged | grep -Ev "development|master|main" > /tmp/merged-branches && vim /tmp/merged-branches && xargs git branch -D < /tmp/merged-branches'
alias ls='ls -a'
alias be='bundle exec'
alias -g grn='grep -rn --color '

alias base64url="base64 | sed 's/+/-/g; s,/,_,g'"
alias claude="claude --allow-dangerously-skip-permissions"

export PATH="/usr/local/opt/mysql@5.6/bin:$PATH"
export PATH="/usr/local/sbin:$PATH"

test -s "$HOME/.kiex/scripts/kiex" && source "$HOME/.kiex/scripts/kiex"

[ -f ~/.fzf.zsh ] && source ~/.fzf.zsh

export PYENV_ROOT="$HOME/.pyenv"
command -v pyenv >/dev/null || export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init -)"

# Allow compilers to find openssl@3
export LDFLAGS="-L/opt/homebrew/opt/openssl@3/lib"
export CPPFLAGS="-I/opt/homebrew/opt/openssl@3/include"
export PKG_CONFIG_PATH="/opt/homebrew/opt/openssl@3/lib/pkgconfig"

# Allow autocompletion for poetry
fpath+=~/.zfunc
autoload -Uz compinit && compinit


# JINA_CLI_BEGIN

## autocomplete
if [[ ! -o interactive ]]; then
    return
fi

compctl -K _jina jina

_jina() {
  local words completions
  read -cA words

  if [ "${#words}" -eq 2 ]; then
    completions="$(jina commands)"
  else
    completions="$(jina completions ${words[2,-2]})"
  fi

  reply=(${(ps:
:)completions})
}

# session-wise fix
ulimit -n 4096
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES

# JINA_CLI_END


# xhost + 127.0.0.1


# zinit light jonmosco/kube-ps1
PROMPT='$(kube_ps1)'$PROMPT # or RPROMPT='$(kube_ps1)'

alias ae='asdf exec'
export PATH="$HOME/.asdf/shims:$PATH"

export PATH="$HOME/.rbenv/bin:$PATH"
if which rbenv > /dev/null; then eval "$(rbenv init -)"; fi

eval "$(nodenv init - zsh)"

# bun completions
[ -s "/Users/alechoey/.bun/_bun" ] && source "/Users/alechoey/.bun/_bun"

# bun
export BUN_INSTALL="$HOME/.bun"
export PATH="$BUN_INSTALL/bin:$PATH"
export PATH="$HOME/.local/bin:$PATH"

# opencode
export PATH=/Users/alechoey/.opencode/bin:$PATH

# Claude Oracle
export PATH="$HOME/.oracle:$PATH"

# Added by Antigravity
export PATH="/Users/alechoey/.antigravity/antigravity/bin:$PATH"

# mise version manager
eval "$(mise activate zsh)"

#compdef gt
###-begin-gt-completions-###
#
# yargs command completion script
#
# Installation: gt completion >> ~/.zshrc
#    or gt completion >> ~/.zprofile on OSX.
#
_gt_yargs_completions()
{
  local reply
  local si=$IFS
  IFS=$'
' reply=($(COMP_CWORD="$((CURRENT-1))" COMP_LINE="$BUFFER" COMP_POINT="$CURSOR" gt --get-yargs-completions "${words[@]}"))
  IFS=$si
  _describe 'values' reply
}
compdef _gt_yargs_completions gt
###-end-gt-completions-###

# ============================================
# Worktree Slot Navigation (za-zi/zm/zl)
# ============================================
# Naming convention: [repo]-worktree-[a|b|c]
# Example: mutiny-frontend-worktree-a

# Get base repo name (strips -worktree-X suffix if present)
function _wt_base() {
  local root
  root=$(git rev-parse --show-toplevel 2>/dev/null) || return 1
  local name=$(basename "$root")
  # Strip -worktree-[a-z] suffix
  [[ "$name" =~ ^(.+)-worktree-[a-z]$ ]] && echo "${match[1]}" || echo "$name"
}

# Jump to worktree slot (creates if doesn't exist)
# Usage: _wt_jump <slot> [branch-name]
function _wt_jump() {
  local slot=$1
  local branch_name=$2
  local base=$(_wt_base) || { echo "Not in a git repository"; return 1; }
  local parent=$(dirname "$(git rev-parse --show-toplevel)")
  local target="${parent}/${base}-worktree-${slot}"

  if [[ -d "$target" ]]; then
    cd "$target"
    echo "→ $(git branch --show-current) [$slot]"
  else
    # Worktree doesn't exist, create it
    local branch="${branch_name:-wt-${slot}}"
    echo "Creating worktree: ${base}-worktree-${slot} with branch ${branch}"

    if git worktree add -b "$branch" "$target" HEAD; then
      cd "$target"
      echo "→ $branch [$slot]"
    else
      echo "Failed to create worktree. Branch '$branch' may already exist."
      echo "Try: z${slot} <new-branch-name>"
      return 1
    fi
  fi
}

# Jump to main repo
function zm() {
  local base=$(_wt_base) || { echo "Not in a git repository"; return 1; }
  local parent=$(dirname "$(git rev-parse --show-toplevel)")
  local target="${parent}/${base}"
  [[ -d "$target" ]] && cd "$target" && echo "→ $(git branch --show-current) [main]" || echo "Main repo not found"
}

# List worktree slots
function zl() {
  local base=$(_wt_base) || { echo "Not in a git repository"; return 1; }
  local parent=$(dirname "$(git rev-parse --show-toplevel)")
  echo "Worktrees for ${base}:"
  for slot in main a b c d e f g h i; do
    local target=$([[ "$slot" == "main" ]] && echo "${parent}/${base}" || echo "${parent}/${base}-worktree-${slot}")
    if [[ -d "$target" ]]; then
      local branch=$(cd "$target" && git branch --show-current 2>/dev/null)
      printf "  [%-4s] %s\n" "$slot" "$branch"
    else
      printf "  [%-4s] (not created)\n" "$slot"
    fi
  done
}

function za() { _wt_jump a "$1"; }
function zb() { _wt_jump b "$1"; }
function zc() { _wt_jump c "$1"; }
function zd() { _wt_jump d "$1"; }
function ze() { _wt_jump e "$1"; }
function zf() { _wt_jump f "$1"; }
function zg() { _wt_jump g "$1"; }
function zh() { _wt_jump h "$1"; }
function zi() { _wt_jump i "$1"; }

# >>> railway initialize >>>
source "$HOME/.railway/env"
# <<< railway initialize <<<

# Local, machine-specific secrets (API keys, tokens) — not tracked in git
[ -f "$HOME/.zshrc.local" ] && source "$HOME/.zshrc.local"
