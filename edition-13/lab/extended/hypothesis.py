"""Read-only hypothesis for the registered two-document experiment."""
def predict(same_ref,old_readable,old_name,acquired,selected):
    if not old_readable:return 'none'
    if old_name!='Save':return 'unknown'
    return selected if same_ref else acquired

