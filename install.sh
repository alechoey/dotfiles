#! /usr/bin/env bash

pushd `dirname $0` > /dev/null
SCRIPT_PATH=`pwd`
popd > /dev/null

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

declare -A VIM_PACKAGE_REMOTES
VIM_PACKAGE_REMOTES=(
  ['fzf.vim']='git@github.com:junegunn/fzf.vim.git'
  ['nerdtree']='git@github.com:scrooloose/nerdtree.git'
  ['supertab']='git@github.com:ervandew/supertab.git'
  ['tsuquyomi']='git@github.com:Quramy/tsuquyomi.git'
  ['typescript-vim']='git@github.com:leafgarland/typescript-vim.git'
  ['vim-abolish']='git://github.com/tpope/vim-abolish.git'
  ['vim-airline']='git@github.com:vim-airline/vim-airline.git'
  ['vim-airline-themes']='git@github.com:vim-airline/vim-airline-themes.git'
  ['vim-colors-solarized']='git@github.com:altercation/vim-colors-solarized.git'
  ['vim-commentary']='git@github.com:tpope/vim-commentary.git'
  ['vim-dadbod']='git@github.com:tpope/vim-dadbod.git'
  ['vim-elixir']='git@github.com:elixir-lang/vim-elixir.git'
  ['vim-endwise']='git@github.com:tpope/vim-endwise.git'
  ['vim-fugitive']='git@github.com:tpope/vim-fugitive.git'
  ['vim-rails']='git@github.com:tpope/vim-rails.git'
  ['vim-repeat']='git@github.com:tpope/vim-repeat.git'
  ['vim-ruby']='git@github.com:vim-ruby/vim-ruby.git'
  ['vim-surround']='git@github.com:tpope/vim-surround.git'
  ['vim-tbone']='git@github.com:tpope/vim-tbone.git'
  ['vim-unimpaired']='git@github.com:tpope/vim-unimpaired.git'
  ['vim-typescript']='git@github.com:leafgarland/typescript-vim.git'
)

install_brew_package() {
  pkg_name=$1
  if brew ls --versions $pkg_name > /dev/null;
  then
    echo "$pkg_name already installed; skipping"
  else
    if $DRY_RUN;
    then
      echo "Would have installed $pkg_name, but --dry-run was enabled"
    else
      brew install $pkg_name
    fi
  fi
}

install_vim_package() {
  package_name=$1
  git_remote=${VIM_PACKAGE_REMOTES[$package_name]}

  exec 3>&2
  exec 2> /dev/null
  ls -H "$HOME/.vim/bundle/$package_name" > /dev/null
  if [[ $? != 0 ]];
  then
    echo "Installing $package_name"
    git clone --quiet $git_remote "$HOME/.vim/bundle/$package_name"
    echo "Done installing $package_name"
  else
    echo "$git_remote was already installed"
  fi
  exec 2>&3
}

link_and_backup_dotfile() {
  filename=$1
  pathname="$HOME/$filename"

  exec 3>&2
  exec 2> /dev/null
  ls -H $pathname > /dev/null
  if [[ $? != 0 ]];
  then
    if $DRY_RUN;
    then
      echo "Would have linked $filename to $pathname  but --dry-run was enabled"
    else
      link_dotfile $filename
    fi
  else
    backup_pathname="$pathname.bak"
    if $DRY_RUN;
    then
      echo "Would have moved $pathname to $backup_pathname and linked $filename to $pathname but --dry-run was enabled"
    else
      backup_dotfile $filename
      link_dotfile $filename
    fi
  fi
  exec 2>&3
}

backup_dotfile() {
  filename=$1
  pathname="$HOME/$filename"
  backup_pathname="$pathname.bak"
  mv $pathname $backup_pathname
}

link_dotfile() {
  filename=$1
  target="$HOME/$filename"
  echo "Linking $SCRIPT_PATH/$filename to $target"
  ln -s "$SCRIPT_PATH/$filename" $target
}


DRY_RUN=false
OPTS=`getopt -o d: --long dry-run -n 'install.sh' --"$@"`

while [ "$1" != "" ]; do
  case $1 in
    -d|--dry-run)
      DRY_RUN=true; shift;;
    *)
      ;;
  esac
done

export PATH=/usr/local/bin:$PATH
which -s brew
if [[ $? != 0 ]];
then
  if $DRY_RUN;
  then
    echo 'Would have installed brew, but --dry-run was enabled'
  else
    /usr/bin/ruby -e "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/master/install)"
    echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> $HOME/.zprofile
    eval "$(/opt/homebrew/bin/brew shellenv)"
  fi
else
  echo 'brew already installed; skipping'
fi

if brew ls --versions zsh > /dev/null;
then
  echo 'zsh already installed; not installing oh-my-zsh'
else
  if $DRY_RUN;
  then
    echo 'Would have installed oh-my-zsh, but --dry-run was enabled'
  else
    font_path = "$SCRIPT_PATH/Inconsolata-dz for Powerline Nerd Font Complete Mono.otf"
    curl -L 'https://github.com/ryanoasis/nerd-fonts/raw/master/patched-fonts/Inconsolata/complete/Inconsolata%20Nerd%20Font%20Complete%20Mono.otf' > $font_path
    open $font_path
    sh -c "$(curl -fsSL https://raw.githubusercontent.com/robbyrussell/oh-my-zsh/master/tools/install.sh)"
    git clone https://github.com/bhilburn/powerlevel9k.git ~/.oh-my-zsh/custom/themes/powerlevel9k
  fi
fi

# Install all homebrew packages
for pkg in "${HOMEBREW_PACKAGES[@]}"
do
  install_brew_package $pkg
done

# Link all dotfiles
mkdir -p "$HOME/.vim/bundle"

# Install all vim packages
mkdir -p ~/.vim/autoload ~/.vim/bundle && \
curl -LSso ~/.vim/autoload/pathogen.vim https://tpo.pe/pathogen.vim
for package_name in  "${!VIM_PACKAGE_REMOTES[@]}"
do
  install_vim_package $package_name
done

# Backup and link all the dotfiles
link_and_backup_dotfile '.gitconfig'
link_and_backup_dotfile '.gitk'
link_and_backup_dotfile '.tmux.conf'
link_and_backup_dotfile '.vim'
link_and_backup_dotfile '.vimrc'
link_and_backup_dotfile '.zshrc'
link_and_backup_dotfile '.localrc'
