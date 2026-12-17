using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text.Json;
using System.Windows;
using System.Windows.Interop;
using System.Windows.Threading;
using Liz.Services;
using Microsoft.Web.WebView2.Core;

namespace Liz;

public partial class MainWindow : Window
{
    [DllImport("user32.dll")]
    static extern bool ReleaseCapture();

    [DllImport("user32.dll")]
    static extern IntPtr SendMessage(IntPtr hWnd, int msg, IntPtr wParam, IntPtr lParam);

    const int WmNcLButtonDown = 0xA1;
    const int HtCaption = 2;

    readonly SystemMonitor _sys = new();
    readonly DispatcherTimer _statTimer = new() { Interval = TimeSpan.FromSeconds(1) };
    readonly DispatcherTimer _parentTimer = new() { Interval = TimeSpan.FromSeconds(2) };
    static readonly string LogPath = Path.Combine(Path.GetTempPath(), "liz_ui.log");

    IslandWindow? _island;

    public MainWindow()
    {
        InitializeComponent();
        Loaded += OnLoaded;
        Activated += (_, _) => _island?.SetWanted(false);
        Deactivated += (_, _) => UpdateIsland();
        StateChanged += (_, _) => UpdateIsland();
        Closing += (_, _) => { _island?.Shutdown(); _island?.Close(); };
        _statTimer.Tick += (_, _) => PostStats();
        _parentTimer.Tick += (_, _) => CheckParent();
    }

    async void OnLoaded(object sender, RoutedEventArgs e)
    {
        WindowState = WindowState.Maximized;
        try
        {
            var dataDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "LIZ", "WebView2");
            var options = new CoreWebView2EnvironmentOptions("--autoplay-policy=no-user-gesture-required --ignore-gpu-blocklist --enable-gpu-rasterization");
            var env = await CoreWebView2Environment.CreateAsync(null, dataDir, options);
            Web.DefaultBackgroundColor = System.Drawing.Color.FromArgb(255, 1, 4, 10);
            await Web.EnsureCoreWebView2Async(env);
        }
        catch (Exception ex)
        {
            Log("WebView2 baslatilamadi: " + ex.Message);
            MessageBox.Show("Arayüz motoru (WebView2) başlatılamadı:\n" + ex.Message, "LİZ", MessageBoxButton.OK, MessageBoxImage.Error);
            Close();
            return;
        }

        var core = Web.CoreWebView2;
        var debug = Environment.GetEnvironmentVariable("LIZ_UI_DEBUG") == "1";
        core.Settings.AreDevToolsEnabled = debug;
        core.Settings.AreDefaultContextMenusEnabled = debug;
        core.Settings.IsZoomControlEnabled = false;
        core.Settings.IsStatusBarEnabled = false;
        core.Settings.AreBrowserAcceleratorKeysEnabled = debug;
        core.Settings.IsPinchZoomEnabled = false;

        var webDir = Path.Combine(AppContext.BaseDirectory, "web");
        core.SetVirtualHostNameToFolderMapping("liz.ui", webDir, CoreWebView2HostResourceAccessKind.Allow);
        bool sfx = !string.IsNullOrEmpty(App.SfxDir) && Directory.Exists(App.SfxDir);
        if (sfx) core.SetVirtualHostNameToFolderMapping("liz.sfx", App.SfxDir, CoreWebView2HostResourceAccessKind.Allow);

        core.WebMessageReceived += OnWebMessage;
        core.ProcessFailed += (_, a) => Log("WebView2 sureci coktu: " + a.ProcessFailedKind);
        Web.Source = new Uri($"https://liz.ui/index.html?port={App.Port}&sfx={(sfx ? 1 : 0)}");

        _island = new IslandWindow(App.Port, RestoreFromIsland);

        _sys.Sample();
        _statTimer.Start();
        if (App.ParentPid > 0) _parentTimer.Start();
    }

    void OnWebMessage(object? sender, CoreWebView2WebMessageReceivedEventArgs e)
    {
        try
        {
            using var doc = JsonDocument.Parse(e.WebMessageAsJson);
            var root = doc.RootElement;
            string cmd = root.TryGetProperty("cmd", out var c) ? c.GetString() ?? "" : "";
            switch (cmd)
            {
                case "fullscreen":
                    WindowState = WindowState == WindowState.Maximized ? WindowState.Normal : WindowState.Maximized;
                    break;
                case "exitfullscreen":
                    if (WindowState == WindowState.Maximized) WindowState = WindowState.Normal;
                    break;
                case "minimize":
                    WindowState = WindowState.Minimized;
                    break;
                case "front":
                    if (root.TryGetProperty("hwnd", out var hv) && hv.TryGetInt64(out var hw) && hw != 0)
                        BringToFront(new IntPtr(hw));
                    break;
                case "compact":
                    EnterCompact();
                    break;
                case "expand":
                    ExitCompact();
                    break;
                case "drag":
                    if (WindowState == WindowState.Normal)
                    {
                        var hwnd = new WindowInteropHelper(this).Handle;
                        ReleaseCapture();
                        SendMessage(hwnd, WmNcLButtonDown, (IntPtr)HtCaption, IntPtr.Zero);
                    }
                    break;
                case "close":
                    Close();
                    break;
                case "log":
                    Log(root.TryGetProperty("text", out var t) ? t.GetString() ?? "" : "");
                    break;
            }
        }
        catch (Exception ex)
        {
            Log("Mesaj islenemedi: " + ex.Message);
        }
    }

    [DllImport("user32.dll")]
    static extern bool AllowSetForegroundWindow(int processId);

    [DllImport("user32.dll")]
    static extern bool SetForegroundWindow(IntPtr hWnd);

    [DllImport("user32.dll")]
    static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);

    [DllImport("user32.dll")]
    static extern bool IsIconic(IntPtr hWnd);

    [DllImport("user32.dll")]
    static extern bool IsWindow(IntPtr hWnd);

    void BringToFront(IntPtr hwnd)
    {
        if (!IsWindow(hwnd)) return;
        AllowSetForegroundWindow(-1);
        if (IsIconic(hwnd)) ShowWindow(hwnd, 9);
        if (!SetForegroundWindow(hwnd))
        {
            ShowWindow(hwnd, 6);
            ShowWindow(hwnd, 9);
            SetForegroundWindow(hwnd);
        }
    }

    void UpdateIsland()
    {
        if (_island == null || _compact) return;
        bool background = WindowState == WindowState.Minimized || !IsActive;
        _island.SetWanted(background);
    }

    void RestoreFromIsland()
    {
        if (_compact) ExitCompact();
        if (WindowState == WindowState.Minimized) WindowState = WindowState.Maximized;
        Topmost = true;
        Activate();
        Topmost = false;
        Focus();
    }

    bool _compact;

    void EnterCompact()
    {
        if (_compact) return;
        _compact = true;
        AllowSetForegroundWindow(-1);
        WindowState = WindowState.Normal;
        MinWidth = 0;
        MinHeight = 0;
        var wa = SystemParameters.WorkArea;
        Width = 300;
        Height = 330;
        Left = wa.Right - Width - 18;
        Top = wa.Bottom - Height - 18;
        Topmost = true;
        ShowActivated = false;
    }

    void ExitCompact()
    {
        if (!_compact) return;
        _compact = false;
        Topmost = false;
        MinWidth = 1100;
        MinHeight = 680;
        WindowState = WindowState.Maximized;
        Activate();
    }

    void PostStats()
    {
        if (Web.CoreWebView2 == null) return;
        _sys.Sample();
        var payload = new
        {
            t = "stats",
            cpu = _sys.Cpu,
            ram = _sys.Ram,
            ramUsed = _sys.RamUsedGb,
            ramTotal = _sys.RamTotalGb,
            disk = _sys.Disk,
            diskFree = _sys.DiskFreeGb,
            down = _sys.DownKBps,
            up = _sys.UpKBps,
            battery = _sys.Battery,
            charging = _sys.Charging,
            uptime = (long)_sys.Uptime.TotalSeconds,
        };
        try
        {
            Web.CoreWebView2.PostWebMessageAsJson(JsonSerializer.Serialize(payload));
        }
        catch
        {
        }
    }

    void CheckParent()
    {
        try
        {
            using var p = Process.GetProcessById(App.ParentPid);
            if (!p.HasExited) return;
        }
        catch
        {
        }
        _parentTimer.Stop();
        Close();
    }

    static void Log(string text)
    {
        try
        {
            File.AppendAllText(LogPath, $"{DateTime.Now:HH:mm:ss} {text}{Environment.NewLine}");
        }
        catch
        {
        }
    }
}
