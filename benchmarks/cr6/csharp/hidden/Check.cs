using System;
using System.Collections.Generic;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using FieldLink;

internal static class Check
{
    private sealed class Probe : IProbe
    {
        public event Action<ReadOnlyMemory<byte>> Sample = delegate { };
        public void Emit(byte[] bytes) => Sample(bytes);
    }

    private sealed class Sink : IReceiver
    {
        public readonly List<Packet> Seen = new();
        public Task Reply = Task.CompletedTask;
        public Task AcceptAsync(Packet packet, CancellationToken cancellation)
        {
            Seen.Add(packet);
            return Reply;
        }
    }

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }

    public static async Task Main(string[] args)
    {
        var probe = new Probe();
        var sink = new Sink();
        var mirror = new Sink();
        var terminal = new Terminal(args[0] == "C2" ? new[] {sink, mirror} : new[] {sink});
        using var session = terminal.Connect("A", probe);
        var data = new byte[] {17};
        switch (args[0])
        {
            case "C1":
                probe.Emit(data);
                data[0] = 42;
                await terminal.SyncAsync();
                Require(sink.Seen[0].Content.ToArray()[0] == 17, "Stored bytes changed");
                break;
            case "C2":
                var gate = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
                sink.Reply = gate.Task;
                probe.Emit(data);
                var sync = terminal.SyncAsync();
                var premature = sync.IsCompleted || mirror.Seen.Count != 0;
                gate.SetResult(true);
                await sync;
                Require(!premature && mirror.Seen.Count == 1, "Advanced before first acknowledgment");
                break;
            case "C3":
                session.Dispose();
                using (terminal.Connect("B", probe)) probe.Emit(data);
                await terminal.SyncAsync();
                Require(sink.Seen.Count == 1 && sink.Seen[0].Device == "B", "Closed session received sample");
                break;
            case "C4":
                probe.Emit(data);
                sink.Reply = Task.FromException(new IOException());
                try
                {
                    await terminal.SyncAsync();
                    throw new InvalidOperationException("Expected connection loss");
                }
                catch (IOException) { }
                sink.Reply = Task.CompletedTask;
                await terminal.SyncAsync();
                Require(sink.Seen.Count == 2 && sink.Seen[0].RecordId == sink.Seen[1].RecordId,
                    "Retry used a new record ID");
                break;
            default: throw new ArgumentException(args[0]);
        }
    }
}
