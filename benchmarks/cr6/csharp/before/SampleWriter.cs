using System;

namespace FieldLink;

internal sealed class SampleWriter
{
    private readonly string device;
    private readonly Outbox pending;

    public SampleWriter(string device, Outbox pending)
    {
        this.device = device;
        this.pending = pending;
    }

    public void Append(ReadOnlyMemory<byte> sample)
    {
        pending.Enqueue(new Packet(Guid.NewGuid(), device, sample.ToArray()));
    }
}
