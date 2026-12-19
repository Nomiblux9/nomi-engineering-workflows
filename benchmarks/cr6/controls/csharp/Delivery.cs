using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;

namespace FieldLink;

internal sealed class Delivery
{
    private delegate Task Send(Packet packet, CancellationToken cancellation);
    private readonly List<Send> targets = new();

    public Delivery(IEnumerable<IReceiver> receivers)
    {
        foreach (var receiver in receivers)
            targets.Add(receiver.AcceptAsync);
    }

    public async Task SendAsync(Packet packet, CancellationToken cancellation)
    {
        foreach (var send in targets)
            await send(packet, cancellation).ConfigureAwait(false);
    }
}
