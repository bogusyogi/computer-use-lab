#!/bin/zsh
# Which TextEdit save routes exist, what do they bind to, and what does TextEdit do by itself?
T=/private/tmp/t
say_(){ print -r -- "## $*"; }
fresh(){ # persistence flag
  pkill -x TextEdit; sleep 1; rm -rf $T; mkdir -p $T/a $T/b; print -n one > $T/a/same.txt; print -n two > $T/b/same.txt
  defaults write com.apple.TextEdit NSQuitAlwaysKeepsWindows -bool false
  defaults write com.apple.TextEdit ApplePersistence -bool $1
  open -a TextEdit $T/a/same.txt; sleep 2; open -a TextEdit $T/b/same.txt; sleep 2; }
disk(){ print "disk a=[$(cat $T/a/same.txt)] b=[$(cat $T/b/same.txt)]"; }
docs(){ osascript -e 'tell application "TextEdit" to get {path, modified, text} of documents' 2>&1; }
edit(){ osascript -e "tell application \"TextEdit\" to set text of (first document whose path is \"$T/$1/same.txt\") to \"$2\"" 2>&1; }
save(){ osascript -e "with timeout of ${4:-5} seconds" -e "tell application \"TextEdit\" to save (every document whose path is \"$T/$1/same.txt\" and text is \"$2\")" -e "end timeout" 2>&1; print "exit $?"; }
for persist in true false; do
  say_ "persistence=$persist"; fresh $persist; docs
  say_ "edit both, wait: does TextEdit save alone?"; edit a draftA; edit b draftB; disk; sleep 1; docs; sleep 25; disk; open -a Finder; sleep 3; disk; docs
done
say_ "scripted save of background document a"; fresh false; edit a draftA; edit b draftB; save a draftA; disk; docs
say_ "same command again"; m=$(stat -f %Fm $T/a/same.txt); save a draftA; print "rewritten: $([[ $m == $(stat -f %Fm $T/a/same.txt) ]] && print no || print yes)"
say_ "text no longer matches"; save b other; disk
say_ "case or accent folding: draftb versus draftB"; save b draftb; disk
say_ "menu save with b in front"; fresh false; edit a draftA; edit b draftB; osascript -e 'tell application "System Events" to tell process "TextEdit" to click menu item "Save" of menu "File" of menu bar 1' 2>&1; sleep 1; disk
say_ "file changed by another program first"; fresh false; edit a draftA; sleep 1.1; print -n outside > $T/a/same.txt; time save a draftA; disk; screencapture -x /tmp/conflict.png
osascript -e 'tell application "System Events" to tell process "TextEdit" to get {name, subrole, count of sheets} of windows' 2>&1
say_ "TextEdit frozen, 2 second timeout, then resumed: does the save arrive late?"; fresh false; edit a draftA; p=$(pgrep -x TextEdit); kill -STOP $p; time save a draftA x 2; disk; kill -CONT $p; sleep 2; disk
say_ "dictionary"; sdef /System/Applications/TextEdit.app | grep -E '<(command|property|class) ' | cut -c1-150
