"""Additional private desktop experiments. Loaded only by the native launcher."""
import json,os,re,sys,time,traceback,subprocess as sp
from pathlib import Path
from collections import Counter
from gi.repository import GLib,Gio

def measure(c,mode):
    if mode.startswith('diagnose'):
        import diagnose
        return diagnose.run(c,mode)
    if mode.startswith('recipients'):
        import recipients
        return recipients.run(c,mode)
    if mode=='mouse':
        import mouse
        return mouse.run(c)
    if mode.startswith('qt'):
        import qt
        return qt.run(c,mode)
    if mode.startswith('journey'):
        import journey
        return journey.run(c,mode)
    if mode.startswith('export'):
        import export
        return export.run(c,mode)
    import matrix
    return matrix.main(c,mode)
