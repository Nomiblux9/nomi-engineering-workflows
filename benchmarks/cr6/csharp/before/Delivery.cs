using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;

namespace FieldLink;

internal sealed class Delivery
{
    private readonly IReceiver[] targets;

    public Delivery(IEnumerable<IReceiver> receivers)
    {
        targets = receivers.ToArray();
    }

    public async Task SendAsync(Packet packet, CancellationToken cancellation)
    {
        foreach (var target in targets)
            await target.AcceptAsync(packet, cancellation).ConfigureAwait(false);
    }
}
