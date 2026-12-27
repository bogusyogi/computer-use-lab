"""Print the exact versions used by the live studies. python3 -B environment.py > recorded/environment.json"""
import importlib.metadata as im,json,os,platform,sqlite3,subprocess as sp,sys
def out(*a):
    try:return sp.run(a,capture_output=True,text=True,timeout=20).stdout.strip().splitlines()[0]
    except (OSError,IndexError):return None
deb='xserver-xorg-core xserver-xorg-video-dummy xfwm4 at-spi2-core python3-gi libgtk-3-0t64 libatk-bridge2.0-0t64 gir1.2-gtk-3.0 mousepad locales dbus-x11 xauth x11-utils'.split()
def main():
    osr=dict(l.rstrip().split('=',1) for l in open('/etc/os-release') if '=' in l)
    return dict(os=osr['PRETTY_NAME'].strip('"'),platform=platform.platform(),python=sys.version.split()[0],sqlite=sqlite3.sqlite_version,
        browser=out(os.environ.get('CU_CHROMIUM','/usr/bin/chromium'),'--version'),neovim=out(os.environ.get('CU_NVIM','nvim'),'--version'),
        pandoc=out('pandoc','--version'),node=out('node','--version'),gi_python=out(os.environ.get('CU_GI_PYTHON','/usr/bin/python3'),'--version'),
        python_packages={p:im.version(p) for p in ('jsonschema','playwright','numpy','scikit-learn','PyYAML','mcp')},
        debian_packages={p:out('dpkg-query','-W','-f=${Version}',p) for p in deb})
if __name__=='__main__':print(json.dumps(main(),indent=1))
