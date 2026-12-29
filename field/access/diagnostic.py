"""Test public AT-SPI with fictional applications, on a new desktop-free session only."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent


def isolated(command,seconds=60):
    with tempfile.TemporaryDirectory(dir=HERE.parents[1],prefix='a') as root:
        env=dict(HOME=root,PATH='/usr/bin:/bin',LANG='C.UTF-8',XDG_RUNTIME_DIR=root,XDG_CONFIG_HOME=root,
                 DBUS_SYSTEM_BUS_ADDRESS='unix:path='+root+'/unused',GIO_USE_VFS='local',
                 XDG_CACHE_HOME=root,TMPDIR=root,QT_QPA_PLATFORM='offscreen',
                 QT_LINUX_ACCESSIBILITY_ALWAYS_ON='1',QT_ACCESSIBILITY='1',NO_AT_BRIDGE='0')
        subprocess.run(['/usr/bin/dbus-run-session','--',*command],check=True,env=env,timeout=seconds)


def require_private():
    if ('DISPLAY' in os.environ or 'WAYLAND_DISPLAY' in os.environ or
            os.environ.get('QT_QPA_PLATFORM')!='offscreen' or not os.environ.get('DBUS_SESSION_BUS_ADDRESS') or
            Path(os.environ['XDG_RUNTIME_DIR']).parent!=HERE.parents[1] or
            os.environ['XDG_RUNTIME_DIR']!=os.environ['HOME']):
        raise ValueError('private fixture session required')
    if not __debug__:raise RuntimeError('assertions required')


def bus():
    require_private()
    from gi.repository import Gio
    session=Gio.bus_get_sync(Gio.BusType.SESSION,None)
    addr=session.call_sync('org.a11y.Bus','/org/a11y/bus','org.a11y.Bus','GetAddress',
                    None,None,Gio.DBusCallFlags.NONE,4000,None).unpack()[0]
    os.environ['AT_SPI_BUS_ADDRESS']=addr
    return Gio.DBusConnection.new_for_address_sync(addr,
        Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT|Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,None,None)


def private(python):
    from gi.repository import Gio
    import time
    import select
    a=bus()
    def children():
        return a.call_sync('org.a11y.atspi.Registry','/org/a11y/atspi/accessible/root',
              'org.a11y.atspi.Accessible','GetChildren',None,None,Gio.DBusCallFlags.NONE,3000,None).unpack()[0]
    assert not children()
    for child in ['qt','browser']:
        with subprocess.Popen(['/usr/bin/python3' if child=='qt' else python,'-B',__file__,child],
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as c:
            try:
                assert select.select([c.stdout],[],[],15)[0] and c.stdout.readline().strip()=='ready'
                deadline=time.monotonic()+2
                while not children() and time.monotonic()<deadline:time.sleep(.04)
                print(child,len(children()),'accessible roots')
            finally:
                if c.poll() is None:
                    c.stdin.write('done\n')
                    c.stdin.flush()
                    c.wait(timeout=6)


if __name__=='__main__':
    if len(sys.argv)>1:require_private()
    if len(sys.argv)==1:isolated(['/usr/bin/python3','-B',__file__,'private',sys.executable])
    elif sys.argv[1]=='private':private(sys.argv[2])
    elif sys.argv[1]=='qt':
        from PyQt5.QtWidgets import QApplication,QPushButton
        from PyQt5.QtCore import QSocketNotifier
        app=QApplication([])
        widget=QPushButton('Northwind')
        widget.show()
        notifier=QSocketNotifier(0,QSocketNotifier.Read)
        notifier.activated.connect(lambda *_:app.quit())
        print('ready',flush=True)
        app.exec()
    elif sys.argv[1]=='browser':
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True,
                                       args=['--force-renderer-accessibility'])
            ctx=browser.new_context(service_workers='block',offline=True)
            ctx.route('**/*',lambda r:r.abort())
            p=ctx.new_page()
            p.set_content('<title>Fixture</title><button>Northwind</button>')
            assert 'Northwind' in p.locator('body').aria_snapshot()
            print('ready',flush=True)
            sys.stdin.readline()
            browser.close()
