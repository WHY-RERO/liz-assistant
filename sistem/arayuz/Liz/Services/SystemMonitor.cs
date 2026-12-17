using System.IO;
using System.Net.NetworkInformation;
using System.Runtime.InteropServices;

namespace Liz.Services;

public sealed class SystemMonitor
{
    [StructLayout(LayoutKind.Sequential)]
    struct FileTime
    {
        public uint Low;
        public uint High;
        public readonly ulong Value => ((ulong)High << 32) | Low;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct MemoryStatusEx
    {
        public uint Length;
        public uint MemoryLoad;
        public ulong TotalPhys;
        public ulong AvailPhys;
        public ulong TotalPageFile;
        public ulong AvailPageFile;
        public ulong TotalVirtual;
        public ulong AvailVirtual;
        public ulong AvailExtendedVirtual;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct PowerStatus
    {
        public byte AcLineStatus;
        public byte BatteryFlag;
        public byte BatteryLifePercent;
        public byte SystemStatusFlag;
        public int BatteryLifeTime;
        public int BatteryFullLifeTime;
    }

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GetSystemTimes(out FileTime idle, out FileTime kernel, out FileTime user);

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GlobalMemoryStatusEx(ref MemoryStatusEx status);

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GetSystemPowerStatus(out PowerStatus status);

    ulong _idle, _kernel, _user;
    long _rx, _tx;
    DateTime _netAt = DateTime.MinValue;

    public double Cpu { get; private set; }
    public double Ram { get; private set; }
    public double RamUsedGb { get; private set; }
    public double RamTotalGb { get; private set; }
    public double Disk { get; private set; }
    public double DiskFreeGb { get; private set; }
    public double DownKBps { get; private set; }
    public double UpKBps { get; private set; }
    public int Battery { get; private set; } = -1;
    public bool Charging { get; private set; }
    public TimeSpan Uptime => TimeSpan.FromMilliseconds(Environment.TickCount64);

    public void Sample()
    {
        if (GetSystemTimes(out var i, out var k, out var u))
        {
            ulong di = i.Value - _idle, dk = k.Value - _kernel, du = u.Value - _user;
            ulong total = dk + du;
            if (_kernel != 0 && total > 0) Cpu = Math.Clamp(1.0 - (double)di / total, 0, 1);
            _idle = i.Value;
            _kernel = k.Value;
            _user = u.Value;
        }

        var m = new MemoryStatusEx { Length = (uint)Marshal.SizeOf<MemoryStatusEx>() };
        if (GlobalMemoryStatusEx(ref m))
        {
            RamTotalGb = m.TotalPhys / 1073741824.0;
            RamUsedGb = (m.TotalPhys - m.AvailPhys) / 1073741824.0;
            Ram = RamTotalGb > 0 ? RamUsedGb / RamTotalGb : 0;
        }

        try
        {
            var d = new DriveInfo(Path.GetPathRoot(Environment.SystemDirectory) ?? "C:\\");
            Disk = 1.0 - (double)d.AvailableFreeSpace / d.TotalSize;
            DiskFreeGb = d.AvailableFreeSpace / 1073741824.0;
        }
        catch
        {
        }

        try
        {
            long rx = 0, tx = 0;
            foreach (var n in NetworkInterface.GetAllNetworkInterfaces())
            {
                if (n.OperationalStatus != OperationalStatus.Up) continue;
                if (n.NetworkInterfaceType == NetworkInterfaceType.Loopback) continue;
                var s = n.GetIPv4Statistics();
                rx += s.BytesReceived;
                tx += s.BytesSent;
            }
            var now = DateTime.UtcNow;
            if (_netAt != DateTime.MinValue)
            {
                double sec = Math.Max(0.001, (now - _netAt).TotalSeconds);
                DownKBps = Math.Max(0, (rx - _rx) / 1024.0 / sec);
                UpKBps = Math.Max(0, (tx - _tx) / 1024.0 / sec);
            }
            _rx = rx;
            _tx = tx;
            _netAt = now;
        }
        catch
        {
        }

        if (GetSystemPowerStatus(out var p))
        {
            Battery = p.BatteryFlag == 128 || p.BatteryLifePercent == 255 ? -1 : p.BatteryLifePercent;
            Charging = p.AcLineStatus == 1;
        }
    }
}
