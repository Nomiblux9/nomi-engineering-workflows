using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;

namespace FieldLink;

public sealed class Terminal
{
    private readonly Outbox pending = new();
    private readonly Delivery delivery;

    public Terminal(IEnumerable<IReceiver> receivers)
    {
        delivery = new Delivery(receivers);
    }

    public IDisposable Connect(string device, IProbe probe)
    {
        var writer = new SampleWriter(device, pending);
        return new Subscription(probe, sample => writer.Append(sample));
    }

    public Task SyncAsync(CancellationToken cancellation = default) =>
        pending.DrainAsync(delivery, cancellation);
}
