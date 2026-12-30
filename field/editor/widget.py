"""Private two-draft application. Only the controller pipe can dismiss informational sheets."""
import sys,os,json,socket
from pathlib import Path
from PyQt5.QtWidgets import QApplication,QTabWidget,QPlainTextEdit,QMessageBox
from PyQt5.QtCore import QMimeData,QSocketNotifier
from PyQt5.QtGui import QTextCursor
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'journey'))
from adapters import LockedDocument
from desk import seen
root=Path.cwd()
assert root.parent==Path(__file__).resolve().parent and root.name.startswith('desk-')
job,case,route,pos=sys.argv[1:]
app=QApplication([])
assert app.platformName()=='offscreen'
path=root/'notes'
base=seen(path)
ref='NW-2042'
suffix=ref+'\n'
tabs=QTabWidget()
a,b=QPlainTextEdit(),QPlainTextEdit()
for w in ([a,b] if pos=='0' else [b,a]):
    tabs.addTab(w,'Agenda')
a.setPlainText('Agenda\nMy draft\n')
b.setPlainText('Earlier agenda\nOther draft\n')
tabs.setCurrentWidget(b)
tabs.show()
b.setFocus()
cb=app.clipboard()
changes=[]
focus=[]
calls=[]
reads=set()
dialog=None
def clip(text,kind):
    m=QMimeData()
    m.setText(text)
    m.setHtml('<p>'+text+'</p>')
    m.setData('application/x-lab',kind.encode())
    cb.setMimeData(m)
def state():
    m=cb.mimeData()
    return [m.text(),m.html(),bytes(m.data('application/x-lab')).decode()]
clip('Original','start')
app.processEvents()
cb.dataChanged.connect(lambda:changes.append(state()))
app.focusChanged.connect(lambda old,new:focus.append('peer' if new==b else 'target' if new==a else 'other'))
def modal(before):
    global dialog
    dialog=QMessageBox(QMessageBox.Question if before else QMessageBox.Information,'Review',
        'Overwrite?' if before else 'Review changes',QMessageBox.Yes|QMessageBox.No if before else QMessageBox.Close,tabs)
    dialog.setModal(True)
    dialog.show()
def evidence():
    disk=path.read_text()
    live=a.toPlainText()
    return dict(same_document=tabs.indexOf(a)>=0 and seen(path)==base,
          prompt_cleared=app.activeModalWidget() is None,
          draft_preserved=live=='Agenda\nMy draft\n'+suffix and disk=='Agenda\n'+suffix,
          disk_count=disk.splitlines().count(ref),live_count=live.splitlines().count(ref))
def plugin():
    a.appendPlainText('Plugin')
def insert():
    if case=='dialog_before':
        modal(True)
        return 'review'
    if case=='reorder':tabs.tabBar().moveTab(0,1)
    if case=='draft_before':plugin()
    if a.toPlainText()!='Agenda\nMy draft\n':return 'no delivery'
    status=LockedDocument(str(path),base).add(ref)
    if status:return 'no delivery' if status.name=='REFUSED' else 'unknown'
    if case=='dialog_file':
        modal(True)
        return 'review'
    if case=='draft_after':
        plugin()
        return 'unknown'
    direct=route=='direct'
    if not direct:
        clip(suffix,'temporary')
        generation=len(changes)
    if case=='clip_before':clip('Elsewhere','outside')
    cursor=a.textCursor()
    cursor.movePosition(QTextCursor.End)
    if direct:cursor.insertText(suffix)
    elif len(changes)==generation and state()==[suffix,'<p>'+suffix+'</p>','temporary']:
        a.setTextCursor(cursor)
        a.paste()
    if case in ('clip_after','same_text'):clip(suffix if case=='same_text' else 'Elsewhere','outside')
    if not direct and (route=='restore' or len(changes)==generation and state()==changes[generation-1]):
        clip('Original','start')
    if case=='late_draft':plugin()
    if case=='late_file':
        with path.open('a') as f:f.write('Outside\n')
    if case=='closed_tab':tabs.removeTab(tabs.indexOf(a))
    if case in ('review_open','review_closed','lost_review','lost_cleared'):
        modal(False)
        return 'review'
    return 'verified' if all(evidence().values()) else 'unknown'
server=socket.socket(socket.AF_UNIX)
server.bind('review.sock')
server.listen()
def request(*_):
    with server.accept()[0] as s:
        s.settimeout(3)
        with s.makefile('rb') as f:q=json.loads(f.readline(4096))
        verb=q.pop('op')
        if q.get('read_id') in reads or q!=dict(read_id=q.get('read_id'),job=job,document=str(path),identity=base,reference=ref):return
        reads.add(q['read_id'])
        if verb=='append' and not calls:
            calls.append(verb)
            reply=dict(result=insert())
            if case.startswith('lost_'):return
        elif verb=='inspect':
            calls.append(verb)
            reply=evidence()
        else:return
        s.sendall(json.dumps(dict(query=q,**reply)).encode()+b'\n')
def send():
    print(json.dumps(dict(live=a.toPlainText(),peer=b.toPlainText(),attached=tabs.indexOf(a)>=0,
        front=tabs.currentWidget()==b,focused=b.hasFocus(),position=tabs.indexOf(a),cursor=a.textCursor().position(),
        changes=changes,focus=focus,clipboard=state(),calls=calls,modal=app.activeModalWidget() is not None)),flush=True)
def operator(*_):
    cmd=sys.stdin.readline().strip()
    if cmd=='close-review':
        assert case in ('review_closed','lost_cleared') and dialog.standardButtons()==QMessageBox.Close
        dialog.close()
    elif cmd=='after-reply':
        assert case.startswith('post_') and calls==['append']
        if case=='post_edit':plugin()
        elif case=='post_dialog':modal(True)
        elif case=='post_close':tabs.removeTab(tabs.indexOf(a))
        elif case=='post_reorder':tabs.tabBar().moveTab(0,1)
        elif case=='post_disk':path.write_text('Outside edit\n')
        else:assert case=='post_stable'
        app.processEvents()
    elif cmd!='read':return app.quit()
    send()
listeners=[]
for fd,fn in [(0,operator),(server.fileno(),request)]:
    n=QSocketNotifier(fd,QSocketNotifier.Read)
    n.activated.connect(fn)
    listeners.append(n)
send()
app.exec()
