####################
# key binding
####################

# emacs binding
bindkey -e

# default keybinding is ^X^F
bindkey '^]' 'vi-find-next-char'
bindkey '^[^]' 'vi-find-prev-char'

####################
# Alias
####################

if [[ -f "${HOME}/.zsh_alias" ]]; then
  source "${HOME}/.zsh_alias"
fi

####################
# path
####################

# remove duplicate path
typeset -U path cdpath fpath manpath

path=(
  ${HOME}/bin(N-/)
  /opt/homebrew/bin(N-/)
  ${HOME}/.local/bin(N-/)
  /opt/homebrew/opt/unzip/bin(N-/)
  /opt/homebrew/opt/curl/bin(N-/)
  ${HOME}/.krew/bin(N-/)
  ${HOME}/.opencode/bin(N-/)
  $path
)

if type mise &>/dev/null; then
  eval "$(mise activate zsh)"
fi

if (( $+commands[go] )) && _gopath=$(go env GOPATH 2>/dev/null) && [[ -n $_gopath ]]; then
  export GOBIN="${_gopath}/bin"
  path=("$GOBIN" $path)
fi
unset _gopath

####################
# Completion
####################

fpath=(
  ${HOME}/.zsh/completions(N-/)
  ${HOME}/.zfunc(N-/)
  ${HOME}/.zsh/functions(N-/)
  $fpath
)

if (( $+commands[brew] )) && _brew_prefix=$(brew --prefix) && [[ -n $_brew_prefix ]]; then
  fpath=("$_brew_prefix"/share/zsh/site-functions(N-/) $fpath)
fi

# zsh functions
function() {
  local file
  for file in ${HOME}/.zsh/functions/*(N-.); do
    local func_name="${file:t}"
    autoload -Uz -- "$func_name"
    zle -N -- "$func_name"
  done
}

if type sheldon &>/dev/null; then
  eval "$(sheldon source)"
fi

# zsh-autocomplete provides compdef and initializes completion at the first prompt.
if (( ! $+functions[compdef] )); then
  autoload -Uz compinit
  compinit
fi
autoload -Uz bashcompinit
bashcompinit

zstyle ':completion:*' matcher-list 'm:{a-z}={A-Z}'

autoload -Uz add-zsh-hook

####################
# history
####################

# not history command prefixed with space
setopt hist_ignore_space

# no history history command
setopt hist_no_store

# history file
HISTFILE="${HOME}/.zhistory"

# history file size
HISTSIZE=40000

# saveする量
SAVEHIST=40000

setopt hist_ignore_all_dups

# delete unnececally space
setopt hist_reduce_blanks

# share history file
setopt share_history

# history zsh start and end
setopt EXTENDED_HISTORY

# append history file
setopt append_history

####################
# cd
####################

# change directory when entering directory name only
setopt auto_cd

# automatical register current directory in directory stack
setopt auto_pushd

# not register duplicate directory name in directory stack
setopt pushd_ignore_dups

# cdr
autoload -Uz chpwd_recent_dirs cdr
add-zsh-hook chpwd chpwd_recent_dirs
zstyle ':chpwd:*' recent-dirs-max 200

####################
# Plugin key bindings
####################

if (( $+widgets[history-substring-search-up] )); then
  # zsh-users/zsh-history-substring-search
  bindkey -M emacs '^P' history-substring-search-up
  bindkey -M emacs '^N' history-substring-search-down
fi

if (( $+functions[anyframe-init] )); then
  # mollifier/anyframe settings
  zstyle ":anyframe:selector:" use peco
  if [[ -f "${HOME}/.peco_config.json" ]]; then
    zstyle ":anyframe:selector:peco:" command "peco --rcfile=${HOME}/.peco_config.json"
  fi

  anyframe-source-ghq-repository() {
    local extra_dirs_script="$HOME/anyframe-extra-dirs.sh"

    ghq list --full-path

    if [[ -f "$extra_dirs_script" ]]; then
      zsh -f "$extra_dirs_script"
    fi
  }

  anyframe-widget-cd-ghq-repository() {
    local directory

    directory=$(anyframe-source-ghq-repository | anyframe-selector-auto) || return
    [[ -n "$directory" ]] || return

    print -r -- "${(q)directory}" | anyframe-action-execute cd --
  }

  anyframe-widget-cd-git-worktree() {
    local worktrees field directory commit label selection
    local -a entries

    worktrees=$(git worktree list --porcelain -z) || return

    for field in "${(@0)worktrees}"; do
      case "$field" in
        'worktree '*)
          directory=${field#worktree }
          ;;
        'HEAD '*)
          commit=${field#HEAD }
          ;;
        'branch refs/heads/'*)
          label=${field#branch refs/heads/}
          ;;
        detached)
          label="(detached ${commit[1,12]})"
          ;;
        bare)
          label='(bare)'
          ;;
        '')
          [[ -n "$directory" ]] || continue

          entries+=("${(qqqq)directory}"$'\t'"$label")
          directory=
          ;;
      esac
    done

    selection=$(
      print -rl -- "${entries[@]}" |
        anyframe-selector-fzf '' --delimiter=$'\t' --with-nth=2.. --no-multi
    ) || return
    [[ -n "$selection" ]] || return

    print -r -- "${selection%%$'\t'*}" | anyframe-action-execute cd --
  }

  zle -N anyframe-widget-cd-git-worktree
  bindkey '^xw' anyframe-widget-cd-git-worktree

  bindkey '^xr' anyframe-widget-execute-history
  bindkey '^xi' anyframe-widget-put-history
  bindkey '^xg' anyframe-widget-cd-ghq-repository
  bindkey '^x^b' anyframe-widget-checkout-git-branch
  bindkey '^xe' anyframe-widget-insert-git-branch
  bindkey '^xt' anyframe-widget-tmux-attach
  bindkey '^xb' anyframe-widget-cdr
fi

####################
# PROMPT
####################

if [[ -n "$SSH_TTY" ]]; then
  _ssh_tty="@$(echo "$SSH_TTY" | grep -oE 's[0-9]+')"
fi

if [[ -n $_brew_prefix && -r "$_brew_prefix/opt/kube-ps1/share/kube-ps1.sh" ]]; then
  source "$_brew_prefix/opt/kube-ps1/share/kube-ps1.sh"
fi
unset _brew_prefix
setopt prompt_subst
KUBE_PS1_SYMBOL_ENABLE=false
KUBE_PS1_DIVIDER="|"
PROMPT='%n${_ssh_tty}$([[ -n "$AWS_SESSION_TOKEN" ]] && echo %{$fg_bold[red]%}@aws%{${reset_color}%}) %F{blue}%~%f%b '
(( $+functions[-zsh-git-prompt] )) && PROMPT+='$(-zsh-git-prompt)'
(( $+functions[kube_ps1] )) && PROMPT+='$(kube_ps1)'
PROMPT+='[%?]'$'\n''%(!,#,$) '

####################
# Misc Settings
####################

# locale
if ! [[ "$(locale)" =~ 'en_US\.UTF-8' ]]; then
  export LC_ALL="en_US.UTF-8"
  export LANG="en_US.UTF-8"
fi

# ls color
if [[ "$OSTYPE" =~ "darwin*" ]]; then
  export CLICOLOR=1
fi

# editor
if type nvim &>/dev/null; then
  export EDITOR="nvim"
else
  export EDITOR="vim"
fi

export XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"

# use zed
autoload zed

# use zmv
autoload zmv
alias zmv="noglob zmv"

# use zargs
autoload zargs

# extended globbing
setopt extended_glob
setopt numeric_glob_sort

setopt correct

# recognize variable contained abs path as directory name
setopt cdable_vars

# display packed list
setopt list_packed

setopt list_types

# not display prompt when completing command
setopt always_last_prompt

# show time command outputs if command executing time exceeds 1 sec
REPORTTIME=1

# direnv
if type direnv &>/dev/null; then
  eval "$(direnv hook zsh)"
fi

# npm completion
if type npm &>/dev/null; then
  source <(npm completion)
fi

if type terraform &>/dev/null; then
  complete -o nospace -C terraform terraform
fi

if type aws-vault &>/dev/null; then
  eval "$(aws-vault --completion-script-zsh)"
fi

if type kind &>/dev/null; then
  source <(kind completion zsh)
fi

if type kubectl &>/dev/null; then
  source <(kubectl completion zsh)
fi

if type helm &>/dev/null; then
  source <(helm completion zsh)
fi

if [[ -f "${HOME}/.work.env" ]]; then
  source "${HOME}/.work.env"
fi

if type colima &>/dev/null; then
  source <(colima completion zsh)
fi

if type nerdctl &>/dev/null; then
  source <(nerdctl completion zsh)
fi

#THIS MUST BE AT THE END OF THE FILE FOR SDKMAN TO WORK!!!
export SDKMAN_DIR="$HOME/.sdkman"
if [[ -s "$SDKMAN_DIR/bin/sdkman-init.sh" ]]; then
  source "$SDKMAN_DIR/bin/sdkman-init.sh"
fi

