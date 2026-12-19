using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;

namespace FieldLink;

internal readonly record struct Reading(string Device, ReadOnlyMemory<byte> Content)
{
    public Packet ToPacket() => new(Guid.NewGuid(), Device, Content);
}

internal sealed class Outbox
{
    private readonly Queue<Reading> records = new();

    public void Enqueue(Reading reading) => records.Enqueue(reading);

    public async Task DrainAsync(Delivery delivery, CancellationToken cancellation)
    {
        while (records.TryPeek(out var reading))
        {
            cancellation.ThrowIfCancellationRequested();
            await delivery.SendAsync(reading.ToPacket(), cancellation).ConfigureAwait(false);
            records.Dequeue();
        }
    }
}
