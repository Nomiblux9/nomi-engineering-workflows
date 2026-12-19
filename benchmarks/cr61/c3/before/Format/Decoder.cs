using System;
using System.Text;

namespace Glacier;

public sealed record Record(string Tenant, int Epoch, string Key);

public sealed class Decoder(Func<ReadOnlyMemory<byte>, string> decodeKey)
{
    public Row Parse(string tenant, ReadOnlyMemory<byte> frame)
    {
        var epoch = frame.Span[0];
        return new Row(tenant, epoch, () => decodeKey(frame[1..]));
    }

    public static Decoder Utf8 => new(bytes => Encoding.UTF8.GetString(bytes.Span));
}

public sealed record Row(string Tenant, int Epoch, Func<string> Key)
{
    public Record Materialize() => new(Tenant, Epoch, Key());
}
