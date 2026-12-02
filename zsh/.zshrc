# .zshrc -- ZDOTDIR is ~/.config/zsh, so this is the rc zsh reads; ~/.zshrc is
# sourced at the bottom as the machine-local hook.
#
# One file for Arch, WSL and macOS, and for the ~/.opswat checkout, which links
# this one. A line for one terminal or tool runs only where that thing is.
#
# The plugins are sourced relative to this file -- %x is the only reliable way
# to get its path, since $0 in a top-level rc is the shell name, not the file --
# so they load from wherever the checkout is linked rather than from a
# hardcoded ~/.config/zsh that is only right once setup.sh has run.

HISTSIZE=10000
SAVEHIST=10000

unsetopt menu_complete
unsetopt flowcontrol

setopt prompt_subst
setopt always_to_end
setopt append_history
setopt auto_menu
setopt complete_in_word
setopt extended_history
setopt hist_expire_dups_first
setopt hist_ignore_dups
setopt hist_ignore_space
setopt hist_verify
setopt inc_append_history
setopt share_history
setopt no_list_ambiguous

# where setup links zsh completions (_virutil); zsh-autocomplete below runs
# compinit, so this has to come first
fpath+=( "${XDG_DATA_HOME:-$HOME/.local/share}/zsh/site-functions" )

ZSH_CFG="${${(%):-%x}:A:h}"

source $ZSH_CFG/zsh-syntax-highlighting/zsh-syntax-highlighting.plugin.zsh
source $ZSH_CFG/zsh-history-substring-search/zsh-history-substring-search.plugin.zsh
source $ZSH_CFG/zsh-autosuggestions/zsh-autosuggestions.plugin.zsh
source $ZSH_CFG/zsh-autocomplete/zsh-autocomplete.plugin.zsh
source $ZSH_CFG/themes/minimal.zsh-theme

bindkey "^[[A"			history-substring-search-up
bindkey "^[[B" 			history-substring-search-down

bindkey "^ " 			autosuggest-accept

bindkey "^I"			menu-select
bindkey "$terminfo[kcbt]" 	menu-select

bindkey "^[[1;5D" 		backward-word 
bindkey "^[[1;5C" 		forward-word
bindkey "^[[3~" 		delete-char
bindkey "^[[3;5~" 		delete-word
bindkey "^H" 			backward-delete-word
bindkey "^[[1~" 		beginning-of-line
bindkey "^[[H"			beginning-of-line
bindkey "^A" 			beginning-of-line
bindkey "^[[4~" 		end-of-line
bindkey "^[[F"			end-of-line
bindkey "^E" 			end-of-line

bindkey -s "^f" 		"~/.config/tmux-sessionizer/scripts/tmux-sessionizer\n"
bindkey -r "^["

ZSH_AUTOSUGGEST_STRATEGY=(history completion)

# Ghostty integration
if [[ -n $GHOSTTY_RESOURCES_DIR ]]; then
  ZSH_AUTOSUGGEST_HIGHLIGHT_STYLE='fg=#818386'
  source "$GHOSTTY_RESOURCES_DIR"/shell-integration/zsh/ghostty-integration
fi

zstyle ':completion:*' menuselect
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}'
zstyle -e ':autocomplete:*:*' list-lines 'reply=( $(( LINES / 3 )) )'

alias clear='clear && history -p && printf "\e[3J"'

if [ -f $HOME/.zshrc ]; then
   source $HOME/.zshrc
fi

# opencode
if [[ -d $HOME/.opencode/bin ]]; then
  export PATH=$HOME/.opencode/bin:$PATH
fi
