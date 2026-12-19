using System;
using System.Threading;
using System.Threading.Tasks;

namespace FieldLink;

public interface IProbe
{
    event Action<ReadOnlyMemory<byte>> Sample;
}

public sealed record Packet(Guid RecordId, string Device, ReadOnlyMemory<byte> Content);

public interface IReceiver
{
    Task AcceptAsync(Packet packet, CancellationToken cancellation);
}
