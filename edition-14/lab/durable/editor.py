"""Neovim save driver. editor.lua runs inside the editor, serves a socket with four calls and checks the whole record there."""
from geany import Geany,call
class Editor(Geany):
    """Same protocol as the Geany receiver. Only the settle arguments and the rule name differ."""
    rule='lab.editor.save'
    def outcome(self,op,g,before,cancel):return self.read(self.ask('settle',op,cancel,before['instance']))
