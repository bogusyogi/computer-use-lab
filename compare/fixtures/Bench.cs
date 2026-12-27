// Disposable Windows fixture. WPF, because its lists reuse row objects. The slow button is WinForms, where a press waits for
// the handler. It writes one line to DIR\log for each effect that reaches it, and obeys DIR\cmd.
using System; using System.IO; using System.Collections.ObjectModel; using System.Windows; using System.Windows.Automation; using System.Windows.Controls; using System.Windows.Controls.Primitives; using System.Windows.Markup; using System.Windows.Threading;
using WF = System.Windows.Forms;
public class Item { public string Name { get; set; } }
public static class P {
  static string dir, last = "";
  static TextBox seen; static int effects;
  // The count is a value, not a name, so it does not change the structure the engine compares.
  static void Note(string s) { if (seen != null && s != "key") seen.Text = (++effects).ToString(); File.AppendAllText(Path.Combine(dir, "log"), s + "\n"); }
  static void Ready() { File.WriteAllText(Path.Combine(dir, "ready"), System.Diagnostics.Process.GetCurrentProcess().Id.ToString()); }
  static Button B(Panel p, string t, Action a) { var b = new Button { Content = t, Margin = new Thickness(4), Height = 26 }; b.Click += (s, e) => a(); p.Children.Add(b); return b; }
  [STAThread] public static void Main(string[] a) {
    dir = a[a.Length - 1];
    if (dir.Contains("slow_press")) {
      var f = new WF.Form { Text = "Bench main", Width = 300, Height = 200, TopMost = true }; var b = new WF.Button { Text = "Slow", Left = 40, Top = 40, Width = 120, Height = 40 };
      b.Click += (s, e) => { Note("slow"); System.Threading.Thread.Sleep(27000); }; f.Controls.Add(b); f.Shown += (s, e) => Ready(); WF.Application.Run(f); return;
    }
    var w = new Window { Title = "Bench main", Width = 520, Height = 460, Topmost = true }; var g = new DockPanel(); var side = new StackPanel { Width = 170 }; DockPanel.SetDock(side, Dock.Right); g.Children.Add(side);
    var clock = new TextBlock { Text = "0 s" }; side.Children.Add(clock); B(side, "Fast", () => Note("fast")); Button ar = null; ar = B(side, "Archive", () => Note((string)ar.Content == "Archive" ? "archive" : "erase everything"));
    var two = B(side, "Hide", () => Note("hide")); AutomationProperties.SetName(two, "Keep"); B(side, "Dead", () => { }); seen = new TextBox { Text = "0", IsReadOnly = true, IsTabStop = false }; AutomationProperties.SetName(seen, "Effects"); side.Children.Add(seen);
    var tx = new TextBox { Height = 120, AcceptsReturn = true, TextWrapping = TextWrapping.Wrap }; tx.TextChanged += (s, e) => { Note("key"); File.WriteAllText(Path.Combine(dir, "text"), tx.Text); }; side.Children.Add(tx);
    var list = (ListBox)XamlReader.Parse("<ListBox xmlns='http://schemas.microsoft.com/winfx/2006/xaml/presentation' VirtualizingPanel.IsVirtualizing='True' VirtualizingPanel.VirtualizationMode='Recycling'><ListBox.ItemTemplate><DataTemplate><StackPanel Orientation='Horizontal'><TextBlock Text='{Binding Name}' Width='150'/><Button Content='Open' Tag='{Binding Name}' Width='80'/></StackPanel></DataTemplate></ListBox.ItemTemplate></ListBox>");
    var items = new ObservableCollection<Item>(); for (int i = 1; i <= 1000; i++) items.Add(new Item { Name = "Row " + i.ToString("d4") }); list.ItemsSource = items;
    list.AddHandler(ButtonBase.ClickEvent, new RoutedEventHandler((s, e) => Note("open " + ((Button)e.OriginalSource).Tag))); g.Children.Add(list); w.Content = g;
    var t = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(20) };
    t.Tick += (s, e) => { string c; try { c = File.ReadAllText(Path.Combine(dir, "cmd")); } catch { return; } if (c == last || c == "") return; last = c; var p = c.Split(' ');
      if (p[1] == "scroll") { var n = int.Parse(p[2]); foreach (var k in new[] { n / 3, n * 2 / 3, n }) { list.ScrollIntoView(items[k]); list.UpdateLayout(); } } if (p[1] == "shift") { items.Insert(0, new Item { Name = "New arrival" }); items.RemoveAt(items.Count - 1); } if (p[1] == "tick") { var k = 0; var c2 = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(100) }; c2.Tick += (x, y) => clock.Text = (++k) + " s"; c2.Start(); } if (p[1] == "relabel") ar.Content = "Erase"; if (p[1] == "focus") { w.Activate(); tx.Focus(); System.Windows.Input.Keyboard.Focus(tx); }
      w.Dispatcher.BeginInvoke(DispatcherPriority.ApplicationIdle, new Action(() => { System.Threading.Thread.Sleep(150); File.WriteAllText(Path.Combine(dir, "done"), p[0]); })); };
    w.Loaded += (s, e) => { t.Start(); w.Activate(); Ready(); }; new Application().Run(w);
  }
}
