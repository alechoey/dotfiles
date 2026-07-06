#!/usr/bin/env bash

set -euo pipefail

SCRIPT_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

HOMEBREW_PACKAGES=(
  'git'
  'vim'
  'tmux'
  'reattach-to-user-namespace'
  'zsh'
  'jenv'
  'the_silver_searcher'
  'ruby-build'
  'rbenv'
  'fzf'
)

VIM_PACKAGE_NAMES=(
  'fzf.vim'
  'nerdtree'
  'supertab'
  'tsuquyomi'
  'typescript-vim'
  'vim-abolish'
  'vim-airline'
  'vim-airline-themes'
  'vim-colors-solarized'
  'tokyonight-vim'
  'vim-commentary'
  'vim-dadbod'
  'vim-elixir'
  'vim-endwise'
  'vim-fugitive'
  'vim-rails'
  'vim-repeat'
  'vim-ruby'
  'vim-surround'
  'vim-tbone'
  'vim-unimpaired'
  'vim-typescript'
)

VIM_PACKAGE_REMOTES=(
  'https://github.com/junegunn/fzf.vim.git'
  'https://github.com/scrooloose/nerdtree.git'
  'https://github.com/ervandew/supertab.git'
  'https://github.com/Quramy/tsuquyomi.git'
  'https://github.com/leafgarland/typescript-vim.git'
  'https://github.com/tpope/vim-abolish.git'
  'https://github.com/vim-airline/vim-airline.git'
  'https://github.com/vim-airline/vim-airline-themes.git'
  'https://github.com/altercation/vim-colors-solarized.git'
  'https://github.com/ghifarit53/tokyonight-vim.git'
  'https://github.com/tpope/vim-commentary.git'
  'https://github.com/tpope/vim-dadbod.git'
  'https://github.com/elixir-lang/vim-elixir.git'
  'https://github.com/tpope/vim-endwise.git'
  'https://github.com/tpope/vim-fugitive.git'
  'https://github.com/tpope/vim-rails.git'
  'https://github.com/tpope/vim-repeat.git'
  'https://github.com/vim-ruby/vim-ruby.git'
  'https://github.com/tpope/vim-surround.git'
  'https://github.com/tpope/vim-tbone.git'
  'https://github.com/tpope/vim-unimpaired.git'
  'https://github.com/leafgarland/typescript-vim.git'
)

install_brew_package() {
  local pkg_name=$1

  if [[ "$DRY_RUN" == true ]];
  then
    echo "Would have ensured $pkg_name is installed, but --dry-run was enabled"
    return
  fi

  if ! command -v brew > /dev/null;
  then
    echo "brew is not installed; skipping $pkg_name"
    return
  fi

  if brew ls --versions "$pkg_name" > /dev/null;
  then
    echo "$pkg_name already installed; skipping"
  else
    brew install "$pkg_name"
  fi
}

install_vim_package() {
  local package_name=$1
  local git_remote=$2
  local package_path="$HOME/.vim/bundle/$package_name"

  if [[ -e "$package_path" ]];
  then
    echo "$package_name already installed; skipping"
  elif [[ "$DRY_RUN" == true ]];
  then
    echo "Would have installed $package_name, but --dry-run was enabled"
  else
    echo "Installing $package_name"
    git clone --quiet "$git_remote" "$package_path"
    echo "Done installing $package_name"
  fi
}

link_and_backup_dotfile() {
  local filename=$1
  local pathname="$HOME/$filename"
  local source_path="$SCRIPT_PATH/$filename"

  if [[ ! -e "$source_path" && ! -L "$source_path" ]];
  then
    echo "$source_path does not exist; skipping"
    return
  fi

  if [[ -L "$pathname" && "$(readlink "$pathname")" == "$source_path" ]];
  then
    echo "$pathname already links to $source_path; skipping"
  elif [[ ! -e "$pathname" && ! -L "$pathname" ]];
  then
    if [[ "$DRY_RUN" == true ]];
    then
      echo "Would have linked $source_path to $pathname, but --dry-run was enabled"
    else
      link_dotfile "$filename"
    fi
  else
    local backup_pathname
    backup_pathname="$(backup_path_for "$pathname")"

    if [[ "$DRY_RUN" == true ]];
    then
      echo "Would have moved $pathname to $backup_pathname and linked $source_path to $pathname, but --dry-run was enabled"
    else
      backup_dotfile "$pathname" "$backup_pathname"
      link_dotfile "$filename"
    fi
  fi
}

backup_path_for() {
  local pathname=$1
  local backup_pathname="$pathname.bak"

  if [[ -e "$backup_pathname" || -L "$backup_pathname" ]];
  then
    backup_pathname="$pathname.bak.$(date +%Y%m%d%H%M%S)"
  fi

  printf '%s\n' "$backup_pathname"
}

backup_dotfile() {
  local pathname=$1
  local backup_pathname=$2

  echo "Moving $pathname to $backup_pathname"
  mv "$pathname" "$backup_pathname"
}

link_dotfile() {
  local filename=$1
  local target
  target="$HOME/$filename"
  echo "Linking $SCRIPT_PATH/$filename to $target"
  ln -s "$SCRIPT_PATH/$filename" "$target"
}

install_homebrew() {
  if command -v brew > /dev/null;
  then
    echo 'brew already installed; skipping'
    return
  fi

  if [[ "$DRY_RUN" == true ]];
  then
    echo 'Would have installed brew, but --dry-run was enabled'
    return
  fi

  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

  if [[ -x /opt/homebrew/bin/brew ]];
  then
    echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> "$HOME/.zprofile"
    eval "$(/opt/homebrew/bin/brew shellenv)"
  elif [[ -x /usr/local/bin/brew ]];
  then
    echo 'eval "$(/usr/local/bin/brew shellenv)"' >> "$HOME/.zprofile"
    eval "$(/usr/local/bin/brew shellenv)"
  fi
}

install_oh_my_zsh() {
  if [[ -d "$HOME/.oh-my-zsh" ]];
  then
    echo 'oh-my-zsh already installed; skipping'
    return
  fi

  if [[ "$DRY_RUN" == true ]];
  then
    echo 'Would have installed oh-my-zsh, but --dry-run was enabled'
    return
  fi

  local font_path="$SCRIPT_PATH/Inconsolata-dz for Powerline Nerd Font Complete Mono.otf"

  curl -L 'https://github.com/ryanoasis/nerd-fonts/raw/master/patched-fonts/Inconsolata/complete/Inconsolata%20Nerd%20Font%20Complete%20Mono.otf' > "$font_path"
  open "$font_path"
  sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"

  if [[ ! -d "$HOME/.oh-my-zsh/custom/themes/powerlevel9k" ]];
  then
    git clone https://github.com/bhilburn/powerlevel9k.git "$HOME/.oh-my-zsh/custom/themes/powerlevel9k"
  fi
}

usage() {
  echo 'Usage: ./install.sh [--dry-run|-d]'
}

DRY_RUN=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    -d|--dry-run)
      DRY_RUN=true; shift;;
    -h|--help)
      usage; exit 0;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 1;;
  esac
done

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

install_homebrew

# Install all homebrew packages
for pkg in "${HOMEBREW_PACKAGES[@]}"
do
  install_brew_package "$pkg"
done

install_oh_my_zsh

# Install all vim packages
if [[ "$DRY_RUN" == true ]];
then
  echo 'Would have installed pathogen.vim, but --dry-run was enabled'
else
  mkdir -p "$HOME/.vim/autoload" "$HOME/.vim/bundle"
  curl -LSso "$HOME/.vim/autoload/pathogen.vim" https://tpo.pe/pathogen.vim
fi

for index in "${!VIM_PACKAGE_NAMES[@]}"
do
  install_vim_package "${VIM_PACKAGE_NAMES[$index]}" "${VIM_PACKAGE_REMOTES[$index]}"
done

# Backup and link all the dotfiles
link_and_backup_dotfile '.gitconfig'
link_and_backup_dotfile '.gitk'
link_and_backup_dotfile '.tmux.conf'
link_and_backup_dotfile '.vim'
link_and_backup_dotfile '.vimrc'
link_and_backup_dotfile '.zshrc'
link_and_backup_dotfile '.localrc'
