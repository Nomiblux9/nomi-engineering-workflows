using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;

namespace FieldLink;

internal sealed class Delivery
{
    private delegate Task Send(Packet packet, CancellationToken cancellation);
    private readonly Send dispatch = null!;

    public Delivery(IEnumerable<IReceiver> receivers)
    {
        foreach (var receiver in receivers)
            dispatch += receiver.AcceptAsync;
    }

    public Task SendAsync(Packet packet, CancellationToken cancellation) =>
        dispatch(packet, cancellation);
}
