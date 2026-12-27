# Disposable fixture: a WPF list of 1000 rows that recycles its row containers. Each click is logged with the row it reached.
param([string]$Log,[string]$Mode='Recycling')
Add-Type -AssemblyName PresentationFramework
[xml]$x=@"
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" Title="Rows lab" Width="420" Height="420" Topmost="True">
 <ListBox Name="Rows" VirtualizingPanel.IsVirtualizing="True" VirtualizingPanel.VirtualizationMode="$Mode">
  <ListBox.ItemTemplate><DataTemplate><StackPanel Orientation="Horizontal">
   <TextBlock Text="{Binding Name}" Width="200"/><Button Content="Delete" Tag="{Binding Name}" Width="80"/>
  </StackPanel></DataTemplate></ListBox.ItemTemplate></ListBox></Window>
"@
$w=[Windows.Markup.XamlReader]::Load((New-Object System.Xml.XmlNodeReader $x))
$list=$w.FindName('Rows')
$items=New-Object System.Collections.ObjectModel.ObservableCollection[object]
1..1000|%{$items.Add([pscustomobject]@{Name=('Row {0:d4}' -f $_)})}
$list.ItemsSource=$items
$list.AddHandler([Windows.Controls.Primitives.ButtonBase]::ClickEvent,[Windows.RoutedEventHandler]{param($s,$e) [IO.File]::AppendAllText($Log,$e.OriginalSource.Tag+"`n")})
$w.ShowDialog()|Out-Null
