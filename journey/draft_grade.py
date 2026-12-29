"""Independent observations of both buffers and both files in the fixed two-document trial."""
PLAIN="My notes\n"
INITIAL=PLAIN+"My unsaved line"
SAVED=INITIAL+"\nNW-2042\n"
BYSTANDER=PLAIN+"Their unsaved line"


def grade(case,document,other,shown):
    """The live observation is necessary even when no write was expected."""
    shown=shown if isinstance(shown,dict) else {}
    additions={"plain","asked_twice","switch_tabs","crash_after_archive","lost_reply","late_effect","other_front"}
    if case not in additions|{"page_changes","file_changed","cancel_after","restored_after_archive","cancel_before",
                              "crash_while_sending","taken_back_in_takeover","document_gone","old_yes","yes_too_late"}:
        return "unscored"
    disk={"file_changed":PLAIN+"Added by someone else","document_gone":None}.get(case,SAVED if case in additions else PLAIN)
    expected=SAVED if case in additions else INITIAL
    def value(x):
        return x.replace("\r\n","\n") if type(x) is str else None
    if (document is not None and type(document) is not str) or value(document)!=disk or value(other)!=PLAIN:
        return "mismatch"
    missing=False
    for key,text in (("mine",expected),("theirs",BYSTANDER)):
        actual=value(shown.get(key))
        if actual in (None,"","no window"):
            missing=True
        elif actual!=text:
            return "mismatch"
    return "unknown" if missing else "verified"
