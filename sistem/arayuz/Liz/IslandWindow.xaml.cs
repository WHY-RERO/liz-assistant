using System.Diagnostics;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Shapes;
using Liz.Services;

namespace Liz;

public partial class IslandWindow : Window
{
    const double IdleW = 196, IdleH = 34;
    const double ActiveW = 300, ActiveH = 38;
    const double CaptionW = 460;

    static readonly Dictionary<string, (Color main, Color edge, string label)> States = new()
    {
        ["LISTENING"] = (Color.FromRgb(0x00, 0xE5, 0xFF), Color.FromRgb(0x0A, 0x5C, 0x7A), "Dinliyorum"),
        ["SPEAKING"] = (Color.FromRgb(0x1A, 0x9D, 0xFF), Color.FromRgb(0x5B, 0x2D, 0xB0), "Konuşuyor"),
        ["THINKING"] = (Color.FromRgb(0xFF, 0x9F, 0x1C), Color.FromRgb(0x8A, 0x3A, 0x00), "İşleniyor"),
        ["ERROR"] = (Color.FromRgb(0xFF, 0x2D, 0x55), Color.FromRgb(0x6E, 0x0A, 0x1E), "Hata"),
        ["INITIALISING"] = (Color.FromRgb(0x4D, 0x7C, 0xFF), Color.FromRgb(0x2A, 0x2A, 0x7A), "Başlatılıyor"),
        ["NO_KEY"] = (Color.FromRgb(0xFF, 0x9F, 0x1C), Color.FromRgb(0x8A, 0x3A, 0x00), "API anahtarı gerekli"),
        ["PAUSED"] = (Color.FromRgb(0x6F, 0x86, 0x93), Color.FromRgb(0x2C, 0x3E, 0x50), "Beklemede"),
        ["OFFLINE"] = (Color.FromRgb(0x5D, 0x7A, 0x8A), Color.FromRgb(0x1B, 0x2A, 0x4A), "Bağlantı yok"),
    };

    readonly CoreLink _link;
    readonly Rectangle[] _bars = new Rectangle[5];
    readonly Stopwatch _clock = Stopwatch.StartNew();
    readonly double[] _barVals = new double[5];
    readonly Action _onActivateMain;

    string _state = "OFFLINE";
    bool _connected;
    bool _muted;
    bool _paused;
    double _mic, _out, _level, _last;
    double _targetW = IdleW, _targetH = IdleH;
    string _caption = "";
    double _captionUntil;
    double _activeUntil;
    bool _hover;
    bool _wanted;
    bool _rendering;

    public IslandWindow(int port, Action onActivateMain)
    {
        InitializeComponent();
        _onActivateMain = onActivateMain;
        for (int i = 0; i < _bars.Length; i++)
        {
            var r = new Rectangle { Width = 3, Height = 4, RadiusX = 1.5, RadiusY = 1.5, Fill = Brushes.White };
            Canvas.SetLeft(r, i * 7.5);
            Wave.Children.Add(r);
            _bars[i] = r;
        }
        _link = new CoreLink(port);
        _link.Message += m => Dispatcher.BeginInvoke(() => OnMessage(m));
        _link.ConnectionChanged += c => Dispatcher.BeginInvoke(() => { _connected = c; ApplyState(); });
        SourceInitialized += (_, _) =>
        {
            var hwnd = new WindowInteropHelper(this).Handle;
            int ex = GetWindowLong(hwnd, -20);
            SetWindowLong(hwnd, -20, ex | 0x08000000 | 0x00000080);
        };
        Loaded += (_, _) => Position();
        _link.Start();
        ApplyState();
    }

    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern int GetWindowLong(IntPtr hWnd, int nIndex);

    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern int SetWindowLong(IntPtr hWnd, int nIndex, int dwNewLong);

    void Position()
    {
        Left = SystemParameters.PrimaryScreenWidth / 2 - Width / 2;
        Top = 0;
    }

    public void SetWanted(bool wanted)
    {
        if (wanted == _wanted) return;
        _wanted = wanted;
        if (wanted)
        {
            Position();
            Pill.Width = 40;
            Pill.Height = 20;
            Pill.Opacity = 0;
            Show();
            Pill.BeginAnimation(OpacityProperty, new DoubleAnimation(1, TimeSpan.FromMilliseconds(220)));
            _targetW = _targetH = 0;
            Relayout(true);
            StartRendering();
        }
        else
        {
            var a = new DoubleAnimation(0, TimeSpan.FromMilliseconds(180));
            a.Completed += (_, _) => { if (!_wanted) { Hide(); StopRendering(); } };
            Pill.BeginAnimation(OpacityProperty, a);
            Spring(Pill, WidthProperty, 60, 260);
            Spring(Pill, HeightProperty, 22, 260);
        }
    }

    void StartRendering()
    {
        if (_rendering) return;
        _rendering = true;
        CompositionTarget.Rendering += OnFrame;
    }

    void StopRendering()
    {
        if (!_rendering) return;
        _rendering = false;
        CompositionTarget.Rendering -= OnFrame;
    }

    void OnMessage(JsonElement m)
    {
        string t = Str(m, "t");
        switch (t)
        {
            case "hello":
                _state = Str(m, "state", _state);
                _muted = Bool(m, "muted");
                _paused = Bool(m, "paused");
                ApplyState();
                break;
            case "state":
                _state = Str(m, "v", _state);
                if (_state is "SPEAKING" or "THINKING" or "ERROR") _activeUntil = Now + 2.5;
                ApplyState();
                break;
            case "flags":
                _muted = Bool(m, "muted");
                _paused = Bool(m, "paused");
                ApplyState();
                break;
            case "level":
                _mic = _muted || _paused ? 0 : Num(m, "mic");
                _out = Num(m, "out");
                if (Math.Max(_mic, _out) > 0.18) _activeUntil = Math.Max(_activeUntil, Now + 1.6);
                break;
            case "caption":
                var text = Str(m, "text").Trim();
                if (text.Length == 0) break;
                bool user = Str(m, "who") == "user";
                _caption = user ? "“" + text + "”" : text;
                Caption.Foreground = new SolidColorBrush(user ? Color.FromArgb(0xCC, 0xB8, 0xC7, 0xD1) : Color.FromArgb(0xF0, 0xFF, 0xFF, 0xFF));
                Caption.FontStyle = user ? FontStyles.Italic : FontStyles.Normal;
                Caption.Text = _caption;
                _captionUntil = Now + (Bool(m, "final") ? 4.5 : 3.0);
                _activeUntil = Math.Max(_activeUntil, _captionUntil);
                Relayout();
                break;
        }
    }

    double Now => _clock.Elapsed.TotalSeconds;

    string Visual => !_connected ? "OFFLINE" : _paused ? "PAUSED" : _state;

    void ApplyState()
    {
        var v = Visual;
        var s = States.TryGetValue(v, out var x) ? x : States["OFFLINE"];
        var main = _muted && v == "LISTENING" ? States["PAUSED"].main : s.main;
        Animate(OrbStop, main);
        Animate(OrbEdge, s.edge);
        Animate(GlowStop, Color.FromArgb(0xAA, main.R, main.G, main.B));
        Label.Text = _muted && v == "LISTENING" ? "Mikrofon kapalı" : s.label;
        Label.Foreground = new SolidColorBrush(v is "LISTENING" or "SPEAKING" ? Colors.White : main);
        foreach (var b in _bars) b.Fill = new SolidColorBrush(main);
        OrbRing.BeginAnimation(OpacityProperty, new DoubleAnimation(v == "THINKING" ? 1 : 0, TimeSpan.FromMilliseconds(250)));
        Relayout();
    }

    void Relayout(bool force = false)
    {
        double now = Now;
        bool caption = now < _captionUntil && _caption.Length > 0;
        bool active = caption || _hover || now < _activeUntil || Visual is "THINKING" or "ERROR" or "NO_KEY" || (_muted && Visual == "LISTENING");
        double w, h;
        if (caption)
        {
            w = CaptionW;
            Caption.MaxWidth = CaptionW - 26;
            Caption.Measure(new Size(CaptionW - 26, double.PositiveInfinity));
            h = IdleH + Math.Min(88, Caption.DesiredSize.Height) + 2;
        }
        else if (active)
        {
            w = ActiveW;
            h = ActiveH;
        }
        else
        {
            w = IdleW;
            h = IdleH;
        }
        if (!force && Math.Abs(w - _targetW) < 0.5 && Math.Abs(h - _targetH) < 0.5) return;
        _targetW = w;
        _targetH = h;
        Pill.CornerRadius = new CornerRadius(h > 44 ? 22 : h / 2);
        Spring(Pill, WidthProperty, w, 520);
        Spring(Pill, HeightProperty, h, 520);
        Label.BeginAnimation(OpacityProperty, new DoubleAnimation(active ? 1 : 0, TimeSpan.FromMilliseconds(active ? 320 : 140)) { BeginTime = TimeSpan.FromMilliseconds(active ? 120 : 0) });
        Caption.BeginAnimation(OpacityProperty, new DoubleAnimation(caption ? 1 : 0, TimeSpan.FromMilliseconds(caption ? 300 : 120)) { BeginTime = TimeSpan.FromMilliseconds(caption ? 160 : 0) });
    }

    void OnFrame(object? sender, EventArgs e)
    {
        double now = Now;
        double dt = Math.Clamp(now - _last, 0, 0.1);
        _last = now;
        double target = Math.Max(_mic, _out);
        _level += (target - _level) * Math.Min(1, dt * 12);
        for (int i = 0; i < _bars.Length; i++)
        {
            double wobble = 0.5 + 0.5 * Math.Sin(now * (7 + i * 1.9) + i * 1.3);
            double v = 0.12 + _level * (0.45 + 0.55 * wobble);
            if (Visual == "THINKING") v = 0.2 + 0.25 * (0.5 + 0.5 * Math.Sin(now * 6 - i * 0.9));
            _barVals[i] += (v - _barVals[i]) * Math.Min(1, dt * 18);
            double hgt = 3 + _barVals[i] * 15;
            _bars[i].Height = hgt;
            Canvas.SetTop(_bars[i], (18 - hgt) / 2);
        }
        double pulse = 1 + _level * 0.35 + 0.04 * Math.Sin(now * 2.4);
        Orb.Width = Orb.Height = 12 * pulse;
        OrbGlow.Width = OrbGlow.Height = 18 + 10 * _level;
        RingSpin.Angle = (now * 300) % 360;
        Relayout();
    }

    static void Spring(UIElement el, DependencyProperty prop, double to, int ms)
    {
        var a = new DoubleAnimation(to, TimeSpan.FromMilliseconds(ms))
        {
            EasingFunction = new ElasticEase { Oscillations = 1, Springiness = 7, EasingMode = EasingMode.EaseOut },
        };
        el.BeginAnimation(prop, a, HandoffBehavior.SnapshotAndReplace);
    }

    static void Animate(GradientStop stop, Color to) =>
        stop.BeginAnimation(GradientStop.ColorProperty, new ColorAnimation(to, TimeSpan.FromMilliseconds(350)));

    void Pill_Click(object sender, MouseButtonEventArgs e) => _onActivateMain();

    void Pill_MouseEnter(object sender, MouseEventArgs e)
    {
        _hover = true;
        Relayout();
    }

    void Pill_MouseLeave(object sender, MouseEventArgs e)
    {
        _hover = false;
        Relayout();
    }

    public void Shutdown()
    {
        StopRendering();
        _link.Dispose();
    }

    static string Str(JsonElement e, string k, string def = "") =>
        e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() ?? def : def;

    static bool Bool(JsonElement e, string k) =>
        e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.True;

    static double Num(JsonElement e, string k, double def = 0) =>
        e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : def;
}
