using System.Windows;

namespace Liz;

public partial class App : Application
{
    public static int Port { get; private set; } = 8765;
    public static int ParentPid { get; private set; }
    public static string SfxDir { get; private set; } = "";

    protected override void OnStartup(StartupEventArgs e)
    {
        var args = e.Args;
        for (int i = 0; i < args.Length - 1; i++)
        {
            switch (args[i])
            {
                case "--port" when int.TryParse(args[i + 1], out var p):
                    Port = p;
                    break;
                case "--parent" when int.TryParse(args[i + 1], out var pid):
                    ParentPid = pid;
                    break;
                case "--sfx":
                    SfxDir = args[i + 1];
                    break;
            }
        }
        base.OnStartup(e);
        new MainWindow().Show();
    }
}
