using System.IO;
using System.Net.WebSockets;
using System.Text;
using System.Text.Json;

namespace Liz.Services;

public sealed class CoreLink : IDisposable
{
    readonly Uri _uri;
    readonly CancellationTokenSource _cts = new();
    readonly SemaphoreSlim _sendLock = new(1, 1);
    ClientWebSocket? _ws;

    public event Action<JsonElement>? Message;
    public event Action<bool>? ConnectionChanged;

    public bool Connected => _ws?.State == WebSocketState.Open;

    public CoreLink(int port) => _uri = new Uri($"ws://127.0.0.1:{port}/");

    public void Start() => _ = Task.Run(RunAsync);

    async Task RunAsync()
    {
        var buffer = new byte[1 << 16];
        while (!_cts.IsCancellationRequested)
        {
            using var ws = new ClientWebSocket();
            ws.Options.KeepAliveInterval = TimeSpan.FromSeconds(15);
            try
            {
                await ws.ConnectAsync(_uri, _cts.Token);
                _ws = ws;
                ConnectionChanged?.Invoke(true);
                var acc = new MemoryStream();
                while (ws.State == WebSocketState.Open && !_cts.IsCancellationRequested)
                {
                    var r = await ws.ReceiveAsync(buffer, _cts.Token);
                    if (r.MessageType == WebSocketMessageType.Close) break;
                    acc.Write(buffer, 0, r.Count);
                    if (!r.EndOfMessage) continue;
                    var bytes = acc.ToArray();
                    acc.SetLength(0);
                    try
                    {
                        using var doc = JsonDocument.Parse(bytes);
                        Message?.Invoke(doc.RootElement.Clone());
                    }
                    catch (JsonException)
                    {
                    }
                }
            }
            catch
            {
            }
            finally
            {
                if (_ws == ws)
                {
                    _ws = null;
                    ConnectionChanged?.Invoke(false);
                }
            }
            try
            {
                await Task.Delay(1000, _cts.Token);
            }
            catch (TaskCanceledException)
            {
                break;
            }
        }
    }

    public async Task SendAsync(object payload)
    {
        var ws = _ws;
        if (ws == null || ws.State != WebSocketState.Open) return;
        var data = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(payload));
        await _sendLock.WaitAsync();
        try
        {
            await ws.SendAsync(data, WebSocketMessageType.Text, true, _cts.Token);
        }
        catch
        {
        }
        finally
        {
            _sendLock.Release();
        }
    }

    public void Dispose()
    {
        _cts.Cancel();
        _ws?.Abort();
    }
}
