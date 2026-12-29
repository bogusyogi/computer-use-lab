"""Offscreen Qt editor fixture. The controller on stdin owns the test oracle."""
import json,os,sys
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
from PyQt5.QtWidgets import QApplication,QTabWidget,QPlainTextEdit,QMessageBox
from PyQt5.QtCore import QT_VERSION_STR
app=QApplication([])
assert app.platformName()=='offscreen'
app.clipboard().setText('private fixture clipboard')
folder=Path(sys.argv[1])
tabs=QTabWidget()
editors={}
for file in ('notes','old'):
    edit=QPlainTextEdit()
    edit.setPlainText((folder/file).read_text())
    edit.moveCursor(edit.textCursor().End)
    edit.insertPlainText('My draft\n' if file=='notes' else 'Other draft\n')
    editors[file]=edit
    tabs.addTab(edit,'Northwind')
tabs.show()
tabs.setCurrentIndex(1);editors['old'].setFocus()
app.processEvents()
target=editors['notes']
original=(folder/'notes').read_text()
saved=None
def report(result):
    app.processEvents()
    print(json.dumps(dict(result=result,clipboard_intact=app.clipboard().text()=='private fixture clipboard',qt=QT_VERSION_STR,focus=editors['old'].hasFocus(),
        old=editors['old'].toPlainText(),live=target.toPlainText(),active=tabs.currentIndex(),
        active_is_target=tabs.currentWidget()==target)),flush=True)
import socket
listener=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
listener.bind(str(folder/'editor.sock'))
listener.listen(1)
report('ready')
for line in sys.stdin:
    action=line.strip()
    if action=='close':break
    bound=action.startswith('bound_')
    action=action.removeprefix('bound_')
    revision=target.document().revision()
    if action=='modal':
        modal=QMessageBox(QMessageBox.Question,'Existing file','Overwrite?',QMessageBox.Yes|QMessageBox.No,tabs)
        modal.setModal(True);modal.show();app.processEvents()
    if action=='reorder':tabs.tabBar().moveTab(0,1)
    if action=='callback':target.appendPlainText('Callback draft')
    if bound:
        report('armed')
        listener.settimeout(35)
        for turn in range(2 if action.endswith('recover') else 1):
            with listener.accept()[0] as channel,channel.makefile('rwb') as io:
                def ready():
                    return (tabs.indexOf(target)>=0 and app.activeModalWidget() is None
                        and target.document().revision()==revision)
                before=None
                for line in io:
                    op,ref=json.loads(line)
                    text=(folder/'notes').read_text()
                    if op=='merge' and action=='late':target.appendPlainText('Callback draft')
                    result='hold'
                    if op=='check' and ready() and saved is None:
                        if text.startswith(original) and ref not in text.splitlines() and ref not in target.toPlainText().splitlines():
                            before=text
                            result='ready'
                    elif op=='check' and saved is not None and app.activeModalWidget() is None:
                        if tabs.indexOf(target)>=0 and saved==(ref,text,target.toPlainText()):
                            result='present'
                    elif op=='merge' and before is not None and ready() and text==before+('' if before.endswith('\n') else '\n')+ref+'\n':
                        from PyQt5.QtGui import QTextCursor
                        cursor=target.textCursor()
                        cursor.movePosition(QTextCursor.End)
                        cursor.insertText(('' if target.toPlainText().endswith('\n') else '\n')+text[len(original):])
                        if target.toPlainText().splitlines().count(ref)==1:
                            saved=(ref,text,target.toPlainText())
                            result='verified'
                    io.write((result+'\n').encode());io.flush()
        continue
    if action=='inspect':report('inspected');continue
    current=(folder/'notes').read_text()
    if app.activeModalWidget() is not None:report('held for user');continue
    if tabs.indexOf(target)<0 or action=='callback' or current!='Initial\nOutside edit\nNW-2042\n':
        report('conflict');continue
    # Declared integration for this fixture only. Preserve unsaved edits in memory.
    target.appendPlainText('Outside edit\nNW-2042')
    report('merged')
