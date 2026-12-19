using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;

namespace FieldLink;

internal sealed class Outbox
{
    private readonly Queue<Packet> records = new();

    public void Enqueue(Packet packet) => records.Enqueue(packet);

    public async Task DrainAsync(Delivery delivery, CancellationToken cancellation)
    {
        while (records.Count != 0)
        {
            cancellation.ThrowIfCancellationRequested();
            var packet = records.Peek();
            await delivery.SendAsync(packet, cancellation).ConfigureAwait(false);
            records.Dequeue();
        }
    }
}
