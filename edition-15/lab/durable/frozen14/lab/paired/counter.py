"""Real GTK controls on a private X server. Synthetic application logic."""
import os,sys,json
from pathlib import Path
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk,GLib

class Fixture:
    def __init__(self):
        self.win=Gtk.Window(title='Private counters')
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.win.add(box)
        self.buttons=[Gtk.Button(label=v) for v in ('unassigned','decoy')]
        self.labels=[Gtk.Label(label="0"),Gtk.Label(label="0")]
        self.waiting=[]
        self.hold=False
        for b,l in zip(self.buttons,self.labels):
            box.add(b)
            box.add(l)
            b.connect('clicked',self.receive,l)
        self.win.show_all()
    def reset(self,key,hold):
        assert not self.waiting
        self.buttons[0].set_label(key)
        for label in self.labels:label.set_text('0')
        self.hold=hold
    def receive(self,button,label):
        if self.hold:self.waiting.append((button.get_label(),button,label))
        else:self.increment(label)
    def increment(self,label):
        label.set_text(str(int(label.get_text())+1))
    def drain(self):
        self.hold=False
        while self.waiting:
            key,button,label=self.waiting.pop(0)
            assert button.get_label()==key
            self.increment(label)

class Observe:
    """Separate signal handlers. No calls from the application or policy."""
    def __init__(self,app):
        self.app=app
        self.start()
        for b,l in zip(app.buttons,app.labels):
            b.connect_after('clicked',self.invoked)
            l.connect('notify::label',self.changed,b)
    def invoked(self,b):
        self.clicks.append(b.get_label())
    def changed(self,label,pspec,b):
        self.changes.append([b.get_label(),self.prior[label]])
        self.prior[label]=int(label.get_text())
    def start(self):
        self.prior={l:int(l.get_text()) for l in self.app.labels}
        self.clicks=[]
        self.changes=[]
    def read(self):
        return dict(clicks=self.clicks,changes=self.changes,
                    key=self.app.buttons[0].get_label(),values=[int(x.get_text()) for x in self.app.labels],
                    pending=len(self.app.waiting))

def main():
    assert Path.cwd()==Path(os.environ["HOME"]) and Path.cwd().name.startswith('mousepad-study-')
    app=Fixture()
    obs=Observe(app)
    def read(ch,condition):
        line=sys.stdin.readline()
        if not line:
            Gtk.main_quit()
            return False
        cmd,*args=json.loads(line)
        if cmd=='reset':
            app.reset(*args)
            obs.start()
        elif cmd=='drain':app.drain()
        elif cmd!='trace':raise ValueError(cmd)
        print(json.dumps(obs.read()),flush=True)
        return True
    GLib.io_add_watch(sys.stdin,GLib.IO_IN|GLib.IO_HUP,read)
    Gtk.main()

if __name__=='__main__':main()
