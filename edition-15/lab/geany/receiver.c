/* Geany plug-in: the receiver for one save route. It checks a whole driver record and saves in one turn of Geany's main loop.
 * The socket in CU_SOCKET answers look, save, settle and verify, and nothing else.
 * CU_LAB_SOCKET, set only by the lab host, binds records and changes the editor. A real deployment leaves it unset.
 * Build: cc -shared -fPIC receiver.c $(pkg-config --cflags --libs geany json-glib-1.0) */
#include <geanyplugin.h>
#include <glib/gstdio.h>
#include <gio/gio.h>
#include <gio/gunixsocketaddress.h>
#include <json-glib/json-glib.h>
#include <fcntl.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static GeanyPlugin *geany_plugin;
static GeanyData *geany_data;
static char *instance;
static GHashTable *lives, *ticks, *done, *begun, *cancelled;
static GSocketService *driver_service, *lab_service;
static const char *skip; /* negative controls only: the one guard to leave out */

static int on(const char *guard) { return !skip || !strstr(skip, guard); }
static char *sha_bytes(const char *p, gsize n) { return g_compute_checksum_for_data(G_CHECKSUM_SHA256, (const guchar *)p, n); }
/* Opening a pipe would block the main loop for ever and a device could fill memory. Only a bounded regular file is read. */
#define LARGEST (64 * 1024 * 1024)
static char *sha_file(const char *path) {
  int fd = g_open(path, O_RDONLY | O_NONBLOCK, 0);
  struct stat s;
  if (fd < 0) return g_strdup("");
  if (fstat(fd, &s) || !S_ISREG(s.st_mode) || s.st_size > LARGEST) { close(fd); return g_strdup(""); }
  GChecksum *sum = g_checksum_new(G_CHECKSUM_SHA256);
  guchar chunk[65536];
  ssize_t n;
  gint64 total = 0;
  while ((n = read(fd, chunk, sizeof chunk)) > 0 && (total += n) <= LARGEST) g_checksum_update(sum, chunk, n);
  close(fd);
  char *h = g_strdup(n ? "" : g_checksum_get_string(sum));
  g_checksum_free(sum);
  return h;
}
static char *text_of(GeanyDocument *doc) { return sci_get_contents(doc->editor->sci, -1); }
static gsize strlen_of(GeanyDocument *doc) {
  char *t = text_of(doc);
  gsize n = strlen(t);
  g_free(t);
  return n;
}
static char *sha_doc(GeanyDocument *doc) {
  char *t = text_of(doc), *h = sha_bytes(t, strlen(t));
  g_free(t);
  return h;
}
static const char *life(guint id) {
  char *l = g_hash_table_lookup(lives, GUINT_TO_POINTER(id));
  if (!l) {
    l = g_strdup_printf("%s:%u:%" G_GINT64_FORMAT, instance, id, g_get_monotonic_time());
    g_hash_table_insert(lives, GUINT_TO_POINTER(id), l);
  }
  return l;
}
static gint64 tick(guint id) { return GPOINTER_TO_INT(g_hash_table_lookup(ticks, GUINT_TO_POINTER(id))); }
static void ended(GObject *o, GeanyDocument *doc, gpointer d) { g_hash_table_remove(lives, GUINT_TO_POINTER(doc->id)); }
static gboolean notified(GObject *o, GeanyEditor *editor, SCNotification *n, gpointer d) {
  if (n->nmhdr.code == SCN_MODIFIED && (n->modificationType & (SC_MOD_INSERTTEXT | SC_MOD_DELETETEXT)))
    g_hash_table_insert(ticks, GUINT_TO_POINTER(editor->document->id), GINT_TO_POINTER(tick(editor->document->id) + 1));
  return FALSE;
}
/* Handlers cannot be named, but GObject can find them one at a time: block each found one to reach the next, then unblock all. */
static int handlers(const char *name) {
  guint signal = g_signal_lookup(name, G_OBJECT_TYPE(geany_data->object));
  gulong found[64];
  int n = 0;
  while (n < 64 && (found[n] = g_signal_handler_find(geany_data->object, G_SIGNAL_MATCH_ID | G_SIGNAL_MATCH_UNBLOCKED, signal, 0, NULL, NULL, NULL)))
    g_signal_handler_block(geany_data->object, found[n++]);
  for (int i = 0; i < n; i++) g_signal_handler_unblock(geany_data->object, found[i]);
  return n;
}
/* Geany's own handlers are present when this plug-in starts. Anything added later is a hook nobody qualified.
 * Handlers that another plug-in connected earlier would be counted as Geany's, so the lab loads this plug-in alone. */
static int own_before, own_after;
static int hooked(void) { return handlers("document-before-save") > own_before || handlers("document-save") > own_after; }
static int transforms(void) {
  GeanyFilePrefs *p = geany_data->file_prefs;
  return p->final_new_line || p->strip_trailing_spaces || p->replace_tabs || p->ensure_convert_new_lines;
}
static int modal(void) {
  int found = 0;
  GList *all = gtk_window_list_toplevels();
  for (GList *i = all; i; i = i->next)
    if (gtk_widget_get_visible(i->data) && gtk_window_get_modal(i->data)) found = 1;
  g_list_free(all);
  return found;
}
static JsonNode *identity(const char *path) {
  struct stat s;
  JsonBuilder *b = json_builder_new();
  json_builder_begin_object(b);
  if (path && !lstat(path, &s)) {
    char *real = realpath(path, NULL);
#define F(k, v) json_builder_set_member_name(b, k), json_builder_add_int_value(b, (gint64)(v))
    json_builder_set_member_name(b, "type");
    json_builder_add_string_value(b, S_ISREG(s.st_mode) ? "file" : "other");
    F("dev", s.st_dev); F("inode", s.st_ino); F("links", s.st_nlink); F("mode", s.st_mode); F("size", s.st_size);
    F("mtime_s", s.st_mtim.tv_sec); F("mtime_ns", s.st_mtim.tv_nsec);
    json_builder_set_member_name(b, "real");
    json_builder_add_string_value(b, real ? real : "");
    free(real);
  }
  json_builder_end_object(b);
  JsonNode *r = json_builder_get_root(b);
  g_object_unref(b);
  return r;
}
static JsonObject *obj(JsonObject *o, const char *k) { return json_object_get_object_member(o, k); }
static const char *str(JsonObject *o, const char *k) { return json_object_get_string_member(o, k); }
static gint64 num(JsonObject *o, const char *k) { return json_object_get_int_member(o, k); }

static const char *check(JsonObject *r) {
  if (strcmp(str(obj(r, "recipient"), "instance"), instance)) return "instance";
  GeanyDocument *doc = document_find_by_id(num(obj(r, "recipient"), "document"));
  if (!doc || !doc->is_valid) return "lifetime";
  if (on("lifetime") && g_strcmp0(g_hash_table_lookup(lives, GUINT_TO_POINTER(doc->id)), str(obj(r, "recipient"), "lifetime"))) return "lifetime";
  /* Everything below reads the buffer as a C string. A NUL would cut the text short, so such a draft is refused. */
  if (on("format") && (gsize)sci_get_length(doc->editor->sci) != strlen_of(doc)) return "format";
  if (on("revision")) {
    char *h = sha_doc(doc);
    int bad = tick(doc->id) != num(obj(r, "revision"), "tick") || strcmp(h, str(obj(r, "revision"), "draft"));
    g_free(h);
    if (bad) return "revision";
  }
  JsonObject *dest = obj(r, "destination");
  if (on("path") && g_strcmp0(doc->file_name, str(dest, "path"))) return "path";
  if (on("format") && (g_strcmp0(doc->encoding, "UTF-8") || doc->has_bom || doc->readonly || transforms())) return "format";
  if (on("hooks") && hooked()) return "hooks";
  if (modal()) return "modal";
  if (on("destination")) {
    JsonNode *now = identity(doc->file_name);
    JsonObject *o = json_node_get_object(now);
    char *h = sha_file(str(dest, "path"));
    int bad = !json_object_has_member(o, "type") || strcmp(str(o, "type"), "file") || num(o, "links") != 1 ||
              !json_node_equal(now, json_object_get_member(dest, "identity")) || strcmp(h, str(dest, "before"));
    g_free(h);
    json_node_unref(now);
    if (bad) return "destination";
  }
  return NULL;
}
/* Every other open document: its draft, its flag and its file. */
static char *others(GeanyDocument *self) {
  GString *s = g_string_new(NULL);
  guint i;
  foreach_document(i) {
    GeanyDocument *d = documents[i];
    if (d == self) continue;
    char *a = sha_doc(d), *f = d->file_name ? sha_file(d->file_name) : g_strdup("");
    g_string_append_printf(s, "%u:%s:%d:%s:%s;", d->id, a, d->changed, d->file_name ? d->file_name : "", f);
    g_free(a);
    g_free(f);
  }
  return g_string_free(s, FALSE);
}
static int applied(JsonObject *r) {
  GeanyDocument *doc = document_find_by_id(num(obj(r, "recipient"), "document"));
  if (!doc || strcmp(str(obj(r, "recipient"), "instance"), instance) ||
      g_strcmp0(g_hash_table_lookup(lives, GUINT_TO_POINTER(doc->id)), str(obj(r, "recipient"), "lifetime")) || doc->changed) return 0;
  char *a = sha_doc(doc), *f = sha_file(str(obj(r, "destination"), "path"));
  int ok = !strcmp(a, str(obj(r, "revision"), "draft")) && !strcmp(f, str(obj(r, "serialization"), "bytes"));
  g_free(a);
  g_free(f);
  return ok;
}
static char *state(const char *s, const char *why, const char *record) {
  return record ? g_strdup_printf("{\"state\":\"%s\",\"record\":%s}", s, record)
                : why ? g_strdup_printf("{\"state\":\"%s\",\"why\":\"%s\"}", s, why) : g_strdup_printf("{\"state\":\"%s\"}", s);
}
static char *save(const char *op, JsonObject *r, gint64 deadline) {
  if (g_hash_table_contains(done, op)) return state("applied", NULL, g_hash_table_lookup(done, op));
  if (g_hash_table_contains(cancelled, op)) return state("never", NULL, NULL);
  if (g_hash_table_contains(begun, op)) return state("unverified", NULL, NULL);
  /* The caller stops waiting at the deadline. A request that sat behind a busy or modal editor must not act after it. */
  if (on("deadline") && g_get_monotonic_time() > deadline) { g_hash_table_add(cancelled, g_strdup(op)); return state("never", "expired", NULL); }
  const char *why = check(r);
  if (why) return state("refused", why, NULL);
  GeanyDocument *doc = document_find_by_id(num(obj(r, "recipient"), "document"));
  char *near = others(doc), *before = g_strdup(str(obj(r, "destination"), "before"));
  /* The checks above read whole files. Ask again, so a slow check cannot carry the save past the deadline. */
  if (on("deadline") && g_get_monotonic_time() > deadline) { g_hash_table_add(cancelled, g_strdup(op)); return state("never", "expired", NULL); }
  g_hash_table_add(begun, g_strdup(op)); /* From here silence is not proof of absence. */
  gboolean ok = document_save_file(doc, FALSE);
  char *bytes = sha_file(str(obj(r, "destination"), "path")), *after = others(doc), *out;
  if (!ok || strcmp(bytes, str(obj(r, "serialization"), "bytes")) || doc->changed || strcmp(near, after))
    out = state("unverified", NULL, NULL);
  else {
    char *rec = g_strdup_printf("{\"before\":\"%s\",\"after\":\"%s\",\"siblings_unchanged\":true}", before, bytes);
    g_hash_table_insert(done, g_strdup(op), rec);
    out = state("applied", NULL, rec);
  }
  g_free(near); g_free(after); g_free(before); g_free(bytes);
  return out;
}
/* Nothing from a socket is used before its type is checked. A wrong shape is an answer, never a crash. */
static int is_str(JsonNode *n) { return n && JSON_NODE_HOLDS_VALUE(n) && json_node_get_value_type(n) == G_TYPE_STRING; }
static int is_int(JsonNode *n) { return n && JSON_NODE_HOLDS_VALUE(n) && json_node_get_value_type(n) == G_TYPE_INT64; }
static int is_bool(JsonNode *n) { return n && JSON_NODE_HOLDS_VALUE(n) && json_node_get_value_type(n) == G_TYPE_BOOLEAN; }
static JsonObject *member_object(JsonObject *o, const char *k) {
  JsonNode *n = json_object_has_member(o, k) ? json_object_get_member(o, k) : NULL;
  return n && JSON_NODE_HOLDS_OBJECT(n) ? json_node_get_object(n) : NULL;
}
static int has_str(JsonObject *o, const char *k) { return json_object_has_member(o, k) && is_str(json_object_get_member(o, k)); }
static int has_int(JsonObject *o, const char *k) { return json_object_has_member(o, k) && is_int(json_object_get_member(o, k)); }
static int is_record(JsonNode *n) {
  if (!n || !JSON_NODE_HOLDS_OBJECT(n)) return 0;
  JsonObject *r = json_node_get_object(n), *who = member_object(r, "recipient"), *rev = member_object(r, "revision"),
             *dest = member_object(r, "destination"), *ser = member_object(r, "serialization");
  return who && rev && dest && ser && has_str(who, "instance") && has_int(who, "document") && has_str(who, "lifetime") && has_int(rev, "tick") &&
         has_str(rev, "draft") && has_str(dest, "path") && member_object(dest, "identity") && has_str(dest, "before") && has_str(ser, "bytes");
}
/* One letter for each argument: s string, i integer, b boolean, r record. */
static int fits(JsonArray *a, const char *shape) {
  if (json_array_get_length(a) != strlen(shape)) return 0;
  for (guint i = 0; shape[i]; i++) {
    JsonNode *n = json_array_get_element(a, i);
    if (!(shape[i] == 's' ? is_str(n) : shape[i] == 'i' ? is_int(n) : shape[i] == 'b' ? is_bool(n) : is_record(n))) return 0;
  }
  return 1;
}
static char *receiver_call(const char *call, JsonArray *a) {
  if (!strcmp(call, "look") && fits(a, "r")) {
    JsonObject *r = json_array_get_object_element(a, 0);
    if (applied(r)) return g_strdup("{\"state\":\"bound\",\"saved\":true}");
    const char *why = check(r);
    return why ? state("held", why, NULL) : g_strdup("{\"state\":\"bound\",\"saved\":false}");
  }
  if (!strcmp(call, "save") && fits(a, "sri"))
    return save(json_array_get_string_element(a, 0), json_array_get_object_element(a, 1), json_array_get_int_element(a, 2));
  if (!strcmp(call, "settle") && fits(a, "ss")) {
    const char *op = json_array_get_string_element(a, 0);
    if (g_strcmp0(json_array_get_string_element(a, 1), instance)) return state("lost", NULL, NULL);
    if (g_hash_table_contains(done, op)) return state("applied", NULL, g_hash_table_lookup(done, op));
    if (g_hash_table_contains(begun, op)) return state("unverified", NULL, NULL);
    g_hash_table_add(cancelled, g_strdup(op)); /* A save still waiting in the socket can never run now, so absence is proven. */
    return state("never", NULL, NULL);
  }
  if (!strcmp(call, "verify") && fits(a, "r")) {
    JsonObject *r = json_array_get_object_element(a, 0);
    char *f = sha_file(str(obj(r, "destination"), "path"));
    int ok = !strcmp(f, str(obj(r, "serialization"), "bytes"));
    g_free(f);
    return g_strdup_printf("{\"match\":%s}", ok ? "true" : "false");
  }
  return g_strdup("{\"error\":\"unknown_call\"}");
}
static char *quoted(const char *s) {
  JsonNode *n = json_node_alloc();
  json_node_init_string(n, s ? s : "");
  char *r = json_to_string(n, FALSE);
  json_node_unref(n);
  return r;
}
static char *bind_record(guint id) {
  GeanyDocument *doc = document_find_by_id(id);
  JsonNode *who = identity(doc->file_name);
  char *ident = json_to_string(who, FALSE), *draft = sha_doc(doc), *before = sha_file(doc->file_name),
       *path = quoted(doc->file_name), *l = quoted(life(id)), *enc = quoted(doc->encoding);
  char *r = g_strdup_printf("{\"record_version\":1,\"route\":\"geany.save\",\"recipient\":{\"instance\":\"%s\",\"document\":%u,\"lifetime\":%s,\"selection\":\"explicit_document\"},"
    "\"revision\":{\"tick\":%" G_GINT64_FORMAT ",\"draft\":\"%s\"},\"destination\":{\"path\":%s,\"identity\":%s,\"before\":\"%s\"},"
    "\"serialization\":{\"encoding\":%s,\"bom\":%s,\"bytes\":\"%s\"},\"hooks\":{\"allowed\":[]},\"exclusivity\":{\"editor\":\"single_turn\",\"filesystem\":\"checked_not_locked\"},"
    "\"evidence\":[\"receiver_record\",\"disk_digest\",\"sibling_state\"],\"invalidation\":[\"lifetime\",\"revision\",\"path\",\"destination\",\"format\",\"hooks\"]}",
    instance, id, l, tick(id), draft, path, ident, before, enc, doc->has_bom ? "true" : "false", draft);
  g_free(ident); g_free(draft); g_free(before); g_free(path); g_free(l); g_free(enc);
  json_node_unref(who);
  return r;
}
static void lab_hook(GObject *o, GeanyDocument *doc, gpointer d) {
  if (!strcmp(d, "edit")) sci_set_text(doc->editor->sci, "changed in hook\n");
  else { char *p = g_build_filename(g_get_home_dir(), "extra", NULL); g_file_set_contents(p, "hook\n", -1, NULL); g_free(p); }
}
static gboolean dismiss(gpointer w) { gtk_dialog_response(w, GTK_RESPONSE_CLOSE); return FALSE; }
/* Lab host only. */
static gboolean busy(gpointer ms) { g_usleep(GPOINTER_TO_INT(ms) * 1000); return FALSE; }
static char *lab_call(const char *call, JsonArray *a) {
  static const char *shapes[][2] = {{"open", "s"}, {"docs", ""}, {"hookstate", "s"}, {"hook", "ss"}, {"pref", ""}, {"modal", "i"}, {"busy", "i"}, {"ambient", ""},
                                    {"bind", "i"}, {"select", "i"}, {"edit", "is"}, {"reload", "i"}, {"close", "i"}, {"rename", "is"}, {"nul", "i"}};
  int known = 0;
  for (guint i = 0; i < G_N_ELEMENTS(shapes); i++)
    if (!strcmp(call, shapes[i][0])) known = fits(a, shapes[i][1]);
  if (!known) return g_strdup("{\"error\":\"unknown_call\"}");
  static const char *needs_document[] = {"nul", "rename", "bind", "select", "edit", "reload", "close"};
  for (guint i = 0; i < G_N_ELEMENTS(needs_document); i++)
    if (!strcmp(call, needs_document[i]) && !document_find_by_id(json_array_get_int_element(a, 0))) return g_strdup("null");
  if (!strcmp(call, "busy")) { g_timeout_add(20, busy, GINT_TO_POINTER((int)json_array_get_int_element(a, 0))); return g_strdup("true"); }
  if (!strcmp(call, "open")) {
    const char *wanted = json_array_get_string_element(a, 0);
    GeanyDocument *doc = g_file_test(wanted, G_FILE_TEST_IS_REGULAR) ? document_open_file(wanted, FALSE, NULL, NULL) : NULL;
    if (!doc) return g_strdup("null");
    life(doc->id);
    return g_strdup_printf("%u", doc->id);
  }
  if (!strcmp(call, "docs")) {
    GString *s = g_string_new("[");
    guint i;
    foreach_document(i) {
      char *t = text_of(documents[i]), *q = quoted(t), *p = quoted(documents[i]->file_name);
      g_string_append_printf(s, "%s{\"id\":%u,\"path\":%s,\"text\":%s,\"changed\":%s}", s->len > 1 ? "," : "", documents[i]->id, p, q, documents[i]->changed ? "true" : "false");
      g_free(t); g_free(q); g_free(p);
    }
    g_string_append_c(s, ']');
    return g_string_free(s, FALSE);
  }
  if (!strcmp(call, "hookstate")) return g_strdup_printf("[%d,%d,%d]", handlers(json_array_get_string_element(a, 0)), own_before, own_after);
  if (!strcmp(call, "hook")) { g_signal_connect(geany_data->object, json_array_get_string_element(a, 1), G_CALLBACK(lab_hook), g_strdup(json_array_get_string_element(a, 0))); return g_strdup("true"); }
  if (!strcmp(call, "nul")) { /* JSON strings stop at NUL here, so the lab builds this draft directly. */
    GeanyDocument *d = document_find_by_id(json_array_get_int_element(a, 0));
    scintilla_send_message(d->editor->sci, SCI_CLEARALL, 0, 0);
    scintilla_send_message(d->editor->sci, SCI_ADDTEXT, 6, (sptr_t)"ab\0cd\n");
    return g_strdup("true");
  }
  if (!strcmp(call, "rename")) { GeanyDocument *d = document_find_by_id(json_array_get_int_element(a, 0)); g_free(d->file_name); d->file_name = g_strdup(json_array_get_string_element(a, 1)); return g_strdup("true"); }
  if (!strcmp(call, "pref")) { geany_data->file_prefs->strip_trailing_spaces = TRUE; return g_strdup("true"); }
  if (!strcmp(call, "modal")) {
    GtkWidget *w = gtk_message_dialog_new(GTK_WINDOW(geany_data->main_widgets->window), GTK_DIALOG_MODAL, GTK_MESSAGE_INFO, GTK_BUTTONS_CLOSE, "Private lab question");
    gtk_widget_show_all(w);
    g_signal_connect(w, "response", G_CALLBACK(gtk_widget_destroy), NULL);
    g_timeout_add(json_array_get_int_element(a, 0), dismiss, w);
    return g_strdup("true");
  }
  if (!strcmp(call, "ambient")) return g_strdup(document_save_file(document_get_current(), FALSE) ? "true" : "false"); /* what the Save menu does */
  GeanyDocument *doc = document_find_by_id(json_array_get_int_element(a, 0));
  if (!doc) return g_strdup("null");
  if (!strcmp(call, "bind")) return bind_record(doc->id);
  if (!strcmp(call, "select")) { gtk_notebook_set_current_page(GTK_NOTEBOOK(geany_data->main_widgets->notebook), document_get_notebook_page(doc)); return g_strdup("true"); }
  if (!strcmp(call, "edit")) { sci_set_text(doc->editor->sci, json_array_get_string_element(a, 1)); return g_strdup("true"); }
  if (!strcmp(call, "reload")) { gboolean r = document_reload_force(doc, NULL); return g_strdup(r ? "true" : "false"); }
  if (!strcmp(call, "close")) { doc->changed = FALSE; return g_strdup(document_close(doc) ? "true" : "false"); }
  return g_strdup("{\"error\":\"unknown_call\"}");
}
/* One request for each connection, read without ever blocking Geany's main loop. */
#define LIMIT 65536
#define CONNECTIONS 8
typedef struct { GSocketConnection *c; GByteArray *got; GCancellable *stop; guint timer; gpointer lab; guint8 chunk[4096]; } Client;
static int open_clients;
static void drop(Client *k) {
  if (k->timer) g_source_remove(k->timer);
  g_io_stream_close(G_IO_STREAM(k->c), NULL, NULL);
  g_object_unref(k->c);
  g_object_unref(k->stop);
  g_byte_array_free(k->got, TRUE);
  g_free(k);
  open_clients--;
}
static char *answer(const char *line, gpointer lab) {
  JsonParser *p = json_parser_new();
  char *reply = NULL;
  if (json_parser_load_from_data(p, line, -1, NULL) && json_parser_get_root(p) && JSON_NODE_HOLDS_OBJECT(json_parser_get_root(p))) {
    JsonObject *q = json_node_get_object(json_parser_get_root(p));
    JsonNode *args = json_object_has_member(q, "args") ? json_object_get_member(q, "args") : NULL;
    if (has_str(q, "call") && args && JSON_NODE_HOLDS_ARRAY(args))
      reply = lab ? lab_call(str(q, "call"), json_node_get_array(args)) : receiver_call(str(q, "call"), json_node_get_array(args));
  }
  g_object_unref(p);
  return reply ? reply : g_strdup("{\"error\":\"malformed\"}");
}
static void more(GObject *src, GAsyncResult *res, gpointer data) {
  Client *k = data;
  gssize n = g_input_stream_read_finish(G_INPUT_STREAM(src), res, NULL);
  if (n <= 0 || k->got->len + n > LIMIT) { drop(k); return; }
  g_byte_array_append(k->got, k->chunk, n);
  guint8 *end = memchr(k->got->data, '\n', k->got->len);
  if (!end) { g_input_stream_read_async(G_INPUT_STREAM(src), k->chunk, sizeof k->chunk, G_PRIORITY_DEFAULT, k->stop, more, k); return; }
  *end = 0;
  char *reply = answer((const char *)k->got->data, k->lab);
  GOutputStream *out = g_io_stream_get_output_stream(G_IO_STREAM(k->c));
  g_socket_set_timeout(g_socket_connection_get_socket(k->c), 1); /* replies are short and fit the socket buffer */
  g_output_stream_write_all(out, reply, strlen(reply), NULL, NULL, NULL);
  g_output_stream_write_all(out, "\n", 1, NULL, NULL, NULL);
  g_free(reply);
  drop(k);
}
static gboolean too_slow(gpointer data) {
  Client *k = data;
  k->timer = 0;
  g_cancellable_cancel(k->stop);
  return FALSE;
}
static gboolean incoming(GSocketService *s, GSocketConnection *c, GObject *src, gpointer lab) {
  if (open_clients >= CONNECTIONS) return TRUE; /* dropped: the last reference goes with this return */
  Client *k = g_new0(Client, 1);
  open_clients++;
  k->c = g_object_ref(c);
  k->got = g_byte_array_new();
  k->stop = g_cancellable_new();
  k->lab = lab;
  k->timer = g_timeout_add_seconds(10, too_slow, k);
  g_input_stream_read_async(g_io_stream_get_input_stream(G_IO_STREAM(c)), k->chunk, sizeof k->chunk, G_PRIORITY_DEFAULT, k->stop, more, k);
  return TRUE;
}
static GSocketService *serve(const char *path, gpointer lab) {
  if (!path) return NULL;
  g_unlink(path);
  GSocketService *s = g_socket_service_new();
  GSocketAddress *a = g_unix_socket_address_new(path);
  if (!g_socket_listener_add_address(G_SOCKET_LISTENER(s), a, G_SOCKET_TYPE_STREAM, G_SOCKET_PROTOCOL_DEFAULT, NULL, NULL, NULL)) return NULL;
  g_chmod(path, 0600);
  g_signal_connect(s, "incoming", G_CALLBACK(incoming), lab);
  g_object_unref(a);
  return s;
}
static gboolean start(GeanyPlugin *plugin, gpointer d) {
  geany_plugin = plugin;
  geany_data = plugin->geany_data;
  instance = g_strdup_printf("%d-%" G_GINT64_FORMAT, (int)getpid(), g_get_real_time());
  lives = g_hash_table_new_full(NULL, NULL, NULL, g_free);
  ticks = g_hash_table_new(NULL, NULL);
  done = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, g_free);
  begun = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, NULL);
  cancelled = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, NULL);
  skip = g_getenv("CU_SKIP");
  own_before = handlers("document-before-save");
  own_after = handlers("document-save");
  plugin_signal_connect(plugin, NULL, "document-close", TRUE, G_CALLBACK(ended), NULL);
  plugin_signal_connect(plugin, NULL, "document-reload", TRUE, G_CALLBACK(ended), NULL);
  plugin_signal_connect(plugin, NULL, "editor-notify", FALSE, G_CALLBACK(notified), NULL);
  driver_service = serve(g_getenv("CU_SOCKET"), NULL);
  lab_service = serve(g_getenv("CU_LAB_SOCKET"), GINT_TO_POINTER(1));
  return driver_service != NULL;
}
static void stop(GeanyPlugin *plugin, gpointer d) {}
G_MODULE_EXPORT void geany_load_module(GeanyPlugin *plugin) {
  plugin->info->name = "cu-receiver";
  plugin->info->description = "Lab receiver for a bound save";
  plugin->info->version = "1";
  plugin->info->author = "lab";
  plugin->funcs->init = start;
  plugin->funcs->cleanup = stop;
  GEANY_PLUGIN_REGISTER(plugin, 225);
}
