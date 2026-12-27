/* Geany 2.0 laboratory plug-in. This is fixture code for a private instance.
 * It has no public listener, free-form command evaluator or caller-supplied path.
 * Do not install. The test injector can deliberately change a scratch buffer. */
#include <geanyplugin.h>
#include <stdio.h>
#include <string.h>
#include <glib/gstdio.h>
#include <sys/stat.h>
#include <unistd.h>

GeanyPlugin *geany_plugin;
GeanyData *geany_data;
PLUGIN_VERSION_CHECK(247)
PLUGIN_SET_INFO("Document lab", "Two scratch documents", "1", "CU lab")

static guint saved_id, tick, at_bind, hook_calls;
static gchar *left, *right, *base, *p1, *p2;
static GStatBuf st;
static gboolean injected, spent;
static GeanyDocument *find(const gchar *path) {return document_find_by_filename(path);}
static gboolean same(GeanyDocument *d,const gchar *wanted) {
    if(!d || !wanted || sci_get_length(d->editor->sci)!=(int)strlen(wanted))return FALSE;
    gchar *s=sci_get_contents(d->editor->sci,-1);
    gboolean ok=g_strcmp0(s,wanted)==0;
    g_free(s);
    return ok;
}
static gboolean changed(GObject *obj,GeanyEditor *ed,SCNotification *nt,gpointer data) {
    if(ed->document && ed->document->id==saved_id && nt->nmhdr.code==SCN_MODIFIED &&
        nt->modificationType & (SC_MOD_INSERTTEXT | SC_MOD_DELETETEXT))tick++;
    return FALSE;
}
static void hook(GObject *o, GeanyDocument *d, gpointer data) {
    hook_calls++;
    if(injected && d && d->id==saved_id) {
        injected=FALSE;
        sci_set_text(d->editor->sci,"changed in hook\n");
    }
}
static const gchar *run(gchar *cmd) {
    GeanyDocument *a=find(left),*b=find(right);
    if(!strcmp(cmd,"stage")) {
        if(!a || !b || !same(a,"L\n") || !same(b,"R\n"))return "notready";
        if(saved_id)return "already";
        saved_id=a->id;
        base=g_strdup("L\n");
        if(g_lstat(left,&st)!=0 || !S_ISREG(st.st_mode))return "stat";
        sci_set_text(b->editor->sci,p2);
        sci_set_text(a->editor->sci,p1);
        gtk_notebook_set_current_page(GTK_NOTEBOOK(geany_data->main_widgets->notebook),document_get_notebook_page(a));
        at_bind=tick;
        return same(a,p1)&&same(b,p2)?"bound":"badbind";
    }
    if(!saved_id)return "unbound";
    if(!strcmp(cmd,"peek"))return "read";
    if(!strcmp(cmd,"edit") && a){sci_set_text(a->editor->sci,"newer\n");return "edited";}
    if(!strcmp(cmd,"restore") && a){sci_set_text(a->editor->sci,p1);return "restored";}
    if(!strcmp(cmd,"reopen") && a){
        /* Test-only discard on a disposable draft. */
        document_set_text_changed(a,FALSE);
        if(!document_close(a))return "close_failed";
        a=document_open_file(left,FALSE,NULL,NULL);
        if(!a)return "open_failed";
        sci_set_text(a->editor->sci,p1);
        return "reopened";
    }
    if(!strcmp(cmd,"arm")){injected=TRUE;return "armed";}
    if(!strcmp(cmd,"bom") && a){a->has_bom=TRUE;return "bom";}
    if(spent)return "spent";
    /* Negative controls deliberately omit checks, but target only one of the
       two private fixture documents. */
    if(!strcmp(cmd,"current"))a=document_get_current();
    else if(!strcmp(cmd,"lookup"))a=find(left);
    else if(!strcmp(cmd,"direct") || !strcmp(cmd,"checked")){
        a=document_find_by_id(saved_id);
        if(!a || !a->is_valid || a->id!=saved_id)return "identity";
        if(!strcmp(cmd,"checked")) {
            if(tick!=at_bind || !same(a,p1))return "revision";
            if(g_strcmp0(a->encoding,"UTF-8") || a->has_bom || a->readonly || !a->changed)return "format";
            gchar *v=NULL;
            gsize n=0;
            GStatBuf now;
            gboolean ok=!g_strcmp0(a->file_name,left) && !g_strcmp0(a->real_path,left) &&
              g_lstat(left,&now)==0 && S_ISREG(now.st_mode) && now.st_dev==st.st_dev &&
              now.st_ino==st.st_ino && now.st_nlink==1 && g_file_get_contents(left,&v,&n,NULL)
              && n==strlen(base) && !memcmp(base,v,n);
            g_free(v);
            if(!ok)return "destination";
        }
    } else return "unsupported";
    if(!a || (a!=find(left) && a!=find(right)))return "unknown";
    spent=TRUE;
    return document_save_file(a,FALSE)?"accepted":"refused";
}
static gboolean receive(GIOChannel *channel,GIOCondition cond,gpointer arg){
    gchar *line=NULL;
    if(g_io_channel_read_line(channel,&line,NULL,NULL,NULL)!=G_IO_STATUS_NORMAL)return FALSE;
    const gchar *reply=run(g_strchomp(line));
    GeanyDocument *a=find(left),*b=find(right),*cur=document_get_current();
    printf("LAB %s %u %u %u %u %u %u %u %u %u %u %u\n",reply,saved_id,
      a?a->id:0,b?b->id:0,cur?cur->id:0,tick,at_bind,hook_calls,
      same(a,p1),same(b,p2),a?a->changed:0,b?b->changed:0);
    fflush(stdout);
    g_free(line);
    return TRUE;
}
static guint listener;
void plugin_init(GeanyData *data){
    const gchar *home=g_getenv("HOME");
    if(!home || !g_str_has_prefix(home,"/tmp/mousepad-study-") || !g_getenv("CU_FIXTURE") ||
        g_strcmp0(g_getenv("CU_FIXTURE"),home) || !g_file_test(".lab-only",G_FILE_TEST_IS_REGULAR))return;
    left=g_build_filename(home,"left","same.txt",NULL);
    right=g_build_filename(home,"right","same.txt",NULL);
    p1=g_strdup(g_getenv("DRAFT"));
    p2=g_strdup("other\n");
    plugin_signal_connect(geany_plugin,NULL,"editor-notify",FALSE,G_CALLBACK(changed),NULL);
    plugin_signal_connect(geany_plugin,NULL,"document-before-save",FALSE,G_CALLBACK(hook),NULL);
    GIOChannel *ch=g_io_channel_unix_new(STDIN_FILENO);
    listener=g_io_add_watch(ch,G_IO_IN,receive,NULL);
    g_io_channel_unref(ch);
}
void plugin_cleanup(void){
    if(listener)g_source_remove(listener);
    g_free(left);g_free(right);g_free(base);g_free(p1);g_free(p2);
}
