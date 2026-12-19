using System;
using System.Threading;

namespace FieldLink;

internal sealed class Subscription : IDisposable
{
    private Action? release;

    public Subscription(IProbe probe, Action<ReadOnlyMemory<byte>> handler)
    {
        probe.Sample += handler.Invoke;
        release = () => probe.Sample -= handler;
    }

    public void Dispose() => Interlocked.Exchange(ref release, null)?.Invoke();
}
