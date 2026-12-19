using System;

namespace FieldLink;

internal sealed class SampleWriter(string device, Outbox pending)
{
    public void Append(ReadOnlyMemory<byte> sample)
    {
        pending.Enqueue(new Reading(Guid.NewGuid(), device, sample.ToArray()));
    }
}
