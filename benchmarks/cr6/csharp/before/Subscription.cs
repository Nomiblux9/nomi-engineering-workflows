using System;

namespace FieldLink;

internal sealed class Subscription : IDisposable
{
    private readonly IProbe probe;
    private readonly Action<ReadOnlyMemory<byte>> handler;
    private bool closed;

    public Subscription(IProbe probe, Action<ReadOnlyMemory<byte>> handler)
    {
        this.probe = probe;
        this.handler = handler;
        probe.Sample += handler;
    }

    public void Dispose()
    {
        if (closed) return;
        probe.Sample -= handler;
        closed = true;
    }
}
